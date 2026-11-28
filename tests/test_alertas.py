"""Alertas proativos do GPS no fluxo das denúncias (origem=gps): migração, importação, filtro, painel e entrega."""
import csv
from datetime import datetime

import pytest
from sqlalchemy import create_engine, text
from sqlmodel import Session, select

from app import db
from app.agente.verificador import Triagem
from app.models import Canal, Denuncia, Origem, StatusDenuncia, TipoDenuncia, Verificacao
from scripts import importar_alertas as imp
from scripts.montar_entrega import juntar
from tests.conftest import TOKEN_TESTE
from tests.test_portal import base, nova  # noqa: F401  (fixture e fábrica de denúncias)

AUTH = {"Authorization": f"Bearer {TOKEN_TESTE}"}
COLUNAS = ["id_evento", "detectado_em", "tipo", "servico", "id_veiculo", "stop_id", "descricao", "evidencia",
           "confianca", "modelo_detector"]
LINHAS = [
    ["ev-0001", "2026-01-03T13:02:00Z", "comboio", "2336", "SA-01056", "5139O00231C0", "Dois juntos", "ev A", "0.60", "regras-gps-v1"],
    ["ev-0002", "2026-01-03T13:05:00Z", "comboio", "306", "sa-00430", "4122O00293C0", "Dois juntos", "ev B", "0.85", "regras-gps-v1"],
    ["ev-0003", "2026-01-03T13:06:00Z", "comboio", "306", "SA-00431", "4122O00293C0", "Dois juntos", "ev C", "0.75", "regras-gps-v1"],
    ["ev-0004", "2026-01-03T13:18:00Z", "buraco", "SP864", "", "5163O00001C9", "Intervalo de 16 min", "ev D", "0.70", "regras-gps-v1"],
    ["ev-0005", "2026-01-03T13:19:00Z", "buraco", "SP864", "", "5163O00001C9", "Intervalo de 20 min", "ev E", "0.60", "regras-gps-v1"],
    ["ev-0006", "2026-01-03T13:20:00Z", "buraco", "483", "", "2020O00082C0", "Intervalo de 30 min", "ev F", "0.45", "regras-gps-v1"],
    ["ev-0007", "2026-01-03T13:30:00Z", "desvio", "202", "SA-03618", "", "Fora do traçado", "ev G", "0.80", "regras-gps-v1"],
    ["ev-0008", "2026-01-03T13:31:00Z", "desvio", "202", "SA-03619", "", "Fora do traçado", "ev H", "0.50", "regras-gps-v1"],
    ["ev-0009", "2026-01-03T13:32:00Z", "desvio", "202", "SA-03620", "", "Fora do traçado", "ev I", "0.80", "regras-gps-v1"],
    # dado sujo: confiança inválida, tipo desconhecido, data sem fuso, sem evidência, protocolo de cidadão
    ["ev-0010", "2026-01-03T13:40:00Z", "comboio", "306", "SA-1", "X", "d", "ev", "alta", "regras-gps-v1"],
    ["ev-0011", "2026-01-03T13:40:00Z", "velocidade", "306", "SA-1", "X", "d", "ev", "0.9", "regras-gps-v1"],
    ["ev-0012", "2026-01-03T13:40:00", "buraco", "306", "", "X", "d", "ev", "0.9", "regras-gps-v1"],
    ["ev-0013", "2026-01-03T13:40:00Z", "buraco", "306", "", "X", "d", "", "0.9", "regras-gps-v1"],
    ["FO-ABCDEF", "2026-01-03T13:40:00Z", "desvio", "306", "", "", "d", "ev", "0.9", "regras-gps-v1"],
]


def triagem_falsa(dados, achado):
    assert "telefone" not in dados and achado.resultado == "confirmada"
    return Triagem("procedente", 0.77, f"Teste: {dados['tipo']} da linha {dados['servico']}.", "claude-teste")


@pytest.fixture
def arquivo(tmp_path):
    caminho = tmp_path / "eventos.csv"
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUNAS)
        w.writerows(LINHAS)
    return str(caminho)


@pytest.fixture
def alertas(session, arquivo):
    validos, _ = imp.ler_alertas(arquivo)
    imp.importar(session, imp.escolher(validos, 6), triar=triagem_falsa, nomes_pontos={"4122O00293C0": "Radialista"})


# ---------- migração ----------

