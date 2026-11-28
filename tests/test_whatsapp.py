"""Testes da integração com a Meta Cloud API (sem rede real: transporte httpx falso)."""
import hashlib
import hmac
import json
import logging

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import config
from app.config import Settings
from app.whatsapp import meta, sessao, webhook
from app.whatsapp.dispatcher import AVISO_ANONIMATO, BOTAO_DENUNCIA, BOTAO_PREVISAO, MSG_LOCALIZACAO_RECEBIDA
from app.whatsapp.mensagem import TIPO_OUTRO, extrair_mensagens
from app.whatsapp.privacidade import mascarar_telefone, mascarar_texto

SEGREDO = "segredo-de-teste"
WA_ID = "5521900001234"


class MetaFalsa:
    """Transporte httpx que registra as chamadas à Graph API e responde conforme `respostas`."""

    def __init__(self):
        self.chamadas: list[dict] = []
        self.urls: list[str] = []
        self.headers: list[httpx.Headers] = []
        self.respostas: list = []  # status int ou exceção; vazio = 200

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.urls.append(str(request.url))
        self.headers.append(request.headers)
        self.chamadas.append(json.loads(request.content))
        r = self.respostas.pop(0) if self.respostas else 200
        if isinstance(r, Exception):
            raise r
        return httpx.Response(r, json={"messages": [{"id": "wamid.resposta"}]} if r < 400 else {"error": {}})

    def envios(self) -> list[dict]:
        """Só as mensagens enviadas (sem os 'marcar como lida')."""
        return [c for c in self.chamadas if c.get("status") != "read"]


@pytest.fixture
def configurar(monkeypatch):
    def _configurar(**extra) -> Settings:
        valores = dict(
            app_env="prod",
            meta_app_secret=SEGREDO,
            meta_verify_token="token-verificacao",
            meta_access_token="TOKEN",
            meta_phone_number_id="123456",
            meta_graph_version="v23.0",
        )
        valores.update(extra)
        s = Settings(_env_file=None, **{"anthropic_api_key": "", **valores})
        monkeypatch.setattr(config, "get_settings", lambda: s)
        return s

    _configurar()
    return _configurar


@pytest.fixture
def meta_falsa(monkeypatch, configurar):
    falsa = MetaFalsa()
    monkeypatch.setattr(meta, "_transport", httpx.MockTransport(falsa))
    monkeypatch.setattr(meta, "ESPERA_RETRY", 0)
    sessao.limpar_tudo()
    webhook.mensagens_vistas.limpar()
    yield falsa
    sessao.limpar_tudo()
    webhook.mensagens_vistas.limpar()


@pytest.fixture
def client(meta_falsa):
    app = FastAPI()
    app.include_router(webhook.router)
    return TestClient(app)


# ---------- payloads de exemplo ----------

def _payload(mensagem: dict | None = None, statuses: list | None = None) -> dict:
    value = {
        "messaging_product": "whatsapp",
        "metadata": {"display_phone_number": "5521900000000", "phone_number_id": "123456"},
    }
    if mensagem is not None:
        value["contacts"] = [{"profile": {"name": "Fulano"}, "wa_id": WA_ID}]
        value["messages"] = [{"from": WA_ID, "timestamp": "1764331200", **mensagem}]
    if statuses is not None:
        value["statuses"] = statuses
    return {
        "object": "whatsapp_business_account",
        "entry": [{"id": "WABA", "changes": [{"field": "messages", "value": value}]}],
    }


def texto(corpo: str, mid: str = "wamid.t1") -> dict:
    return _payload({"id": mid, "type": "text", "text": {"body": corpo}})


def localizacao(mid: str = "wamid.l1") -> dict:
    return _payload({"id": mid, "type": "location", "location": {"latitude": -22.9068, "longitude": -43.1729}})


def botao(bid: str, titulo: str, mid: str = "wamid.b1") -> dict:
    return _payload({"id": mid, "type": "interactive",
                     "interactive": {"type": "button_reply", "button_reply": {"id": bid, "title": titulo}}})


def assinar(corpo: bytes, segredo: str = SEGREDO) -> str:
    return "sha256=" + hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()


def postar(client: TestClient, payload: dict, assinatura: str | None = "auto"):
    corpo = json.dumps(payload).encode()
    headers = {"Content-Type": "application/json"}
    if assinatura == "auto":
        headers["X-Hub-Signature-256"] = assinar(corpo)
    elif assinatura is not None:
        headers["X-Hub-Signature-256"] = assinatura
    return client.post("/webhook/meta", content=corpo, headers=headers)


