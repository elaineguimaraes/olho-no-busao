"""Denúncias: criação (usada pela API e pelo agente do WhatsApp), lista com filtros, detalhe, decisão e mapa."""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from sqlalchemy import func, or_
from sqlmodel import Session, select

from app.models import (
    AcaoFiscalizacao, Decisao, Denuncia, Origem, ResultadoGPS, StatusDenuncia, StatusFiscalizacao, TipoDenuncia, Verificacao, novo_protocolo,
)
from app.schemas import (
    DecisaoEntrada, DenunciaDetalhe, DenunciaEntrada, DenunciaResumo, PaginaDenuncias, PontoMapa,
)
from app.servicos.tempo import agora_utc_naive, para_utc_naive
from app.whatsapp.privacidade import remover_contatos

POR_PAGINA_MAX = 200
LIMITE_MAPA = 2000
ORDENS = {
    "criada_em": (Denuncia.criada_em.asc(), Denuncia.id.asc()),
    "-criada_em": (Denuncia.criada_em.desc(), Denuncia.id.desc()),
    "ocorrido_em": (Denuncia.ocorrido_em.asc(), Denuncia.id.asc()),
    "-ocorrido_em": (Denuncia.ocorrido_em.desc(), Denuncia.id.desc()),
}


@dataclass
class Filtros:
    """Filtros de /api/denuncias e /api/painel/mapa. Listas vazias = sem filtro."""
    servico: Optional[str] = None
    id_veiculo: Optional[str] = None
    tipo: list[TipoDenuncia] = field(default_factory=list)
    status: list[StatusDenuncia] = field(default_factory=list)
    resultado_gps: list[ResultadoGPS] = field(default_factory=list)
    desde: Optional[datetime] = None
    ate: Optional[datetime] = None
    demonstracao: Optional[bool] = None
    origem: Optional[Origem] = None
    q: Optional[str] = None


def ultima_verificacao():
    """Subconsulta com a verificação mais recente de cada denúncia (denuncia_id, resultado_gps, recomendacao)."""
    ordem = func.row_number().over(
        partition_by=Verificacao.denuncia_id, order_by=(Verificacao.criada_em.desc(), Verificacao.id.desc())
    ).label("rn")
    todas = select(Verificacao.denuncia_id, Verificacao.resultado_gps, Verificacao.recomendacao, ordem).subquery()
    return select(todas.c.denuncia_id, todas.c.resultado_gps, todas.c.recomendacao).where(todas.c.rn == 1).subquery()


def ultima_decisao():
    """Subconsulta com a decisão vigente (a última) de cada denúncia (denuncia_id, decisao_humana)."""
    ordem = func.row_number().over(
        partition_by=Decisao.denuncia_id, order_by=(Decisao.decidido_em.desc(), Decisao.id.desc())
    ).label("rn")
    todas = select(Decisao.denuncia_id, Decisao.decisao_humana, ordem).subquery()
    return select(todas.c.denuncia_id, todas.c.decisao_humana).where(todas.c.rn == 1).subquery()


def condicoes_periodo(desde: Optional[datetime], ate: Optional[datetime], demonstracao: Optional[bool]) -> list:
    cond = []
    if desde is not None:
        cond.append(Denuncia.ocorrido_em >= para_utc_naive(desde))
    if ate is not None:
        cond.append(Denuncia.ocorrido_em <= para_utc_naive(ate))
    if demonstracao is not None:
        cond.append(Denuncia.demonstracao == demonstracao)
    return cond


