"""Testes da API do portal (contrato em docs/API.md)."""
import csv
import io
import re
from datetime import datetime, timedelta

import pytest
from sqlmodel import select

from app.models import (
    Decisao, DecisaoHumana, Denuncia, Recomendacao, ResultadoGPS, StatusDenuncia, TipoDenuncia, Verificacao,
)
from app.servicos import denuncias as srv
from app.servicos.tempo import agora_utc_naive
from tests.conftest import TOKEN_TESTE

ISO_Z = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
AUTH = {"Authorization": f"Bearer {TOKEN_TESTE}"}


def nova(session, protocolo, *, tipo=TipoDenuncia.passou_direto, servico="483", id_veiculo="B31003",
         ocorrido_em=datetime(2026, 11, 12, 10, 0), criada_em=None, status=StatusDenuncia.recebida,
         demonstracao=False, descricao="", stop_name=None, lat=-22.95, lon=-43.18):
    d = Denuncia(protocolo=protocolo, tipo=tipo, servico=servico, id_veiculo=id_veiculo, ocorrido_em=ocorrido_em,
                 criada_em=criada_em or ocorrido_em + timedelta(minutes=5), status=status,
                 demonstracao=demonstracao, descricao=descricao, stop_name=stop_name, latitude=lat, longitude=lon,
                 stop_id="2020O00082C0")
    session.add(d)
    session.commit()
    session.refresh(d)
    return d


def verificar(session, den, resultado, recomendacao=Recomendacao.procedente, quando=None, triagem="claude-haiku-5-5"):
    v = Verificacao(denuncia_id=den.id, resultado_gps=resultado, evidencia="GPS: teste", confianca_detector=0.8,
                    modelo_triagem=triagem, confianca_triagem=0.7, recomendacao=recomendacao, justificativa="ok",
                    criada_em=quando or den.criada_em + timedelta(seconds=30))
    session.add(v)
    session.commit()
    return v


def decidir(session, den, humana, final, quando=None):
    session.add(Decisao(denuncia_id=den.id, decisao_humana=humana, resultado_final=final, operador="Servidor Demo",
                        decidido_em=quando or den.criada_em + timedelta(minutes=10)))
    den.status = final
    session.add(den)
    session.commit()


@pytest.fixture
def base(session):
    """Cenário: 4 denúncias com tipos, status, linhas, verificações e decisões variados."""
    a = nova(session, "FO-AAAAAA", tipo=TipoDenuncia.passou_direto, servico="483", id_veiculo="B31003",
             ocorrido_em=datetime(2026, 11, 12, 10, 0), descricao="Passou direto no Ouro Preto",
             stop_name="Visconde de Ouro Preto")
    b = nova(session, "FO-BBBBBB", tipo=TipoDenuncia.demora, servico="483", id_veiculo="B31003",
             ocorrido_em=datetime(2026, 11, 12, 21, 30))
    c = nova(session, "FO-CCCCCC", tipo=TipoDenuncia.lotacao, servico="006", id_veiculo=None,
             ocorrido_em=datetime(2026, 11, 11, 11, 0), demonstracao=True, lat=None, lon=None)
    d = nova(session, "FO-DDDDDD", tipo=TipoDenuncia.nao_passou, servico="629", id_veiculo="B27043",
             ocorrido_em=datetime(2026, 11, 10, 9, 0))
    # A: primeiro inconclusiva, depois confirmada (vale a mais recente); decidida: aceitou -> procedente
    verificar(session, a, ResultadoGPS.inconclusiva, Recomendacao.inconclusiva)
    verificar(session, a, ResultadoGPS.confirmada, Recomendacao.procedente, quando=a.criada_em + timedelta(minutes=2))
    decidir(session, a, DecisaoHumana.aceitou, StatusDenuncia.procedente)
    # B: confirmada; primeira decisão aceitou, a vigente é rejeitou -> não concorda
    verificar(session, b, ResultadoGPS.confirmada)
    decidir(session, b, DecisaoHumana.aceitou, StatusDenuncia.procedente, quando=b.criada_em + timedelta(minutes=10))
    decidir(session, b, DecisaoHumana.rejeitou, StatusDenuncia.improcedente, quando=b.criada_em + timedelta(minutes=20))
    # C: não verificável, aguardando decisão
    verificar(session, c, ResultadoGPS.nao_verificavel, Recomendacao.inconclusiva)
    c.status = StatusDenuncia.aguardando_decisao
    session.add(c)
    session.commit()
    # D: sem verificação (recebida)
    return {"a": a, "b": b, "c": c, "d": d}


