"""Modelo de dados. Contrato público em docs/API.md: mudou aqui, atualize lá.

ANONIMATO: nenhuma tabela guarda telefone, wa_id, nome ou qualquer dado que identifique o cidadão,
nem em hash. O acompanhamento é feito pelo protocolo. O estado da conversa do WhatsApp vive só em
memória, com expiração, e nunca é ligado a uma denúncia.
"""
import secrets
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from sqlmodel import Field, SQLModel


class PerfilUsuario(str, Enum):
    admin = "admin"
    servidor = "servidor"


def agora_utc() -> datetime:
    return datetime.now(timezone.utc)


def novo_protocolo() -> str:
    alfabeto = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sem 0/O e 1/I/L para ditar sem erro
    return "FO-" + "".join(secrets.choice(alfabeto) for _ in range(6))


class TipoDenuncia(str, Enum):
    passou_direto = "passou_direto"  # não parou no ponto
    demora = "demora"  # espera longa, intervalo irregular
    nao_passou = "nao_passou"  # linha não apareceu
    desvio = "desvio"  # fora do itinerário
    velocidade = "velocidade"  # direção perigosa, excesso de velocidade
    lotacao = "lotacao"
    conservacao = "conservacao"  # ônibus em mau estado, ar-condicionado
    conduta = "conduta"  # comportamento de motorista ou cobrador
    outro = "outro"
    # só alertas do detector proativo (origem=gps; mesmos valores de eventos.csv). O cidadão não escolhe.
    comboio = "comboio"  # dois ônibus da mesma linha e sentido juntos em vários pontos
    buraco = "buraco"  # intervalo entre passagens muito acima do programado


TIPOS_SO_GPS = frozenset({TipoDenuncia.comboio, TipoDenuncia.buraco})


class Origem(str, Enum):
    cidadao = "cidadao"  # denúncia anônima (WhatsApp ou chat web)
    gps = "gps"  # alerta do detector proativo (eventos.csv), protocolo = id_evento ("ev-0001")


class Canal(str, Enum):
    whatsapp = "whatsapp"
    web = "web"
    gps = "gps"  # alerta do detector proativo (origem=gps); nunca usado pelo cidadão


class StatusDenuncia(str, Enum):
    recebida = "recebida"
    verificando = "verificando"
    aguardando_decisao = "aguardando_decisao"
    procedente = "procedente"
    improcedente = "improcedente"
    arquivada = "arquivada"


class ResultadoGPS(str, Enum):
    confirmada = "confirmada"  # o GPS sustenta o relato
    sem_evidencia = "sem_evidencia"  # o GPS contradiz o relato
    inconclusiva = "inconclusiva"  # dados insuficientes
    nao_verificavel = "nao_verificavel"  # tipo que o GPS não mede (lotação, conduta...)


class Recomendacao(str, Enum):
    procedente = "procedente"
    improcedente = "improcedente"
    inconclusiva = "inconclusiva"


class DecisaoHumana(str, Enum):
    aceitou = "aceitou"
    rejeitou = "rejeitou"
    ajustou = "ajustou"


class Denuncia(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    protocolo: str = Field(default_factory=novo_protocolo, unique=True, index=True)
    criada_em: datetime = Field(default_factory=agora_utc, index=True)
    canal: Canal = Canal.whatsapp
    tipo: TipoDenuncia = Field(index=True)
    descricao: str = ""  # relato do cidadão, sem dados pessoais (o agente remove se aparecer)
    servico: str = Field(index=True)  # linha, sempre texto ("006", "SP759")
    id_veiculo: Optional[str] = Field(default=None, index=True)  # número de ordem, ex.: "B31003"
    ocorrido_em: datetime = Field(index=True)  # quando aconteceu, em UTC
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    stop_id: Optional[str] = None
    stop_name: Optional[str] = None
    status: StatusDenuncia = Field(default=StatusDenuncia.recebida, index=True)
    demonstracao: bool = False  # True em dados de exemplo; o portal mostra o selo "demonstração"
    origem: Origem = Field(default=Origem.cidadao, index=True)


class Verificacao(SQLModel, table=True):
    """Resultado do detector por regras (GPS) e do agente verificador (modelo de linguagem)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    denuncia_id: int = Field(foreign_key="denuncia.id", index=True)
    criada_em: datetime = Field(default_factory=agora_utc)
    # detector por regras
    resultado_gps: ResultadoGPS
    evidencia: str  # texto legível: registros de GPS, intervalos, distâncias usados
    modelo_detector: str = "regras-gps-v1"
    confianca_detector: float = 0.0  # 0 a 1
    # agente verificador
    modelo_triagem: Optional[str] = None
    confianca_triagem: Optional[float] = None
    recomendacao: Optional[Recomendacao] = None
    justificativa: Optional[str] = None


class Decisao(SQLModel, table=True):
    """Decisão do servidor da Prefeitura no portal. É o registro auditável do humano no ciclo."""
    id: Optional[int] = Field(default=None, primary_key=True)
    denuncia_id: int = Field(foreign_key="denuncia.id", index=True)
    decisao_humana: DecisaoHumana
    resultado_final: StatusDenuncia  # procedente | improcedente | arquivada
    operador: str  # nome do servidor (da equipe, na demo), nunca do cidadão
    observacao: str = ""
    decidido_em: datetime = Field(default_factory=agora_utc)


class PerfilUsuario(str, Enum):
    admin = "admin"
    servidor = "servidor"


class Usuario(SQLModel, table=True):
    """Servidor da Prefeitura com acesso ao portal. NUNCA armazena dados de cidadãos."""
    id: Optional[int] = Field(default=None, primary_key=True)
    nome: str = Field(index=True)
    email: str = Field(unique=True, index=True)  # e-mail institucional ou matrícula@prefeitura
    senha_hash: str  # bcrypt/argon2 — gerado no serviço, nunca armazenado em texto puro
    perfil: PerfilUsuario = Field(default=PerfilUsuario.servidor, index=True)
    ativo: bool = Field(default=True, index=True)
    criado_em: datetime = Field(default_factory=agora_utc)
