"""Estado da conversa, SÓ em memória (chave: wa_id), com expiração de 30 minutos sem atividade.

Este é o único lugar onde o wa_id fica guardado, e só enquanto a conversa está ativa.
Nada aqui vai para banco ou arquivo. Para ligar algo da conversa a um registro persistente
(ex.: denúncia), use `Sessao.id_anonimo`, um identificador aleatório que não deriva do telefone.

Obs.: por ser memória do processo, rode o servidor com 1 worker (reiniciar zera as conversas).
"""
from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.whatsapp.privacidade import mascarar_telefone

EXPIRACAO_SEGUNDOS = 30 * 60

_relogio = time.monotonic  # os testes podem trocar
_sessoes: dict[str, "Sessao"] = {}
_lock = threading.Lock()


@dataclass
class Sessao:
    wa_id: str = field(repr=False)
    etapa: str = "inicio"
    dados: dict[str, Any] = field(default_factory=dict)
    id_anonimo: str = field(default_factory=lambda: uuid.uuid4().hex)
    atualizada_em: float = 0.0

    def __repr__(self) -> str:
        return f"Sessao(wa_id={mascarar_telefone(self.wa_id)!r}, etapa={self.etapa!r}, id_anonimo={self.id_anonimo!r})"


def _expirada(sessao: Sessao, agora: float) -> bool:
    return agora - sessao.atualizada_em > EXPIRACAO_SEGUNDOS


def _limpar_expiradas(agora: float) -> None:
    for chave in [k for k, s in _sessoes.items() if _expirada(s, agora)]:
        del _sessoes[chave]


def obter_ou_criar(wa_id: str) -> tuple[Sessao, bool]:
    """Devolve (sessão, nova). `nova` é True na primeira mensagem ou depois de 30 min parado. Renova a expiração."""
    agora = _relogio()
    with _lock:
        _limpar_expiradas(agora)
        sessao = _sessoes.get(wa_id)
        nova = sessao is None
        if nova:
            sessao = Sessao(wa_id=wa_id)
            _sessoes[wa_id] = sessao
        sessao.atualizada_em = agora
        return sessao, nova


def obter(wa_id: str) -> Sessao | None:
    """Devolve a sessão ativa ou None (não cria, não renova)."""
    agora = _relogio()
    with _lock:
        sessao = _sessoes.get(wa_id)
        if sessao is not None and _expirada(sessao, agora):
            del _sessoes[wa_id]
            return None
        return sessao


def encerrar(wa_id: str) -> None:
    """Apaga a sessão (ex.: fim da denúncia)."""
    with _lock:
        _sessoes.pop(wa_id, None)


def limpar_tudo() -> None:
    with _lock:
        _sessoes.clear()


def quantidade() -> int:
    with _lock:
        return len(_sessoes)
