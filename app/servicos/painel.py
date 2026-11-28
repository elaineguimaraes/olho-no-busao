"""Painel: resumo (contagens, por hora no horário do Rio, concordância IA x servidor) e rankings.

O resumo conta tudo o que está na fila do servidor (denúncias de cidadãos e alertas do GPS), com a divisão em
`por_origem`, para bater com a lista e com decisoes.csv. Os rankings de "mais denunciadas" contam só cidadãos.
"""
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import case, func
from sqlmodel import Session, select

from app.models import DecisaoHumana, Denuncia, Origem, ResultadoGPS, StatusDenuncia, TipoDenuncia
from app.schemas import HoraTotal, PainelResumo, RankingLinha, RankingVeiculo
from app.servicos.denuncias import condicoes_periodo, ultima_verificacao
from app.servicos.exportar import decisoes_avaliadas
from app.servicos.tempo import agora_utc_naive, hora_rio, para_utc_naive


def _cond(desde: Optional[datetime], ate: Optional[datetime], demonstracao: Optional[bool]) -> list:
    return condicoes_periodo(desde, ate, demonstracao) + [Denuncia.origem == Origem.cidadao]


def _valor(v) -> str:
    return v.value if hasattr(v, "value") else str(v)


def resumo(session: Session, desde: Optional[datetime] = None, ate: Optional[datetime] = None,
           demonstracao: Optional[bool] = None) -> PainelResumo:
    cond = condicoes_periodo(desde, ate, demonstracao)
    total = session.exec(select(func.count(Denuncia.id)).where(*cond)).one()
    ultimas_24h = session.exec(
        select(func.count(Denuncia.id)).where(*cond, Denuncia.criada_em >= agora_utc_naive() - timedelta(hours=24))
    ).one()

    por_status = {s.value: 0 for s in StatusDenuncia}
    for s, n in session.exec(select(Denuncia.status, func.count(Denuncia.id)).where(*cond).group_by(Denuncia.status)):
        por_status[_valor(s)] = n

    por_origem = {o.value: 0 for o in Origem}
    for o, n in session.exec(select(Denuncia.origem, func.count(Denuncia.id)).where(*cond).group_by(Denuncia.origem)):
        por_origem[_valor(o)] = n

    por_tipo = {t.value: 0 for t in TipoDenuncia}
    for t, n in session.exec(select(Denuncia.tipo, func.count(Denuncia.id)).where(*cond).group_by(Denuncia.tipo)):
        por_tipo[_valor(t)] = n

    ult = ultima_verificacao()
    por_resultado_gps = {r.value: 0 for r in ResultadoGPS}
    for r, n in session.exec(
        select(ult.c.resultado_gps, func.count(Denuncia.id))
        .join(ult, ult.c.denuncia_id == Denuncia.id).where(*cond).group_by(ult.c.resultado_gps)
    ):
        por_resultado_gps[_valor(r)] = n

    horas = [0] * 24
    for ocorrido_em in session.exec(select(Denuncia.ocorrido_em).where(*cond)):
        horas[hora_rio(ocorrido_em)] += 1

    # Concordância com a mesma base de decisoes.csv (denúncias e alertas do GPS com triagem do agente), para o
    # número da tela bater com o que se calcula no arquivo. O período filtra ocorrido_em, como no resto do resumo.
    avaliadas = [dec for d, dec, _ in decisoes_avaliadas(session, demonstracao)
                 if (desde is None or d.ocorrido_em >= para_utc_naive(desde))
                 and (ate is None or d.ocorrido_em <= para_utc_naive(ate))]
    decididas = len(avaliadas)
    aceitas = sum(dec.decisao_humana == DecisaoHumana.aceitou for dec in avaliadas)

    return PainelResumo(
        total=total,
        ultimas_24h=ultimas_24h,
        por_status=por_status,
        por_origem=por_origem,
        por_tipo=por_tipo,
        por_resultado_gps=por_resultado_gps,
        por_hora=[HoraTotal(hora=h, total=n) for h, n in enumerate(horas)],
        concordancia_ia_operador=round(aceitas / decididas, 4) if decididas else None,
    )


def ranking_linhas(session: Session, limite: int = 10, desde: Optional[datetime] = None,
                   ate: Optional[datetime] = None, demonstracao: Optional[bool] = None) -> list[RankingLinha]:
    ult = ultima_verificacao()
    total = func.count(Denuncia.id).label("total")
    linhas = session.exec(
        select(
            Denuncia.servico, total,
            func.sum(case((Denuncia.status == StatusDenuncia.procedente, 1), else_=0)),
            func.sum(case((ult.c.resultado_gps == ResultadoGPS.confirmada, 1), else_=0)),
        )
        .outerjoin(ult, ult.c.denuncia_id == Denuncia.id)
        .where(*_cond(desde, ate, demonstracao))
        .group_by(Denuncia.servico).order_by(total.desc(), Denuncia.servico).limit(limite)
    ).all()
    return [RankingLinha(servico=s, total=t, procedentes=p or 0, confirmadas_gps=c or 0) for s, t, p, c in linhas]


def ranking_veiculos(session: Session, limite: int = 10, desde: Optional[datetime] = None,
                     ate: Optional[datetime] = None, demonstracao: Optional[bool] = None) -> list[RankingVeiculo]:
    total = func.count(Denuncia.id).label("total")
    linhas = session.exec(
        select(Denuncia.id_veiculo, Denuncia.servico, total,
               func.sum(case((Denuncia.status == StatusDenuncia.procedente, 1), else_=0)))
        .where(*_cond(desde, ate, demonstracao), Denuncia.id_veiculo.is_not(None), Denuncia.id_veiculo != "")
        .group_by(Denuncia.id_veiculo, Denuncia.servico)
        .order_by(total.desc(), Denuncia.id_veiculo).limit(limite)
    ).all()
    return [RankingVeiculo(id_veiculo=v, servico=s, total=t, procedentes=p or 0) for v, s, t, p in linhas]
