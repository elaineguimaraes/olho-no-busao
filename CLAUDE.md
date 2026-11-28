# Olho no Busão · Builders Day Rio

Hackathon de hoje (28/11/2026), Trilha Prefeitura do Rio. **Envio: 17h30.** O cidadão denuncia o ônibus pelo WhatsApp (de forma **anônima**) ou pede a previsão de chegada no ponto mais próximo. Cada denúncia é conferida pelo GPS da SMTR, e o servidor decide no portal.

## Documentos (leia antes de mexer)

| Arquivo | O que é |
| --- | --- |
| `docs/PLANO.md` | Plano, fluxo, cronograma e o que pode ser cortado |
| `docs/API.md` | **Contrato** entre o backend e o portal. A fonte da verdade dos campos |
| `docs/PORTAL.md` | Especificação das telas do portal |
| `docs/WHATSAPP.md` | Integração com a Meta Cloud API |
| `docs/DEPLOY.md` | Deploy no Easypanel com Supabase |
| `docs/REGRAS.md` | Checklist das regras do hackathon (o que desclassifica) |
| `data/builders-day-rio/` | Dataset oficial da SMTR (fora do git). Copie de lá ou clone `github.com/jucmaluco/builders-day-rio` |

## Estrutura e responsáveis

| Pasta | O que tem | Responsável |
| --- | --- | --- |
| `app/whatsapp/` | Webhook da Meta, cliente de envio, sessão em memória, dispatcher | Elaine |
| `app/agente/` | Agente de atendimento (Claude + ferramentas) e agente verificador | Elaine / Pessoa 4 |
| `app/motor/` | GTFS, GPS ao vivo, previsão de chegada, CSVs obrigatórios | Pessoa 3 |
| `app/servicos/`, `app/api/`, `app/schemas.py`, `app/models.py` | Regra de negócio, API REST do portal, modelo de dados | Pessoa 3 / Pessoa 4 (combinar) |
| `portal/` | Portal React (ver `docs/PORTAL.md`) | Pessoa 2 |
| `Dockerfile` | Imagem única (portal + API) para o Easypanel | Elaine |
| `docs/apresentacao/` | Material do pitch (agente `apresentador`) | Pessoa 4 |

Troque "Pessoa N" pelos nomes. **Mexer na pasta de outra pessoa:** avise antes no grupo.

## Como rodar

```bash
python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt   # Windows
cp .env.example .env                                   # preencha o que for usar
.venv/Scripts/python -m app.seed                       # denúncias de demonstração
.venv/Scripts/python -m uvicorn app.main:app --reload  # API em http://localhost:8000 (Swagger em /docs)
.venv/Scripts/python -m pytest -q                      # testes
cd portal && npm install && npm run dev                # portal em http://localhost:5173
```

No Linux e no macOS, troque `.venv/Scripts/python` por `.venv/bin/python`.

## Regras do time (inegociáveis)

1. **Anonimato.** Nenhuma tabela, resposta, log ou arquivo guarda telefone, wa_id, nome ou outro dado do cidadão, nem em hash. O wa_id só existe na sessão em memória do WhatsApp. Logs mascaram números (`5521*****1234`).
2. **Contrato primeiro.** Mudou campo ou endpoint: atualize `docs/API.md`, os modelos e `portal/src/api/tipos.ts` no mesmo commit, e avise.
3. **Nada fixo apresentado como real** (desclassifica). Dado de exemplo só via `app/seed.py`, com `demonstracao=True` e selo na tela. Saída de IA de exemplo marcada como `demonstracao`.
4. **Datas em UTC** no banco e na API (ISO 8601 com `Z`). Horário do Rio só na tela.
5. **IDs são texto:** `servico` (`"006"`), `id_veiculo`, `stop_id`, `protocolo`.
6. **Segredos só no `.env`** (fora do git). Variável nova vai para `app/config.py` e `.env.example`.
7. **Regra de corte dos dados da SMTR:** para prever ou verificar no instante T, use só registros de GPS com `datetime < T` **e** `minuto_utc < T`. Os jurados leem esse código.
8. **Modelo diferente na triagem:** o detector é por regras (`regras-gps-v1`) e o verificador é um modelo de linguagem (`MODELO_VERIFICADOR`). Registre o modelo em cada verificação.
9. **Não quebre o `main`:** antes de dar push, rode `pytest -q` (backend) e/ou `npm run build` (portal).

## Git

- **Um branch por tarefa**, criado a partir do `main` atualizado: `portal/<tela>`, `identidade/<assunto>`, `backend/<assunto>`, `whatsapp/<assunto>`, `motor/<assunto>`.
- **PR pequeno** (uma tela ou um assunto), com o checklist do template preenchido. O **CI precisa ficar verde** (testes, lint, build, checagem de anonimato e de `fetch` direto). Merge logo em seguida, com squash. PR parado vira conflito.
- Antes de começar e antes de abrir o PR: `git pull --rebase origin main`.
- Mensagens em português no imperativo: "Adiciona filtro por linha na lista". **Sem** linha `Co-Authored-By` do Claude.
- Nunca commite `.env`, `data/`, `var/`, `node_modules/` ou `dist/`. Nunca `push --force` no `main` (o `.claude/settings.json` bloqueia).
- Regras específicas do portal e da identidade visual: `portal/CLAUDE.md` e `docs/IDENTIDADE.md`.

## Agentes do Claude Code neste repositório

| Agente | Quando usar |
| --- | --- |
| `dev` | Implementar ou corrigir backend, portal e modelo de dados, com testes |
| `revisor` | Antes de cada marco: confere regras, plano, código e entregas |
| `apresentador` | Atualiza o roteiro, os slides (em md, para a designer) e os números com fonte |
| `seguranca` | Antes do deploy e do envio, e quando mudar o agente, as ferramentas, a API ou o banco: vazamento de denúncia, injeção de prompt e de SQL, token do portal, anonimato |

## O que veio pronto (manter atualizado para o README final)

- Dataset, GTFS e scripts da organização (`data/builders-day-rio/`), da SMTR e Prefeitura do Rio.
- Bibliotecas: FastAPI, Uvicorn, SQLModel, httpx, pydantic-settings, Anthropic SDK, NumPy, psycopg; React, Vite, TypeScript, Tailwind, Recharts, TanStack Query, React Router, supabase-js.
- Serviços: Meta WhatsApp Cloud API, API da Anthropic, API pública de GPS da SMTR, Supabase (Postgres e Auth).
- A lista completa está no `README.md` (seção "O que veio pronto"): mantenha os dois iguais.
- Todo o resto foi escrito no dia, a partir das 10h de 28/11/2026, com a ajuda do Claude Code.
