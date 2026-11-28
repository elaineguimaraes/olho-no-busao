"""Testes da fiscalização em campo (contrato em docs/API.md)."""
from datetime import datetime

import pytest
from sqlmodel import select

from app.models import AcaoFiscalizacao, ResultadoGPS, StatusDenuncia, StatusFiscalizacao
from tests.test_portal import AUTH, ISO_Z, nova, verificar

PROCEDENTE = {"decisao_humana": "aceitou", "resultado_final": "procedente", "operador": "Ana (SMTR)",
              "enviar_fiscalizacao": True}


@pytest.fixture
def cenario(client, session):
    """Três denúncias aguardando decisão; P1 e P2 decididas procedentes pela API (P2 em outra linha)."""
    p1 = nova(session, "FO-PPPPP1", servico="483", status=StatusDenuncia.aguardando_decisao, stop_name="Ponto A")
    p2 = nova(session, "FO-PPPPP2", servico="006", status=StatusDenuncia.aguardando_decisao, demonstracao=True,
              ocorrido_em=datetime(2026, 11, 12, 11, 0))
    nova(session, "FO-PPPPP3", servico="483", status=StatusDenuncia.aguardando_decisao)
    verificar(session, p1, ResultadoGPS.confirmada)
    for p in ("FO-PPPPP1", "FO-PPPPP2"):
        assert client.post(f"/api/denuncias/{p}/decisao", json=PROCEDENTE).status_code == 200
    return {"p1": p1, "p2": p2}


def test_decidir_procedente_cria_acao_pendente(client, session, cenario):
    acoes = session.exec(select(AcaoFiscalizacao)).all()
    assert len(acoes) == 2
    assert all(a.status == StatusFiscalizacao.pendente and a.responsavel == "Ana (SMTR)" for a in acoes)


def test_decidir_de_novo_nao_duplica(client, session, cenario):
    client.post("/api/denuncias/FO-PPPPP1/decisao", json={**PROCEDENTE, "decisao_humana": "ajustou"})
    acoes = session.exec(select(AcaoFiscalizacao).where(AcaoFiscalizacao.denuncia_id == cenario["p1"].id)).all()
    assert len(acoes) == 1


def test_procedente_sem_envio_nao_cria(client, session, cenario):
    r = client.post("/api/denuncias/FO-PPPPP3/decisao", json={**PROCEDENTE, "enviar_fiscalizacao": False})
    assert r.status_code == 200 and r.json()["status"] == "procedente" and r.json()["fiscalizacao"] is None
    assert len(session.exec(select(AcaoFiscalizacao)).all()) == 2
    assert "FO-PPPPP3" not in [i["protocolo"] for i in client.get("/api/fiscalizacao").json()]


def test_procedente_sem_envio_retira_acao_pendente(client, cenario):
    sem_envio = {k: v for k, v in PROCEDENTE.items() if k != "enviar_fiscalizacao"}
    client.post("/api/denuncias/FO-PPPPP1/decisao", json=sem_envio)
    assert [i["protocolo"] for i in client.get("/api/fiscalizacao").json()] == ["FO-PPPPP2"]


def test_procedente_sem_envio_mantem_acao_em_campo(client, cenario):
    client.post("/api/fiscalizacao/FO-PPPPP1", json={"status": "em_campo"})
    client.post("/api/denuncias/FO-PPPPP1/decisao", json={**PROCEDENTE, "enviar_fiscalizacao": False})
    assert client.get("/api/denuncias/FO-PPPPP1").json()["fiscalizacao"]["status"] == "em_campo"


def test_decisao_nao_procedente_nao_cria(client, session, cenario):
    client.post("/api/denuncias/FO-PPPPP3/decisao", json={**PROCEDENTE, "resultado_final": "improcedente"})
    assert len(session.exec(select(AcaoFiscalizacao)).all()) == 2


def test_lista_formato_e_ordem(client, cenario):
    r = client.get("/api/fiscalizacao")
    assert r.status_code == 200
    itens = r.json()
    assert [i["protocolo"] for i in itens] == ["FO-PPPPP2", "FO-PPPPP1"]  # por servico: "006" antes de "483"
    p1 = itens[1]
    assert p1["status"] == "pendente" and p1["servico"] == "483" and p1["id_veiculo"] == "B31003"
    assert p1["resultado_gps"] == "confirmada" and p1["stop_name"] == "Ponto A" and p1["demonstracao"] is False
    assert itens[0]["resultado_gps"] is None
    assert all(ISO_Z.match(p1[c]) for c in ("criada_em", "atualizada_em", "ocorrido_em"))
    assert not {"telefone", "wa_id", "nome", "descricao"} & set(p1)