def protocolos(resp):
    assert resp.status_code == 200, resp.text
    return {i["protocolo"] for i in resp.json()["itens"]}


# ---------- lista ----------

def test_lista_sem_filtro_e_formato(client, base):
    r = client.get("/api/denuncias")
    corpo = r.json()
    assert corpo["total"] == 4 and corpo["pagina"] == 1 and corpo["por_pagina"] == 50
    assert [i["protocolo"] for i in corpo["itens"]] == ["FO-BBBBBB", "FO-AAAAAA", "FO-CCCCCC", "FO-DDDDDD"]
    a = next(i for i in corpo["itens"] if i["protocolo"] == "FO-AAAAAA")
    assert a["resultado_gps"] == "confirmada" and a["recomendacao"] == "procedente"  # verificação mais recente
    d = next(i for i in corpo["itens"] if i["protocolo"] == "FO-DDDDDD")
    assert d["resultado_gps"] is None and d["recomendacao"] is None
    assert set(a) == {"protocolo", "criada_em", "ocorrido_em", "canal", "tipo", "servico", "id_veiculo",
                      "stop_name", "status", "resultado_gps", "recomendacao", "demonstracao", "origem"}
    assert a["origem"] == "cidadao"


@pytest.mark.parametrize("params,esperado", [
    ({"servico": "483"}, {"FO-AAAAAA", "FO-BBBBBB"}),
    ({"servico": "006"}, {"FO-CCCCCC"}),
    ({"id_veiculo": "B27043"}, {"FO-DDDDDD"}),
    ({"tipo": "demora"}, {"FO-BBBBBB"}),
    ([("tipo", "demora"), ("tipo", "nao_passou")], {"FO-BBBBBB", "FO-DDDDDD"}),
    ({"status": "procedente"}, {"FO-AAAAAA"}),
    ([("status", "improcedente"), ("status", "recebida")], {"FO-BBBBBB", "FO-DDDDDD"}),
    ({"resultado_gps": "confirmada"}, {"FO-AAAAAA", "FO-BBBBBB"}),
    ([("resultado_gps", "nao_verificavel"), ("resultado_gps", "inconclusiva")], {"FO-CCCCCC"}),
    ({"desde": "2026-11-12T00:00:00Z"}, {"FO-AAAAAA", "FO-BBBBBB"}),
    ({"ate": "2026-11-11T12:00:00Z"}, {"FO-CCCCCC", "FO-DDDDDD"}),
    ({"desde": "2026-11-11T00:00:00Z", "ate": "2026-11-12T12:00:00Z"}, {"FO-AAAAAA", "FO-CCCCCC"}),
    ({"desde": "2026-11-12T08:00:00-03:00"}, {"FO-BBBBBB"}),  # 08:00 no Rio = 11:00Z, depois de A (10:00Z)
    ({"demonstracao": "true"}, {"FO-CCCCCC"}),
    ({"demonstracao": "false"}, {"FO-AAAAAA", "FO-BBBBBB", "FO-DDDDDD"}),
    ({"q": "ouro preto"}, {"FO-AAAAAA"}),
    ({"q": "OURO"}, {"FO-AAAAAA"}),
    ({"q": "100%"}, set()),
    ({"servico": "483", "tipo": "passou_direto", "status": "procedente"}, {"FO-AAAAAA"}),
])
def test_lista_filtros(client, base, params, esperado):
    assert protocolos(client.get("/api/denuncias", params=params)) == esperado


def test_lista_paginacao_e_ordem(client, base):
    p1 = client.get("/api/denuncias", params={"por_pagina": 3, "ordem": "ocorrido_em"}).json()
    p2 = client.get("/api/denuncias", params={"por_pagina": 3, "pagina": 2, "ordem": "ocorrido_em"}).json()
    assert p1["total"] == p2["total"] == 4
    assert [i["protocolo"] for i in p1["itens"]] == ["FO-DDDDDD", "FO-CCCCCC", "FO-AAAAAA"]
    assert [i["protocolo"] for i in p2["itens"]] == ["FO-BBBBBB"]
    desc = client.get("/api/denuncias", params={"ordem": "-ocorrido_em"}).json()["itens"]
    assert desc[0]["protocolo"] == "FO-BBBBBB"
    assert client.get("/api/denuncias", params={"pagina": 9}).json()["itens"] == []


