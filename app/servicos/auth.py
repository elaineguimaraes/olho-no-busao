"""Serviço de autenticação de usuários do portal.

Usa HMAC-SHA256 como JWT simplificado (sem dependência extra), com expiração de 24h.
O token estático PORTAL_ADMIN_TOKEN continua funcionando para backward-compat com testes
e com o FormDecisao existente — a rota de decisão aceita os dois.

Privacidade: só servidores da Prefeitura têm usuário aqui. Nenhum campo guarda dados de cidadãos.
"""
import hashlib
import hmac
import json
import secrets
import time
from typing import Optional

from sqlmodel import Session, select

from app.models import PerfilUsuario, Usuario

# Comprimento mínimo de senha
SENHA_MIN = 8
# Expiração do token JWT simples: 24 horas
TOKEN_TTL_S = 86_400
# Separador do payload no token (não aparece em base64url)
_SEP = "."


def _hash_senha(senha: str, sal: str) -> str:
    """HMAC-SHA256 da senha com o sal. Simples, sem bcrypt para não adicionar dependência."""
    return hmac.new(sal.encode(), senha.encode(), hashlib.sha256).hexdigest()


def gerar_sal() -> str:
    return secrets.token_hex(16)


def hash_senha(senha: str) -> str:
    """Retorna 'sal$hash' para armazenar em senha_hash."""
    sal = gerar_sal()
    return f"{sal}${_hash_senha(senha, sal)}"


def verificar_senha(senha: str, senha_hash: str) -> bool:
    if "$" not in senha_hash:
        return False
    sal, _, esperado = senha_hash.partition("$")
    calculado = _hash_senha(senha, sal)
    return hmac.compare_digest(calculado, esperado)


# ---------- Token JWT simplificado (HMAC-SHA256, sem biblioteca extra) ----------

def _assinar(payload: dict, segredo: str) -> str:
    corpo = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    import base64
    corpo_b64 = base64.urlsafe_b64encode(corpo.encode()).rstrip(b"=").decode()
    assinatura = hmac.new(segredo.encode(), corpo_b64.encode(), hashlib.sha256).hexdigest()
    return f"{corpo_b64}{_SEP}{assinatura}"


def _verificar_token(token: str, segredo: str) -> Optional[dict]:
    try:
        partes = token.split(_SEP)
        if len(partes) != 2:
            return None
        corpo_b64, assinatura = partes
        esperada = hmac.new(segredo.encode(), corpo_b64.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(assinatura, esperada):
            return None
        import base64
        # re-padding
        pad = 4 - len(corpo_b64) % 4
        corpo = base64.urlsafe_b64decode(corpo_b64 + "=" * (pad % 4))
        return json.loads(corpo)
    except Exception:
        return None


def emitir_token(usuario: Usuario, segredo: str) -> str:
    payload = {
        "sub": usuario.id,
        "nome": usuario.nome,
        "email": usuario.email,
        "perfil": usuario.perfil.value,
        "exp": int(time.time()) + TOKEN_TTL_S,
    }
    return _assinar(payload, segredo)


def validar_token_jwt(token: str, segredo: str) -> Optional[dict]:
    """Retorna o payload se o token for válido e não expirado, ou None."""
    payload = _verificar_token(token, segredo)
    if not payload:
        return None
    if payload.get("exp", 0) < time.time():
        return None
    return payload


# ---------- CRUD de usuários ----------

def buscar_por_email(session: Session, email: str) -> Optional[Usuario]:
    return session.exec(select(Usuario).where(Usuario.email == email.lower().strip())).first()


def buscar_por_id(session: Session, usuario_id: int) -> Optional[Usuario]:
    return session.get(Usuario, usuario_id)


def listar_usuarios(session: Session) -> list[Usuario]:
    return list(session.exec(select(Usuario).order_by(Usuario.criado_em)).all())


def criar_usuario(session: Session, nome: str, email: str, senha: str,
                  perfil: PerfilUsuario = PerfilUsuario.servidor) -> Usuario:
    """Cria um novo usuário. Lança ValueError se o e-mail já existir ou a senha for curta."""
    email = email.lower().strip()
    if len(senha) < SENHA_MIN:
        raise ValueError(f"Senha deve ter pelo menos {SENHA_MIN} caracteres.")
    if buscar_por_email(session, email):
        raise ValueError(f"E-mail '{email}' já cadastrado.")
    u = Usuario(nome=nome.strip(), email=email, senha_hash=hash_senha(senha), perfil=perfil)
    session.add(u)
    session.commit()
    session.refresh(u)
    return u


def atualizar_usuario(session: Session, usuario_id: int, *,
                      perfil: Optional[PerfilUsuario] = None,
                      ativo: Optional[bool] = None,
                      nome: Optional[str] = None) -> Optional[Usuario]:
    u = buscar_por_id(session, usuario_id)
    if not u:
        return None
    if perfil is not None:
        u.perfil = perfil
    if ativo is not None:
        u.ativo = ativo
    if nome is not None:
        u.nome = nome.strip()
    session.add(u)
    session.commit()
    session.refresh(u)
    return u


def autenticar(session: Session, email: str, senha: str) -> Optional[Usuario]:
    """Verifica credenciais e retorna o usuário ativo, ou None se inválido/inativo."""
    u = buscar_por_email(session, email)
    if not u or not u.ativo:
        return None
    if not verificar_senha(senha, u.senha_hash):
        return None
    return u