# ---------- verificação GET ----------

def test_verificacao_ok(client):
    r = client.get("/webhook/meta", params={"hub.mode": "subscribe", "hub.verify_token": "token-verificacao",
                                            "hub.challenge": "1158201444"})
    assert r.status_code == 200
    assert r.text == "1158201444"
    assert r.headers["content-type"].startswith("text/plain")


@pytest.mark.parametrize("params", [
    {"hub.mode": "subscribe", "hub.verify_token": "errado", "hub.challenge": "x"},
    {"hub.mode": "unsubscribe", "hub.verify_token": "token-verificacao", "hub.challenge": "x"},
    {},
])
def test_verificacao_falha(client, params):
    assert client.get("/webhook/meta", params=params).status_code == 403


def test_verificacao_falha_sem_token_configurado(client, configurar):
    configurar(meta_verify_token="")
    r = client.get("/webhook/meta", params={"hub.mode": "subscribe", "hub.verify_token": "", "hub.challenge": "x"})
    assert r.status_code == 403


# ---------- assinatura ----------

def test_assinatura_valida(client, meta_falsa):
    assert postar(client, texto("oi")).status_code == 200
    assert meta_falsa.envios()


def test_assinatura_invalida(client, meta_falsa):
    r = postar(client, texto("oi"), assinatura=assinar(b"outro corpo"))
    assert r.status_code == 403
    assert meta_falsa.chamadas == []


def test_assinatura_ausente_em_prod(client, meta_falsa):
    assert postar(client, texto("oi"), assinatura=None).status_code == 403
    assert meta_falsa.chamadas == []


def test_segredo_vazio_em_prod_recusa(client, configurar, meta_falsa):
    configurar(meta_app_secret="", app_env="prod")
    assert postar(client, texto("oi"), assinatura=None).status_code == 403


def test_segredo_vazio_em_dev_aceita(client, configurar, meta_falsa):
    configurar(meta_app_secret="", app_env="dev")
    assert postar(client, texto("oi"), assinatura=None).status_code == 200
    assert meta_falsa.envios()


# ---------- fluxo do dispatcher ----------

def test_texto_primeira_mensagem_mostra_menu_com_aviso(client, meta_falsa):
    assert postar(client, texto("oi")).status_code == 200
    assert meta_falsa.chamadas[0] == {"messaging_product": "whatsapp", "status": "read", "message_id": "wamid.t1"}
    # Texto simples primeiro (o WhatsApp Web não exibe interativas), botões depois
    [texto_menu, envio] = meta_falsa.envios()
    assert texto_menu["type"] == "text" and AVISO_ANONIMATO in texto_menu["text"]["body"]
    assert envio["to"] == WA_ID
    assert envio["type"] == "interactive"
    inter = envio["interactive"]
    assert inter["type"] == "button"
    ids = [b["reply"]["id"] for b in inter["action"]["buttons"]]
    titulos = [b["reply"]["title"] for b in inter["action"]["buttons"]]
    assert ids == [BOTAO_PREVISAO, BOTAO_DENUNCIA]
    assert titulos == ["Previsão de chegada", "Denunciar problema"]
    assert meta_falsa.urls[0] == "https://graph.facebook.com/v23.0/123456/messages"
    assert meta_falsa.headers[0]["authorization"] == "Bearer TOKEN"


def test_texto_qualquer_depois_mostra_menu_de_novo(client, meta_falsa):
    postar(client, texto("oi", mid="wamid.1"))
    postar(client, texto("quero pizza", mid="wamid.2"))
    envios = meta_falsa.envios()
    assert len(envios) == 4
    assert envios[2]["type"] == "text" and AVISO_ANONIMATO not in envios[2]["text"]["body"]
    assert envios[3]["interactive"]["type"] == "button"


def test_texto_menu_mostra_saudacao(client, meta_falsa):
    postar(client, texto("oi", mid="wamid.1"))
    postar(client, texto("Menu", mid="wamid.2"))
    assert AVISO_ANONIMATO in meta_falsa.envios()[2]["text"]["body"]


def test_botao_previsao_pede_localizacao(client, meta_falsa):
    postar(client, botao(BOTAO_PREVISAO, "Previsão de chegada"))
    [texto_pedido, envio] = meta_falsa.envios()
    assert texto_pedido["type"] == "text"
    assert envio["interactive"]["type"] == "location_request_message"
    assert envio["interactive"]["action"] == {"name": "send_location"}
    assert sessao.obter(WA_ID).etapa == "aguardando_localizacao"