def _condicoes(f: Filtros, ult) -> list:
    cond = condicoes_periodo(f.desde, f.ate, f.demonstracao)
    if f.servico:
        cond.append(Denuncia.servico == f.servico.strip())
    if f.id_veiculo:
        cond.append(Denuncia.id_veiculo == f.id_veiculo.strip().upper())
    if f.tipo:
        cond.append(Denuncia.tipo.in_(f.tipo))
    if f.status:
        cond.append(Denuncia.status.in_(f.status))
    if f.resultado_gps:
        cond.append(ult.c.resultado_gps.in_(f.resultado_gps))
    if f.origem is not None:
        cond.append(Denuncia.origem == f.origem)
    termo = (f.q or "").strip().lower()
    if termo:
        cond.append(or_(
            func.lower(Denuncia.descricao).contains(termo, autoescape=True),
            func.lower(func.coalesce(Denuncia.stop_name, "")).contains(termo, autoescape=True),
        ))
    return cond


def _resumo(den: Denuncia, resultado_gps, recomendacao) -> DenunciaResumo:
    return DenunciaResumo.model_validate({**den.model_dump(), "resultado_gps": resultado_gps,
                                          "recomendacao": recomendacao})


def listar(session: Session, f: Filtros, ordem: str = "-criada_em", pagina: int = 1,
           por_pagina: int = 50) -> PaginaDenuncias:
    por_pagina = max(1, min(por_pagina, POR_PAGINA_MAX))
    pagina = max(1, pagina)
    ult = ultima_verificacao()
    cond = _condicoes(f, ult)
    total = session.exec(
        select(func.count(Denuncia.id)).select_from(Denuncia)
        .outerjoin(ult, ult.c.denuncia_id == Denuncia.id).where(*cond)
    ).one()
    linhas = session.exec(
        select(Denuncia, ult.c.resultado_gps, ult.c.recomendacao)
        .outerjoin(ult, ult.c.denuncia_id == Denuncia.id).where(*cond)
        .order_by(*ORDENS.get(ordem, ORDENS["-criada_em"]))
        .offset((pagina - 1) * por_pagina).limit(por_pagina)
    ).all()
    return PaginaDenuncias(itens=[_resumo(*l) for l in linhas], total=total, pagina=pagina, por_pagina=por_pagina)


def normalizar_protocolo(protocolo: str) -> str:
    """FO-XXXXXX (cidadão) em maiúsculas; ev-NNNN (alerta do GPS, = id_evento de eventos.csv) em minúsculas."""
    p = protocolo.strip()
    return p.lower() if p.lower().startswith("ev-") else p.upper()


def buscar(session: Session, protocolo: str) -> Optional[Denuncia]:
    return session.exec(select(Denuncia).where(Denuncia.protocolo == normalizar_protocolo(protocolo))).first()


def detalhe(session: Session, protocolo: str) -> Optional[DenunciaDetalhe]:
    den = buscar(session, protocolo)
    return None if den is None else _detalhe(session, den)


def _detalhe(session: Session, den: Denuncia) -> DenunciaDetalhe:
    verificacoes = session.exec(
        select(Verificacao).where(Verificacao.denuncia_id == den.id)
        .order_by(Verificacao.criada_em, Verificacao.id)
    ).all()
    decisoes = session.exec(
        select(Decisao).where(Decisao.denuncia_id == den.id).order_by(Decisao.decidido_em, Decisao.id)
    ).all()
    ultima = verificacoes[-1] if verificacoes else None
    acao = None
    if den.status == StatusDenuncia.procedente:  # ação de denúncia que deixou de ser procedente não aparece
        acao = session.exec(select(AcaoFiscalizacao).where(AcaoFiscalizacao.denuncia_id == den.id)).first()
    return DenunciaDetalhe.model_validate({
        **den.model_dump(),
        "resultado_gps": ultima.resultado_gps if ultima else None,
        "recomendacao": ultima.recomendacao if ultima else None,
        "verificacoes": [v.model_dump() for v in verificacoes],
        "decisoes": [d.model_dump() for d in decisoes],
        "fiscalizacao": acao.model_dump() if acao else None,
    })


