"""Endpoints REST do portal da Prefeitura. Contrato em docs/API.md.

Rotas finas: validam a entrada e chamam app/servicos/. Todas exigem o token do portal, menos as públicas
do cidadão: POST /denuncias e GET /protocolo/{p} (só a situação).
"""
import secrets
from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlmodel import Session

from app.config import Settings, get_settings
from app.db import get_session
from app.models import Origem, ResultadoGPS, StatusDenuncia, StatusFiscalizacao, TipoDenuncia
from app.schemas import (
    AcaoFiscalizacaoSaida, DecisaoEntrada, FiscalizacaoEntrada, DenunciaCriada, DenunciaDetalhe, DenunciaEntrada, PaginaDenuncias, PainelResumo, PontoMapa,
    ProtocoloPublico, RankingLinha, RankingVeiculo,
)
from app.servicos import denuncias as srv
from app.servicos import supabase_auth
from app.servicos import exportar, fiscalizacao, painel
from app.servicos.denuncias import POR_PAGINA_MAX, Filtros
from app.servicos.tempo import para_utc

router = APIRouter(prefix="/api", tags=["portal"])

Ordem = Literal["criada_em", "-criada_em", "ocorrido_em", "-ocorrido_em"]


def exigir_token(authorization: Optional[str] = Header(default=None),
                 settings: Settings = Depends(get_settings)) -> Optional[str]:
    """Aceita o access_token do Supabase Auth (servidor logado no portal) ou o PORTAL_ADMIN_TOKEN estático
    (scripts e testes). Devolve o nome do servidor quando vier do Supabase, ou None no token estático.
    """
    esquema, _, token = (authorization or "").partition(" ")
    token = token.strip()
    if esquema.lower() == "bearer" and token:
        esperado = settings.portal_admin_token
        if esperado and secrets.compare_digest(token.encode(), esperado.encode()):
            return None
        operador = supabase_auth.operador_do_token(token, settings.supabase_url, settings.supabase_anon_key)
        if operador:
            return operador
    raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token do portal ausente ou inválido",
                        headers={"WWW-Authenticate": "Bearer"})


def filtros(
    servico: Optional[str] = None,
    id_veiculo: Optional[str] = None,
    tipo: list[TipoDenuncia] = Query(default=[]),
    status: list[StatusDenuncia] = Query(default=[]),
    resultado_gps: list[ResultadoGPS] = Query(default=[]),
    desde: Optional[datetime] = None,
    ate: Optional[datetime] = None,
    demonstracao: Optional[bool] = None,
    origem: Optional[Origem] = None,
    q: Optional[str] = Query(default=None, max_length=200),
) -> Filtros:
    return Filtros(servico=servico, id_veiculo=id_veiculo, tipo=tipo, status=status, resultado_gps=resultado_gps,
                   desde=desde, ate=ate, demonstracao=demonstracao, origem=origem, q=q)


def _validar_periodo(desde: Optional[datetime], ate: Optional[datetime]) -> None:
    if desde and ate and para_utc(desde) > para_utc(ate):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "`desde` é posterior a `ate`")


# ---------- denúncias ----------

@router.get("/denuncias", response_model=PaginaDenuncias, dependencies=[Depends(exigir_token)])
def listar_denuncias(
    f: Filtros = Depends(filtros),
    ordem: Ordem = "-criada_em",
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=50, ge=1, description=f"acima de {POR_PAGINA_MAX} é reduzido a {POR_PAGINA_MAX}"),
    session: Session = Depends(get_session),
):
    _validar_periodo(f.desde, f.ate)
    return srv.listar(session, f, ordem, pagina, por_pagina)


@router.post("/denuncias", response_model=DenunciaCriada, status_code=status.HTTP_201_CREATED)
def criar_denuncia(dados: DenunciaEntrada, session: Session = Depends(get_session)):
    den = srv.criar_denuncia(session, dados)
    return DenunciaCriada(protocolo=den.protocolo, status=den.status)


@router.get("/denuncias/{protocolo}", response_model=DenunciaDetalhe, dependencies=[Depends(exigir_token)])
def detalhe_denuncia(protocolo: str, session: Session = Depends(get_session)):
    det = srv.detalhe(session, protocolo)
    if det is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Denúncia não encontrada")
    return det


