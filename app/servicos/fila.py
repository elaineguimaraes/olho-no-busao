"""Fila de verificação, usando o próprio banco como fila (sobrevive a reinício do container).

A cada RODADA_S, uma thread em segundo plano:
1. verifica denúncias de cidadão paradas em recebida/verificando (thread perdida, reinício);
2. reconfere as que foram verificadas com o GPS da SMTR fora do ar, enquanto o GPS ainda cobre o horário
   (até JANELA_REVERIFICAR_S depois da denúncia), sem decisão do servidor e só se o GPS já voltou;
3. refaz as triagens da IA que ficaram pendentes (modelo falhou).
A regra de corte continua valendo: verificar_denuncia só usa registros com datetime < T e minuto_utc < T.
"""
from __future__ import annotations

import logging
import threading
from datetime import timedelta

from sqlmodel import Session, select

from app.models import Decisao, Denuncia, Origem, StatusDenuncia, Verificacao
from app.motor import aovivo
from app.servicos import verificacao
from app.servicos.tempo import agora_utc_naive

log = logging.getLogger("fila")

RODADA_S = 120
PARADA_S = 120                 # recebida/verificando há mais que isso = thread perdida
JANELA_REVERIFICAR_S = 3600
MARCA_GPS_FORA = "GPS da SMTR indisponível"


def pendentes(session: Session) -> tuple[list[int], list[int]]:
    """(paradas, a_reconferir): ids de denúncias de cidadão (reais) que precisam de verificação."""
    agora = agora_utc_naive()
    base = select(Denuncia).where(Denuncia.origem == Origem.cidadao, Denuncia.demonstracao == False)  # noqa: E712
    paradas = [d.id for d in session.exec(base.where(
        Denuncia.status.in_([StatusDenuncia.recebida, StatusDenuncia.verificando]),
        Denuncia.criada_em < agora - timedelta(seconds=PARADA_S))).all()]
    reconferir = []
    for d in session.exec(base.where(Denuncia.status == StatusDenuncia.aguardando_decisao,
                                     Denuncia.criada_em > agora - timedelta(seconds=JANELA_REVERIFICAR_S))).all():
        if session.exec(select(Decisao.id).where(Decisao.denuncia_id == d.id)).first():
            continue
        ultima = session.exec(select(Verificacao).where(Verificacao.denuncia_id == d.id)
                              .order_by(Verificacao.criada_em.desc(), Verificacao.id.desc())).first()
        if ultima and MARCA_GPS_FORA in (ultima.evidencia or ""):
            reconferir.append(d.id)
    return paradas, reconferir


def rodada(session: Session) -> dict:
    paradas, reconferir = pendentes(session)
    if aovivo.gps_fora():
        reconferir = []        # espera o GPS voltar
    for did in paradas + reconferir:
        try:
            verificacao.verificar_denuncia(session, did)
        except Exception:  # noqa: BLE001 uma denúncia ruim não para a fila
            log.exception("fila: falha ao verificar a denúncia id=%s", did)
    refeitas, ainda = verificacao.refazer_triagens_pendentes(session)
    resumo = {"paradas": len(paradas), "reconferidas": len(reconferir), "triagens_refeitas": refeitas,
              "triagens_pendentes": ainda}
    if any(resumo.values()):
        log.info("fila: %s", resumo)
    return resumo


def _loop(parar: threading.Event) -> None:
    from app import db

    while not parar.wait(RODADA_S):
        try:
            with Session(db.engine) as s:
                rodada(s)
        except Exception:  # noqa: BLE001 a thread nunca morre
            log.exception("fila: erro na rodada")


_parar = threading.Event()


def start() -> None:
    threading.Thread(target=_loop, args=(_parar,), name="fila-verificacao", daemon=True).start()
