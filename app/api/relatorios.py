"""Endpoints da Central de Relatórios (GET /api/relatorios/...).

Três visões dentro do escopo do Desafio 10 — SMTR:
  1. /api/relatorios/irregularidades   — atrasos, demoras e irregularidades GPS × GTFS por linha/veículo
  2. /api/relatorios/denuncias         — volume e verificação IA por tipo, horário e linha
  3. /api/relatorios/decisoes          — histórico de decisões humanas e auditoria SMTR

Leituras abertas (sem token). Os dados de demonstração são excluídos por padrão.
Exportação CSV reutiliza os endpoints existentes em /api/exportar/.
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, case, and_
from sqlmodel import Session, select

from app.db import get_session
from app.models import (
    Canal, Decisao, Denuncia, DecisaoHumana, Origem, Recomendacao, ResultadoGPS,
    StatusDenuncia, TipoDenuncia, Verificacao,
)
from app.servicos.tempo import para_utc, iso_z, FUSO_RIO

router = APIRouter(prefix="/api/relatorios", tags=["relatorios"])

# Tipos que o GPS pode verificar (detectados por regras-gps-v1)
TIPOS_GPS = {TipoDenuncia.passou_direto, TipoDenuncia.demora, TipoDenuncia.nao_passou,
             TipoDenuncia.desvio, TipoDenuncia.velocidade, TipoDenuncia.comboio, TipoDenuncia.buraco}


def _aplicar_periodo(query, model, desde, ate):
    if desde:
        query = query.where(model.ocorrido_em >= para_utc(desde))
    if ate:
        query = query.where(model.ocorrido_em <= para_utc(ate))
    return query


# ======================================================================
# 1. Relatório de Irregularidades Operacionais (GPS × GTFS)
# ======================================================================

@router.get("/irregularidades")
def relatorio_irregularidades(
    desde: Optional[datetime] = None,
    ate: Optional[datetime] = None,
    servico: Optional[str] = None,
    tipo: Optional[list[TipoDenuncia]] = Query(default=None),
    origem: Optional[Origem] = None,
    situacao: Optional[list[StatusDenuncia]] = Query(default=None),
    demonstracao: bool = False,
    session: Session = Depends(get_session),
):
    """
    Consolida denúncias de demora, atraso, nao_passou, desvio, velocidade e alertas
    do GPS (comboio, buraco), comparadas ao GTFS. Agrupadas por linha e veículo.
    """
    # Subquery: última verificação de cada denúncia
    sub_verif = (
        select(Verificacao.denuncia_id,
               func.max(Verificacao.id).label("ultimo_id"))
        .group_by(Verificacao.denuncia_id)
        .subquery()
    )

    tipos_irregulares = [
        TipoDenuncia.demora, TipoDenuncia.nao_passou, TipoDenuncia.passou_direto,
        TipoDenuncia.desvio, TipoDenuncia.velocidade, TipoDenuncia.comboio, TipoDenuncia.buraco
    ]

    q = (
        select(Denuncia, Verificacao)
        .join(sub_verif, Denuncia.id == sub_verif.c.denuncia_id)
        .join(Verificacao, Verificacao.id == sub_verif.c.ultimo_id)
        .where(Denuncia.tipo.in_(tipos_irregulares))
        .where(Denuncia.demonstracao == demonstracao)
    )
    if desde:
        q = q.where(Denuncia.ocorrido_em >= para_utc(desde))
    if ate:
        q = q.where(Denuncia.ocorrido_em <= para_utc(ate))
    if servico:
        q = q.where(Denuncia.servico == servico)
    if tipo:
        q = q.where(Denuncia.tipo.in_(tipo))
    if origem:
        q = q.where(Denuncia.origem == origem)
    if situacao:
        q = q.where(Denuncia.status.in_(situacao))

    # Agrupa por linha e veículo
    por_linha: dict[str, dict] = {}
    por_veiculo: dict[str, dict] = {}
    total_eventos = 0

    for den, verif in session.exec(q).all():
        total_eventos += 1
        chave_l = den.servico
        chave_v = den.id_veiculo or "(sem identificação)"

        for agrup, chave in [(por_linha, chave_l), (por_veiculo, chave_v)]:
            if chave not in agrup:
                agrup[chave] = {
                    "total": 0, "confirmadas_gps": 0, "sem_evidencia": 0,
                    "inconclusivas": 0, "nao_verificaveis": 0,
                    "por_tipo": {t.value: 0 for t in TipoDenuncia},
                    "procedentes": 0, "pendentes": 0,
                }
            r = agrup[chave]
            r["total"] += 1
            r["por_tipo"][den.tipo.value] += 1
            if verif.resultado_gps == ResultadoGPS.confirmada:
                r["confirmadas_gps"] += 1
            elif verif.resultado_gps == ResultadoGPS.sem_evidencia:
                r["sem_evidencia"] += 1
            elif verif.resultado_gps == ResultadoGPS.inconclusiva:
                r["inconclusivas"] += 1
            else:
                r["nao_verificaveis"] += 1
            if den.status == StatusDenuncia.procedente:
                r["procedentes"] += 1
            elif den.status in (StatusDenuncia.recebida, StatusDenuncia.verificando,
                                StatusDenuncia.aguardando_decisao):
                r["pendentes"] += 1

    linhas_sorted = sorted(por_linha.items(), key=lambda x: -x[1]["total"])
    veiculos_sorted = sorted(por_veiculo.items(), key=lambda x: -x[1]["total"])

    return {
        "total_eventos": total_eventos,
        "por_linha": [{"servico": k, **v} for k, v in linhas_sorted],
        "por_veiculo": [{"id_veiculo": k, **v} for k, v in veiculos_sorted[:50]],
    }


# ======================================================================
# 2. Relatório Consolidado de Denúncias e Verificação IA
# ======================================================================

@router.get("/denuncias-verificacao")
def relatorio_denuncias_verificacao(
    desde: Optional[datetime] = None,
    ate: Optional[datetime] = None,
    servico: Optional[str] = None,
    tipo: Optional[list[TipoDenuncia]] = Query(default=None),
    origem: Optional[Origem] = None,
    situacao: Optional[list[StatusDenuncia]] = Query(default=None),
    demonstracao: bool = False,
    session: Session = Depends(get_session),
):
    """
    Volume de denúncias por tipo, faixa horária e linha,
    cruzando o relato com o resultado determinístico do GPS e a recomendação do MODELO_VERIFICADOR.
    """
    sub_verif = (
        select(Verificacao.denuncia_id,
               func.max(Verificacao.id).label("ultimo_id"))
        .group_by(Verificacao.denuncia_id)
        .subquery()
    )

    q = (
        select(Denuncia, Verificacao)
        .outerjoin(sub_verif, Denuncia.id == sub_verif.c.denuncia_id)
        .outerjoin(Verificacao, Verificacao.id == sub_verif.c.ultimo_id)
        .where(Denuncia.demonstracao == demonstracao)
    )
    if desde:
        q = q.where(Denuncia.ocorrido_em >= para_utc(desde))
    if ate:
        q = q.where(Denuncia.ocorrido_em <= para_utc(ate))
    if servico:
        q = q.where(Denuncia.servico == servico)
    if tipo:
        q = q.where(Denuncia.tipo.in_(tipo))
    if origem:
        q = q.where(Denuncia.origem == origem)
    if situacao:
        q = q.where(Denuncia.status.in_(situacao))

    # Acumuladores
    por_tipo: dict[str, dict] = {t.value: {"total": 0, "confirmadas_gps": 0, "procedentes": 0,
                                            "recomendadas_procedentes": 0} for t in TipoDenuncia}
    por_hora: dict[int, dict] = {h: {"total": 0, "confirmadas_gps": 0} for h in range(24)}
    por_linha: dict[str, dict] = {}
    por_origem: dict[str, int] = {"cidadao": 0, "gps": 0}
    total = 0
    com_verificacao = 0
    concordancia_total = 0
    concordancia_count = 0

    for den, verif in session.exec(q).all():
        total += 1
        por_tipo[den.tipo.value]["total"] += 1
        por_origem[den.origem.value] += 1

        # Hora no Rio
        hora_rio = den.ocorrido_em.replace(tzinfo=__import__("datetime").timezone.utc)\
            .astimezone(FUSO_RIO).hour
        por_hora[hora_rio]["total"] += 1

        if verif:
            com_verificacao += 1
            if verif.resultado_gps == ResultadoGPS.confirmada:
                por_tipo[den.tipo.value]["confirmadas_gps"] += 1
                por_hora[hora_rio]["confirmadas_gps"] += 1
            if verif.recomendacao == Recomendacao.procedente:
                por_tipo[den.tipo.value]["recomendadas_procedentes"] += 1

        if den.status == StatusDenuncia.procedente:
            por_tipo[den.tipo.value]["procedentes"] += 1

        # Por linha
        if den.servico not in por_linha:
            por_linha[den.servico] = {"total": 0, "confirmadas_gps": 0, "procedentes": 0}
        por_linha[den.servico]["total"] += 1
        if verif and verif.resultado_gps == ResultadoGPS.confirmada:
            por_linha[den.servico]["confirmadas_gps"] += 1
        if den.status == StatusDenuncia.procedente:
            por_linha[den.servico]["procedentes"] += 1

    linhas_sorted = sorted(por_linha.items(), key=lambda x: -x[1]["total"])

    return {
        "total": total,
        "com_verificacao": com_verificacao,
        "por_origem": por_origem,
        "por_tipo": por_tipo,
        "por_hora": [{"hora": h, **v} for h, v in sorted(por_hora.items())],
        "por_linha": [{"servico": k, **v} for k, v in linhas_sorted[:20]],
    }


# ======================================================================
# 3. Relatório de Decisões Humanas e Auditoria SMTR
# ======================================================================

@router.get("/auditoria")
def relatorio_auditoria(
    desde: Optional[datetime] = None,
    ate: Optional[datetime] = None,
    servico: Optional[str] = None,
    tipo: Optional[list[TipoDenuncia]] = Query(default=None),
    situacao: Optional[list[StatusDenuncia]] = Query(default=None),
    demonstracao: bool = False,
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, le=200),
    session: Session = Depends(get_session),
):
    """
    Histórico das decisões humanas tomadas pelos servidores autenticados.
    Com protocolo, modelo detector, modelo de triagem, servidor responsável e data/hora.
    """
    # Subquery: última verificação por denúncia
    sub_verif = (
        select(Verificacao.denuncia_id,
               func.max(Verificacao.id).label("ultimo_id"))
        .group_by(Verificacao.denuncia_id)
        .subquery()
    )

    q = (
        select(Denuncia, Verificacao, Decisao)
        .join(Decisao, Denuncia.id == Decisao.denuncia_id)
        .outerjoin(sub_verif, Denuncia.id == sub_verif.c.denuncia_id)
        .outerjoin(Verificacao, Verificacao.id == sub_verif.c.ultimo_id)
        .where(Denuncia.demonstracao == demonstracao)
        .order_by(Decisao.decidido_em.desc())
    )
    if desde:
        q = q.where(Decisao.decidido_em >= para_utc(desde))
    if ate:
        q = q.where(Decisao.decidido_em <= para_utc(ate))
    if servico:
        q = q.where(Denuncia.servico == servico)
    if tipo:
        q = q.where(Denuncia.tipo.in_(tipo))
    if situacao:
        q = q.where(Denuncia.status.in_(situacao))

    todos = session.exec(q).all()
    total = len(todos)
    inicio = (pagina - 1) * por_pagina
    pagina_itens = todos[inicio: inicio + por_pagina]

    itens = []
    for den, verif, dec in pagina_itens:
        itens.append({
            "protocolo": den.protocolo,
            "tipo": den.tipo.value,
            "servico": den.servico,
            "id_veiculo": den.id_veiculo,
            "origem": den.origem.value,
            "ocorrido_em": iso_z(den.ocorrido_em),
            "status_atual": den.status.value,
            "modelo_detector": verif.modelo_detector if verif else "regras-gps-v1",
            "resultado_gps": verif.resultado_gps.value if verif else None,
            "confianca_detector": verif.confianca_detector if verif else None,
            "modelo_triagem": verif.modelo_triagem if verif else None,
            "recomendacao": verif.recomendacao.value if verif and verif.recomendacao else None,
            "decisao_humana": dec.decisao_humana.value,
            "resultado_final": dec.resultado_final.value,
            "operador": dec.operador,
            "observacao": dec.observacao,
            "decidido_em": iso_z(dec.decidido_em),
        })

    # Estatísticas agregadas
    total_aceitou = sum(1 for _, _, d in todos if d.decisao_humana == DecisaoHumana.aceitou)
    total_rejeitou = sum(1 for _, _, d in todos if d.decisao_humana == DecisaoHumana.rejeitou)
    total_ajustou = sum(1 for _, _, d in todos if d.decisao_humana == DecisaoHumana.ajustou)
    concordancia = round(total_aceitou / total, 4) if total else None

    return {
        "total": total,
        "pagina": pagina,
        "por_pagina": por_pagina,
        "estatisticas": {
            "aceitou": total_aceitou,
            "rejeitou": total_rejeitou,
            "ajustou": total_ajustou,
            "concordancia_ia_operador": concordancia,
        },
        "itens": itens,
    }
