"""Endpoints REST do portal da Prefeitura. Contrato em docs/API.md.

Rotas finas: validam a entrada e chamam app/servicos/. Todas exigem o token do portal, menos as públicas
do cidadão: POST /denuncias e GET /protocolo/{p} (só a situação). O token aceito é:
  - PORTAL_ADMIN_TOKEN (token estático, para compatibilidade com testes e ferramentas)
  - JWT emitido por /api/auth/login (preferencial para servidores autenticados)
"""
import secrets
from datetime import datetime
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlmodel import Session

from app.config import Settings, get_settings
from app.db import get_session
from app.models import Origem, ResultadoGPS, StatusDenuncia, TipoDenuncia
from app.schemas import (
    DecisaoEntrada, DenunciaCriada, DenunciaDetalhe, DenunciaEntrada, PaginaDenuncias, PainelResumo, PontoMapa,
    ProtocoloPublico, RankingLinha, RankingVeiculo,
)
from app.servicos import denuncias as srv
from app.servicos import exportar, painel
from app.servicos.denuncias import POR_PAGINA_MAX, Filtros
from app.servicos.tempo import para_utc

router = APIRouter(prefix="/api", tags=["portal"])

Ordem = Literal["criada_em", "-criada_em", "ocorrido_em", "-ocorrido_em"]


def _operador_do_jwt(token: str, settings: Settings) -> Optional[str]:
    """Tenta extrair o nome do servidor do JWT. Retorna None se não for JWT válido."""
    try:
        from app.servicos.auth import validar_token_jwt
        payload = validar_token_jwt(token, settings.portal_admin_token)
        if payload:
            return payload.get("nome")
    except Exception:
        pass
    return None


def exigir_token(authorization: Optional[str] = Header(default=None),
                 settings: Settings = Depends(get_settings)) -> Optional[str]:
    """Valida o token (estático OU JWT). Retorna o nome do operador se vier de JWT, ou None."""
    esperado = settings.portal_admin_token
    esquema, _, token = (authorization or "").partition(" ")
    if not esperado or esquema.lower() != "bearer":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token do portal ausente ou inválido",
                            headers={"WWW-Authenticate": "Bearer"})
    token = token.strip()
    # Tenta JWT primeiro
    nome_jwt = _operador_do_jwt(token, settings)
    if nome_jwt:
        return nome_jwt  # autenticado por JWT — nome vem do token
    # Fallback: token estático
    if secrets.compare_digest(token, esperado):
        return None  # autenticado pelo token estático — operador vem do corpo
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
                     operador_jwt: Optional[str] = Depends(exigir_token)):
    # Se autenticado por JWT, usa o nome do usuário do token; caso contrário, usa o nome do corpo
    if operador_jwt:
        from pydantic import BaseModel
        # Sobrescreve o operador no corpo com o nome do usuário autenticado
        entrada = type(entrada)(**{**entrada.model_dump(), "operador": operador_jwt})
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