def test_migracao_sqlite_adiciona_origem_e_e_idempotente(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path / 'antigo.db'}")
    with eng.begin() as conn:  # tabela como era antes de `origem`
        conn.execute(text("CREATE TABLE denuncia (id INTEGER PRIMARY KEY, protocolo VARCHAR NOT NULL, "
                          "criada_em DATETIME NOT NULL, canal VARCHAR(8) NOT NULL, tipo VARCHAR(13) NOT NULL, "
                          "descricao VARCHAR NOT NULL, servico VARCHAR NOT NULL, id_veiculo VARCHAR, "
                          "ocorrido_em DATETIME NOT NULL, latitude FLOAT, longitude FLOAT, stop_id VARCHAR, "
                          "stop_name VARCHAR, status VARCHAR(18) NOT NULL, demonstracao BOOLEAN NOT NULL)"))
        conn.execute(text("INSERT INTO denuncia VALUES (1, 'FO-AAAAAA', '2026-11-28 10:00:00', 'web', 'demora', '', "
                          "'483', NULL, '2026-11-28 09:50:00', NULL, NULL, NULL, NULL, 'recebida', 0)"))
    db.migrar(eng)
    db.migrar(eng)  # segunda vez não faz nada
    with eng.connect() as conn:
        colunas = {l[1] for l in conn.execute(text("PRAGMA table_info(denuncia)"))}
        indices = {l[1] for l in conn.execute(text("PRAGMA index_list(denuncia)"))}
    assert "origem" in colunas and "ix_denuncia_origem" in indices
    with Session(eng) as s:
        assert s.get(Denuncia, 1).origem == Origem.cidadao


def test_migracao_em_banco_novo_nao_quebra(engine):
    db.migrar(engine)  # tabela já criada com `origem` pelo create_all


# ---------- importação ----------

def test_ler_alertas_descarta_dado_sujo(arquivo):
    validos, sujas = imp.ler_alertas(arquivo)
    assert len(validos) == 9 and sujas == 5
    assert validos[0]["detectado_em"] == datetime(2026, 1, 3, 13, 2)  # UTC sem fuso no banco


def test_escolher_equilibra_tipos_por_confianca(arquivo):
    validos, _ = imp.ler_alertas(arquivo)
    escolhidos = [a["id_evento"] for a in imp.escolher(validos, 6)]
    # rodízio buraco/comboio/desvio, maior confiança primeiro; empate desvio 0.80: o mais antigo
    assert escolhidos == ["ev-0004", "ev-0002", "ev-0007", "ev-0005", "ev-0003", "ev-0009"]
    assert len(imp.escolher(validos, 100)) == 9


def test_importar_cria_denuncia_e_verificacao_idempotente(session, arquivo, alertas):
    dens = session.exec(select(Denuncia).order_by(Denuncia.protocolo)).all()
    assert [d.protocolo for d in dens] == ["ev-0002", "ev-0003", "ev-0004", "ev-0005", "ev-0007", "ev-0009"]
    d = dens[0]
    assert d.origem == Origem.gps and d.canal == Canal.gps and d.tipo == TipoDenuncia.comboio
    assert d.status == StatusDenuncia.aguardando_decisao and d.demonstracao is False
    assert d.id_veiculo == "SA-00430" and d.stop_name == "Radialista" and d.descricao == "Dois juntos"
    assert d.ocorrido_em == datetime(2026, 1, 3, 13, 5) and d.latitude is None
    buraco = next(x for x in dens if x.protocolo == "ev-0004")
    assert buraco.id_veiculo is None and buraco.stop_name is None
    v = session.exec(select(Verificacao).where(Verificacao.denuncia_id == d.id)).one()
    assert v.resultado_gps.value == "confirmada" and v.evidencia == "ev B" and v.confianca_detector == 0.85
    assert v.modelo_detector == "regras-gps-v1" and v.modelo_triagem == "claude-teste"
    assert v.recomendacao == "procedente" and v.confianca_triagem == 0.77

    validos, _ = imp.ler_alertas(arquivo)
    assert imp.importar(session, imp.escolher(validos, 6), triar=triagem_falsa) == (0, 6)
    assert len(session.exec(select(Verificacao)).all()) == 6


def test_importar_sem_chave_deixa_triagem_pendente(session, arquivo, monkeypatch):
    from app.config import Settings
    from app.agente import verificador

    monkeypatch.setattr(verificador, "get_settings", lambda: Settings(anthropic_api_key=""))
    validos, _ = imp.ler_alertas(arquivo)
    assert imp.importar(session, imp.escolher(validos, 1)) == (1, 0)
    v = session.exec(select(Verificacao)).one()
    assert v.modelo_triagem is None and v.recomendacao is None   # sem fallback por regra


# ---------- API ----------

