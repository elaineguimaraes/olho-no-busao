# Plano do time: Olho no Busão

Slogan: "Saiba quando chega. Avise quando falha." Trilha Prefeitura do Rio (Desafio 10 da SMTR). Prazo: 17h30 de 28/11/2026.
Documento vivo: atualize quando o plano mudar e rode o revisor.

## Status (13h de 28/11; atualize a cada marco)

| Item | Situação | Onde |
| --- | --- | --- |
| 1. Motor (GTFS, limpeza do GPS com regra de corte, calibração por trecho, previsão) | **Pronto** | `app/motor/` |
| 2. CSVs obrigatórios: principal (42.480 pedidos) e adicional (226), 100% respondidos; 78,6% em até 2 min nos 5 exemplos | **Pronto** | raiz, `scripts/gerar_previsoes.py` |
| 3. Regras de verificação `regras-gps-v1` (passou direto, intervalo, desvio, velocidade, identificação do veículo) | **Pronto** | `app/motor/regras.py` |
| Webhook da Meta, API do portal, modelo de dados, seed, Dockerfile único, Postgres | **Pronto** | `app/whatsapp/`, `app/api/`, `Dockerfile` |
| README final e deploy documentado | **Rascunho**, com `[PREENCHER]` | `README.md`, `docs/DEPLOY.md` |
| 4. Agente de atendimento (WhatsApp + chat web `/api/chat`) | Em andamento | `app/agente/` |
| GPS ao vivo | Em andamento | `app/motor/aovivo.py` |
| 5. Agente verificador (Haiku) | Em andamento | `app/agente/`, `app/servicos/verificacao.py` |
| 6. Detector proativo + `eventos.csv` | Em andamento | `app/motor/` |
| Portal (painel, lista, detalhe com decisão) | Em andamento (colegas) | `portal/` |
| 7. Regularidade por linha, 8. "Me avise" | Não iniciado | |
| Deploy público com HTTPS | [A PREENCHER] | `docs/DEPLOY.md` |

## A ideia em uma frase

O cidadão fiscaliza o ônibus pelo WhatsApp, e cada denúncia é **conferida automaticamente contra o GPS da SMTR** antes de chegar ao servidor da Prefeitura, que decide no portal. O mesmo WhatsApp responde quando o próximo ônibus chega ao ponto mais próximo.

## Usuários

- **Cidadão:** quer saber quando o ônibus chega, ou relatar um problema sem ligar nem preencher formulário.
- **Servidor da SMTR (fiscalização):** hoje recebe reclamações soltas e sem prova. Com o portal, recebe denúncias com evidência do GPS, prioriza e decide.

## Fluxo

```
Cidadão no WhatsApp ──► Agente de atendimento (Claude + ferramentas)
  ├─ Previsão: localização → ponto mais próximo (GTFS) → próximos ônibus (motor)
  └─ Denúncia: pergunta só o que falta, identifica o veículo pelo GPS, confirma, registra com protocolo
                    │
                    ▼
     Regras sobre o GPS (app/motor/regras.py) ──► Agente verificador (outro modelo)
     evidência + resultado_gps                       confiança + recomendação + justificativa
                    │
                    ▼
     Portal: painel, rankings, regularidade, lista, detalhe → o servidor decide (registrado)
```

## Ligação com o desafio oficial

| Nível | Como atendemos |
| --- | --- |
| 1. Previsão | O motor do WhatsApp gera também os **CSVs obrigatórios** dos dois casos |
| 2. Eventos | As **mesmas regras** rodam em dois modos: sob demanda (verificar uma denúncia) e proativo (varrer a rede). Saída em `eventos.csv` |
| 3. Triagem | Verificador por modelo de linguagem (`MODELO_VERIFICADOR`), diferente do detector por regras (`regras-gps-v1`). O servidor decide e a decisão vai para `decisoes.csv` |
| Bônus GTFS-rt | Fora do escopo |

## "Treinamento": sem fine-tuning

| Camada | Como aprende |
| --- | --- |
| Regras (`regras-gps-v1`) | **Calibradas no histórico** (07, 14 e 21/11, com 222 mil chegadas): tempo típico por trecho, intervalo típico por linha e horário, velocidade típica. Gera `var/calibracao.json` |
| Verificador (Haiku) | Prompt com a política de decisão, exemplos (few-shot) e "evento não é fato". Lê só a evidência calculada, nunca o GPS bruto |
| Atendimento (Sonnet) | Classifica o tipo, extrai linha, veículo, hora e local, e valida tudo contra o GTFS |
| Ajuste contínuo | A concordância IA × servidor em `decisoes.csv` (meta da Prefeitura: 85%) mostra se o verificador está calibrado |

## Regras de verificação por tipo

