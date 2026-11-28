"""Agente de atendimento: ferramentas (GTFS sintético, GPS falso), loop de tool_use com cliente Anthropic falso,
fallback para o menu v0 sem chave, e o chat web /api/chat. Sem rede e sem chave real."""
import asyncio
import json
import logging
from datetime import datetime, timezone
from types import SimpleNamespace

import numpy as np
import pytest
from sqlmodel import select

import app.main  # noqa: F401  importa as rotas ANTES de qualquer monkeypatch de config.get_settings
from app import config
from app.agente import atendimento, ferramentas
from app.api import chat
from app.config import Settings
from app.models import Canal, Denuncia
from app.motor import aovivo
from app.motor import servico as motor
from app.motor.geo import KX, LAT0, ts
from app.motor.gps import Registro
from app.motor.gtfs import Gtfs
from app.motor.previsao import Previsor
from app.servicos import verificacao
from app.whatsapp import dispatcher, meta, sessao as sessoes
from app.whatsapp.mensagem import TIPO_LOCALIZACAO, TIPO_OUTRO, TIPO_TEXTO, MensagemRecebida

T = ts("2026-11-21T14:10:00Z")
WA_ID = "5521900001234"


def lon(m):
    return m / KX - 43.2


def reg(t, m_recebido, metro, shape="s1", servico="999"):
    return Registro(t, LAT0, lon(metro), shape, servico, 30.0, m_recebido)


# ---------- fixtures ----------

@pytest.fixture(autouse=True)
def configuracao(monkeypatch):
    """Nunca lê o .env do desenvolvedor: por padrão, com chave falsa (o cliente é sempre falso nos testes)."""
    def _configurar(chave="chave-falsa"):
        s = Settings(_env_file=None, anthropic_api_key=chave, modelo_atendimento="modelo-teste")
        monkeypatch.setattr(config, "get_settings", lambda: s)
        return s

    _configurar()
    sessoes.limpar_tudo()
    chat.limpar_tudo()
    yield _configurar
    sessoes.limpar_tudo()
    chat.limpar_tudo()


@pytest.fixture
def gtfs_sintetico(monkeypatch):
    """Reta de 3 km para leste (linha 999, destino Fim), pontos P1, P2, P3 a 1, 2 e 3 km."""
    pontos = {f"P{k}": (f"Ponto {k}", LAT0, lon(1000 * k)) for k in (1, 2, 3)}
    g = Gtfs(pontos=pontos,
             tracados={"s1": (np.array([0.0, 3000.0]), np.array([0.0, 0.0]), np.array([0.0, 3000.0]))},
             info={"s1": ("999", "R", "0", "Fim")}, seq={"s1": [(1, "P1"), (2, "P2"), (3, "P3")]})
    prev = Previsor(g, {"trechos": {"P1|P2": 120.0, "P2|P3": 180.0}})
    monkeypatch.setattr(motor, "gtfs", lambda: g)
    monkeypatch.setattr(motor, "previsor", lambda: prev)
    ferramentas._indice.clear()
    yield g
    ferramentas._indice.clear()


@pytest.fixture
def gps(monkeypatch):
    """GPS falso: `gps.dados` (id_veiculo -> registros) e `gps.modo`."""
    estado = SimpleNamespace(dados={}, modo="aovivo")
    monkeypatch.setattr(aovivo, "gps_agora", lambda: (estado.dados, T))
    monkeypatch.setattr(aovivo, "modo", lambda: estado.modo)
    return estado


@pytest.fixture
def agendadas(monkeypatch):
    chamadas = []
    monkeypatch.setattr(verificacao, "agendar_verificacao", lambda den_id: chamadas.append(den_id))
    return chamadas


class ClienteFalso:
    """Imita anthropic.Anthropic: cada create devolve a próxima resposta roteirizada e guarda os argumentos."""

    def __init__(self, roteiro):
        self.roteiro = list(roteiro)
        self.chamadas = []
        self.messages = self

    def create(self, **kwargs):
        self.chamadas.append(json.loads(json.dumps(kwargs, default=str)))
        r = self.roteiro.pop(0) if len(self.roteiro) > 1 else self.roteiro[0]
        if isinstance(r, Exception):
            raise r
        return r


