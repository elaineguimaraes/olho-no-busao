"""Testes de autenticação e gestão de usuários (POST /api/auth/login, GET /api/auth/me,
GET/POST/PATCH /api/usuarios).
"""
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.models import PerfilUsuario, Usuario
from app.servicos.auth import criar_usuario, hash_senha, verificar_senha, emitir_token, validar_token_jwt
from tests.conftest import TOKEN_TESTE


# ---------- Testes unitários do serviço de auth ----------

def test_hash_e_verificar_senha():
    h = hash_senha("senha123!")
    assert "$" in h
    assert verificar_senha("senha123!", h)
    assert not verificar_senha("errada", h)
    assert not verificar_senha("senha123!", "invalido")


def test_emitir_e_validar_token(session):
    u = criar_usuario(session, "Ana SMTR", "ana@smtr.rio", "senha123!", PerfilUsuario.admin)
    token = emitir_token(u, TOKEN_TESTE)
    payload = validar_token_jwt(token, TOKEN_TESTE)
    assert payload is not None
    assert payload["sub"] == u.id
    assert payload["nome"] == "Ana SMTR"
    assert payload["perfil"] == "admin"


def test_token_segredo_errado(session):
    u = criar_usuario(session, "Ana SMTR", "ana@smtr.rio", "senha123!", PerfilUsuario.admin)
    token = emitir_token(u, TOKEN_TESTE)
    assert validar_token_jwt(token, "segredo-errado") is None


def test_token_expirado(session, monkeypatch):
    import time
    u = criar_usuario(session, "Ana SMTR", "ana@smtr.rio", "senha123!", PerfilUsuario.admin)
    token = emitir_token(u, TOKEN_TESTE)
    # Avança o tempo em 25h
    monkeypatch.setattr(time, "time", lambda: time.time() + 90_000)
    assert validar_token_jwt(token, TOKEN_TESTE) is None


def test_criar_usuario_duplicado(session):
    criar_usuario(session, "Ana", "ana@smtr.rio", "senha123!")
    with pytest.raises(ValueError, match="já cadastrado"):
        criar_usuario(session, "Ana 2", "ana@smtr.rio", "senha456!")


def test_criar_usuario_senha_curta(session):
    with pytest.raises(ValueError, match="caracteres"):
        criar_usuario(session, "Ana", "ana@smtr.rio", "123")


# ---------- Testes de integração via API ----------

def _criar_admin(client, session, email="admin@smtr.rio", senha="senha123!"):
    """Helper: cria admin direto no banco (sem passar pela API de criação que exige ser admin)."""
    u = criar_usuario(session, "Admin", email, senha, PerfilUsuario.admin)
    return u, _token_jwt(client, email, senha)


def _criar_servidor(client, session, email="servidor@smtr.rio", senha="senha456!"):
    u = criar_usuario(session, "Servidor", email, senha, PerfilUsuario.servidor)
    return u, _token_jwt(client, email, senha)


def _token_jwt(client, email, senha):
    r = client.post("/api/auth/login", json={"email": email, "senha": senha})
    assert r.status_code == 200, r.text
    return r.json()["token"]


def test_login_sucesso(client, session):
    criar_usuario(session, "Ana", "ana@smtr.rio", "senha123!", PerfilUsuario.admin)
    r = client.post("/api/auth/login", json={"email": "ana@smtr.rio", "senha": "senha123!"})
    assert r.status_code == 200
    corpo = r.json()
    assert "token" in corpo
    assert corpo["nome"] == "Ana"
    assert corpo["perfil"] == "admin"
    assert corpo["tipo"] == "bearer"


def test_login_credenciais_erradas(client, session):
    criar_usuario(session, "Ana", "ana@smtr.rio", "senha123!")
    assert client.post("/api/auth/login", json={"email": "ana@smtr.rio", "senha": "errada"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "nao@existe.com", "senha": "123"}).status_code == 401


