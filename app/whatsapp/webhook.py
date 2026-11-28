"""Webhook da Meta Cloud API (WhatsApp).

GET  /webhook/meta  verificação do webhook (hub.challenge)
POST /webhook/meta  recebe eventos: valida a assinatura, responde 200 e processa em background
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app import config
from app.whatsapp import dispatcher, meta
from app.whatsapp.dedup import CacheTTL
from app.whatsapp.mensagem import MensagemRecebida, extrair_mensagens
from app.whatsapp.privacidade import mascarar_telefone

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook", tags=["whatsapp"])

mensagens_vistas = CacheTTL(ttl_segundos=24 * 3600)


@router.get("/meta", response_class=PlainTextResponse)
def verificar_webhook(
    modo: str | None = Query(None, alias="hub.mode"),
    token: str | None = Query(None, alias="hub.verify_token"),
    desafio: str | None = Query(None, alias="hub.challenge"),
) -> PlainTextResponse:
    esperado = config.get_settings().meta_verify_token
    if modo == "subscribe" and esperado and token is not None and hmac.compare_digest(token, esperado):
        return PlainTextResponse(desafio or "")
    logger.warning("verificação do webhook recusada (modo=%s)", modo)
    raise HTTPException(status_code=403, detail="verificação recusada")


def assinatura_valida(corpo: bytes, cabecalho: str | None) -> bool:
    """Confere X-Hub-Signature-256 = 'sha256=' + HMAC-SHA256(corpo bruto, META_APP_SECRET)."""
    s = config.get_settings()
    segredo = s.meta_app_secret
    if not segredo:
        if s.app_env == "dev":
            logger.warning("META_APP_SECRET vazio: assinatura NÃO conferida (aceito só porque APP_ENV=dev)")
            return True
        logger.error("META_APP_SECRET vazio fora de dev: webhook recusado")
        return False
    if not cabecalho or not cabecalho.startswith("sha256="):
        return False
    esperado = hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, cabecalho.removeprefix("sha256=").strip().lower())


async def processar_mensagens(mensagens: list[MensagemRecebida]) -> None:
    """Roda em background: marca como lida e entrega ao dispatcher, sem deixar um erro derrubar as outras."""
    for msg in mensagens:
        try:
            await meta.marcar_como_lida(msg.message_id)
            await dispatcher.tratar_mensagem(msg)
        except Exception:
            logger.exception("erro ao tratar mensagem %s de %s", msg.message_id, mascarar_telefone(msg.wa_id))


@router.post("/meta")
async def receber_webhook(request: Request, background_tasks: BackgroundTasks) -> dict:
    corpo = await request.body()
    if not assinatura_valida(corpo, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=403, detail="assinatura inválida")
    try:
        payload = json.loads(corpo)
    except ValueError:
        raise HTTPException(status_code=400, detail="JSON inválido")

    novas = [m for m in extrair_mensagens(payload) if mensagens_vistas.primeira_vez(m.message_id)]
    if novas:
        background_tasks.add_task(processar_mensagens, novas)
    return {"status": "ok", "mensagens": len(novas)}