def texto(t):
    return SimpleNamespace(content=[SimpleNamespace(type="text", text=t)], stop_reason="end_turn")


def ferramenta(nome, entrada, uid="tu_1", t=None):
    blocos = ([SimpleNamespace(type="text", text=t)] if t else []) + [
        SimpleNamespace(type="tool_use", id=uid, name=nome, input=entrada)]
    return SimpleNamespace(content=blocos, stop_reason="tool_use")


# ---------- ferramentas ----------

def test_ponto_mais_proximo_ordena_por_distancia(gtfs_sintetico):
    r = ferramentas.ponto_mais_proximo(LAT0, lon(1900))
    assert [p["stop_id"] for p in r["pontos"]] == ["P2", "P1", "P3"]
    assert r["pontos"][0]["distancia_m"] == 100 and r["pontos"][0]["linhas"] == ["999"]


def test_ponto_mais_proximo_fora_da_area(gtfs_sintetico):
    r = ferramentas.ponto_mais_proximo(-23.5, -46.6)  # São Paulo
    assert r["pontos"] == [] and "3 km" in r["mensagem"]


def test_ponto_mais_proximo_coordenada_invalida(gtfs_sintetico):
    assert "erro" in ferramentas.executar("ponto_mais_proximo", {"lat": 200, "lon": 0})


def test_linhas_do_ponto(gtfs_sintetico):
    assert ferramentas.linhas_do_ponto("P2")["linhas"] == [{"servico": "999", "destino": "Fim"}]
    assert "erro" in ferramentas.linhas_do_ponto("NAO-EXISTE")


def test_prever_chegada_usa_so_registros_disponiveis(gtfs_sintetico, gps):
    gps.dados = {
        "A1": [reg(T - 40, T - 60, 900), reg(T - 10, T - 60, 1500)],   # km 1,5: P3 em 60 + 180 s
        "B2": [reg(T - 20, T - 60, 2900)],                             # a 100 m do P3, já passou do P2
        "C3": [reg(T - 5, T, 1200)],                                   # recebido no minuto T: fora (regra de corte)
        "D4": [reg(T - 900, T - 960, 1000)],                           # posição velha demais
    }
    r = ferramentas.prever_chegada("P3")
    assert [o["id_veiculo"] for o in r["onibus"]] == ["B2", "A1"]  # mais perto primeiro
    a1 = r["onibus"][1]
    assert a1["minutos"] == 4 and a1["servico"] == "999" and a1["destino"] == "Fim"
    assert "aviso" not in r
    assert [o["id_veiculo"] for o in ferramentas.prever_chegada("P2")["onibus"]] == ["A1"]


def test_prever_chegada_filtra_linha_e_avisa_replay(gtfs_sintetico, gps):
    gps.dados = {"A1": [reg(T - 10, T - 60, 1500)]}
    gps.modo = "replay"
    r = ferramentas.prever_chegada("P3", servico="123")
    assert r["onibus"] == [] and "123" in r["mensagem"] and "simulado" in r["aviso"]


def test_prever_chegada_sem_gps(gtfs_sintetico, gps):
    r = ferramentas.prever_chegada("P2")
    assert r["onibus"] == [] and "Sem ônibus" in r["mensagem"]
    assert "erro" in ferramentas.prever_chegada("NAO-EXISTE")


def test_veiculos_proximos(gtfs_sintetico, gps):
    gps.dados = {"A1": [reg(T - 60, T - 120, 1950)], "Z9": [reg(T - 60, T - 120, 1950, servico="888")]}
    r = ferramentas.veiculos_proximos("999", LAT0, lon(2000))
    assert [v["id_veiculo"] for v in r["veiculos"]] == ["A1"]
    assert ferramentas.veiculos_proximos("777", LAT0, lon(2000))["veiculos"] == []


