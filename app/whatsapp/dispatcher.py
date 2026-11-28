"""Roteamento das mensagens do cidadão: ponto de entrada onde o agente de IA será plugado.

Contrato de `tratar_mensagem(msg)`:
- Recebe uma `MensagemRecebida` já normalizada, deduplicada e com assinatura validada.
  É chamada em background, depois de o webhook já ter respondido 200 à Meta.
- Responde ao cidadão usando `app.whatsapp.meta` (enviar_texto; nada de mensagem interativa,
  que o WhatsApp Web/Desktop mostra como "Não foi possível carregar a mensagem").
- Guarda o estado da conversa em `app.whatsapp.sessao` (memória, 30 min). NUNCA persiste o
  `msg.wa_id`; para ligar a conversa a um registro no banco, use `sessao.id_anonimo`.
- Em log, o número aparece só via `mascarar_telefone`. Não logue o texto do cidadão.
- Pode levantar exceção: o chamador loga e segue (a mensagem não é reprocessada).

Quem responde é sempre o agente de atendimento (app/agente/atendimento.py). O histórico da conversa
fica só em `sessao.dados["historico"]` (memória, 30 min). Sem fallback: sem chave ou com erro na API da
Anthropic (depois de 1 nova tentativa), o cidadão recebe só o aviso de instabilidade (MSG_INDISPONIVEL), nunca
respostas fixas. Erro de ferramenta não chega aqui: vira {"erro": ...} para o modelo explicar.

Localização: o WhatsApp não entrega sozinho (a Cloud API só recebe quando o cidadão envia). A instrução de como enviar vai em texto puro,
no máximo uma vez por conversa (`sessao.dados["pediu_localizacao"]`); depois disso, quem digita o ponto ou a rua
é atendido pela ferramenta buscar_ponto.
"""
from __future__ import annotations

import asyncio
import logging

from app.agente import atendimento
from app.whatsapp import meta, sessao as sessoes
from app.whatsapp.mensagem import TIPO_BOTAO, TIPO_LOCALIZACAO, TIPO_TEXTO, MensagemRecebida
from app.whatsapp.privacidade import mascarar_telefone

logger = logging.getLogger(__name__)

MSG_INDISPONIVEL = "Estou com instabilidade agora e não consegui responder. Tente de novo em alguns minutos."
MSG_SO_TEXTO = "Por aqui eu entendo texto e localização. Pode escrever o que aconteceu?"
# WhatsApp Web/Desktop não exibem mensagens interativas ("Não foi possível carregar a mensagem").
# Por isso o texto do agente vai sempre em mensagem simples e o botão segue numa mensagem curta à parte.
MSG_BOTAO_LOCALIZACAO = (
    "Para enviar sua localização: toque no 📎 (clipe) > *Localização*. "
    "No computador não dá: só pelo celular — ou escreva o nome do ponto, da rua ou de uma referência."
)

ETAPA_AGENTE = "agente"

# Comando oculto (não aparece em menu nem prompt): apaga a sessão e começa a conversa do zero.
COMANDO_ZERAR = "--zerar"
MSG_ZERADA = "Prontinho, começamos do zero! Pode mandar sua pergunta ou denúncia."


async def _pedir_localizacao(wa_id: str, texto: str) -> None:
    # Sem o botão nativo (location_request_message): no WhatsApp Web/Desktop ele vira
    # "Não foi possível carregar a mensagem". A instrução vai em texto puro, que aparece em todo lugar.
    await meta.enviar_texto(wa_id, texto)
    await meta.enviar_texto(wa_id, MSG_BOTAO_LOCALIZACAO)


def _entrada_do_agente(msg: MensagemRecebida) -> str | None:
    """Texto que o modelo recebe. Localização vira texto com lat/lon. None = tipo que o agente não trata."""
    if msg.tipo == TIPO_LOCALIZACAO and msg.latitude is not None and msg.longitude is not None:
        return atendimento.texto_localizacao(msg.latitude, msg.longitude)
    if msg.tipo in (TIPO_TEXTO, TIPO_BOTAO) and (msg.texto or "").strip():
        return msg.texto.strip()[:2000]
    return None


async def _tratar_com_agente(msg: MensagemRecebida, sessao: sessoes.Sessao) -> bool:
    """Responde com o agente. Devolve False (sem ter enviado nada) se o agente estiver indisponível."""
    entrada = _entrada_do_agente(msg)
    if entrada is None:
        await meta.enviar_texto(msg.wa_id, MSG_SO_TEXTO)
        return True
    if msg.tipo == TIPO_LOCALIZACAO:
        sessao.dados["localizacao"] = (msg.latitude, msg.longitude)
    try:
        # SDK síncrona: roda fora do event loop. Só o texto vai para o agente, nunca o wa_id.
        respostas, historico = await asyncio.to_thread(
            atendimento.responder, sessao.dados.get("historico", []), entrada, "whatsapp")
    except atendimento.AgenteIndisponivel:
        return False
    except Exception:
        logger.exception("falha inesperada no agente (mensagem %s)", msg.message_id)
        return False
    sessao.dados["historico"] = historico
    sessao.etapa = ETAPA_AGENTE
    for i, texto in enumerate(respostas):
        if i == len(respostas) - 1 and _deve_pedir_localizacao(texto, sessao):
            sessao.dados["pediu_localizacao"] = True
            await _pedir_localizacao(msg.wa_id, texto)
        else:
            await meta.enviar_texto(msg.wa_id, texto)
    return True


def _deve_pedir_localizacao(texto: str, sessao: sessoes.Sessao) -> bool:
    """O agente pediu a localização: o botão nativo vai junto, no máximo uma vez por conversa."""
    if "localizacao" in sessao.dados or sessao.dados.get("pediu_localizacao"):
        return False
    return "localiza" in texto.lower()


async def tratar_mensagem(msg: MensagemRecebida) -> None:
    """Trata uma mensagem do cidadão com o agente de IA. Se ele estiver indisponível, só avisa (sem fallback)."""
    if msg.tipo == TIPO_TEXTO and (msg.texto or "").strip().lower() == COMANDO_ZERAR:
        sessoes.encerrar(msg.wa_id)
        logger.info("sessão zerada pelo comando oculto (mensagem %s)", msg.message_id)
        await meta.enviar_texto(msg.wa_id, MSG_ZERADA)
        return
    sessao, nova = sessoes.obter_ou_criar(msg.wa_id)
    logger.info("mensagem %s de %s tipo=%s nova_sessao=%s",
                msg.message_id, mascarar_telefone(msg.wa_id), msg.tipo, nova)
    if atendimento.disponivel() and await _tratar_com_agente(msg, sessao):
        return
    logger.error("agente indisponível; cidadão avisado (mensagem %s)", msg.message_id)
    await meta.enviar_texto(msg.wa_id, MSG_INDISPONIVEL)