def test_lista_por_pagina_maximo_200(client, session):
    for i in range(205):
        session.add(Denuncia(protocolo=f"FO-X{i:05d}", tipo=TipoDenuncia.demora, servico="483",
                             ocorrido_em=datetime(2026, 11, 12, 10, 0)))
    session.commit()
    corpo = client.get("/api/denuncias", params={"por_pagina": 500}).json()
    assert corpo["por_pagina"] == 200 and len(corpo["itens"]) == 200 and corpo["total"] == 205


@pytest.mark.parametrize("params", [{"tipo": "xpto"}, {"status": "nada"}, {"resultado_gps": "x"},
                                    {"ordem": "servico"}, {"pagina": 0}, {"por_pagina": 0}, {"desde": "ontem"}])
def test_lista_validacao(client, params):
    assert client.get("/api/denuncias", params=params).status_code == 422


def test_lista_periodo_invertido(client):
    r = client.get("/api/denuncias", params={"desde": "2026-11-13T00:00:00Z", "ate": "2026-11-12T00:00:00Z"})
    assert r.status_code == 400 and "detail" in r.json()


# ---------- detalhe ----------

def test_detalhe(client, base):
    r = client.get("/api/denuncias/FO-BBBBBB")
    assert r.status_code == 200
    det = r.json()
    assert det["descricao"] == "" and det["latitude"] == -22.95 and det["stop_id"] == "2020O00082C0"
    assert len(det["verificacoes"]) == 1 and det["verificacoes"][0]["modelo_triagem"] == "claude-haiku-5-5"
    assert [d["decisao_humana"] for d in det["decisoes"]] == ["aceitou", "rejeitou"]  # cronológica
    assert det["status"] == "improcedente"
    a = client.get("/api/denuncias/fo-aaaaaa").json()  # protocolo sem diferenciar maiúsculas
    assert [v["resultado_gps"] for v in a["verificacoes"]] == ["inconclusiva", "confirmada"]


def test_detalhe_404(client):
    r = client.get("/api/denuncias/FO-NAOEXI")
    assert r.status_code == 404 and r.json() == {"detail": "Denúncia não encontrada"}


def test_anonimato_sem_campos_do_cidadao(client, base):
    textos = [client.get("/api/denuncias").text, client.get("/api/denuncias/FO-AAAAAA").text,
              client.get("/api/protocolo/FO-AAAAAA").text]
    for t in textos:
        for proibido in ("telefone", "wa_id", "phone", "nome_cidadao"):
            assert proibido not in t


def test_datas_em_utc_com_z(client, base):
    item = client.get("/api/denuncias").json()["itens"][0]
    det = client.get("/api/denuncias/FO-BBBBBB").json()
    datas = [item["criada_em"], item["ocorrido_em"], det["criada_em"], det["ocorrido_em"],
             det["verificacoes"][0]["criada_em"], *[d["decidido_em"] for d in det["decisoes"]]]
    assert all(ISO_Z.match(x) for x in datas), datas
    assert det["ocorrido_em"] == "2026-11-12T21:30:00Z"


# ---------- decisão ----------

CORPO_DECISAO = {"decisao_humana": "ajustou", "resultado_final": "arquivada", "operador": "Ana (SMTR)",
                 "observacao": "Relato repetido."}


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer errado"}, {"Authorization": TOKEN_TESTE},
                                     {"Authorization": f"Basic {TOKEN_TESTE}"}])
def test_decisao_sem_token_401(client, base, headers):
    client.headers.pop("Authorization")
    r = client.post("/api/denuncias/FO-CCCCCC/decisao", json=CORPO_DECISAO, headers=headers)
    assert r.status_code == 401 and "detail" in r.json()
    assert client.get("/api/denuncias/FO-CCCCCC", headers=AUTH).json()["decisoes"] == []