def test_registrar_denuncia_grava_e_agenda_verificacao(session, gtfs_sintetico, agendadas):
    r = ferramentas.executar("registrar_denuncia", {
        "tipo": "passou_direto", "servico": "999", "descricao": "Não parou. Meu zap 21987654321",
        "stop_id": "P2", "id_veiculo": "a1", "ocorrido_em": "2026-11-21T10:55:00-03:00"}, canal="web")
    assert r["protocolo"].startswith("FO-") and r["status"] == "recebida"
    den = session.exec(select(Denuncia)).one()
    assert agendadas == [den.id]
    assert den.canal == Canal.web and den.id_veiculo == "A1" and den.stop_name == "Ponto 2"
    assert den.latitude == pytest.approx(LAT0)  # coordenada do ponto quando o cidadão não mandou a dele
    assert den.ocorrido_em == datetime(2026, 11, 21, 13, 55)  # gravado em UTC
    assert "21987654321" not in den.descricao  # número digitado no relato é mascarado


def test_registrar_denuncia_invalida_nao_grava(session, gtfs_sintetico, agendadas):
    assert "Tipo inválido" in ferramentas.registrar_denuncia(tipo="briga", servico="999")["erro"]
    assert "erro" in ferramentas.registrar_denuncia(tipo="demora", servico="")
    assert "erro" in ferramentas.registrar_denuncia(tipo="demora", servico="999", ocorrido_em="2099-01-01T00:00:00Z")
    assert session.exec(select(Denuncia)).all() == [] and agendadas == []


def test_registrar_denuncia_sem_gtfs_ainda_grava(session, monkeypatch, agendadas):
    def sem_dados():
        raise FileNotFoundError("gtfs")
    monkeypatch.setattr(motor, "gtfs", sem_dados)
    r = ferramentas.registrar_denuncia(tipo="lotacao", servico="483", descricao="cheio", stop_id="X1")
    assert r["protocolo"].startswith("FO-") and len(agendadas) == 1


def test_consultar_protocolo_sem_dado_pessoal(session, gtfs_sintetico, agendadas):
    prot = ferramentas.registrar_denuncia(tipo="demora", servico="999", descricao="relato")["protocolo"]
    r = ferramentas.consultar_protocolo(prot.lower())
    assert r == {"protocolo": prot, "status": "recebida"}   # só a situação, nenhum outro dado da denúncia
    assert "erro" in ferramentas.consultar_protocolo("FO-NAOTEM")


def test_consultar_protocolo_recusa_formato_e_injecao(session):
    for entrada in ("FO-ABC' OR '1'='1", "%", "FO-%", "*", "1; DROP TABLE denuncia", "ev-0001", "", None):
        assert "erro" in ferramentas.consultar_protocolo(entrada)


def test_prompt_tem_regras_de_seguranca():
    p = atendimento.SISTEMA
    assert "Nunca informe dados de denúncias" in p and "SQL" in p and "190" in p


def test_executar_nunca_levanta(monkeypatch):
    assert "desconhecida" in ferramentas.executar("apagar_tudo", {})["erro"]
    assert "Argumentos" in ferramentas.executar("linhas_do_ponto", {"xyz": 1})["erro"]

    def sem_dados():
        raise FileNotFoundError("gtfs")
    monkeypatch.setattr(motor, "gtfs", sem_dados)
    assert "indisponíveis" in ferramentas.executar("linhas_do_ponto", {"stop_id": "P1"})["erro"]


# ---------- loop do agente ----------

def test_loop_chama_ferramenta_e_responde(session, gtfs_sintetico, agendadas):
    cliente = ClienteFalso([
        ferramenta("registrar_denuncia", {"tipo": "passou_direto", "servico": "999", "descricao": "não parou",
                                          "stop_id": "P2"}),
        texto("Registrado! Protocolo na mão. Sua denúncia é anônima: não guardamos seu número."),
    ])
    respostas, hist = atendimento.responder([], "sim, pode registrar", canal="whatsapp", cliente=cliente)
    assert respostas == ["Registrado! Protocolo na mão. Sua denúncia é anônima: não guardamos seu número."]
    den = session.exec(select(Denuncia)).one()
    assert agendadas == [den.id] and den.canal == Canal.whatsapp
    # 2ª chamada ao modelo leva o tool_result com o protocolo
    segunda = cliente.chamadas[1]
    resultado = segunda["messages"][-1]["content"][0]
    assert resultado["type"] == "tool_result" and resultado["tool_use_id"] == "tu_1"
    assert den.protocolo in resultado["content"]
    assert segunda["model"] == "modelo-teste" and segunda["tools"] == ferramentas.DEFINICOES
    assert [m["role"] for m in hist] == ["user", "assistant", "user", "assistant"]


