"""Valida o access_token do Supabase Auth (login dos servidores no portal).

Sem segredo novo no backend: pergunta ao próprio Supabase quem é o dono do token
(GET {SUPABASE_URL}/auth/v1/user com a chave anon). Resultado guardado ~60 s em memória, indexado pelo
SHA-256 do token (o token não fica no cache nem em log). Usuários são servidores da Prefeitura,
gerenciados no painel do Supabase; nenhum dado de cidadão passa por aqui.
"""
import hashlib
import logging
import threading
import time
from typing import Optional

import httpx

log = logging.getLogger(__name__)

CACHE_S = 60
TIMEOUT_S = 3.0
TOKEN_MAX = 4096
_CACHE_MAX = 1000
_cache: dict[str, tuple[float, Optional[str]]] = {}  # sha256(token) -> (expira_em, operador ou None)
_lock = threading.Lock()


def _operador(usuario: dict) -> Optional[str]:
    meta = usuario.get("user_metadata") or {}
    nome = meta.get("nome") if isinstance(meta, dict) else None
    return (str(nome).strip() if nome and str(nome).strip() else None) or usuario.get("email") or None


def operador_do_token(token: str, supabase_url: str, anon_key: str) -> Optional[str]:
    """Nome (ou e-mail) do servidor dono do token do Supabase; None se inválido ou se o Supabase não respondeu."""
    if not token or len(token) > TOKEN_MAX or not supabase_url or not anon_key:
        return None
    chave = hashlib.sha256(token.encode()).hexdigest()
    agora = time.monotonic()
    with _lock:
        item = _cache.get(chave)
        if item and item[0] > agora:
            return item[1]
    try:
        r = httpx.get(f"{supabase_url.rstrip('/')}/auth/v1/user", timeout=TIMEOUT_S,
                      headers={"Authorization": f"Bearer {token}", "apikey": anon_key})
    except httpx.HTTPError as e:
        log.warning("Supabase Auth indisponível: %s", type(e).__name__)
        return None  # falha de rede não vai para o cache
    if r.status_code in (401, 403):
        operador = None
    elif r.status_code == 200:
        try:
            operador = _operador(r.json())
        except ValueError:
            return None
    else:
        log.warning("Supabase Auth respondeu %s", r.status_code)
        return None
    with _lock:
        if len(_cache) >= _CACHE_MAX:
            for k in [k for k, (exp, _) in _cache.items() if exp <= agora] or list(_cache)[: _CACHE_MAX // 2]:
                _cache.pop(k, None)
        _cache[chave] = (agora + CACHE_S, operador)
    return operador
