"""Conexão com o banco (SQLite em WAL; trocar DATABASE_URL para Postgres não muda o resto)."""
import os
from collections.abc import Iterator

from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine

from app.config import get_settings

_url = get_settings().database_url
# Painéis costumam entregar postgres:// ou postgresql://; o driver instalado é o psycopg 3.
for _prefixo in ("postgres://", "postgresql://"):
    if _url.startswith(_prefixo):
        _url = "postgresql+psycopg://" + _url.removeprefix(_prefixo)
if _url.startswith("sqlite:///"):
    os.makedirs(os.path.dirname(_url.removeprefix("sqlite:///")) or ".", exist_ok=True)
engine = create_engine(
    _url,
    connect_args={"check_same_thread": False} if _url.startswith("sqlite") else {},
    pool_pre_ping=True,
)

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
    if engine.dialect.name == "postgresql":
        # Supabase expõe o schema public pela API REST: RLS ligada e sem políticas = só o backend
        # (dono das tabelas) acessa. Idempotente.
        from sqlalchemy import text

        with engine.begin() as conn:
            for tabela in SQLModel.metadata.tables:
                conn.execute(text(f'ALTER TABLE "{tabela}" ENABLE ROW LEVEL SECURITY'))


def get_session() -> Iterator[Session]:
    with Session(engine) as s:
        yield s
