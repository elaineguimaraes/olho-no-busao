# Olho no Busão

**Saiba quando chega. Avise quando falha.**

O cidadão pergunta pelo WhatsApp quando o próximo ônibus chega ao ponto mais perto, ou denuncia um ônibus de forma **anônima**. Cada denúncia é **conferida automaticamente pelo GPS da SMTR** antes de chegar ao servidor da Prefeitura, que decide no portal.

| | |
| --- | --- |
| **Time** | [PREENCHER: nome do time] |
| **Integrantes** | Elaine Guimarães, [PREENCHER], [PREENCHER], [PREENCHER] |
| **Trilha** | Prefeitura do Rio (Desafio 10, SMTR: Monitor Inteligente da Mobilidade) |
| **Deploy** | [PREENCHER: https://...] |
| **WhatsApp** | [PREENCHER: número ou link wa.me] |
| **Vídeo demo** | [PREENCHER: link, opcional] |

Fonte dos dados de mobilidade: **SMTR, Prefeitura do Rio de Janeiro**.

## Problema

- **Passageiro:** no ponto, não sabe quando o próximo ônibus chega. Quando o ônibus passa direto, demora ou desvia, reclamar dá trabalho (ligação, formulário, identificação) e a reclamação chega solta, sem prova.
- **Servidor da SMTR (fiscalização):** recebe relatos sem evidência e só consegue apurar depois, cruzando o GPS manualmente. Não sabe quais denúncias priorizar.
- A cidade **já sabe onde cada ônibus está** (GPS da frota), mas não cruza isso com o que o passageiro vive. [PREENCHER: custo em tempo ou dinheiro, com fonte]

## Resumo da solução

1. **Previsão de chegada:** o cidadão manda a localização, o agente acha o ponto mais próximo (GTFS), as linhas que passam ali e prevê a chegada dos próximos ônibus pelo GPS.
2. **Denúncia anônima:** o agente pergunta só o que falta (linha, local, hora, tipo), identifica o ônibus provável pelo GPS ("foi o D53622?"), confirma e registra com protocolo. Nenhum dado do cidadão é gravado.
3. **Verificação:** regras sobre o GPS (`regras-gps-v1`) calculam a evidência; um segundo modelo, de linguagem e diferente, avalia e recomenda.
4. **Decisão humana:** o servidor vê a evidência e a recomendação no portal e decide. A decisão fica registrada e exportada em `decisoes.csv`.

## Como testar (jurado)

[PREENCHER: confirmar cada passo no deploy final]

**Chat web (mesmo agente do WhatsApp, sem cadastro):** abra [PREENCHER: https://.../chat].

- *Previsão:* envie "Quando passa o ônibus no ponto perto da Praça Saens Peña?" (ou compartilhe a localização). Confira o ponto encontrado, as linhas e o horário previsto.
- *Denúncia:* envie "O 629 passou direto no meu ponto agora". Responda o que o agente perguntar, confirme e anote o protocolo (`FO-XXXXXX`).

**WhatsApp:** mande "oi" para [PREENCHER: número]. A primeira mensagem avisa que a denúncia é anônima. [PREENCHER: se o número for de teste da Meta, ele só responde a telefones cadastrados; nesse caso use o chat web]

**Portal do servidor:** abra [PREENCHER: https://...].

- *Painel:* denúncias por tipo, horário e situação, e ranking de linhas e veículos.
- *Lista → detalhe:* procure o protocolo que você gerou. Veja o resultado do GPS, a evidência, a recomendação da IA e decida (aceitar, rejeitar). Token de servidor: [PREENCHER: enviado aos jurados por canal privado].
- Denúncias com o selo **Demonstração** vêm do `app/seed.py`, não são reais.
- *Exportação:* `/api/exportar/eventos.csv` e `/api/exportar/decisoes.csv`.

## Arquitetura

```
Cidadão ── WhatsApp (Meta Cloud API) ──► /webhook/meta ──┐
        └─ Chat web ─────────────────────► /api/chat ────┤
                                                         ▼
                       Agente de atendimento (MODELO_ATENDIMENTO, com ferramentas)
                       ponto_mais_proximo · linhas_do_ponto · prever_chegada
                       veiculos_proximos · registrar_denuncia · consultar_protocolo
                          │                                │
                          ▼                                ▼
            Motor (app/motor): GTFS, GPS limpo,      Denúncia + protocolo (banco)
            previsão por trecho calibrada                  │
                                                           ▼
                                   Detector por regras regras-gps-v1 (app/motor/regras.py)
                                   evidência + resultado_gps
                                                           │
                                                           ▼
                                   Agente verificador (MODELO_VERIFICADOR)
                                   confiança + recomendação + justificativa
                                                           │
                                                           ▼
                        Portal React: painel, ranking, lista, detalhe ──► servidor decide
                        (decisão registrada → decisoes.csv)
```

- **Backend:** FastAPI + SQLModel (SQLite local ou Postgres do painel), 1 worker de propósito: a sessão do WhatsApp vive só em memória.
- **Portal:** React + Vite + TypeScript + Tailwind + TanStack Query + Recharts, servido pelo mesmo container.
- **Deploy:** Dockerfile único na raiz (portal + API na porta 8000, dataset da SMTR baixado no build, calibração na subida) ou docker compose + Caddy. Ver [`docs/DEPLOY.md`](docs/DEPLOY.md).
- **Contrato da API:** [`docs/API.md`](docs/API.md). Swagger em `/docs`.

### Onde entra a decisão humana

O agente de atendimento **pede confirmação ao cidadão** antes de registrar. O verificador **só recomenda**: nenhuma denúncia vira procedente ou improcedente sem o servidor. Todo evento é **candidato**, com evidência e confiança, nunca apresentado como fato.

## Os 3 níveis do desafio

| Nível | Como atendemos | Entrega |
| --- | --- | --- |
| 1. Previsão | O mesmo motor que responde no WhatsApp gera os CSVs oficiais | `previsoes-caso-principal.csv` (42.480 pedidos, 100% respondidos) e `previsoes-caso-adicional.csv` (226 pedidos) |
| 2. Eventos | As mesmas regras rodam sob demanda (verificar uma denúncia) e em modo proativo (varrer a rede): passou direto, buraco de intervalo, desvio, velocidade | `eventos.csv`: 539 eventos candidatos (231 comboios, 182 buracos de intervalo, 126 desvios) + denúncias verificadas |
| 3. Triagem | Verificador por modelo de linguagem, diferente do detector por regras; o servidor decide no portal | `decisoes.csv`: decisões reais do dia, montadas com `python scripts/montar_entrega.py` (o seed nunca entra) |
| Bônus GTFS-rt | Fora do escopo | |

## Resultado da previsão (Nível 1)

Parcela das previsões com erro de até 2 minutos nos 5 exemplos oficiais (21/11), medida com o `avaliar_previsao.py` da organização. Validação honesta: o motor foi calibrado **só com 07/11 e 14/11**, sem o dia avaliado.

| Linha | Olho no Busão | Linha de base oficial |
| --- | --- | --- |
| 629 | **82,0%** | 45,2% |
| 557 | **79,4%** | 38,3% |
| 483 | **65,7%** | 26,1% |
| 867 | **88,2%** | 46,9% |
| 863 | **71,1%** | 42,6% |
| **Total** | **78,6%** (3.295 de 4.193 pedidos com resposta conhecida) | |

Referências do desafio: linha de base 41,4% e regra de bolso 46% no caso principal; meta da Prefeitura 90%. A nota dos casos principal e adicional é calculada pelos jurados.

**Como funciona:** projeta a última posição válida do veículo no traçado da linha (GTFS) e soma o **tempo típico de cada trecho entre pontos consecutivos**, a mediana observada no histórico de outros sábados (inclui o tempo parado no ponto). Sem fine-tuning: o "treinamento" é estatística por trecho, gravada em `var/calibracao.json`.

### Como reproduzir

```bash
H=data/builders-day-rio/mobilidade
# 1. Calibração para validar (só 07 e 14/11)
python -m app.motor.calibracao $H/historico/chegadas-observadas-2026-11-07.csv.gz \
  $H/historico/chegadas-observadas-2026-11-14.csv.gz --saida var/calibracao-validacao.json
# 2. Previsão e medição num exemplo (repita para 557, 483, 867, 863)
E=$H/exemplos/linha-629
python scripts/gerar_previsoes.py --gps $E/gps.jsonl.gz --pedidos $E/pedidos-de-previsao.csv \
  --saida var/prev-629.csv --calibracao var/calibracao-validacao.json
python $H/scripts/avaliar_previsao.py --previsoes var/prev-629.csv \
  --pedidos $E/pedidos-de-previsao.csv --chegadas $E/chegadas-observadas.csv
# 3. Entregas oficiais (calibração com 07, 14 e 21/11)
python -m app.motor.calibracao
python scripts/gerar_previsoes.py --gps $H/caso-principal/gps-sabado-a.jsonl.xz $H/caso-principal/gps-sabado-b.jsonl.xz \
  --pedidos $H/caso-principal/pedidos-de-previsao.csv --saida previsoes-caso-principal.csv
python scripts/gerar_previsoes.py --gps $H/caso-adicional/gps.jsonl.gz \
  --pedidos $H/caso-adicional/pedidos-de-previsao.csv --saida previsoes-caso-adicional.csv
python scripts/validar_entrega.py   # confere o formato
```

## Regra de corte

Para prever ou verificar no instante T, só entram registros de GPS com `datetime < T` **e** `minuto_utc < T`. Está num lugar só:

- [`app/motor/gps.py`](app/motor/gps.py), função `disponiveis(regs, T)`.
- Usada pela previsão (`Previsor.prever` em [`app/motor/previsao.py`](app/motor/previsao.py) e `scripts/gerar_previsoes.py`) e pelas regras de verificação (`_da_linha` em [`app/motor/regras.py`](app/motor/regras.py), com `ref` = instante da verificação).
- Testada em `tests/test_motor.py` e `tests/test_regras.py`.

O ID do veículo não é usado como feature entre dias (os códigos `SA-`/`SB-` não correspondem ao histórico). `servico`, `stop_id` e `id_veiculo` são lidos como texto.

## Modelos e por que são diferentes

| Papel | Modelo | O que faz |
| --- | --- | --- |
| Atendimento | `claude-sonnet-5-5` (`MODELO_ATENDIMENTO`) | Conversa, classifica o tipo, extrai linha/veículo/hora/local, chama as ferramentas e confirma antes de registrar |
| Detector | `regras-gps-v1` (regras determinísticas, [`app/motor/regras.py`](app/motor/regras.py)) | Passou direto; demora/não passou contra o intervalo programado do GTFS (`frequencies.txt`); desvio (a mais de 250 m de todos os traçados da linha em 3 registros seguidos, depois de andar pelo menos 500 m); velocidade acima de 70 km/h em 2 trechos; identificação do veículo |
| Verificador (triagem) | `claude-haiku-5-5` (`MODELO_VERIFICADOR`) | Lê só a evidência calculada (nunca o GPS bruto), dá confiança, recomendação e justificativa |

O detector e o verificador são **de natureza diferente** (regras sobre o GPS × modelo de linguagem), como pede o desafio: um não confere o próprio trabalho. O modelo é gravado em cada verificação e nas colunas `modelo_detector` e `modelo_triagem`.

## Anonimato

- Nenhuma tabela, resposta, log ou arquivo guarda telefone, wa_id ou nome do cidadão, nem em hash.
- O wa_id só existe na sessão em memória do WhatsApp (por isso 1 worker). Reiniciar zera as conversas, não as denúncias.
- Logs mascaram números (`5521*****1234`). O cidadão acompanha a denúncia só pelo protocolo.
- A primeira mensagem avisa: a denúncia é anônima.

## Decisões testadas e descartadas

- **Fator de ritmo recente do veículo** (corrigir o tempo típico pela velocidade dos últimos minutos, pesos 0,5 e 1): **piorou** a precisão nos exemplos. Ficou no código, desligado (`MOTOR_FATOR_PESO=0`, em `app/motor/previsao.py`).
- **Fine-tuning:** descartado. Mediana por trecho é auditável, roda em segundos e generaliza para a rede inteira.
- **Mesmo modelo com outro prompt na triagem:** descartado; o detector é por regras e o verificador é outro modelo.

## Limitações (honestas)

- A **chegada observada** usada para calibrar e medir é calculada pela organização a partir do GPS, não é um registro físico de chegada.
- Cerca de **22% dos registros não casam com um traçado** do GTFS; nesses casos a previsão cai para linha reta × 1,3 na velocidade típica (como a linha de base) e a verificação sai **inconclusiva**, nunca improcedente.
- **Evento não é fato:** GPS com relógio errado, registro duplicado ou ônibus sem traçado geram resultado inconclusivo. Lotação, conservação e conduta o GPS não enxerga (`nao_verificavel`), só contam para a recorrência.
- A precisão de 78,6% é dos 5 exemplos; a nota dos casos principal e adicional é dos jurados.
- [PREENCHER: limitações do WhatsApp (número de teste?), do GPS ao vivo e do que não ficou pronto]

## Como rodar local

```bash
python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt   # Windows (.venv/bin/python no Linux/macOS)
git clone --depth 1 https://github.com/jucmaluco/builders-day-rio data/builders-day-rio
cp .env.example .env                                   # ANTHROPIC_API_KEY para os agentes; META_* para o WhatsApp
.venv/Scripts/python -m app.motor.calibracao           # gera var/calibracao.json
.venv/Scripts/python -m app.seed                       # denúncias de demonstração
.venv/Scripts/python -m uvicorn app.main:app --reload  # API em http://localhost:8000 (Swagger em /docs)
.venv/Scripts/python -m pytest -q                      # testes
cd portal && npm install && npm run dev                # portal em http://localhost:5173
```

Ou tudo num container: `docker build -t olho-no-busao . && docker run -p 8000:8000 --env-file .env olho-no-busao`.

## Como a IA foi usada para construir

Todo o código foi escrito no dia com o **Claude Code**, com agentes do repositório (`.claude/agents/`): `dev` (implementação com testes), `revisor` (confere regras do hackathon e plano antes de cada marco) e `apresentador` (roteiro e números com fonte). Planos e contrato em `docs/`.

## O que veio pronto

- **Dados e scripts da organização** (`data/builders-day-rio/`, SMTR, Prefeitura do Rio de Janeiro): GPS histórico, chegadas observadas, GTFS, casos principal e adicional, exemplos, modelos de CSV e os scripts `avaliar_previsao.py`, `baseline_previsao.py`, `chegadas_observadas.py`, `baixar_gps.py` e `exemplo_juncao.py`.
- **Bibliotecas:** FastAPI, Uvicorn, SQLModel, httpx, pydantic-settings, Anthropic SDK, NumPy, psycopg; React, Vite, TypeScript, Tailwind, Recharts, TanStack Query, React Router.
- **Serviços:** Meta WhatsApp Cloud API, API da Anthropic (Claude), API pública de GPS da SMTR.
- **Todo o resto** (motor, regras, agentes, API, portal, infra e documentação) foi escrito no dia, **a partir das 10h de 28/11/2026**, com a ajuda do Claude Code. O histórico de commits mostra a evolução.
