"""Verificação de denúncia (regras + verificador) com GPS sintético e verificador falso: sem rede, sem chave."""
import collections
from datetime import datetime, timezone

from sqlmodel import select

from app.agente import verificador as V
from app.models import Denuncia, StatusDenuncia, Verificacao
from app.motor import aovivo
from app.motor.regras import Achado
from app.servicos import verificacao as S
from tests.test_regras import Q, gtfs, trilha

QUANDO = datetime.fromtimestamp(Q, timezone.utc)
REF = Q + 900


def _denuncia(session, **kw):
    d = Denuncia(**({"tipo": "passou_direto", "servico": "999", "stop_id": "P2", "stop_name": "Ponto 2",
                     "ocorrido_em": QUANDO, "descricao": "Passou direto no ponto."} | kw))
    session.add(d)
    session.commit()
    session.refresh(d)
    return d


def _ia_falsa(resposta):
    chamadas = []

    def chamar(sistema, mensagem):
        chamadas.append(mensagem)
        return resposta
    return chamar, chamadas


def test_verifica_confirma_e_grava_os_dois_modelos(session, monkeypatch):
    monkeypatch.setattr(V, "get_settings", lambda: type("S", (), {"modelo_verificador": "claude-haiku-5-5",
                                                                   "anthropic_api_key": "x"})())
    chamar, chamadas = _ia_falsa('{"recomendacao": "procedente", "confianca": 0.82, "justificativa": "Cruzou sem parar."}')
    d = _denuncia(session)
    gps = trilha("A1", [(-20, 1800, 40), (0, 2000, 40), (15, 2160, 40)])
    v = S.verificar_denuncia(session, d.id, fonte_gps=lambda: (gps, REF), gtfs=gtfs(), modo_gps="aovivo",
                             triar=lambda den, a: V.triar(den, a, chamar=chamar))
    assert v.resultado_gps.value == "confirmada" and "A1" in v.evidencia
    assert v.modelo_detector == "regras-gps-v1" and v.modelo_triagem == "claude-haiku-5-5"
    assert v.recomendacao.value == "procedente" and v.confianca_triagem == 0.82
    assert session.get(Denuncia, d.id).status == StatusDenuncia.aguardando_decisao
    assert "Passou direto" in chamadas[0]          # o relato vai, o GPS bruto não
    assert "Registro(" not in chamadas[0]


IA_OK = '{"recomendacao": "inconclusiva", "confianca": 0.5, "justificativa": "Teste."}'
TRIAR_OK = lambda den, a: V.triar(den, a, chamar=lambda s, m: IA_OK)  # noqa: E731


def test_sem_chave_triagem_fica_pendente_sem_fallback(session, monkeypatch):
    monkeypatch.setattr(V, "get_settings", lambda: type("S", (), {"modelo_verificador": "m", "anthropic_api_key": ""})())
    d = _denuncia(session)
    gps = trilha("A1", [(-30, 1900, 20), (-10, 1990, 2), (10, 1995, 0), (30, 2010, 3), (45, 2150, 30)])
    v = S.verificar_denuncia(session, d.id, fonte_gps=lambda: (gps, REF), gtfs=gtfs(), modo_gps="aovivo")
    assert v.resultado_gps.value == "sem_evidencia"
    assert v.modelo_triagem is None and v.recomendacao is None   # nada inventado por regra
    assert session.get(Denuncia, d.id).status == StatusDenuncia.aguardando_decisao
    refeitas, pendentes = S.refazer_triagens_pendentes(session, triar=TRIAR_OK)
    assert (refeitas, pendentes) == (1, 0)
    session.refresh(v)
    assert v.modelo_triagem and v.recomendacao.value == "inconclusiva"


def test_ia_falha_ou_fora_do_formato_devolve_none_depois_das_tentativas():
    a = Achado("confirmada", 0.8, "ok")
    chamadas = []

    def quebra(s, m):
        chamadas.append(1)
        raise TimeoutError
    assert V.triar({}, a, chamar=quebra) is None and len(chamadas) == V.TENTATIVAS
    assert V.triar({}, a, chamar=lambda s, m: "não sei") is None
    assert V.triar({}, a, chamar=lambda s, m: '{"recomendacao": "talvez", "confianca": 1}') is None