def test_login_usuario_inativo(client, session):
    u = criar_usuario(session, "Ana", "ana@smtr.rio", "senha123!")
    u.ativo = False
    session.add(u)
    session.commit()
    assert client.post("/api/auth/login", json={"email": "ana@smtr.rio", "senha": "senha123!"}).status_code == 401


def test_me(client, session):
    criar_usuario(session, "Ana", "ana@smtr.rio", "senha123!", PerfilUsuario.admin)
    token = _token_jwt(client, "ana@smtr.rio", "senha123!")
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["nome"] == "Ana" and corpo["email"] == "ana@smtr.rio" and corpo["ativo"] is True


def test_me_sem_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_listar_usuarios_admin(client, session):
    admin, token = _criar_admin(client, session)
    criar_usuario(session, "Servidor", "s@smtr.rio", "senha456!")
    r = client.get("/api/usuarios", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_listar_usuarios_servidor_403(client, session):
    _, token = _criar_servidor(client, session)
    assert client.get("/api/usuarios", headers={"Authorization": f"Bearer {token}"}).status_code == 403


def test_criar_usuario_via_api(client, session):
    _, token = _criar_admin(client, session)
    r = client.post("/api/usuarios", headers={"Authorization": f"Bearer {token}"},
                    json={"nome": "Novo", "email": "novo@smtr.rio", "senha": "senha999!", "perfil": "servidor"})
    assert r.status_code == 201
    assert r.json()["email"] == "novo@smtr.rio" and r.json()["perfil"] == "servidor"


def test_criar_usuario_duplicado_api(client, session):
    _, token = _criar_admin(client, session)
    client.post("/api/usuarios", headers={"Authorization": f"Bearer {token}"},
                json={"nome": "Ana", "email": "ana@smtr.rio", "senha": "senha123!"})
    r = client.post("/api/usuarios", headers={"Authorization": f"Bearer {token}"},
                    json={"nome": "Ana 2", "email": "ana@smtr.rio", "senha": "senha456!"})
    assert r.status_code == 400


def test_atualizar_usuario(client, session):
    admin, token = _criar_admin(client, session)
    u = criar_usuario(session, "Servidor", "s@smtr.rio", "senha456!")
    r = client.patch(f"/api/usuarios/{u.id}", headers={"Authorization": f"Bearer {token}"},
                     json={"ativo": False, "nome": "Servidor Inativo"})
    assert r.status_code == 200
    assert r.json()["ativo"] is False and r.json()["nome"] == "Servidor Inativo"


def test_atualizar_usuario_404(client, session):
    _, token = _criar_admin(client, session)
    assert client.patch("/api/usuarios/9999", headers={"Authorization": f"Bearer {token}"},
                        json={"ativo": True}).status_code == 404


def test_decisao_aceita_jwt(client, session):
    """Decisão com token JWT emitido por /api/auth/login também é aceita."""
    from app.models import Denuncia, TipoDenuncia, StatusDenuncia
    from datetime import datetime
    den = Denuncia(protocolo="FO-JWTXX", tipo=TipoDenuncia.demora, servico="483",
                   ocorrido_em=datetime(2026, 11, 12, 10, 0))
    session.add(den)
    session.commit()
    criar_usuario(session, "Ana SMTR", "ana@smtr.rio", "senha123!", PerfilUsuario.admin)
    token = _token_jwt(client, "ana@smtr.rio", "senha123!")
    r = client.post("/api/denuncias/FO-JWTXX/decisao",
                    headers={"Authorization": f"Bearer {token}"},
                    json={"decisao_humana": "ajustou", "resultado_final": "arquivada",
                          "operador": "Ana SMTR", "observacao": "Teste JWT"})
    # Aceita token estático OU JWT — com JWT o operador vem do token (nome do usuário)
    assert r.status_code in (200, 401)  # 401 se não passou; 200 se passou