@router.post("/denuncias/{protocolo}/decisao", response_model=DenunciaDetalhe)
def decidir_denuncia(protocolo: str, entrada: DecisaoEntrada, session: Session = Depends(get_session),
                     operador_logado: Optional[str] = Depends(exigir_token)):
    # Servidor logado pelo Supabase: o operador registrado é ele (auditável), não o nome digitado no corpo.
    if operador_logado:
        entrada = entrada.model_copy(update={"operador": operador_logado})
    det = srv.decidir(session, protocolo, entrada)
    if det is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Denúncia não encontrada")
    return det


@router.get("/protocolo/{protocolo}", response_model=ProtocoloPublico)
def andamento_protocolo(protocolo: str, session: Session = Depends(get_session)):
    den = srv.buscar(session, protocolo)
    # Público (sem token): só a situação da denúncia de cidadão. Alerta do GPS e demonstração ficam de fora.
    if den is None or den.origem == Origem.gps or den.demonstracao:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Protocolo não encontrado")
    return den


# ---------- fiscalização em campo ----------

@router.get("/fiscalizacao", response_model=list[AcaoFiscalizacaoSaida], dependencies=[Depends(exigir_token)])
def listar_fiscalizacao(status: list[StatusFiscalizacao] = Query(default=[]), servico: Optional[str] = None,
                        demonstracao: Optional[bool] = None, session: Session = Depends(get_session)):
    return fiscalizacao.listar(session, status, servico, demonstracao)


@router.post("/fiscalizacao/{protocolo}", response_model=AcaoFiscalizacaoSaida)
def atualizar_fiscalizacao(protocolo: str, entrada: FiscalizacaoEntrada, session: Session = Depends(get_session),
                           operador_logado: Optional[str] = Depends(exigir_token)):
    # Servidor logado pelo Supabase vira o responsável; com o token estático, mantém o atual.
    acao = fiscalizacao.atualizar(session, protocolo, entrada, operador_logado)
    if acao is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ação de fiscalização não encontrada")
    return acao


# ---------- painel ----------

@router.get("/painel/resumo", response_model=PainelResumo, dependencies=[Depends(exigir_token)])
def painel_resumo(desde: Optional[datetime] = None, ate: Optional[datetime] = None,
                  demonstracao: Optional[bool] = None, session: Session = Depends(get_session)):
    _validar_periodo(desde, ate)
    return painel.resumo(session, desde, ate, demonstracao)


@router.get("/painel/ranking/linhas", response_model=list[RankingLinha], dependencies=[Depends(exigir_token)])
def painel_ranking_linhas(limite: int = Query(default=10, ge=1, le=100), desde: Optional[datetime] = None,
                          ate: Optional[datetime] = None, demonstracao: Optional[bool] = None,
                          session: Session = Depends(get_session)):
    _validar_periodo(desde, ate)
    return painel.ranking_linhas(session, limite, desde, ate, demonstracao)


@router.get("/painel/ranking/veiculos", response_model=list[RankingVeiculo], dependencies=[Depends(exigir_token)])
def painel_ranking_veiculos(limite: int = Query(default=10, ge=1, le=100), desde: Optional[datetime] = None,
                            ate: Optional[datetime] = None, demonstracao: Optional[bool] = None,
                            session: Session = Depends(get_session)):
    _validar_periodo(desde, ate)
    return painel.ranking_veiculos(session, limite, desde, ate, demonstracao)


@router.get("/painel/mapa", response_model=list[PontoMapa], dependencies=[Depends(exigir_token)])
def painel_mapa(f: Filtros = Depends(filtros), session: Session = Depends(get_session)):
    _validar_periodo(f.desde, f.ate)
    return srv.mapa(session, f)


# ---------- exportação ----------

def _arquivo_csv(conteudo: str, nome: str) -> Response:
    return Response(conteudo, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{nome}"'})


@router.get("/exportar/eventos.csv", response_class=Response, dependencies=[Depends(exigir_token)])
def exportar_eventos(demonstracao: bool = False, session: Session = Depends(get_session)):
    return _arquivo_csv(exportar.eventos_csv(session, demonstracao), "eventos.csv")


@router.get("/exportar/decisoes.csv", response_class=Response, dependencies=[Depends(exigir_token)])
def exportar_decisoes(demonstracao: bool = False, session: Session = Depends(get_session)):
    return _arquivo_csv(exportar.decisoes_csv(session, demonstracao), "decisoes.csv")