@pytest.mark.parametrize("rota", ["/api/denuncias", "/api/denuncias/FO-AAAAAA", "/api/painel/resumo",
                                  "/api/painel/ranking/linhas", "/api/painel/ranking/veiculos", "/api/painel/mapa",
                                  "/api/exportar/eventos.csv", "/api/exportar/decisoes.csv"])
def test_leituras_do_portal_exigem_token(client, base, rota):
    """Nenhum dado de denúncia sai sem o token do servidor."""
    client.headers.pop("Authorization")
    assert client.get(rota).status_code == 401
    assert client.get(rota, headers={"Authorization": "Bearer errado"}).status_code == 401
    assert client.get(rota, headers=AUTH).status_code == 200


def test_producao_recusa_token_fraco():
    from app.config import Settings
    from app.main import conferir_token_de_producao

    for fraco in ("", "troque-me", "curto-demais"):
        with pytest.raises(RuntimeError):
            conferir_token_de_producao(Settings(_env_file=None, app_env="prod", portal_admin_token=fraco))
    conferir_token_de_producao(Settings(_env_file=None, app_env="prod", portal_admin_token="x" * 32))
    conferir_token_de_producao(Settings(_env_file=None, app_env="dev", portal_admin_token="troque-me"))


def test_decisao_com_token_grava_e_muda_status(client, base):
    r = client.post("/api/denuncias/FO-BBBBBB/decisao", json=CORPO_DECISAO, headers=AUTH)
    assert r.status_code == 200, r.text
    det = r.json()
    assert det["status"] == "arquivada"
    assert [d["decisao_humana"] for d in det["decisoes"]] == ["aceitou", "rejeitou", "ajustou"]  # não apaga
    assert det["decisoes"][-1]["operador"] == "Ana (SMTR)" and ISO_Z.match(det["decisoes"][-1]["decidido_em"])
    assert client.get("/api/denuncias/FO-BBBBBB").json()["status"] == "arquivada"
    r2 = client.post("/api/denuncias/FO-CCCCCC/decisao", headers=AUTH,
                     json={"decisao_humana": "aceitou", "resultado_final": "procedente", "operador": "Ana"})
    assert r2.json()["status"] == "procedente" and r2.json()["decisoes"][0]["observacao"] == ""


@pytest.mark.parametrize("mudanca", [{"resultado_final": "aguardando_decisao"}, {"resultado_final": "recebida"},
                                     {"decisao_humana": "talvez"}, {"operador": ""}, {"operador": "   "}])
def test_decisao_validacao(client, base, mudanca):
    r = client.post("/api/denuncias/FO-CCCCCC/decisao", json={**CORPO_DECISAO, **mudanca}, headers=AUTH)
    assert r.status_code in (400, 422)
    assert client.get("/api/denuncias/FO-CCCCCC").json()["status"] == "aguardando_decisao"


def test_decisao_404(client):
    r = client.post("/api/denuncias/FO-NAOEXI/decisao", json=CORPO_DECISAO, headers=AUTH)
    assert r.status_code == 404


# ---------- criação e protocolo público ----------

def test_criar_denuncia_201(client):
    corpo = {"canal": "web", "tipo": "passou_direto", "descricao": "Não parou.", "servico": "483",
             "id_veiculo": "b31003", "ocorrido_em": "2026-11-12T10:50:00-03:00", "latitude": -22.95,
             "longitude": -43.18, "stop_id": None}
    r = client.post("/api/denuncias", json=corpo)
    assert r.status_code == 201, r.text
    criada = r.json()
    assert criada["status"] == "recebida" and re.match(r"^FO-[A-Z2-9]{6}$", criada["protocolo"])
    det = client.get(f"/api/denuncias/{criada['protocolo']}").json()
    assert det["ocorrido_em"] == "2026-11-12T13:50:00Z" and det["id_veiculo"] == "B31003"
    assert det["demonstracao"] is False and det["stop_id"] is None and ISO_Z.match(det["criada_em"])
    pub = client.get(f"/api/protocolo/{criada['protocolo']}").json()
    assert pub == {"protocolo": criada["protocolo"], "status": "recebida"}   # rota pública: só a situação


