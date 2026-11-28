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


def migrar(eng) -> None:
    """Migração mínima e idempotente para bancos criados antes de `denuncia.origem` e dos tipos de alerta.

    create_all não altera tabela existente. Roda a cada subida; não faz nada se já estiver migrado.
    """
    from sqlalchemy import text

    from app.models import Canal, Origem, Recomendacao, StatusDenuncia, TipoDenuncia

    if eng.dialect.name == "postgresql":
        # ALTER TYPE ... ADD VALUE fora de transação (o valor novo só pode ser usado depois do commit)
        with eng.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            for tipo_pg, enum in (("tipodenuncia", TipoDenuncia), ("canal", Canal), ("recomendacao", Recomendacao),
                                  ("statusdenuncia", StatusDenuncia)):
                for item in enum:
                    conn.execute(text(f"ALTER TYPE {tipo_pg} ADD VALUE IF NOT EXISTS '{item.value}'"))
            valores = ", ".join(f"'{o.value}'" for o in Origem)
            conn.execute(text(f"DO $$ BEGIN CREATE TYPE origem AS ENUM ({valores}); "
                              "EXCEPTION WHEN duplicate_object THEN NULL; END $$"))
            conn.execute(text("ALTER TABLE denuncia ADD COLUMN IF NOT EXISTS origem origem NOT NULL DEFAULT 'cidadao'"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_denuncia_origem ON denuncia (origem)"))
    elif eng.dialect.name == "sqlite":
        with eng.begin() as conn:
            colunas = {linha[1] for linha in conn.execute(text("PRAGMA table_info(denuncia)"))}
            if colunas and "origem" not in colunas:
                conn.execute(text("ALTER TABLE denuncia ADD COLUMN origem VARCHAR(7) NOT NULL DEFAULT 'cidadao'"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_denuncia_origem ON denuncia (origem)"))


def init_db() -> None:
    from app import models  # noqa: F401  registra as tabelas

    SQLModel.metadata.create_all(engine)
    migrar(engine)
    from app.servicos.fiscalizacao import preencher_pendentes

    with Session(engine) as session:
        preencher_pendentes(session)  # procedentes decididas antes da fila de fiscalização existir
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
