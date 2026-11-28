"""Chat web com o mesmo agente do WhatsApp (para testar sem WhatsApp).

A sessão é um id aleatório (uuid) gerado aqui, com o histórico só em memória por 30 min sem atividade.
Nada vai para o banco além das denúncias que o cidadão confirmar. Rode com 1 worker (memória do processo).
"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agente import atendimento

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["chat"])

EXPIRACAO_SEGUNDOS = 30 * 60
MAX_SESSOES = 2000  # teto de memória: acima disso a sessão mais antiga sai

_relogio = time.monotonic  # os testes podem trocar
_sessoes: dict[str, tuple[list[dict], float]] = {}
_lock = threading.Lock()


class ChatEntrada(BaseModel):
    sessao: Optional[Annotated[str, Field(max_length=64)]] = None
    texto: Optional[Annotated[str, Field(max_length=2000)]] = None
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lon: Optional[float] = Field(default=None, ge=-180, le=180)


class ChatSaida(BaseModel):
    sessao: str
    respostas: list[str]


def _historico(sessao: Optional[str]) -> tuple[str, list[dict]]:
    """Devolve (id, histórico). Id ausente, desconhecido ou expirado vira sessão nova."""
    agora = _relogio()
    with _lock:
        for k in [k for k, (_, t) in _sessoes.items() if agora - t > EXPIRACAO_SEGUNDOS]:
            del _sessoes[k]
        if sessao and sessao in _sessoes:
            return sessao, _sessoes[sessao][0]
    return uuid.uuid4().hex, []


def _guardar(sessao: str, historico: list[dict]) -> None:
    with _lock:
        _sessoes[sessao] = (historico, _relogio())
        while len(_sessoes) > MAX_SESSOES:
            del _sessoes[min(_sessoes, key=lambda k: _sessoes[k][1])]


def limpar_tudo() -> None:
    with _lock:
        _sessoes.clear()


@router.post("/chat", response_model=ChatSaida)
def conversar(entrada: ChatEntrada) -> ChatSaida:
    texto = (entrada.texto or "").strip()
    if (entrada.lat is None) != (entrada.lon is None):
        raise HTTPException(status_code=400, detail="Envie lat e lon juntos.")
    if not texto and entrada.lat is None:
        raise HTTPException(status_code=400, detail="Envie texto ou localização (lat e lon).")
    partes = [atendimento.texto_localizacao(entrada.lat, entrada.lon)] if entrada.lat is not None else []
    if texto:
        partes.append(texto)
    sessao, historico = _historico(entrada.sessao)
    try:
        respostas, novo = atendimento.responder(historico, "\n".join(partes), canal="web")
    except atendimento.AgenteIndisponivel:
        raise HTTPException(status_code=503, detail="Atendente indisponível no momento. Tente de novo em instantes.")
    _guardar(sessao, novo)
    return ChatSaida(sessao=sessao, respostas=respostas)