def test_loop_tem_limite_de_voltas(gtfs_sintetico):
    cliente = ClienteFalso([ferramenta("linhas_do_ponto", {"stop_id": "P1"})])
    respostas, hist = atendimento.responder([], "oi", cliente=cliente)
    assert len(cliente.chamadas) == atendimento.MAX_VOLTAS
    assert respostas and "nó" in respostas[0]
    assert hist[-1]["role"] == "assistant"  # histórico fechado: a próxima chamada é válida


def test_erro_na_api_vira_agente_indisponivel():
    cliente = ClienteFalso([RuntimeError("timeout")])
    historico = [{"role": "user", "content": "oi"}, {"role": "assistant", "content": [{"type": "text", "text": "e aí"}]}]
    with pytest.raises(atendimento.AgenteIndisponivel):
        atendimento.responder(historico, "teste", cliente=cliente)
    assert len(historico) == 2  # histórico da sessão intacto


def test_sem_chave_agente_indisponivel(configuracao):
    configuracao(chave="")
    assert not atendimento.disponivel()
    with pytest.raises(atendimento.AgenteIndisponivel):
        atendimento.criar_cliente()


def test_cortar_historico_comeca_em_fala_do_cidadao():
    hist = []
    for i in range(15):
        hist += [{"role": "user", "content": f"msg {i}"},
                 {"role": "assistant", "content": [{"type": "tool_use", "id": f"t{i}", "name": "x", "input": {}}]},
                 {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{i}", "content": "{}"}]},
                 {"role": "assistant", "content": [{"type": "text", "text": "ok"}]}]
    cortado = atendimento.cortar(hist)
    assert len(cortado) <= atendimento.MAX_HISTORICO
    assert cortado[0]["role"] == "user" and isinstance(cortado[0]["content"], str)
    assert cortado[-1] == hist[-1]


# ---------- WhatsApp (dispatcher) ----------

@pytest.fixture
def envios(monkeypatch):
    enviados = []

    def falso(tipo):
        async def _enviar(wa_id, texto, *extra):
            enviados.append((tipo, wa_id, texto))
            return True
        return _enviar

    monkeypatch.setattr(meta, "enviar_texto", falso("texto"))
    monkeypatch.setattr(meta, "enviar_botoes", falso("botoes"))
    monkeypatch.setattr(meta, "pedir_localizacao", falso("localizacao"))
    return enviados


def _msg(tipo=TIPO_TEXTO, texto_=None, lat=None, lon_=None, mid="wamid.1"):
    return MensagemRecebida(wa_id=WA_ID, message_id=mid, tipo=tipo, texto=texto_, latitude=lat, longitude=lon_,
                            botao_id=None, recebida_em=datetime.now(timezone.utc))


def test_dispatcher_sem_chave_so_avisa_sem_fallback(configuracao, envios):
    configuracao(chave="")
    asyncio.run(dispatcher.tratar_mensagem(_msg(texto_="oi")))
    assert envios == [("texto", WA_ID, dispatcher.MSG_INDISPONIVEL)]


def test_dispatcher_erro_na_api_so_avisa_sem_fallback(monkeypatch, envios):
    monkeypatch.setattr(atendimento, "criar_cliente", lambda: ClienteFalso([RuntimeError("503")]))
    asyncio.run(dispatcher.tratar_mensagem(_msg(texto_="oi")))
    assert envios == [("texto", WA_ID, dispatcher.MSG_INDISPONIVEL)]


def test_dispatcher_com_agente_nao_passa_wa_id(monkeypatch, envios, caplog):
    cliente = ClienteFalso([texto("Opa! Me manda sua localização que eu acho o ponto.")])
    monkeypatch.setattr(atendimento, "criar_cliente", lambda: cliente)
    caplog.set_level(logging.DEBUG)
    asyncio.run(dispatcher.tratar_mensagem(_msg(texto_="quando chega o 999?")))
    assert envios == [("texto", WA_ID, "Opa! Me manda sua localização que eu acho o ponto."),
                      ("localizacao", WA_ID, dispatcher.MSG_BOTAO_LOCALIZACAO)]
    cliente.roteiro = [texto("Achei o ponto.")]
    asyncio.run(dispatcher.tratar_mensagem(_msg(tipo=TIPO_LOCALIZACAO, lat=-22.9, lon_=-43.2, mid="wamid.2")))
    assert envios[-1] == ("texto", WA_ID, "Achei o ponto.")
    ultima = cliente.chamadas[-1]["messages"]
    assert "lat=-22.900000, lon=-43.200000" in ultima[-1]["content"]
    assert len(ultima) == 3  # histórico guardado na sessão em memória
    assert WA_ID not in json.dumps(cliente.chamadas) and WA_ID not in caplog.text
    assert sessoes.obter(WA_ID).dados["historico"][-1]["role"] == "assistant"


def test_dispatcher_tipo_outro_com_agente(envios):
    asyncio.run(dispatcher.tratar_mensagem(_msg(tipo=TIPO_OUTRO)))
    assert envios == [("texto", WA_ID, dispatcher.MSG_SO_TEXTO)]


# ---------- chat web ----------

def test_chat_conversa_mantem_sessao(client, monkeypatch):
    cliente = ClienteFalso([texto("Fala! Em que posso ajudar?")])
    monkeypatch.setattr(atendimento, "criar_cliente", lambda: cliente)
    r = client.post("/api/chat", json={"texto": "oi"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["respostas"] == ["Fala! Em que posso ajudar?"] and len(corpo["sessao"]) == 32
    cliente.roteiro = [texto("Beleza.")]
    r2 = client.post("/api/chat", json={"sessao": corpo["sessao"], "lat": -22.9, "lon": -43.2, "texto": "tô aqui"})
    assert r2.json() == {"sessao": corpo["sessao"], "respostas": ["Beleza."]}
    msgs = cliente.chamadas[-1]["messages"]
    assert len(msgs) == 3 and "lat=-22.900000" in msgs[-1]["content"] and "tô aqui" in msgs[-1]["content"]


def test_chat_registra_denuncia_canal_web(client, session, monkeypatch, gtfs_sintetico, agendadas):
    cliente = ClienteFalso([ferramenta("registrar_denuncia", {"tipo": "demora", "servico": "999", "descricao": "40 min"}),
                            texto("Protocolo gerado.")])
    monkeypatch.setattr(atendimento, "criar_cliente", lambda: cliente)
    assert client.post("/api/chat", json={"texto": "sim"}).status_code == 200
    den = session.exec(select(Denuncia)).one()
    assert den.canal == Canal.web and agendadas == [den.id]


def test_chat_sessao_desconhecida_vira_nova(client, monkeypatch):
    cliente = ClienteFalso([texto("Oi.")])
    monkeypatch.setattr(atendimento, "criar_cliente", lambda: cliente)
    r = client.post("/api/chat", json={"sessao": "inventada", "texto": "oi"})
    assert r.status_code == 200 and r.json()["sessao"] != "inventada"
    assert len(cliente.chamadas[0]["messages"]) == 1


@pytest.mark.parametrize("corpo,status", [
    ({}, 400),
    ({"texto": "   "}, 400),
    ({"lat": -22.9}, 400),
    ({"lat": 123, "lon": -43.2}, 422),
    ({"texto": "x" * 2001}, 422),
])
def test_chat_validacao(client, corpo, status):
    r = client.post("/api/chat", json=corpo)
    assert r.status_code == status and "detail" in r.json()


def test_chat_sem_chave_503(client, configuracao):
    configuracao(chave="")
    r = client.post("/api/chat", json={"texto": "oi"})
    assert r.status_code == 503 and "indisponível" in r.json()["detail"]
