# Deploy na VPS

Um único `docker compose` sobe dois serviços:

- **`api`:** FastAPI na porta interna 8000, com o banco SQLite em `./var` e o dataset em `./data`, só leitura.
- **`web`:** Caddy nas portas 80 e 443. Gera o HTTPS automático, serve o portal e repassa `/api`, `/webhook`, `/health` e `/docs` para a API.

```
Internet ──HTTPS──► Caddy (web) ──┬── /api, /webhook, /health, /docs ──► api:8000 (FastAPI)
                                  └── todo o resto ──► portal estático (React)
```

## Pré-requisitos (uma vez)

1. **DNS:** um registro A do domínio (ex.: `fiscal.seudominio.com.br`) apontando para o IP da VPS. Confira com `nslookup fiscal.seudominio.com.br`.
2. **VPS:** Docker com o plugin Compose (`docker compose version`). Portas 80 e 443 abertas no firewall (`ufw allow 80,443/tcp`, se usar ufw). Nada mais ocupando essas portas (nginx ou apache parados).
3. **Repositório** clonado na VPS: `git clone <repo> fiscal && cd fiscal`.
4. **Dataset da SMTR** em `./data/builders-day-rio/`: `git clone --depth 1 https://github.com/jucmaluco/builders-day-rio data/builders-day-rio`.
5. **Arquivo `.env`:** `cp .env.example .env`, depois preencha:
   - `DOMINIO`;
   - `PORTAL_ORIGIN=https://<DOMINIO>`;
   - `PORTAL_ADMIN_TOKEN`, com um valor forte;
   - todas as `META_*`;
   - `ANTHROPIC_API_KEY`.

   Use `APP_ENV=prod`. Em prod, o webhook recusa mensagem sem assinatura válida da Meta.

## Subir e atualizar

```bash
docker compose up -d --build        # primeira vez e a cada atualização (git pull antes)
docker compose ps                   # os dois serviços "running"; api "healthy"
docker compose logs -f api          # logs da API (telefones aparecem mascarados)
docker compose exec api python -m app.seed      # denúncias de demonstração (uma vez)
curl https://<DOMINIO>/health       # {"status":"ok","env":"prod"}
```

## Registrar o webhook na Meta

No painel do app da Meta, em WhatsApp → Configuração:

- **Callback URL:** `https://<DOMINIO>/webhook/meta`
- **Verify token:** o mesmo valor de `META_VERIFY_TOKEN`
- Assine o campo **`messages`**.

Detalhes e teste com curl em `docs/WHATSAPP.md`.

## Problemas comuns

| Sintoma | Causa provável |
| --- | --- |
| Caddy não obtém o certificado | O DNS ainda não aponta para a VPS ou a porta 80 está bloqueada |
| A Meta não verifica o webhook | `META_VERIFY_TOKEN` diferente do painel, ou HTTPS inválido |
| Mensagens chegam, mas não há resposta | `META_ACCESS_TOKEN` expirado (o token temporário dura 24 h) ou `META_PHONE_NUMBER_ID` errado. Veja `docker compose logs api` |
| 403 no POST do webhook | `META_APP_SECRET` errado (falha na assinatura) |
| Portal em branco | O build do portal falhou: `docker compose build web` e veja o erro |

## Observações

- **1 worker de propósito:** a sessão da conversa do WhatsApp fica só em memória, para garantir o anonimato. Reiniciar a API zera as conversas em andamento, mas não as denúncias.
- **Backup do banco:** `cp var/app.db var/app-$(date +%H%M).db`.
- **Manter no ar** até o fim da avaliação, por volta de 19h30. Não derrube a VPS depois do envio.
