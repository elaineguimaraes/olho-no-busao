"""Configuração lida de variáveis de ambiente (ou do arquivo .env na raiz).

Nunca coloque segredos no código nem no repositório: use o .env (fora do git) e o .env.example como modelo.
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"  # dev | prod
    database_url: str = "sqlite:///./var/app.db"
    portal_origin: str = "http://localhost:5173"  # origem do portal liberada no CORS
    portal_admin_token: str = "troque-me"  # token estático só para scripts e testes (o portal usa o Supabase Auth)
    # Supabase Auth: login dos servidores no portal. O backend valida o access_token em /auth/v1/user.
    supabase_url: str = ""  # https://<projeto>.supabase.co
    supabase_anon_key: str = ""  # chave anon (pública), a mesma do VITE_SUPABASE_ANON_KEY

    # Meta Cloud API (WhatsApp)
    meta_phone_number: str = ""  # número exibido, E.164 sem "+", ex.: 5521900001234
    meta_phone_number_id: str = ""  # ID do número no painel da Meta (usado para enviar)
    meta_access_token: str = ""
    meta_app_secret: str = ""  # valida a assinatura X-Hub-Signature-256 do webhook
    meta_verify_token: str = ""  # token que você define no painel ao registrar o webhook
    meta_graph_version: str = "v23.0"

    # IA
    anthropic_api_key: str = ""
    modelo_atendimento: str = "claude-sonnet-5-5"
    esforco_atendimento: str = "low"  # output_config.effort do atendimento (low|medium|high); vazio = padrão do modelo
    modelo_verificador: str = "claude-haiku-5-5"  # tem de ser diferente do detector (regras)

    # GPS da SMTR (app/motor/aovivo.py)
    gps_modo: str = "aovivo"  # aovivo (API da SMTR) | replay (arquivos do dataset com relógio simulado)
    gps_janela_min: int = 20  # minutos de GPS guardados em memória
    gps_replay_arquivos: str = ""  # globs separados por vírgula; vazio = os cinco exemplos de 21/11
    gps_replay_aquecimento_min: int = 20  # o relógio simulado começa este tanto depois do início do arquivo


@lru_cache
def get_settings() -> Settings:
    return Settings()