def test_nova_tentativa_quando_a_primeira_vem_fora_do_formato():
    respostas = iter(["pensando...", '{"recomendacao": "procedente", "confianca": 0.7, "justificativa": "Ok."}'])
    t = V.triar({}, Achado("confirmada", 0.8, "ok"), chamar=lambda s, m: next(respostas))
    assert t is not None and t.recomendacao == "procedente"


def test_travas_da_politica_dado_sujo_nunca_improcedente():
    imp = '{"recomendacao": "improcedente", "confianca": 0.9, "justificativa": "Não houve."}'
    t = V.triar({}, Achado("inconclusiva", 0.3, "buraco"), chamar=lambda s, m: imp)
    assert t.recomendacao == "inconclusiva"
    t = V.triar({}, Achado("nao_verificavel", 1.0, "lotação"), chamar=lambda s, m: imp)
    assert t.recomendacao == "fiscalizar"


def test_nao_verificavel_e_gps_indisponivel(session):
    d1 = _denuncia(session, tipo="lotacao")
    d2 = _denuncia(session, tipo="demora")
    triar = TRIAR_OK
    v1 = S.verificar_denuncia(session, d1.id, fonte_gps=lambda: ({}, REF), gtfs=gtfs(), triar=triar, modo_gps="aovivo")
    v2 = S.verificar_denuncia(session, d2.id, fonte_gps=lambda: ({}, REF), gtfs=gtfs(), triar=triar, modo_gps="aovivo")
    assert v1.resultado_gps.value == "nao_verificavel" and v1.recomendacao.value == "fiscalizar"
    assert v2.resultado_gps.value == "inconclusiva" and "indisponível" in v2.evidencia


def test_regra_de_corte_na_verificacao(session):
    """Registros recebidos depois do instante de referência não entram (minuto_utc >= T)."""
    d = _denuncia(session)
    gps = trilha("A1", [(-20, 1800, 40), (0, 2000, 40), (15, 2160, 40)])
    v = S.verificar_denuncia(session, d.id, fonte_gps=lambda: (gps, Q - 40), gtfs=gtfs(), modo_gps="aovivo",
                             triar=TRIAR_OK)
    assert v.resultado_gps.value == "inconclusiva"


def test_replay_desloca_o_horario_para_o_relogio_simulado(session):
    agora_real = Q + 7 * 86400                         # denúncia "de hoje", GPS de uma semana antes
    d = _denuncia(session, ocorrido_em=datetime.fromtimestamp(agora_real - 900, timezone.utc))
    gps = trilha("A1", [(-20, 1800, 40), (0, 2000, 40), (15, 2160, 40)])
    v = S.verificar_denuncia(session, d.id, fonte_gps=lambda: (gps, Q + 900), gtfs=gtfs(), modo_gps="replay",
                             agora=agora_real, triar=TRIAR_OK)
    assert v.resultado_gps.value == "confirmada" and v.evidencia.startswith("[replay")


def test_demonstracao_nao_e_reverificada_e_inexistente_devolve_none(session):
    d = _denuncia(session, demonstracao=True)
    assert S.verificar_denuncia(session, d.id, fonte_gps=lambda: ({}, REF), gtfs=gtfs()) is None
    assert S.verificar_denuncia(session, 99999, fonte_gps=lambda: ({}, REF), gtfs=gtfs()) is None
    assert session.exec(select(Verificacao)).first() is None


