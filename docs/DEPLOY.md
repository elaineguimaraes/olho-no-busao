# Deploy

Duas opções. As duas servem o portal, a API e o webhook no mesmo domínio, com HTTPS.

| Opção | Quando usar |
| --- | --- |
| **A. Painel com Dockerfile único** (recomendada) | Painel que builda um `Dockerfile` do GitHub e cuida do HTTPS (Coolify, Easypanel, Dokploy, Railway, Render e similares) |
| **B. Docker Compose + Caddy** | VPS "crua", com Docker e as portas 80 e 443 livres |

## Opção A: painel com Dockerfile único

O `Dockerfile` da raiz gera **uma imagem só**: builda o portal React, instala a API, **baixa o dataset da SMTR no build** (repositório público `jucmaluco/builders-day-rio`), calibra o motor na subida (cerca de 2 s) e sobe o Uvicorn com 1 worker na **porta 8000**.

```
Internet ──HTTPS──► proxy do painel ──► container :8000 ──┬── /api, /webhook, /health, /docs ──► FastAPI
                                                          └── todo o resto ──► portal estático (React)
```

1. **Novo app** no painel, a partir do repositório do GitHub, tipo **Dockerfile** (caminho `Dockerfile`, contexto a raiz).
2. **Porta:** 8000. **Domínio:** o do painel ou um próprio; o **HTTPS é do painel** (Let's Encrypt).
3. **Banco:**
   - Recomendado: crie um **Postgres interno** no painel e use a URL interna em `DATABASE_URL` (`postgresql://usuario:senha@host:5432/banco`; o código ajusta o driver para o psycopg 3).
   - Alternativa: SQLite com volume persistente em **`/srv/var`** e `DATABASE_URL=sqlite:////srv/var/app.db`. Sem volume, o banco some a cada redeploy.
4. **Variáveis de ambiente** (no painel, nunca no repositório):

   | Variável | Valor |
   | --- | --- |
   | `APP_ENV` | `prod` (o webhook recusa mensagem sem assinatura válida da Meta) |
   | `DATABASE_URL` | Postgres interno ou SQLite em `/srv/var` (acima) |
   | `PORTAL_ORIGIN` | `https://<dominio>` |
   | `PORTAL_ADMIN_TOKEN` | valor forte (token do servidor no portal) |
   | `ANTHROPIC_API_KEY` | chave da Anthropic |
   | `MODELO_ATENDIMENTO`, `MODELO_VERIFICADOR` | opcionais (padrão `claude-sonnet-5-5` e `claude-haiku-5-5`) |
   | `META_PHONE_NUMBER`, `META_PHONE_NUMBER_ID`, `META_ACCESS_TOKEN`, `META_APP_SECRET`, `META_VERIFY_TOKEN` | do painel da Meta (ver `docs/WHATSAPP.md`) |
   | `GPS_MODO` | `aovivo` (API da SMTR) ou `replay` (dataset, com o relógio simulado visível). Opcionais: `GPS_JANELA_MIN`, `GPS_REPLAY_ARQUIVOS`, `GPS_REPLAY_AQUECIMENTO_MIN` (ver `.env.example`) |

5. **Deploy.** O primeiro build demora mais por causa do dataset.
6. **Seed de demonstração** (uma vez), pelo console/terminal do container no painel:

   ```bash
   python -m app.seed
   ```

7. **Conferir:** `curl https://<dominio>/health` responde `{"status":"ok","env":"prod"}`; o portal abre na raiz e o Swagger em `/docs`.
8. **Webhook da Meta:** ver "Registrar o webhook na Meta", abaixo.

Para testar a imagem localmente: `docker build -t olho-no-busao . && docker run -p 8000:8000 --env-file .env olho-no-busao`.

## Opção B: Docker Compose + Caddy

Um único `docker compose` sobe dois serviços:

- **`api`:** FastAPI na porta interna 8000, com o banco SQLite em `./var` e o dataset em `./data`, só leitura.
- **`web`:** Caddy nas portas 80 e 443. Gera o HTTPS automático, serve o portal e repassa `/api`, `/webhook`, `/health` e `/docs` para a API.

```
Internet ──HTTPS──► Caddy (web) ──┬── /api, /webhook, /health, /docs ──► api:8000 (FastAPI)
                                  └── todo o resto ──► portal estático (React)
```

### Pré-requisitos (uma vez)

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

### Subir e atualizar

```bash
docker compose up -d --build        # primeira vez e a cada atualização (git pull antes)
docker compose ps                   # os dois serviços "running"; api "healthy"
docker compose logs -f api          # logs da API (telefones aparecem mascarados)
docker compose exec api python -m app.motor.calibracao   # calibra o motor (gera var/calibracao.json)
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
| Portal em branco | O build do portal falhou: veja o log do build (opção A) ou `docker compose build web` (opção B) |
| Denúncias somem a cada deploy (opção A) | SQLite sem volume: use o Postgres do painel ou monte `/srv/var` |
| 502 no painel (opção A) | Porta do app diferente de 8000, ou a calibração falhou na subida (veja o log do container) |

## Observações

- **1 worker de propósito:** a sessão da conversa do WhatsApp fica só em memória, para garantir o anonimato. Reiniciar a API zera as conversas em andamento, mas não as denúncias. Não aumente as réplicas nem os workers no painel.
- **Backup do banco:** SQLite: `cp var/app.db var/app-$(date +%H%M).db`. Postgres: backup do próprio painel.
- **Manter no ar** até o fim da avaliação, por volta de 19h30. Não derrube o deploy depois do envio.
