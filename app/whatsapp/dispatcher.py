"""Roteamento das mensagens do cidadão: ponto de entrada onde o agente de IA será plugado.

Contrato de `tratar_mensagem(msg)`:
- Recebe uma `MensagemRecebida` já normalizada, deduplicada e com assinatura validada.
  É chamada em background, depois de o webhook já ter respondido 200 à Meta.
- Responde ao cidadão usando `app.whatsapp.meta` (enviar_texto, enviar_botoes, pedir_localizacao).
- Guarda o estado da conversa em `app.whatsapp.sessao` (memória, 30 min). NUNCA persiste o
  `msg.wa_id`; para ligar a conversa a um registro no banco, use `sessao.id_anonimo`.
- Em log, o número aparece só via `mascarar_telefone`. Não logue o texto do cidadão.
- Pode levantar exceção: o chamador loga e segue (a mensagem não é reprocessada).

Para plugar a IA: troque o corpo de `tratar_mensagem` (ou chame o agente a partir dele)
mantendo a assinatura. As constantes BOTAO_* e as mensagens abaixo podem ser reaproveitadas.

v0 (sem IA): menu com dois botões, pedido de localização e respostas fixas.
"""
from __future__ import annotations

import logging
import unicodedata

from app.whatsapp import meta, sessao as sessoes
from app.whatsapp.mensagem import TIPO_BOTAO, TIPO_LOCALIZACAO, TIPO_TEXTO, MensagemRecebida
from app.whatsapp.privacidade import mascarar_telefone

logger = logging.getLogger(__name__)

BOTAO_PREVISAO = "previsao"
BOTAO_DENUNCIA = "denuncia"
BOTOES_MENU = [(BOTAO_PREVISAO, "Previsão de chegada"), (BOTAO_DENUNCIA, "Denunciar problema")]

AVISO_ANONIMATO = "Sua denúncia é anônima: não guardamos seu número."
MSG_SAUDACAO = (
    "Olá! Eu sou o *Olho no Busão*. Saiba quando chega, avise quando falha.\n"
    "Posso dizer quando o próximo ônibus chega ao ponto mais perto de você "
    "ou registrar um problema com um ônibus.\n\n"
    f"{AVISO_ANONIMATO}\n\n"
    "O que você quer fazer?"
)
MSG_MENU = "Não entendi. Escolha uma das opções abaixo (ou digite *menu* a qualquer momento):"
MSG_PEDIR_LOCALIZACAO = (
    "Envie sua localização para eu encontrar o ponto de ônibus mais próximo. "
    "Toque no botão abaixo."
)
MSG_LOCALIZACAO_RECEBIDA = "Recebi sua localização. A previsão de chegada estará disponível em breve."
MSG_DENUNCIA_EM_BREVE = (
    "O registro de denúncias estará disponível em breve. "
    f"{AVISO_ANONIMATO}"
)

ETAPA_MENU = "menu"
ETAPA_AGUARDANDO_LOCALIZACAO = "aguardando_localizacao"

_PALAVRAS_MENU = {"menu", "inicio", "oi", "ola", "comecar"}
_TEXTOS_PREVISAO = {"previsao de chegada", "previsao"}
_TEXTOS_DENUNCIA = {"denunciar problema", "denunciar", "denuncia"}


def _normalizar(texto: str | None) -> str:
    if not texto:
        return ""
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return " ".join(sem_acento.lower().strip(" .!?").split())


def _escolha(msg: MensagemRecebida) -> str | None:
    """Identifica clique (ou texto igual ao título) nos botões do menu."""
    if msg.tipo == TIPO_BOTAO and msg.botao_id in (BOTAO_PREVISAO, BOTAO_DENUNCIA):
        return msg.botao_id
    if msg.tipo in (TIPO_TEXTO, TIPO_BOTAO):
        t = _normalizar(msg.texto)
        if t in _TEXTOS_PREVISAO:
            return BOTAO_PREVISAO
        if t in _TEXTOS_DENUNCIA:
            return BOTAO_DENUNCIA
    return None


async def _mostrar_menu(wa_id: str, saudacao: bool) -> None:
    await meta.enviar_botoes(wa_id, MSG_SAUDACAO if saudacao else MSG_MENU, BOTOES_MENU)


async def tratar_mensagem(msg: MensagemRecebida) -> None:
    """Trata uma mensagem do cidadão e envia a resposta pelo WhatsApp (v0, sem IA)."""
    sessao, nova = sessoes.obter_ou_criar(msg.wa_id)
    escolha = _escolha(msg)
    logger.info(
        "mensagem %s de %s tipo=%s nova_sessao=%s etapa=%s escolha=%s",
        msg.message_id, mascarar_telefone(msg.wa_id), msg.tipo, nova, sessao.etapa, escolha,
    )

    if escolha == BOTAO_PREVISAO:
        await meta.pedir_localizacao(msg.wa_id, MSG_PEDIR_LOCALIZACAO)
        sessao.etapa = ETAPA_AGUARDANDO_LOCALIZACAO
    elif escolha == BOTAO_DENUNCIA:
        await meta.enviar_texto(msg.wa_id, MSG_DENUNCIA_EM_BREVE)
        sessao.etapa = ETAPA_MENU
    elif msg.tipo == TIPO_LOCALIZACAO:
        # Fica só na memória da sessão; o motor de previsão vai usar isto depois.
        sessao.dados["localizacao"] = (msg.latitude, msg.longitude)
        await meta.enviar_texto(msg.wa_id, MSG_LOCALIZACAO_RECEBIDA)
        sessao.etapa = ETAPA_MENU
    elif nova or _normalizar(msg.texto) in _PALAVRAS_MENU:
        await _mostrar_menu(msg.wa_id, saudacao=True)
        sessao.etapa = ETAPA_MENU
    else:
        await _mostrar_menu(msg.wa_id, saudacao=False)
        sessao.etapa = ETAPA_MENU