def decidir(session: Session, protocolo: str, entrada: DecisaoEntrada) -> Optional[DenunciaDetalhe]:
    """Grava uma nova Decisao (sem apagar as anteriores: trilha de auditoria) e atualiza o status.

    Procedente com `enviar_fiscalizacao` abre a ação de fiscalização em campo (pendente), uma só por denúncia.
    Procedente sem ela só confirma (nem tudo pede equipe na rua) e retira a ação que ainda estiver pendente.
    Outra decisão não apaga a ação: ela só deixa de aparecer enquanto a denúncia não for procedente.
    """
    den = buscar(session, protocolo)
    if den is None:
        return None
    resultado = StatusDenuncia(entrada.resultado_final)
    agora = agora_utc_naive()
    session.add(Decisao(denuncia_id=den.id, decisao_humana=entrada.decisao_humana, resultado_final=resultado,
                        operador=entrada.operador, observacao=entrada.observacao, decidido_em=agora))
    if resultado == StatusDenuncia.procedente:
        acao = session.exec(select(AcaoFiscalizacao).where(AcaoFiscalizacao.denuncia_id == den.id)).first()
        if entrada.enviar_fiscalizacao and acao is None:
            session.add(AcaoFiscalizacao(denuncia_id=den.id, criada_em=agora, atualizada_em=agora,
                                         responsavel=entrada.operador))
        elif not entrada.enviar_fiscalizacao and acao is not None and acao.status == StatusFiscalizacao.pendente:
            session.delete(acao)  # ninguém foi a campo ainda: a ação sai da fila
    den.status = resultado
    session.add(den)
    session.commit()
    session.refresh(den)
    return _detalhe(session, den)


def criar_denuncia(session: Session, dados: DenunciaEntrada | dict) -> Denuncia:
    """Cria a denúncia com status `recebida` e devolve o objeto já gravado (com protocolo).

    Função reutilizada pelo agente do WhatsApp. `dados` nunca traz telefone nem dado do cidadão.
    """
    if not isinstance(dados, DenunciaEntrada):
        dados = DenunciaEntrada.model_validate(dados)
    agora = agora_utc_naive()
    protocolo = novo_protocolo()
    for _ in range(5):  # colisão é improvável (31^6), mas não custa conferir
        if buscar(session, protocolo) is None:
            break
        protocolo = novo_protocolo()
    den = Denuncia(
        protocolo=protocolo,
        criada_em=agora,
        canal=dados.canal,
        tipo=dados.tipo,
        descricao=remover_contatos(dados.descricao),  # anonimato: nada de telefone/e-mail no relato
        servico=dados.servico,
        id_veiculo=dados.id_veiculo,
        ocorrido_em=para_utc_naive(dados.ocorrido_em) if dados.ocorrido_em else agora,
        # 3 casas (~110 m): basta para o mapa e não guarda a posição exata de quem denunciou
        latitude=None if dados.latitude is None else round(dados.latitude, 3),
        longitude=None if dados.longitude is None else round(dados.longitude, 3),
        stop_id=dados.stop_id,
        stop_name=dados.stop_name,
        status=StatusDenuncia.recebida,
        demonstracao=False,
    )
    session.add(den)
    session.commit()
    session.refresh(den)
    return den


def mapa(session: Session, f: Filtros) -> list[PontoMapa]:
    ult = ultima_verificacao()
    cond = _condicoes(f, ult) + [Denuncia.latitude.is_not(None), Denuncia.longitude.is_not(None)]
    linhas = session.exec(
        select(Denuncia.protocolo, Denuncia.latitude, Denuncia.longitude, Denuncia.tipo, Denuncia.status)
        .outerjoin(ult, ult.c.denuncia_id == Denuncia.id).where(*cond)
        .order_by(Denuncia.criada_em.desc(), Denuncia.id.desc()).limit(LIMITE_MAPA)
    ).all()
    return [PontoMapa(protocolo=p, latitude=la, longitude=lo, tipo=t, status=s) for p, la, lo, t, s in linhas]
