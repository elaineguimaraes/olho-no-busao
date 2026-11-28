"""Conexão com o banco (SQLite em WAL; trocar DATABASE_URL para Postgres não muda o resto)."""
import os
from collections.abc import Iterator

from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings

_url = get_settings().database_url
if _url.startswith("sqlite:///"):
    os.makedirs(os.path.dirname(_url.removeprefix("sqlite:///")) or ".", exist_ok=True)
engine = create_engine(_url, connect_args={"check_same_thread": False} if _url.startswith("sqlite") else {})

if _url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _pragmas(conn, _):
        cur = conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()


def init_db() -> None:
    from app import models  # noqa: F401  registra as tabelas

    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as s:
        yield s
