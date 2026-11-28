"""Verificação de uma denúncia: regras do GPS (regras-gps-v1) + agente verificador (MODELO_VERIFICADOR).

Fluxo: recebida -> verificando -> aguardando_decisao. Grava uma Verificacao com os dois modelos e as duas
confianças. Denúncia de demonstração não é reverificada (a verificação dela vem do seed).

Instante de referência (regra de corte): ref = T devolvido por gps_agora() (agora, ou o relógio simulado
no replay); as regras só usam registros com datetime < ref e minuto_utc < ref. No replay, o horário da
denúncia é deslocado para o relógio simulado (mesma distância até "agora") e a evidência diz isso.
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Callable, Optional

from sqlmodel import Session

from app.agente import verificador
from app.models import Denuncia, ResultadoGPS, StatusDenuncia, Verificacao
from app.motor import aovivo, regras
from app.motor.geo import iso
from app.servicos.tempo import iso_z, para_utc

log = logging.getLogger("verificacao")


def _epoch(d: datetime) -> float:
    return para_utc(d).timestamp()


def verificar_denuncia(session: Session, denuncia_id: int, *,
                       fonte_gps: Callable[[], tuple] | None = None,
                       gtfs=None,
                       triar: Callable | None = None,
                       modo_gps: str | None = None,
                       agora: float | None = None) -> Optional[Verificacao]:
    """Verifica a denúncia e grava a Verificacao. None se não existe ou se é de demonstração.

    Os parâmetros com padrão servem aos testes (GPS sintético, verificador falso, sem rede).
    """
    den = session.get(Denuncia, denuncia_id)
    if den is None or den.demonstracao:
        return None
    if den.status in (StatusDenuncia.recebida, StatusDenuncia.verificando):
        den.status = StatusDenuncia.verificando
        session.add(den)
        session.commit()

    gps, T = (fonte_gps or aovivo.gps_agora)()
    modo_gps = modo_gps or aovivo.modo()
    agora = agora if agora is not None else datetime.now(timezone.utc).timestamp()
    ocorrido = _epoch(den.ocorrido_em or den.criada_em)
    aviso = ""
    if modo_gps == "replay":
        quando = ocorrido + (T - agora)      # mesma distância até o relógio simulado
        aviso = f"[replay: GPS histórico, relógio simulado {iso(T)}] "
    else:
        quando = ocorrido
    ref = T

    tipo = getattr(den.tipo, "value", den.tipo)
    if gtfs is None:
        from app.motor.servico import gtfs as carregar
        gtfs = carregar()
    try:
        achado = regras.verificar(gtfs, gps, tipo, den.servico, quando, ref,
                                  stop_id=den.stop_id, veiculo=den.id_veiculo)
    except Exception as e:  # noqa: BLE001 dado sujo não derruba a verificação
        log.exception("Regras falharam na denúncia %s", den.protocolo)
        achado = regras.Achado("inconclusiva", 0.1, f"Erro ao processar o GPS ({type(e).__name__}): verificação manual.")
    if not gps and achado.resultado != "nao_verificavel":
        achado = regras.Achado("inconclusiva", 0.1, "GPS da SMTR indisponível no momento da verificação "
                               f"({iso(ref)}): não foi possível conferir.", achado.dados)

    if aviso:  # o verificador também precisa saber que o GPS é histórico (modo de demonstração)
        achado = regras.Achado(achado.resultado, achado.confianca, aviso + achado.evidencia, achado.dados, achado.modelo)

    v = gravar_triagem(session, den, achado, triar)
    log.info("Denúncia %s verificada: gps=%s triagem=%s (%s)", den.protocolo, v.resultado_gps.value, v.recomendacao, v.modelo_triagem)
    return v


def gravar_triagem(session: Session, den: Denuncia, achado: regras.Achado, triar: Callable | None = None) -> Verificacao:
    """Passa o achado do detector ao agente verificador, grava a Verificacao (os dois modelos e as duas
    confianças) e põe a denúncia em aguardando_decisao. Usada na verificação de denúncia e na importação
    dos alertas do GPS (scripts/importar_alertas.py)."""
    tri = (triar or verificador.triar)(_dados_triagem(den), achado)

    v = Verificacao(
        denuncia_id=den.id,
        resultado_gps=ResultadoGPS(achado.resultado),
        evidencia=achado.evidencia[:2000],
        modelo_detector=achado.modelo,
        confianca_detector=round(float(achado.confianca), 2),
        # sem fallback: se o modelo não respondeu, a triagem fica vazia (pendente) e é refeita depois
        modelo_triagem=tri.modelo if tri else None,
        confianca_triagem=tri.confianca if tri else None,
        recomendacao=tri.recomendacao if tri else None,
        justificativa=tri.justificativa if tri else None,
    )
    session.add(v)
    session.refresh(den)
    if den.status in (StatusDenuncia.recebida, StatusDenuncia.verificando):   # não desfaz decisão já tomada
        den.status = StatusDenuncia.aguardando_decisao
        session.add(den)
    session.commit()
    session.refresh(v)
    return v


def _dados_triagem(den: Denuncia) -> dict:
    return {"tipo": getattr(den.tipo, "value", den.tipo), "servico": den.servico, "id_veiculo": den.id_veiculo,
            "stop_name": den.stop_name, "ocorrido_em": iso_z(den.ocorrido_em), "descricao": den.descricao,
            "origem": getattr(den.origem, "value", den.origem)}


def refazer_triagens_pendentes(session: Session, triar: Callable | None = None) -> tuple[int, int]:
    """Chama de novo o verificador nas verificações sem recomendação (o modelo falhou antes).
    Usa o achado já gravado; nada do GPS é recalculado. Devolve (refeitas, ainda_pendentes)."""
    from sqlmodel import select

    refeitas = pendentes = 0
    for v in session.exec(select(Verificacao).where(Verificacao.modelo_triagem.is_(None))).all():
        den = session.get(Denuncia, v.denuncia_id)
        if den is None or den.demonstracao:
            continue
        achado = regras.Achado(getattr(v.resultado_gps, "value", v.resultado_gps), v.confianca_detector or 0.0, v.evidencia or "",
                               modelo=v.modelo_detector or "regras-gps-v1")
        tri = (triar or verificador.triar)(_dados_triagem(den), achado)
        if tri is None:
            pendentes += 1
            continue
        v.modelo_triagem, v.confianca_triagem = tri.modelo, tri.confianca
        v.recomendacao, v.justificativa = tri.recomendacao, tri.justificativa
        session.add(v)
        session.commit()
        refeitas += 1
    return refeitas, pendentes


def _rodar(denuncia_id: int) -> None:
    from app import db   # engine atual (os testes trocam db.engine)

    try:
        with Session(db.engine) as s:
            verificar_denuncia(s, denuncia_id)
    except Exception:  # noqa: BLE001 nunca derruba quem registrou a denúncia
        log.exception("Falha ao verificar a denúncia id=%s", denuncia_id)
        try:
            with Session(db.engine) as s:   # não deixa presa em "verificando": volta para a fila do servidor
                den = s.get(Denuncia, denuncia_id)
                if den is not None and den.status == StatusDenuncia.verificando:
                    den.status = StatusDenuncia.aguardando_decisao
                    s.add(den)
                    s.commit()
        except Exception:  # noqa: BLE001
            log.exception("Falha ao liberar a denúncia id=%s", denuncia_id)


def agendar_verificacao(denuncia_id: int) -> None:
    """Dispara a verificação em segundo plano (não bloqueia quem registrou a denúncia). Nunca levanta exceção."""
    try:
        threading.Thread(target=_rodar, args=(denuncia_id,), name=f"verificacao-{denuncia_id}", daemon=True).start()
    except Exception:  # noqa: BLE001
        log.exception("Falha ao agendar a verificação id=%s", denuncia_id)
