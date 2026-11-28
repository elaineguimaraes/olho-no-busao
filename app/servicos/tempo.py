"""Datas: UTC no banco e na API (ISO 8601 com Z); horário do Rio só para agregações por hora local."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    FUSO_RIO = ZoneInfo("America/Sao_Paulo")
except ZoneInfoNotFoundError:  # Windows sem o pacote tzdata. O Rio não tem horário de verão desde 2019: UTC-3 fixo.
    FUSO_RIO = timezone(timedelta(hours=-3), "America/Sao_Paulo")


def agora_utc_naive() -> datetime:
    """Agora em UTC, sem fuso: é o formato em que o SQLite guarda e compara as datas."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def para_utc(dt: datetime) -> datetime:
    """Datetime com fuso UTC. Sem fuso (como o SQLite devolve) é tratado como UTC."""
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def para_utc_naive(dt: datetime) -> datetime:
    """UTC sem fuso, para gravar e filtrar no banco."""
    return para_utc(dt).replace(tzinfo=None)


def iso_z(dt: datetime | None) -> str:
    """ISO 8601 em UTC com Z, em segundos: 2026-11-28T14:05:00Z."""
    return "" if dt is None else para_utc(dt).strftime("%Y-%m-%dT%H:%M:%SZ")


def hora_rio(dt: datetime) -> int:
    return para_utc(dt).astimezone(FUSO_RIO).hour
