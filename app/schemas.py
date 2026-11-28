"""Modelos de entrada e saída da API. Espelham docs/API.md: mudou aqui, atualize lá.

ANONIMATO: nenhum modelo tem campo de telefone, nome ou qualquer dado do cidadão.
"""
from datetime import datetime, timedelta
from typing import Annotated, Literal, Optional

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, PlainSerializer, field_validator

from app.models import (
    TIPOS_SO_GPS, Canal, DecisaoHumana, Origem, Recomendacao, ResultadoGPS, StatusDenuncia, StatusFiscalizacao,
    TipoDenuncia,
)
from app.servicos.tempo import agora_utc_naive, iso_z, para_utc

# Datetime que aceita qualquer fuso (sem fuso = UTC) e sai sempre como "2026-11-28T14:05:00Z".
DataUTC = Annotated[datetime, AfterValidator(para_utc), PlainSerializer(iso_z, return_type=str)]

Texto = Annotated[str, Field(max_length=2000)]
Identificador = Annotated[str, Field(min_length=1, max_length=40)]


class _Saida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- entrada ----------

class DenunciaEntrada(BaseModel):
    """Nova denúncia (chat web, testes e, por dentro, o agente do WhatsApp)."""
    model_config = ConfigDict(str_strip_whitespace=True)

    canal: Canal = Canal.web
    tipo: TipoDenuncia
    descricao: Texto = ""
    servico: Identificador
    id_veiculo: Optional[Annotated[str, Field(max_length=40)]] = None
    ocorrido_em: Optional[DataUTC] = None  # omitido = agora
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    stop_id: Optional[Annotated[str, Field(max_length=40)]] = None
    stop_name: Optional[Annotated[str, Field(max_length=200)]] = None

    @field_validator("tipo")
    @classmethod
    def _tipo_do_cidadao(cls, v: TipoDenuncia) -> TipoDenuncia:
        if v in TIPOS_SO_GPS:
            raise ValueError(f"tipo '{v.value}' é exclusivo dos alertas do GPS")
        return v

    @field_validator("canal")
    @classmethod
    def _canal_do_cidadao(cls, v: Canal) -> Canal:
        if v == Canal.gps:
            raise ValueError("canal 'gps' é exclusivo dos alertas do GPS")
        return v

    @field_validator("id_veiculo", "stop_id", "stop_name")
    @classmethod
    def _vazio_vira_nulo(cls, v: Optional[str]) -> Optional[str]:
        return v or None

    @field_validator("id_veiculo")
    @classmethod
    def _veiculo_maiusculo(cls, v: Optional[str]) -> Optional[str]:
        return v.upper() if v else v

    @field_validator("ocorrido_em")
    @classmethod
    def _nao_no_futuro(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is not None and v.replace(tzinfo=None) > agora_utc_naive() + timedelta(minutes=10):
            raise ValueError("ocorrido_em está no futuro")
        return v


class DecisaoEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    decisao_humana: DecisaoHumana
    resultado_final: Literal["procedente", "improcedente", "arquivada"]
    operador: Annotated[str, Field(min_length=1, max_length=80)]
    observacao: Annotated[str, Field(max_length=1000)] = ""
    # Só vale com procedente: abre a ação de fiscalização em campo. Procedente sem ela fica só confirmada.
    enviar_fiscalizacao: bool = False


class FiscalizacaoEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    status: StatusFiscalizacao
    observacao: Annotated[str, Field(max_length=1000)] = ""


# ---------- saída ----------

class DenunciaCriada(BaseModel):
    protocolo: str
    status: StatusDenuncia


class DenunciaResumo(_Saida):
    protocolo: str
    criada_em: DataUTC
    ocorrido_em: DataUTC
    canal: Canal
    tipo: TipoDenuncia
    servico: str
    id_veiculo: Optional[str] = None
    stop_name: Optional[str] = None
    status: StatusDenuncia
    resultado_gps: Optional[ResultadoGPS] = None
    recomendacao: Optional[Recomendacao] = None
    demonstracao: bool
    origem: Origem = Origem.cidadao


class VerificacaoSaida(_Saida):
    criada_em: DataUTC
    resultado_gps: ResultadoGPS
    evidencia: str
    modelo_detector: str
    confianca_detector: float
    modelo_triagem: Optional[str] = None
    confianca_triagem: Optional[float] = None
    recomendacao: Optional[Recomendacao] = None
    justificativa: Optional[str] = None


class DecisaoSaida(_Saida):
    decisao_humana: DecisaoHumana
    resultado_final: StatusDenuncia
    operador: str
    observacao: str
    decidido_em: DataUTC


class FiscalizacaoResumo(_Saida):
    status: StatusFiscalizacao
    responsavel: str
    observacao: str
    criada_em: DataUTC
    atualizada_em: DataUTC


class DenunciaDetalhe(DenunciaResumo):
    descricao: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    stop_id: Optional[str] = None
    verificacoes: list[VerificacaoSaida]
    decisoes: list[DecisaoSaida]
    fiscalizacao: Optional[FiscalizacaoResumo] = None


class AcaoFiscalizacaoSaida(_Saida):
    """Item da lista de fiscalização em campo. Só dados da denúncia e do servidor, nada do cidadão."""
    protocolo: str
    status: StatusFiscalizacao
    responsavel: str
    observacao: str
    criada_em: DataUTC
    atualizada_em: DataUTC
    servico: str
    id_veiculo: Optional[str] = None
    tipo: TipoDenuncia
    ocorrido_em: DataUTC
    stop_name: Optional[str] = None
    resultado_gps: Optional[ResultadoGPS] = None
    demonstracao: bool
    origem: Origem = Origem.cidadao


class PaginaDenuncias(BaseModel):
    itens: list[DenunciaResumo]
    total: int
    pagina: int
    por_pagina: int


class ProtocoloPublico(_Saida):
    """Rota pública: só a situação. Nenhum outro dado da denúncia sai sem token."""
    protocolo: str
    status: StatusDenuncia


class HoraTotal(BaseModel):
    hora: int
    total: int


class PainelResumo(BaseModel):
    total: int
    ultimas_24h: int
    por_origem: dict[str, int]
    por_status: dict[str, int]
    por_tipo: dict[str, int]
    por_resultado_gps: dict[str, int]
    por_hora: list[HoraTotal]
    concordancia_ia_operador: Optional[float] = None


class RankingLinha(BaseModel):
    servico: str
    total: int
    procedentes: int
    confirmadas_gps: int


class RankingVeiculo(BaseModel):
    id_veiculo: str
    servico: str
    total: int
    procedentes: int


class PontoMapa(BaseModel):
    protocolo: str
    latitude: float
    longitude: float
    tipo: TipoDenuncia
    status: StatusDenuncia