| Tipo | Regra | Resultado possível |
| --- | --- | --- |
| `passou_direto` | Passou a menos de 30 m do ponto, no horário, sem registro com velocidade perto de zero | confirmada / sem_evidencia |
| `demora`, `nao_passou` | Intervalo real no ponto maior que 2× o típico do histórico, ou maior que o planejado (`frequencies.txt`) | confirmada / sem_evidencia |
| `desvio` | Vários registros seguidos a mais de 200 m do traçado | confirmada / sem_evidencia; sem traçado → inconclusiva |
| `velocidade` | Velocidade entre registros consecutivos acima do limite, descontado o ruído | confirmada / inconclusiva |
| `lotacao`, `conservacao`, `conduta`, `outro` | O GPS não enxerga. Conta para a recorrência no ranking | nao_verificavel |
| Dado sujo | Relógio errado (cerca de 3 h), registro duplicado, veículo sem traçado | **inconclusiva**, nunca improcedente |

- **Identificação do veículo:** se o cidadão não sabe o número, o agente procura no GPS os carros da linha perto do local e do horário e pergunta "foi o D53622?".
- **Regra de corte:** para verificar no instante T, use só registros com `datetime < T` e `minuto_utc < T`.
- **Denúncia real de hoje** é verificada pela API ao vivo da SMTR (1 minuto por consulta, até 5 requisições por segundo). As denúncias de demonstração usam o histórico, com o relógio simulado visível.

## Componentes e ordem de construção

Só a Elaine tem Claude Code. A ordem abaixo é por prioridade: se o tempo acabar, o que está no fim é que fica de fora.

| # | Entrega | Onde |
| --- | --- | --- |
| 1 | **Motor:** GTFS (pontos, traçados, linhas por ponto), limpeza do GPS, previsão (projeção no traçado + tempo por trecho calibrado) | `app/motor/` |
| 2 | **CSVs obrigatórios** dos dois casos, validados nos 5 exemplos (meta: passar de 46%) | `scripts/`, saída na raiz |
| 3 | **Regras de verificação** (tabela acima), a mesma função para denúncia e evento | `app/motor/regras.py` |
| 4 | **Agente de atendimento** com as ferramentas `ponto_mais_proximo`, `linhas_do_ponto`, `prever_chegada`, `veiculos_proximos`, `registrar_denuncia` (só depois da confirmação) e `consultar_protocolo` | `app/agente/` |
| 5 | **Agente verificador** gravando a `Verificacao` com modelo e confiança | `app/agente/` |
| 6 | **Detector proativo:** buraco de intervalo, comboio, atraso, desvio e viagem que não saiu, em `eventos.csv`. Denúncia + evento no mesmo trecho e horário = confiança alta | `app/motor/` |
| 7 | **Regularidade por linha** no portal (intervalo real × planejado; frota em operação × planejada), ao lado do ranking de denúncias | endpoint + tela |
| 8 | "Me avise quando estiver chegando" no WhatsApp (sessão em memória, janela de 24 h) | `app/whatsapp/` |

Pronto: webhook da Meta, API do portal, modelo de dados, seed, scaffold do portal e infra.

## Stack

- **Backend:** FastAPI + SQLModel/SQLite, 1 worker (a sessão do WhatsApp fica em memória).
- **Portal:** React + Vite + TypeScript + Tailwind + TanStack Query + Recharts (`portal/`).
- **IA:** `MODELO_ATENDIMENTO` (Sonnet) e `MODELO_VERIFICADOR` (Haiku); detector por regras.
- **Deploy:** VPS com Docker Compose e Caddy (HTTPS automático).

## Riscos

| Risco | Mitigação |
| --- | --- |
| Número de teste da Meta só fala com 5 telefones | Confirmar se é de produção. Se não for, chat web para o jurado |
| Orçamento de Claude (uma conta só) | Seguir a ordem acima; prompts curtos e diretos; nada de refatoração |
| API ao vivo instável | Replay do histórico com relógio simulado visível |
| Volume do caso principal (1,8 mi de registros) | O código calcula, o agente nunca lê o GPS bruto |
| Dados pessoais | Nada gravado sobre o cidadão; número só em memória e mascarado nos logs |

## Cronograma

| Até | Entrega |
| --- | --- |
| 12h30 | VPS com HTTPS e webhook da Meta respondendo |
| 13h45 | Motor + previsão + CSVs obrigatórios gerados e validados (itens 1 e 2) |
| 14h45 | Regras + agente de atendimento no WhatsApp (itens 3 e 4) |
| 15h30 | Verificador + portal com decisão funcionando (item 5) |
| 16h15 | Detector proativo + `eventos.csv`, regularidade se der (itens 6 e 7) |
| 16h45 | Deploy final, demonstração de ponta a ponta |
| 17h15 | README, revisor, apresentador, envio |

**Não pode cortar:** o deploy, os dois CSVs, a denúncia de ponta a ponta com a decisão do servidor.
**Corta primeiro:** item 8, item 7, mapa, chat web (se o número for de produção), consulta de protocolo.