@pytest.mark.parametrize("corpo", [
    {"tipo": "passou_direto"},  # sem servico
    {"tipo": "xpto", "servico": "483"},
    {"tipo": "demora", "servico": 483},  # identificador tem de ser texto
    {"tipo": "demora", "servico": "483", "latitude": 200},
    {"tipo": "demora", "servico": "483", "ocorrido_em": "2099-01-01T00:00:00Z"},
])
def test_criar_denuncia_validacao(client, corpo):
    assert client.post("/api/denuncias", json=corpo).status_code == 422


def test_criar_denuncia_servico_reutilizavel(session):
    den = srv.criar_denuncia(session, {"canal": "whatsapp", "tipo": "demora", "servico": " 006 "})
    assert den.id and den.protocolo.startswith("FO-") and den.status == StatusDenuncia.recebida
    assert den.servico == "006" and den.ocorrido_em is not None


def test_protocolo_publico_404(client):
    assert client.get("/api/protocolo/FO-NAOEXI").status_code == 404


# ---------- painel ----------

def test_resumo(client, base):
    r = client.get("/api/painel/resumo").json()
    assert r["total"] == 4
    assert r["por_status"]["procedente"] == 1 and r["por_status"]["improcedente"] == 1
    assert r["por_status"]["aguardando_decisao"] == 1 and r["por_status"]["recebida"] == 1
    assert r["por_status"]["arquivada"] == 0 and len(r["por_status"]) == 6
    assert r["por_tipo"]["demora"] == 1 and r["por_tipo"]["outro"] == 0 and len(r["por_tipo"]) == len(TipoDenuncia)
    assert r["por_resultado_gps"] == {"confirmada": 2, "sem_evidencia": 0, "inconclusiva": 0, "nao_verificavel": 1}
    assert [h["hora"] for h in r["por_hora"]] == list(range(24))
    horas = {h["hora"]: h["total"] for h in r["por_hora"]}
    # horário do Rio (UTC-3): 10:00Z->7h, 21:30Z->18h, 11:00Z->8h, 09:00Z->6h
    assert horas[7] == horas[18] == horas[8] == horas[6] == 1 and sum(horas.values()) == 4
    # decididas: A (aceitou) e B (vigente = rejeitou) -> 1/2
    assert r["concordancia_ia_operador"] == 0.5
    assert r["ultimas_24h"] == 0


def test_resumo_filtros_e_vazio(client, base, session):
    nova(session, "FO-EEEEEE", ocorrido_em=agora_utc_naive() - timedelta(hours=1))
    r = client.get("/api/painel/resumo", params={"demonstracao": "true"}).json()
    assert r["total"] == 1 and r["concordancia_ia_operador"] is None
    assert client.get("/api/painel/resumo").json()["ultimas_24h"] == 1
    assert client.get("/api/painel/resumo", params={"desde": "2026-11-12T00:00:00Z",
                                                    "ate": "2026-11-12T23:59:59Z"}).json()["total"] == 2


def test_resumo_banco_vazio(client):
    r = client.get("/api/painel/resumo").json()
    assert r["total"] == 0 and r["concordancia_ia_operador"] is None and len(r["por_hora"]) == 24


def test_ranking_linhas(client, base):
    r = client.get("/api/painel/ranking/linhas").json()
    assert r[0] == {"servico": "483", "total": 2, "procedentes": 1, "confirmadas_gps": 2}
    assert {x["servico"] for x in r} == {"483", "006", "629"}
    assert len(client.get("/api/painel/ranking/linhas", params={"limite": 1}).json()) == 1
    assert client.get("/api/painel/ranking/linhas", params={"demonstracao": "true"}).json() == [
        {"servico": "006", "total": 1, "procedentes": 0, "confirmadas_gps": 0}]
    assert client.get("/api/painel/ranking/linhas", params={"limite": 0}).status_code == 422


def test_ranking_veiculos(client, base):
    r = client.get("/api/painel/ranking/veiculos").json()
    assert r[0] == {"id_veiculo": "B31003", "servico": "483", "total": 2, "procedentes": 1}
    assert {x["id_veiculo"] for x in r} == {"B31003", "B27043"}  # ignora sem id_veiculo