def test_lista_filtros(client, cenario):
    client.post("/api/fiscalizacao/FO-PPPPP1", json={"status": "em_campo"})
    assert [i["protocolo"] for i in client.get("/api/fiscalizacao?status=em_campo").json()] == ["FO-PPPPP1"]
    assert [i["protocolo"] for i in client.get("/api/fiscalizacao?status=em_campo&status=pendente").json()] == [
        "FO-PPPPP2", "FO-PPPPP1"]
    assert client.get("/api/fiscalizacao?status=concluida").json() == []
    assert [i["protocolo"] for i in client.get("/api/fiscalizacao?servico=006").json()] == ["FO-PPPPP2"]
    assert [i["protocolo"] for i in client.get("/api/fiscalizacao?demonstracao=false").json()] == ["FO-PPPPP1"]
    assert client.get("/api/fiscalizacao?status=talvez").status_code == 422


def test_lista_some_quando_deixa_de_ser_procedente(client, session, cenario):
    client.post("/api/denuncias/FO-PPPPP1/decisao", json={**PROCEDENTE, "resultado_final": "arquivada"})
    assert [i["protocolo"] for i in client.get("/api/fiscalizacao").json()] == ["FO-PPPPP2"]
    assert len(session.exec(select(AcaoFiscalizacao)).all()) == 2  # não apaga (auditoria)
    assert client.get("/api/denuncias/FO-PPPPP1").json()["fiscalizacao"] is None
    assert client.post("/api/fiscalizacao/FO-PPPPP1", json={"status": "em_campo"}).status_code == 404


def test_post_atualiza(client, cenario):
    antes = client.get("/api/fiscalizacao?servico=483").json()[0]
    r = client.post("/api/fiscalizacao/fo-ppppp1", json={"status": "concluida",
                                                        "observacao": "  Notificação enviada ao consórcio.  "})
    assert r.status_code == 200
    j = r.json()
    assert j["protocolo"] == "FO-PPPPP1" and j["status"] == "concluida"
    assert j["observacao"] == "Notificação enviada ao consórcio."
    assert j["responsavel"] == "Ana (SMTR)"  # token estático mantém o responsável
    assert j["atualizada_em"] >= antes["atualizada_em"] and j["criada_em"] == antes["criada_em"]
    assert client.get("/api/fiscalizacao?status=concluida").json()[0]["protocolo"] == "FO-PPPPP1"


def test_post_com_supabase_troca_responsavel(client, cenario, monkeypatch):
    from app.servicos import supabase_auth

    monkeypatch.setattr(supabase_auth, "operador_do_token", lambda *a: "Bruno (SMTR)")
    r = client.post("/api/fiscalizacao/FO-PPPPP1", json={"status": "em_campo"},
                    headers={"Authorization": "Bearer jwt-do-supabase"})
    assert r.status_code == 200 and r.json()["responsavel"] == "Bruno (SMTR)"


@pytest.mark.parametrize("corpo", [{}, {"status": "talvez"}, {"status": "em_campo", "observacao": "x" * 1001}])
def test_post_validacao(client, cenario, corpo):
    assert client.post("/api/fiscalizacao/FO-PPPPP1", json=corpo).status_code == 422


def test_post_404_sem_acao(client, cenario):
    for p in ("FO-PPPPP3", "FO-NAOEXI"):
        r = client.post(f"/api/fiscalizacao/{p}", json={"status": "em_campo"})
        assert r.status_code == 404 and "detail" in r.json()


@pytest.mark.parametrize("metodo,rota", [("get", "/api/fiscalizacao"), ("post", "/api/fiscalizacao/FO-PPPPP1")])
@pytest.mark.parametrize("headers", [{"Authorization": ""}, {"Authorization": "Bearer errado"}])
def test_sem_token_401(client, cenario, monkeypatch, metodo, rota, headers):
    from app.servicos import supabase_auth

    monkeypatch.setattr(supabase_auth, "operador_do_token", lambda *a: None)
    r = getattr(client, metodo)(rota, headers=headers, **({"json": {"status": "em_campo"}} if metodo == "post" else {}))
    assert r.status_code == 401


def test_detalhe_traz_fiscalizacao(client, cenario):
    det = client.get("/api/denuncias/FO-PPPPP1").json()
    f = det["fiscalizacao"]
    assert f["status"] == "pendente" and f["responsavel"] == "Ana (SMTR)" and f["observacao"] == ""
    assert ISO_Z.match(f["criada_em"]) and ISO_Z.match(f["atualizada_em"])
    assert client.get("/api/denuncias/FO-PPPPP3").json()["fiscalizacao"] is None