def test_botao_denuncia_responde_em_breve(client, meta_falsa):
    postar(client, botao(BOTAO_DENUNCIA, "Denunciar problema"))
    [envio] = meta_falsa.envios()
    assert envio["type"] == "text"
    assert "em breve" in envio["text"]["body"]


def test_list_reply_tambem_conta_como_botao(client, meta_falsa):
    payload = _payload({"id": "wamid.lr", "type": "interactive",
                        "interactive": {"type": "list_reply",
                                        "list_reply": {"id": BOTAO_PREVISAO, "title": "Previsão de chegada"}}})
    postar(client, payload)
    assert meta_falsa.envios()[1]["interactive"]["type"] == "location_request_message"


def test_localizacao_recebida(client, meta_falsa):
    postar(client, botao(BOTAO_PREVISAO, "Previsão de chegada", mid="wamid.1"))
    postar(client, localizacao(mid="wamid.2"))
    envio = meta_falsa.envios()[-1]
    assert envio == {"messaging_product": "whatsapp", "recipient_type": "individual", "to": WA_ID,
                     "type": "text", "text": {"preview_url": False, "body": MSG_LOCALIZACAO_RECEBIDA}}
    assert sessao.obter(WA_ID).dados["localizacao"] == (-22.9068, -43.1729)


def test_tipo_outro_normalizado(client, meta_falsa):
    payload = _payload({"id": "wamid.img", "type": "image", "image": {"id": "MEDIA", "mime_type": "image/jpeg"}})
    [msg] = extrair_mensagens(payload)
    assert msg.tipo == TIPO_OUTRO and msg.tipo_original == "image"
    assert postar(client, payload).status_code == 200
    assert meta_falsa.envios()[1]["interactive"]["type"] == "button"


# ---------- dedup e statuses ----------

def test_deduplicacao(client, meta_falsa):
    payload = texto("oi", mid="wamid.repetida")
    assert postar(client, payload).status_code == 200
    assert postar(client, payload).status_code == 200
    assert len(meta_falsa.chamadas) == 3  # lida + texto + botões, só da primeira vez


def test_statuses_ignorado(client, meta_falsa):
    payload = _payload(statuses=[{"id": "wamid.x", "status": "delivered", "timestamp": "1764331200",
                                  "recipient_id": WA_ID}])
    r = postar(client, payload)
    assert r.status_code == 200
    assert r.json()["mensagens"] == 0
    assert meta_falsa.chamadas == []


# ---------- cliente Meta: retry e erros ----------

def test_retry_em_5xx(client, meta_falsa):
    meta_falsa.respostas = [200, 503, 200]  # lida ok; texto: 503 e depois ok; botões ok
    postar(client, texto("oi"))
    assert len(meta_falsa.envios()) == 3


def test_sem_retry_em_4xx(client, meta_falsa):
    meta_falsa.respostas = [200, 400]
    assert postar(client, texto("oi")).status_code == 200
    assert len(meta_falsa.envios()) == 2  # texto (400, sem nova tentativa) + botões


def test_erro_de_rede_nao_derruba(client, meta_falsa):
    erro = httpx.ConnectError("sem rede")
    meta_falsa.respostas = [erro] * 6
    assert postar(client, texto("oi")).status_code == 200
    assert len(meta_falsa.chamadas) == 6  # 2 tentativas para lida, texto e botões


# ---------- anonimato ----------

def test_mascara_telefone():
    assert mascarar_telefone("5521900001234") == "5521*****1234"
    assert mascarar_telefone("+55 (21) 90000-1234") == "5521*****1234"
    assert mascarar_telefone("552199087492") == "5521****7492"
    assert mascarar_telefone("12345") == "***45"
    assert mascarar_telefone("") == "<sem-numero>"
    assert mascarar_texto("erro para 5521900001234 x") == "erro para 5521*****1234 x"


def test_numero_nunca_aparece_em_claro_no_log(client, meta_falsa, caplog):
    caplog.set_level(logging.DEBUG)
    meta_falsa.respostas = [200, 500, 500]
    postar(client, texto("oi"))
    assert WA_ID not in caplog.text
    assert "5521*****1234" in caplog.text
    [msg] = extrair_mensagens(texto("oi"))
    assert WA_ID not in repr(msg)