def test_mapa(client, base):
    pontos = client.get("/api/painel/mapa").json()
    assert {p["protocolo"] for p in pontos} == {"FO-AAAAAA", "FO-BBBBBB", "FO-DDDDDD"}  # C não tem coordenadas
    assert set(pontos[0]) == {"protocolo", "latitude", "longitude", "tipo", "status"}
    assert [p["protocolo"] for p in client.get("/api/painel/mapa", params={"servico": "629"}).json()] == ["FO-DDDDDD"]


def test_mapa_limite(client, session, monkeypatch):
    monkeypatch.setattr(srv, "LIMITE_MAPA", 3)
    for i in range(5):
        nova(session, f"FO-M{i:05d}")
    assert len(client.get("/api/painel/mapa").json()) == 3


# ---------- exportação ----------

def ler_csv(texto):
    return list(csv.reader(io.StringIO(texto)))


def test_exportar_eventos(client, base):
    r = client.get("/api/exportar/eventos.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    linhas = ler_csv(r.text)
    assert linhas[0] == ["id_evento", "detectado_em", "tipo", "servico", "id_veiculo", "stop_id",
                         "descricao", "evidencia", "confianca", "modelo_detector"]
    ids = [l[0] for l in linhas[1:]]
    assert sorted(ids) == ["FO-AAAAAA", "FO-BBBBBB"]  # só reais por padrão; D sem verificação
    for l in linhas[1:]:
        assert ISO_Z.match(l[1]) and 0 <= float(l[8]) <= 1 and l[9] == "regras-gps-v1"
    demo = ler_csv(client.get("/api/exportar/eventos.csv", params={"demonstracao": "true"}).text)
    assert [l[0] for l in demo[1:]] == ["FO-CCCCCC"]


def test_exportar_decisoes(client, base):
    r = client.get("/api/exportar/decisoes.csv")
    assert r.status_code == 200
    linhas = ler_csv(r.text)
    assert linhas[0] == ["id_evento", "avaliado_em", "modelo_triagem", "confianca_triagem", "recomendacao",
                         "texto_sugerido", "justificativa", "decisao_humana", "operador", "decidido_em",
                         "texto_final"]
    por_id = {l[0]: l for l in linhas[1:]}
    assert set(por_id) == {"FO-AAAAAA", "FO-BBBBBB"}  # uma linha por denúncia: a decisão vigente
    assert por_id["FO-BBBBBB"][7] == "rejeitou" and por_id["FO-BBBBBB"][10] == "improcedente"
    assert por_id["FO-AAAAAA"][4] == "procedente" and por_id["FO-AAAAAA"][2] == "claude-haiku-5-5"
    assert all(ISO_Z.match(l[1]) and ISO_Z.match(l[9]) for l in linhas[1:])


def test_exportar_vazio_tem_cabecalho(client):
    assert client.get("/api/exportar/eventos.csv").text.startswith("id_evento,detectado_em,")
    assert client.get("/api/exportar/decisoes.csv").text.startswith("id_evento,avaliado_em,")


# ---------- seed ----------

def test_seed_demonstracao(session):
    from app import seed

    if not seed.GTFS.exists():
        pytest.skip("GTFS do dataset oficial ausente")
    real = nova(session, "FO-REAL01")
    assert seed.semear(session, quantidade=40) == 40
    assert seed.semear(session, quantidade=40) == 0  # idempotente
    demos = session.exec(select(Denuncia).where(Denuncia.demonstracao == True)).all()  # noqa: E712
    assert len(demos) == 40 and all(re.match(r"^[A-Z]\d{5}$", d.id_veiculo) for d in demos if d.id_veiculo)
    verifs = session.exec(select(Verificacao)).all()
    assert verifs and all(v.evidencia.startswith("[demonstração]") and v.modelo_triagem == "demonstracao"
                          for v in verifs)
    from app.models import AcaoFiscalizacao

    acoes = session.exec(select(AcaoFiscalizacao)).all()
    procedentes = {d.id for d in demos if d.status == StatusDenuncia.procedente}
    assert procedentes and {a.denuncia_id for a in acoes} == procedentes  # toda procedente tem ação, e só elas
    assert seed.semear(session, quantidade=30, reset=True) == 30  # reset apaga as ações antes (FK)
    assert len(session.exec(select(Denuncia).where(Denuncia.demonstracao == True)).all()) == 30  # noqa: E712
    assert session.get(Denuncia, real.id) is not None  # reset não toca dados reais
