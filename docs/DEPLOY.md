# Deploy

Uma imagem só, buildada pelo Easypanel a partir do `Dockerfile` da raiz: portal React + API + webhook na **porta 8000**, mesmo domínio, HTTPS do painel. Banco e login: **Supabase** (Postgres + Auth).

```
Internet ──HTTPS──► Easypanel ──► container :8000 ──┬── /api, /webhook, /health, /docs ──► FastAPI ──► Supabase Postgres
                                                     └── todo o resto ──► portal estático (React) ──► Supabase Auth (login)
```

O build baixa o dataset público da SMTR (`jucmaluco/builders-day-rio`); a subida calibra o motor (cerca de 2 s), liga a coleta do GPS ao vivo e a fila de verificação.

## Passos

1. **App** no Easypanel a partir do GitHub, tipo **Dockerfile** (caminho `Dockerfile`, contexto a raiz). **Porta** 8000. HTTPS do painel.
2. **Variáveis de execução** (no painel, nunca no repositório):

   | Variável | Valor |
   | --- | --- |
   | `APP_ENV` | `prod` (webhook exige assinatura da Meta; token do portal precisa ter 24+ caracteres) |
   | `DATABASE_URL` | URL do pooler do Supabase (`postgresql://...`; o código ajusta o driver) |
   | `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Project URL e chave pública (publishable/anon) do Supabase |
   | `PORTAL_ORIGIN` | `https://<dominio>` |
   | `PORTAL_ADMIN_TOKEN` | 24+ caracteres aleatórios (só para scripts) |
   | `ANTHROPIC_API_KEY` | chave da Anthropic. Opcionais: `MODELO_ATENDIMENTO`, `MODELO_VERIFICADOR` |
   | `META_PHONE_NUMBER_ID`, `META_ACCESS_TOKEN`, `META_APP_SECRET`, `META_VERIFY_TOKEN` | do app da Meta (ver `docs/WHATSAPP.md`) |
   | `GPS_MODO` | `aovivo` |

3. **Variáveis de build** (entram no portal): `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY` (mesmos valores) e `VITE_WHATSAPP_NUMERO` (ex.: `5521990874921`).
4. **Supabase Auth:** crie os usuários em Authentication → Users → Add user (com "Auto Confirm User"); desligue o cadastro aberto ("Allow new users to sign up"); Site URL = domínio do deploy.
5. **Deploy** e confira `https://<dominio>/health` → `{"status":"ok","env":"prod"}`.
6. **Alertas do GPS na fila do portal** (console do container): `python scripts/importar_alertas.py --top 20`. Não rode o seed em produção.
7. **Webhook da Meta** (WhatsApp → Configuração): Callback `https://<dominio>/webhook/meta`, Verify token = `META_VERIFY_TOKEN`, assine `messages`.

## Problemas comuns

| Sintoma | Causa provável |
| --- | --- |
| Container não sobe | `PORTAL_ADMIN_TOKEN` fraco com `APP_ENV=prod` (veja o log) |
| Login diz "indisponível" | `VITE_SUPABASE_*` não entraram no build |
| A Meta não verifica o webhook | `META_VERIFY_TOKEN` diferente ou HTTPS inválido |
| Mensagens chegam, sem resposta | `META_ACCESS_TOKEN` expirado (o temporário dura 24 h) ou `META_PHONE_NUMBER_ID` errado |
| 403 no POST do webhook | `META_APP_SECRET` errado |
| Verificações "inconclusivas" com "GPS indisponível" | API da SMTR fora; a fila reconfere sozinha quando ela volta |

## Observações

- **1 worker de propósito:** a conversa do WhatsApp fica só em memória (anonimato). Não aumente réplicas nem workers.
- Para testar a imagem localmente: `docker build -t olho-no-busao . && docker run -p 8000:8000 --env-file .env olho-no-busao`.
- **Manter no ar** até o fim da avaliação (cerca de 19h30).
