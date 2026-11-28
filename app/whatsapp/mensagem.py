"""Normalização das mensagens recebidas pelo webhook da Meta.

Formato de entrada (resumo): payload["entry"][*]["changes"][*]["value"]["messages"][*].
Atualizações de `statuses` (entregue, lida etc.) são ignoradas aqui.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.whatsapp.privacidade import mascarar_telefone

logger = logging.getLogger(__name__)

TIPO_TEXTO = "texto"
TIPO_LOCALIZACAO = "localizacao"
TIPO_BOTAO = "botao"  # interactive (button_reply / list_reply) ou botão de template
TIPO_OUTRO = "outro"  # imagem, áudio, vídeo, documento, figurinha, contato, reação...


@dataclass(frozen=True)
class MensagemRecebida:
    """Mensagem do cidadão, já normalizada.

    - `wa_id`: identificador WhatsApp (telefone). Só serve para responder e para achar a sessão
      em memória. Nunca grave nem logue em claro (use `mascarar_telefone`). Fora do repr.
    - `tipo`: um de TIPO_TEXTO, TIPO_LOCALIZACAO, TIPO_BOTAO, TIPO_OUTRO.
    - `texto`: corpo do texto; para botão, o título do botão clicado.
    - `latitude`/`longitude`: preenchidos só em TIPO_LOCALIZACAO.
    - `botao_id`: id do botão/item de lista clicado (TIPO_BOTAO).
    - `recebida_em`: horário informado pela Meta (UTC).
    - `tipo_original`: tipo bruto da Meta (ex.: "image", "audio"), útil em TIPO_OUTRO.
    """

    wa_id: str = field(repr=False)
    message_id: str
    tipo: str
    texto: str | None
    latitude: float | None
    longitude: float | None
    botao_id: str | None
    recebida_em: datetime
    tipo_original: str = ""

    def __repr__(self) -> str:  # garante que o número nunca vaze por repr/log
        return (
            f"MensagemRecebida(wa_id={mascarar_telefone(self.wa_id)!r}, message_id={self.message_id!r}, "
            f"tipo={self.tipo!r}, botao_id={self.botao_id!r})"
        )


def _horario(ts: Any) -> datetime:
    try:
        return datetime.fromtimestamp(int(ts), tz=timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return datetime.now(timezone.utc)


def _float(valor: Any) -> float | None:
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def normalizar_mensagem(bruta: dict[str, Any]) -> MensagemRecebida | None:
    """Converte uma mensagem bruta da Meta em MensagemRecebida. Retorna None se faltar o essencial."""
    wa_id = bruta.get("from")
    message_id = bruta.get("id")
    if not wa_id or not message_id:
        return None

    tipo_original = str(bruta.get("type") or "")
    tipo, texto, lat, lon, botao_id = TIPO_OUTRO, None, None, None, None

    if tipo_original == "text":
        tipo = TIPO_TEXTO
        texto = (bruta.get("text") or {}).get("body")
    elif tipo_original == "location":
        loc = bruta.get("location") or {}
        lat, lon = _float(loc.get("latitude")), _float(loc.get("longitude"))
        if lat is not None and lon is not None:
            tipo = TIPO_LOCALIZACAO
    elif tipo_original == "interactive":
        inter = bruta.get("interactive") or {}
        resposta = inter.get("button_reply") or inter.get("list_reply")
        if resposta:
            tipo = TIPO_BOTAO
            botao_id = resposta.get("id")
            texto = resposta.get("title")
    elif tipo_original == "button":  # resposta rápida de template
        botao = bruta.get("button") or {}
        tipo = TIPO_BOTAO
        botao_id = botao.get("payload")
        texto = botao.get("text")

    return MensagemRecebida(
        wa_id=str(wa_id),
        message_id=str(message_id),
        tipo=tipo,
        texto=texto,
        latitude=lat,
        longitude=lon,
        botao_id=botao_id,
        recebida_em=_horario(bruta.get("timestamp")),
        tipo_original=tipo_original,
    )


def extrair_mensagens(payload: Any) -> list[MensagemRecebida]:
    """Extrai todas as mensagens de um payload do webhook, ignorando `statuses` e lixo."""
    mensagens: list[MensagemRecebida] = []
    if not isinstance(payload, dict) or payload.get("object") != "whatsapp_business_account":
        return mensagens
    for entry in payload.get("entry") or []:
        for change in (entry or {}).get("changes") or []:
            if (change or {}).get("field") != "messages":
                continue
            value = change.get("value") or {}
            for bruta in value.get("messages") or []:
                if not isinstance(bruta, dict):
                    continue
                msg = normalizar_mensagem(bruta)
                if msg is not None:
                    mensagens.append(msg)
    return mensagens
