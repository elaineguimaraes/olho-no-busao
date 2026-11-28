"""Endpoints de autenticação e gestão mínima de usuários do portal.

POST /api/auth/login  — retorna token JWT
GET  /api/auth/me     — dados do usuário autenticado pelo JWT
GET  /api/usuarios    — lista servidores (admin)
POST /api/usuarios    — cria servidor/admin (admin)
PATCH /api/usuarios/{id} — altera perfil/ativo/nome (admin)

A rota de decisão (app/api/portal.py) aceita PORTAL_ADMIN_TOKEN (token estático) OU
o JWT emitido aqui. Isso preserva compatibilidade com testes e ferramentas existentes.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, field_validator
from sqlmodel import Session

from app.config import Settings, get_settings
from app.db import get_session
from app.models import PerfilUsuario, Usuario
from app.servicos import auth as svc

router = APIRouter(prefix="/api", tags=["auth"])

# ---------- Schemas de entrada/saída ----------

class LoginEntrada(BaseModel):
    email: str
    senha: str


class TokenResposta(BaseModel):
    token: str
    tipo: str = "bearer"
    nome: str
    perfil: str


class UsuarioPublico(BaseModel):
    id: int
    nome: str
    email: str
    perfil: str
    ativo: bool
    criado_em: str

    @classmethod
    def de(cls, u: Usuario) -> "UsuarioPublico":
        from app.servicos.tempo import iso_z
        return cls(id=u.id, nome=u.nome, email=u.email, perfil=u.perfil.value,
                   ativo=u.ativo, criado_em=iso_z(u.criado_em))


class CriarUsuarioEntrada(BaseModel):
    nome: str
    email: str
    senha: str
    perfil: PerfilUsuario = PerfilUsuario.servidor

    @field_validator("senha")
    @classmethod
    def _senha_min(cls, v: str) -> str:
        if len(v) < svc.SENHA_MIN:
            raise ValueError(f"Senha deve ter pelo menos {svc.SENHA_MIN} caracteres.")
        return v

    @field_validator("nome")
    @classmethod
    def _nome_nao_vazio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Nome não pode ser vazio.")
        return v


class AtualizarUsuarioEntrada(BaseModel):
    nome: Optional[str] = None
    perfil: Optional[PerfilUsuario] = None
    ativo: Optional[bool] = None


# ---------- Dependências ----------

def _exigir_jwt(authorization: Optional[str] = None,
                settings: Settings = Depends(get_settings),
                session: Session = Depends(get_session)) -> dict:
    """Valida o JWT emitido por /api/auth/login e retorna o payload."""
    from fastapi import Header
    token = ""
    if authorization:
        esquema, _, t = authorization.partition(" ")
        if esquema.lower() == "bearer":
            token = t.strip()
    payload = svc.validar_token_jwt(token, settings.portal_admin_token)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token JWT ausente ou inválido",
                            headers={"WWW-Authenticate": "Bearer"})
    return payload


def _exigir_admin(payload: dict = Depends(_exigir_jwt)) -> dict:
    if payload.get("perfil") != PerfilUsuario.admin.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito a administradores.")
    return payload


# ---------- Importação do Header corretamente ----------
from fastapi import Header as _Header  # noqa: E402


def _jwt_dep(authorization: Optional[str] = _Header(default=None),
             settings: Settings = Depends(get_settings),
             session: Session = Depends(get_session)) -> dict:
    token = ""
    if authorization:
        esquema, _, t = authorization.partition(" ")
        if esquema.lower() == "bearer":
            token = t.strip()
    payload = svc.validar_token_jwt(token, settings.portal_admin_token)
    if not payload:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token JWT ausente ou inválido",
                            headers={"WWW-Authenticate": "Bearer"})
    return payload


def _admin_dep(payload: dict = Depends(_jwt_dep)) -> dict:
    if payload.get("perfil") != PerfilUsuario.admin.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito a administradores.")
    return payload


# ---------- Endpoints ----------

@router.post("/auth/login", response_model=TokenResposta)
def login(dados: LoginEntrada, session: Session = Depends(get_session),
          settings: Settings = Depends(get_settings)):
    u = svc.autenticar(session, dados.email, dados.senha)
    if not u:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciais inválidas ou usuário inativo.")
    token = svc.emitir_token(u, settings.portal_admin_token)
    return TokenResposta(token=token, nome=u.nome, perfil=u.perfil.value)


@router.get("/auth/me", response_model=UsuarioPublico)
def me(payload: dict = Depends(_jwt_dep), session: Session = Depends(get_session)):
    u = svc.buscar_por_id(session, payload["sub"])
    if not u or not u.ativo:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Usuário não encontrado ou inativo.")
    return UsuarioPublico.de(u)


@router.get("/usuarios", response_model=list[UsuarioPublico])
def listar_usuarios(payload: dict = Depends(_admin_dep), session: Session = Depends(get_session)):
    return [UsuarioPublico.de(u) for u in svc.listar_usuarios(session)]


@router.post("/usuarios", response_model=UsuarioPublico, status_code=status.HTTP_201_CREATED)
def criar_usuario(dados: CriarUsuarioEntrada, payload: dict = Depends(_admin_dep),
                  session: Session = Depends(get_session)):
    try:
        u = svc.criar_usuario(session, dados.nome, dados.email, dados.senha, dados.perfil)
    except ValueError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e))
    return UsuarioPublico.de(u)


@router.patch("/usuarios/{usuario_id}", response_model=UsuarioPublico)
def atualizar_usuario(usuario_id: int, dados: AtualizarUsuarioEntrada,
                      payload: dict = Depends(_admin_dep),
                      session: Session = Depends(get_session)):
    u = svc.atualizar_usuario(session, usuario_id,
                              perfil=dados.perfil, ativo=dados.ativo, nome=dados.nome)
    if not u:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuário não encontrado.")
    return UsuarioPublico.de(u)
