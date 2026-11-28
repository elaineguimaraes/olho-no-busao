"""Aplicação FastAPI: webhook do WhatsApp, API do portal e saúde do serviço."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.portal import router as portal_router
from app.config import get_settings
from app.db import init_db
from app.whatsapp.webhook import router as whatsapp_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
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


@app.get("/health", tags=["infra"])
def health() -> dict:
    return {"status": "ok", "env": settings.app_env}
