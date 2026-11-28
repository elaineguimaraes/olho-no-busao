"""Fixtures dos testes do portal: banco SQLite temporário por teste. Nunca toca var/app.db."""
import os
import tempfile

# Antes de importar o app: se algo usar o engine padrão por engano, cai num arquivo temporário, não em var/app.db.
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(prefix="fiscal-testes-"), "nao-usar.db")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import event  # noqa: E402
from sqlmodel import Session, SQLModel, create_engine  # noqa: E402

from app import db, models  # noqa: E402,F401
from app.config import Settings, get_settings  # noqa: E402

TOKEN_TESTE = "token-de-teste"


@pytest.fixture
def engine(tmp_path, monkeypatch):
    eng = create_engine(f"sqlite:///{tmp_path / 'teste.db'}", connect_args={"check_same_thread": False})

    @event.listens_for(eng, "connect")
    def _fk(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")

    SQLModel.metadata.create_all(eng)
    monkeypatch.setattr(db, "engine", eng)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as s:
        yield s


@pytest.fixture
def client(engine):
    from app.main import app

    def _sessao():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[db.get_session] = _sessao
    app.dependency_overrides[get_settings] = lambda: Settings(portal_admin_token=TOKEN_TESTE)
    try:
        # sem "with": não roda o lifespan (init_db no banco padrão). Leituras do portal exigem token:
        # o cliente de teste já manda o do servidor; testes sem token tiram o cabeçalho.
        yield TestClient(app, headers={"Authorization": f"Bearer {TOKEN_TESTE}"})
    finally:
        app.dependency_overrides.clear()
