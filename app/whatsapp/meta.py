"""Cliente assíncrono da Meta Cloud API (envio de mensagens do WhatsApp).

Endpoint: POST https://graph.facebook.com/{versao}/{phone_number_id}/messages (Bearer token).
Todas as funções retornam True/False e nunca levantam exceção: um erro de envio é logado
(com o número mascarado) e o processamento segue.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Sequence
from typing import Any

import httpx

from app import config
from app.whatsapp.privacidade import mascarar_telefone, mascarar_texto

logger = logging.getLogger(__name__)

GRAPH_URL = "https://graph.facebook.com"
TIMEOUT = httpx.Timeout(8.0, connect=4.0)
ESPERA_RETRY = 0.5  # segundos antes da 2ª tentativa (os testes zeram)
_transport: httpx.AsyncBaseTransport | None = None  # os testes injetam um transporte falso

LIMITE_TEXTO = 4096
LIMITE_CORPO_INTERATIVO = 1024
LIMITE_TITULO_BOTAO = 20
MAX_BOTOES = 3


def _url(s: config.Settings) -> str:
    return f"{GRAPH_URL}/{s.meta_graph_version}/{s.meta_phone_number_id}/messages"


async def _post(payload: dict[str, Any], descricao: str, wa_id: str | None = None) -> bool:
    s = config.get_settings()
    alvo = mascarar_telefone(wa_id) if wa_id else "-"
    if not s.meta_access_token or not s.meta_phone_number_id:
        logger.warning("Meta não configurada (token/phone_number_id vazios): %s para %s não enviado", descricao, alvo)
        return False

    headers = {"Authorization": f"Bearer {s.meta_access_token}"}
    for tentativa in (1, 2):
        ultima = tentativa == 2
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT, transport=_transport) as client:
                resp = await client.post(_url(s), json=payload, headers=headers)
        except httpx.TransportError as exc:  # rede, DNS, timeout
            logger.warning("Meta: erro de rede em %s para %s (tentativa %d): %s", descricao, alvo, tentativa, type(exc).__name__)
            if not ultima:
                await asyncio.sleep(ESPERA_RETRY)
                continue
            logger.error("Meta: %s para %s falhou após 2 tentativas", descricao, alvo)
            return False
        except Exception:
            logger.exception("Meta: erro inesperado em %s para %s", descricao, alvo)
            return False

        if resp.status_code < 400:
            return True
        corpo = mascarar_texto(resp.text[:500])
        if resp.status_code >= 500 and not ultima:
            logger.warning("Meta: HTTP %d em %s para %s, nova tentativa: %s", resp.status_code, descricao, alvo, corpo)
            await asyncio.sleep(ESPERA_RETRY)
            continue
        logger.error("Meta: HTTP %d em %s para %s: %s", resp.status_code, descricao, alvo, corpo)
        return False
    return False


def _base(wa_id: str) -> dict[str, Any]:
    return {"messaging_product": "whatsapp", "recipient_type": "individual", "to": wa_id}


async def enviar_texto(wa_id: str, texto: str) -> bool:
    """Envia uma mensagem de texto simples."""
    payload = _base(wa_id) | {"type": "text", "text": {"preview_url": False, "body": texto[:LIMITE_TEXTO]}}
    return await _post(payload, "enviar_texto", wa_id)


async def enviar_botoes(wa_id: str, texto: str, botoes: Sequence[tuple[str, str]]) -> bool:
    """Envia mensagem interativa com 1 a 3 botões de resposta. `botoes` = [(id, título)], título até 20 caracteres."""
    if not 1 <= len(botoes) <= MAX_BOTOES:
        raise ValueError(f"enviar_botoes aceita de 1 a {MAX_BOTOES} botões, recebeu {len(botoes)}")
    payload = _base(wa_id) | {
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": texto[:LIMITE_CORPO_INTERATIVO]},
            "action": {
                "buttons": [
                    {"type": "reply", "reply": {"id": str(bid)[:256], "title": titulo[:LIMITE_TITULO_BOTAO]}}
                    for bid, titulo in botoes
                ]
            },
        },
    }
    return await _post(payload, "enviar_botoes", wa_id)


async def pedir_localizacao(wa_id: str, texto: str) -> bool:
    """Envia o pedido de localização (botão "Enviar localização" no app do cidadão)."""
    payload = _base(wa_id) | {
        "type": "interactive",
        "interactive": {
            "type": "location_request_message",
            "body": {"text": texto[:LIMITE_CORPO_INTERATIVO]},
            "action": {"name": "send_location"},
        },
    }
    return await _post(payload, "pedir_localizacao", wa_id)


async def marcar_como_lida(message_id: str) -> bool:
    """Marca a mensagem recebida como lida (os dois tiques azuis)."""
    payload = {"messaging_product": "whatsapp", "status": "read", "message_id": message_id}
    return await _post(payload, "marcar_como_lida")
