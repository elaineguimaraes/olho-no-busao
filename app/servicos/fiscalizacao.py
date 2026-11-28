"""Fiscalização em campo: denúncia procedente enviada pelo servidor vira uma ação para a SMTR abordar a empresa.

A ação nasce em `denuncias.decidir` (uma por denúncia). Se a decisão mudar depois, a ação fica no banco
(auditoria), mas só aparece na lista e no detalhe enquanto a denúncia estiver procedente.
"""
from typing import Optional

from sqlmodel import Session, select

from app.models import AcaoFiscalizacao, Denuncia, StatusDenuncia, StatusFiscalizacao
from app.schemas import AcaoFiscalizacaoSaida, FiscalizacaoEntrada
from app.servicos.denuncias import normalizar_protocolo, ultima_verificacao
from app.servicos.tempo import agora_utc_naive

LIMITE_LISTA = 500


def _saida(acao: AcaoFiscalizacao, den: Denuncia, resultado_gps) -> AcaoFiscalizacaoSaida:
    return AcaoFiscalizacaoSaida(
        protocolo=den.protocolo, status=acao.status, responsavel=acao.responsavel, observacao=acao.observacao,
        criada_em=acao.criada_em, atualizada_em=acao.atualizada_em, servico=den.servico,
        id_veiculo=den.id_veiculo, tipo=den.tipo, ocorrido_em=den.ocorrido_em, stop_name=den.stop_name,
        resultado_gps=resultado_gps, demonstracao=den.demonstracao, origem=den.origem,
    )


def _consulta(ult):
    return (select(AcaoFiscalizacao, Denuncia, ult.c.resultado_gps)
            .join(Denuncia, Denuncia.id == AcaoFiscalizacao.denuncia_id)
            .outerjoin(ult, ult.c.denuncia_id == Denuncia.id)
            .where(Denuncia.status == StatusDenuncia.procedente))


def listar(session: Session, status: list[StatusFiscalizacao], servico: Optional[str] = None,
           demonstracao: Optional[bool] = None) -> list[AcaoFiscalizacaoSaida]:
    ult = ultima_verificacao()
    q = _consulta(ult)
    if status:
        q = q.where(AcaoFiscalizacao.status.in_(status))
    if servico and servico.strip():
        q = q.where(Denuncia.servico == servico.strip())
    if demonstracao is not None:
        q = q.where(Denuncia.demonstracao == demonstracao)
    q = q.order_by(Denuncia.servico.asc(), AcaoFiscalizacao.criada_em.desc(), AcaoFiscalizacao.id.desc())
    return [_saida(*linha) for linha in session.exec(q.limit(LIMITE_LISTA)).all()]


def atualizar(session: Session, protocolo: str, entrada: FiscalizacaoEntrada,
              responsavel: Optional[str]) -> Optional[AcaoFiscalizacaoSaida]:
    """Atualiza status e observação. `responsavel` None (token estático) mantém o atual. None = sem ação."""
    ult = ultima_verificacao()
    linha = session.exec(_consulta(ult).where(Denuncia.protocolo == normalizar_protocolo(protocolo))).first()
    if linha is None:
        return None
    acao, den, resultado_gps = linha
    acao.status = entrada.status
    acao.observacao = entrada.observacao
    acao.atualizada_em = agora_utc_naive()
    if responsavel:
        acao.responsavel = responsavel
    session.add(acao)
    session.commit()
    session.refresh(acao)
    session.refresh(den)
    return _saida(acao, den, resultado_gps)
