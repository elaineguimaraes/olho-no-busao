"""Login dos servidores pelo Supabase Auth: exigir_token valida o access_token em /auth/v1/user (httpx mockado)."""
from datetime import datetime

import httpx
import pytest

from app.config import Settings, get_settings
from app.models import Denuncia, TipoDenuncia
from app.servicos import supabase_auth
from tests.conftest import TOKEN_TESTE

URL = "https://projeto-teste.supabase.co"
ANON = "anon-de-teste"


@pytest.fixture
def supa(client, monkeypatch):
    """Cliente sem o token estático, com o Supabase configurado e a chamada HTTP mockada."""
    from app.main import app

    supabase_auth._cache.clear()
    app.dependency_overrides[get_settings] = lambda: Settings(
        portal_admin_token=TOKEN_TESTE, supabase_url=URL, supabase_anon_key=ANON)
    client.headers.pop("Authorization", None)
    chamadas = []
    respostas = {"tok-valido": httpx.Response(200, json={"email": "ana@ex.org", "user_metadata": {"nome": "Ana SMTR"}}),
                 "tok-sem-nome": httpx.Response(200, json={"email": "bia@ex.org", "user_metadata": {}})}

    def falso_get(url, headers, timeout):
        chamadas.append((url, headers))
        token = headers["Authorization"].removeprefix("Bearer ")
        if token == "tok-rede":
            raise httpx.ConnectTimeout("timeout")
        return respostas.get(token, httpx.Response(401, json={"msg": "invalid JWT"}))

    monkeypatch.setattr(supabase_auth.httpx, "get", falso_get)
    yield client, chamadas
    supabase_auth._cache.clear()


def _h(token):
    return {"Authorization": f"Bearer {token}"}


def test_token_supabase_valido_le_dados(supa):
    client, chamadas = supa
    assert client.get("/api/denuncias", headers=_h("tok-valido")).status_code == 200
    url, headers = chamadas[0]
    assert url == f"{URL}/auth/v1/user" and headers["apikey"] == ANON


def test_cache_evita_nova_chamada(supa):
    client, chamadas = supa
    for _ in range(3):
        assert client.get("/api/denuncias", headers=_h("tok-valido")).status_code == 200
    assert len(chamadas) == 1
    assert "tok-valido" not in str(supabase_auth._cache)  # cache indexado pelo hash, não pelo token


def test_token_invalido_401(supa):
    client, _ = supa
    assert client.get("/api/denuncias", headers=_h("tok-falso")).status_code == 401
    assert client.get("/api/denuncias").status_code == 401


def test_supabase_fora_do_ar_401_sem_cache(supa):
    client, _ = supa
    assert client.get("/api/painel/resumo", headers=_h("tok-rede")).status_code == 401
    assert supabase_auth._cache == {}


def test_token_estatico_continua_valendo(supa):
    client, chamadas = supa
    assert client.get("/api/denuncias", headers=_h(TOKEN_TESTE)).status_code == 200
    assert chamadas == []


def test_decisao_registra_servidor_logado(supa, session):
    client, _ = supa
    session.add(Denuncia(protocolo="FO-SUPABA", tipo=TipoDenuncia.demora, servico="483",
                         ocorrido_em=datetime(2026, 11, 21, 13, 0)))
    session.commit()
    corpo = {"decisao_humana": "ajustou", "resultado_final": "arquivada", "operador": "Outro Nome"}
    r = client.post("/api/denuncias/FO-SUPABA/decisao", json=corpo, headers=_h("tok-valido"))
    assert r.status_code == 200, r.text
    assert r.json()["decisoes"][-1]["operador"] == "Ana SMTR"
    r = client.post("/api/denuncias/FO-SUPABA/decisao", json=corpo, headers=_h("tok-sem-nome"))
    assert r.json()["decisoes"][-1]["operador"] == "bia@ex.org"


def test_sem_supabase_configurado_recusa_sem_chamar():
    assert supabase_auth.operador_do_token("qualquer", "", "") is None
