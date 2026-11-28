"""Aplicação FastAPI: webhook do WhatsApp, API do portal e saúde do serviço."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.portal import router as portal_router
from app.api.relatorios import router as relatorios_router
from app.config import get_settings
from app.db import init_db
from app.whatsapp.webhook import router as whatsapp_router


TOKENS_FRACOS = {"", "troque-me", "changeme", "admin", "token"}


def conferir_token_de_producao(cfg) -> None:
    """Em produção, não sobe com o token do portal padrão, vazio ou curto (ele protege todos os dados)."""
    t = (cfg.portal_admin_token or "").strip()
    if cfg.app_env == "prod" and (t.lower() in TOKENS_FRACOS or len(t) < 24):
        raise RuntimeError("PORTAL_ADMIN_TOKEN fraco em produção: use pelo menos 24 caracteres aleatórios.")


@asynccontextmanager
async def lifespan(_: FastAPI):
    conferir_token_de_producao(settings)
    init_db()
    if settings.app_env == "prod":
        from app.motor import aovivo

        aovivo.start()  # coleta do GPS da SMTR em segundo plano, não bloqueia a subida
    yield


settings = get_settings()
app = FastAPI(title="Olho no Busão", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.portal_origin.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(whatsapp_router)
app.include_router(portal_router)
app.include_router(chat_router)
app.include_router(auth_router)
app.include_router(relatorios_router)


@app.get("/health", tags=["infra"])
def health() -> dict:
    return {"status": "ok", "env": settings.app_env}


# Portal estático no mesmo container (Dockerfile da raiz). Rotas da API acima têm prioridade.
_PORTAL = Path(os.getenv("PORTAL_DIST", "portal/dist"))
if (_PORTAL / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=_PORTAL / "assets"), name="assets")

    @app.get("/{caminho:path}", include_in_schema=False)
    def portal(caminho: str):
        if caminho.startswith(("api/", "webhook/")):
            raise HTTPException(status_code=404, detail="Não encontrado")
        arquivo = (_PORTAL / caminho).resolve()
        if caminho and arquivo.is_file() and _PORTAL.resolve() in arquivo.parents:
            return FileResponse(arquivo)
        return FileResponse(_PORTAL / "index.html")  # rotas do React Router