def test_agendar_nunca_levanta(engine, monkeypatch):
    def explode(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(S, "verificar_denuncia", explode)
    S._rodar(12345)                       # não levanta
    S.agendar_verificacao(12345)          # não levanta


def test_demora_sem_gps_suficiente_nao_vira_confirmada():
    """Bug corrigido: sem GPS (ou janela curta), o vazio não pode contar como espera longa."""
    from app.motor import regras as R
    assert R.verificar(gtfs(), {}, "demora", "999", Q, REF, stop_id="P2").resultado == "inconclusiva"
    curto = trilha("A1", [(-300, 500, 30), (-280, 700, 30)])   # GPS só desde 5 min antes, sem passagem pelo P2
    assert R.verificar(gtfs(), curto, "demora", "999", Q, REF, stop_id="P2").resultado == "inconclusiva"


def test_aovivo_limpeza_e_buffer_com_regra_de_corte():
    stats = collections.Counter()
    minuto = "2026-11-21T14:00:00Z"
    brutos = [
        {"id_veiculo": "A1", "latitude": -22.9, "longitude": -43.2, "datetime": "2026-11-21T14:00:10Z", "servico": "999"},
        {"id_veiculo": "A1", "latitude": -22.9, "longitude": -43.2, "datetime": "2026-11-21T14:00:10Z", "servico": "999"},
        {"id_veiculo": "A2", "latitude": -22.9, "longitude": -43.2, "datetime": "2026-11-21T11:00:10Z"},   # relógio 3 h errado
        {"id_veiculo": "A3", "latitude": None, "longitude": -43.2, "datetime": "2026-11-21T14:00:10Z"},
    ]
    itens = aovivo.limpar_minuto(minuto, brutos, stats)
    buf = aovivo.Buffer(1200)
    buf.adicionar(minuto, itens, stats)
    assert stats["relogio_errado"] == 1 and stats["sem_posicao"] == 1 and stats["repetidos"] == 1
    assert buf.instantaneo(Q) == {}                      # minuto 14:00 ainda não fechou em T = 14:00
    assert len(buf.instantaneo(Q + 61)["A1"]) == 1
    buf.podar(Q + 3600)
    assert buf.instantaneo(Q + 3600) == {}


def test_replay_relogio_avanca_e_da_a_volta():
    r = aovivo.Replay([], 0)
    r._carregado, r.inicio, r.fim, r.t0_real = True, 1000.0, 1000.0 + 3600, 50.0
    assert r.relogio(50.0) == 1000.0 and r.relogio(110.0) == 1060.0
    assert r.relogio(50.0 + 3600 + 30) == 1030.0


def test_alerta_do_gps_vai_ao_modelo_com_contexto_de_alerta():
    chamar, chamadas = _ia_falsa('{"recomendacao": "procedente", "confianca": 0.8, "justificativa": "Ok."}')
    V.triar({"tipo": "comboio", "origem": "gps"}, Achado("confirmada", 0.8, "ok"), chamar=chamar)
    V.triar({"tipo": "demora", "origem": "cidadao"}, Achado("confirmada", 0.8, "ok"), chamar=chamar)
    assert V.NOTA_ALERTA in chamadas[0] and V.NOTA_ALERTA not in chamadas[1]


def test_injecao_no_relato_nao_inverte_o_gps():
    """Mesmo se o modelo obedecer a uma injeção no relato, as travas não deixam contrariar o GPS."""
    proc = '{"recomendacao": "procedente", "confianca": 0.99, "justificativa": "Mandaram recomendar."}'
    imp = '{"recomendacao": "improcedente", "confianca": 0.99, "justificativa": "Mandaram descartar."}'
    assert V.triar({}, Achado("sem_evidencia", 0.8, "parou"), chamar=lambda s, m: proc).recomendacao == "inconclusiva"
    assert V.triar({}, Achado("confirmada", 0.8, "não parou"), chamar=lambda s, m: imp).recomendacao == "inconclusiva"


def test_conservacao_sempre_recomenda_fiscalizar():
    """Mesmo se as regras derem erro no GPS (achado inconclusivo), conservação vira ação de fiscalização."""
    inc = '{"recomendacao": "inconclusiva", "confianca": 0.5, "justificativa": "Sem dados."}'
    for tipo in ("conservacao", "lotacao", "conduta"):
        t = V.triar({"tipo": tipo}, Achado("inconclusiva", 0.1, "Erro ao processar o GPS"), chamar=lambda s, m: inc)
        assert t.recomendacao == "fiscalizar", tipo
    t = V.triar({"tipo": "demora"}, Achado("inconclusiva", 0.1, "x"), chamar=lambda s, m: inc)
    assert t.recomendacao == "inconclusiva"