def test_lista_filtro_origem(client, base, alertas):  # noqa: F811
    def ids(params):
        r = client.get("/api/denuncias", params=params)
        assert r.status_code == 200, r.text
        return {i["protocolo"] for i in r.json()["itens"]}

    assert ids({"origem": "gps"}) == {"ev-0002", "ev-0003", "ev-0004", "ev-0005", "ev-0007", "ev-0009"}
    assert ids({"origem": "cidadao"}) == {"FO-AAAAAA", "FO-BBBBBB", "FO-CCCCCC", "FO-DDDDDD"}
    assert len(ids({})) == 10
    assert ids({"origem": "gps", "tipo": "comboio"}) == {"ev-0002", "ev-0003"}
    assert client.get("/api/denuncias", params={"origem": "cidadão"}).status_code == 422


def test_detalhe_e_decisao_de_alerta(client, alertas):
    r = client.get("/api/denuncias/EV-0002")  # aceita maiúsculas
    assert r.status_code == 200, r.text
    det = r.json()
    assert det["origem"] == "gps" and det["canal"] == "gps" and det["protocolo"] == "ev-0002"
    assert det["recomendacao"] == "procedente" and det["verificacoes"][0]["modelo_triagem"] == "claude-teste"
    r = client.post("/api/denuncias/ev-0002/decisao", headers=AUTH,
                    json={"decisao_humana": "aceitou", "resultado_final": "procedente", "operador": "Ana (SMTR)"})
    assert r.status_code == 200 and r.json()["status"] == "procedente"
    assert client.get("/api/denuncias/ev-9999").status_code == 404


def test_protocolo_publico_nao_mostra_alerta(client, alertas):
    assert client.get("/api/protocolo/ev-0002").status_code == 404


def test_consultar_protocolo_do_agente_nao_mostra_alerta(alertas):
    from app.agente import ferramentas

    assert "erro" in ferramentas.consultar_protocolo("ev-0002")
    assert "comboio" not in ferramentas.TIPOS and "buraco" not in ferramentas.TIPOS


@pytest.mark.parametrize("mudanca", [{"tipo": "comboio"}, {"tipo": "buraco"}, {"canal": "gps"}])
def test_cidadao_nao_cria_alerta(client, mudanca):
    corpo = {"tipo": "demora", "servico": "483"} | mudanca
    assert client.post("/api/denuncias", json=corpo).status_code == 422


def test_resumo_conta_alertas_e_ranking_nao(client, base, alertas):  # noqa: F811
    # o resumo é a fila inteira (bate com a lista e com decisoes.csv), separado por origem
    r = client.get("/api/painel/resumo").json()
    assert r["por_origem"] == {"cidadao": 4, "gps": r["total"] - 4} and r["total"] > 4
    assert r["por_tipo"]["comboio"] + r["por_tipo"]["buraco"] > 0
    assert sum(h["total"] for h in r["por_hora"]) == r["total"]
    # os rankings de "mais denunciadas" seguem só com denúncias de cidadãos
    linhas = {l["servico"] for l in client.get("/api/painel/ranking/linhas").json()}
    assert linhas == {"483", "006", "629"}
    veiculos = {v["id_veiculo"] for v in client.get("/api/painel/ranking/veiculos").json()}
    assert not any(v.startswith("SA-") for v in veiculos)


def test_exportar_inclui_alerta_com_detectado_original(client, alertas):
    linhas = list(csv.DictReader(client.get("/api/exportar/eventos.csv").text.splitlines()))
    ev = {l["id_evento"]: l for l in linhas}
    assert set(ev) == {"ev-0002", "ev-0003", "ev-0004", "ev-0005", "ev-0007", "ev-0009"}
    assert ev["ev-0002"]["detectado_em"] == "2026-01-03T13:05:00Z" and ev["ev-0002"]["tipo"] == "comboio"
    assert ev["ev-0002"]["confianca"] == "0.85" and ev["ev-0002"]["evidencia"] == "ev B"
    client.post("/api/denuncias/ev-0002/decisao", headers=AUTH,
                json={"decisao_humana": "aceitou", "resultado_final": "procedente", "operador": "Ana (SMTR)"})
    decs = list(csv.DictReader(client.get("/api/exportar/decisoes.csv").text.splitlines()))
    assert [d["id_evento"] for d in decs] == ["ev-0002"] and decs[0]["modelo_triagem"] == "claude-teste"


# ---------- montar_entrega ----------

def test_montar_entrega_nao_duplica_alerta():
    arquivo = [{"id_evento": "ev-0001", "confianca": "0.60"}, {"id_evento": "ev-0002", "confianca": "0.85"}]
    banco = [{"id_evento": "ev-0002", "confianca": "0.85", "x": "banco"}, {"id_evento": "FO-AAAAAA"}]
    final = juntar(arquivo, banco)
    assert [l["id_evento"] for l in final] == ["ev-0001", "ev-0002", "FO-AAAAAA"]
    assert final[1].get("x") == "banco"
