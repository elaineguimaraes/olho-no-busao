# Olho no Busão

**Saiba quando chega. Avise quando falha.**

O cidadão pergunta pelo WhatsApp ou pelo chat do site quando o próximo ônibus chega ao ponto mais perto, ou denuncia um ônibus de forma **anônima**. Cada denúncia é **conferida automaticamente pelo GPS da SMTR** (Secretaria Municipal de Transportes) antes de chegar ao servidor da Prefeitura, que decide no portal. O GPS também acha problemas sozinho, mesmo sem denúncia.

| | |
| --- | --- |
| **Time** | [PREENCHER: nome do time] |
| **Integrantes** | Elaine Guimarães, Agatha Ribeiro, Tainá Reis e Mariana Turbiani |
| **Trilha** | Prefeitura do Rio (Desafio 10, SMTR: Monitor Inteligente da Mobilidade) |
| **Deploy** | [https://vps-testes-olho-no-busao.araxxs.easypanel.host](https://vps-testes-olho-no-busao.araxxs.easypanel.host) (atalho: https://tinyurl.com/olhonobusao) |
| **WhatsApp** | +55 21 99087-4921 ([wa.me/5521990874921](https://wa.me/5521990874921)) |
| **Vídeo demo** | [PREENCHER: link, opcional] |

Fonte dos dados de mobilidade: **SMTR, Prefeitura do Rio de Janeiro**.

## Teste em 3 passos (jurado)

1. Abra **https://vps-testes-olho-no-busao.araxxs.easypanel.host/chat**, toque em "Quando chega meu ônibus?" e depois em "Enviar minha localização". O atendente mostra o ponto mais perto, as linhas e quando chega o próximo ônibus.
2. No mesmo chat, escreva "O 629 passou direto no meu ponto agora", responda o que ele perguntar, confirme e anote o protocolo (`FO-XXXXXX`).
3. Abra **https://vps-testes-olho-no-busao.araxxs.easypanel.host/login**, entre com o acesso de servidor que enviamos por canal privado, vá em **Denúncias**, procure o seu protocolo e veja o que o GPS achou, a recomendação da IA e o botão de decisão.

O passo a passo completo está em [Como testar](#como-testar-jurado).

## Problema

- **Passageiro:** cerca de **3 milhões de passageiros por dia** usam o transporte municipal do Rio, e no ponto não há informação de quando o próximo ônibus chega (SMTR, `data/builders-day-rio/mobilidade/README.md`, "A dor da cidade"). Quando o ônibus passa direto, demora ou desvia, reclamar dá trabalho (ligação, formulário, identificação) e a reclamação chega solta, sem prova.
- **Servidor da SMTR (fiscalização):** recebe relatos sem evidência e não sabe quais priorizar. A cidade **já sabe onde cada ônibus está** (GPS da frota), mas não cruza isso com o que o passageiro vive.
- **Como se resolve hoje:** "Atrasos, viagens que não saíram e desvios de itinerário só são apurados horas depois ou no dia seguinte. Enquanto isso, o passageiro e os aplicativos continuam vendo o horário de tabela, mesmo quando ele já não vale." (mesmo documento oficial do desafio).
- **Quanto custa:** o custo é o tempo perdido no ponto, multiplicado por milhões de viagens por dia, e problemas de serviço apurados tarde demais para corrigir.

## Resumo da solução

1. **Previsão de chegada:** o cidadão manda a localização, o atendente acha o ponto mais próximo (pelo GTFS, o arquivo público de linhas, pontos e horários), as linhas que passam ali e prevê a chegada dos próximos ônibus pelo GPS.
2. **Denúncia anônima:** o atendente pergunta só o que falta (linha, local, hora, tipo), identifica o ônibus provável pelo GPS ("foi o D53622?"), confirma e registra com protocolo. Nenhum dado do cidadão é gravado.
3. **Verificação:** regras sobre o GPS (`regras-gps-v1`) calculam a evidência; um segundo modelo, de linguagem e de outra natureza, avalia e recomenda.
4. **Detector sem denúncia:** as mesmas regras varrem o GPS da frota e acham comboios, buracos de intervalo e desvios. Os alertas de maior confiança entram na mesma fila de triagem.
5. **Decisão humana:** o servidor vê a evidência e a recomendação no portal e decide. A decisão fica registrada e exportada em `decisoes.csv`.

## Funcionalidades

Situação às 14h10, conferida no código. **Pronto** = funciona e tem teste automatizado. **Próximo passo** = ideia para depois do hackathon, não está feito.

### Para o cidadão

| # | Funcionalidade | Situação |
| --- | --- | --- |
| 1 | Previsão de chegada no ponto mais perto (GPS ao vivo da SMTR projetado no trajeto da linha + tempo típico de cada trecho) | Pronto |
| 2 | Denúncia anônima em conversa: passou direto, demora, não passou, desvio, velocidade, lotação, conservação, conduta. Gera protocolo `FO-XXXXXX` | Pronto |
| 3 | Identificação automática do ônibus pelo GPS ("Foi o D53622?"): o cidadão não precisa saber o número do carro | Pronto |
| 4 | Acompanhar a denúncia pelo protocolo (recebida, em verificação, aguardando decisão, procedente, improcedente) | Pronto |
| 5 | Chat no site (`/chat`): o mesmo atendente do WhatsApp, sem cadastro e sem app, com botão "Enviar minha localização" e sugestões prontas | Pronto |
| 6 | "Me avise quando o ônibus estiver chegando" | Próximo passo |

### Para a Prefeitura (portal do servidor)

| # | Funcionalidade | Situação |
| --- | --- | --- |
| 7 | Verificação automática de cada denúncia pelo GPS: GPS confirma o relato, sem evidência, inconclusivo ou não verificável | Pronto |
| 8 | Recomendação de uma segunda IA (procedente, improcedente ou inconclusiva, com justificativa) e decisão do servidor (procedente só confirmando ou enviando para fiscalização em campo, improcedente ou inconclusiva e arquivada), registrada com nome e horário | Pronto |
| 9 | Detector de problemas sem denúncia: comboio, buraco de intervalo e desvio de trajeto, cada um com evidência e grau de confiança | Pronto |
| 10 | Alertas do GPS triados pela IA e decididos pelo servidor, na mesma fila das denúncias, com o selo "Alerta do GPS" e filtro por origem (cidadão ou GPS) | Pronto |
| 11 | Painel e ranking: denúncias por tipo, horário e situação; linhas e ônibus mais denunciados, com quantas o GPS confirmou (só denúncias de cidadãos, alertas não inflam o ranking) | Pronto |
| 12 | Exportação de eventos e decisões em CSV no formato do desafio (dados de demonstração nunca entram) | Pronto |
| 13 | Mapa das denúncias e botões de exportação no painel | Pronto |
| 14 | Regularidade de cada linha (intervalo real × programado, frota na rua × prevista) | Próximo passo |

O detector **não** identifica "atraso" nem "viagem que não saiu" (dois tipos citados no desafio): ficaram fora.

## Como testar (jurado)

### Chat web (o caminho mais simples)

Abra **https://vps-testes-olho-no-busao.araxxs.easypanel.host/chat**. É o mesmo atendente do WhatsApp, sem cadastro.

- **Previsão:** toque em "Quando chega meu ônibus?" e depois em "Enviar minha localização" (o navegador pede permissão). Confira o ponto encontrado, a distância, as linhas e em quantos minutos chega o próximo ônibus. Se você não estiver no Rio, o ponto "mais perto" vai ficar longe; nesse caso escreva uma coordenada da cidade, por exemplo "Estou em -22.9246, -43.2322" (região da Praça Saens Peña).
- **Denúncia:** escreva "O 629 passou direto no meu ponto agora". Responda o que o atendente perguntar (ponto, horário). Ele pode sugerir o ônibus provável pelo GPS ("foi o ...?"). Ele mostra um resumo e só registra depois do seu "sim". Anote o protocolo (`FO-XXXXXX`).
- **Acompanhar:** toque em "Consultar protocolo" e mande o protocolo anotado.

### WhatsApp

Mande "oi" para **+55 21 99087-4921**. A primeira resposta avisa: "Sua denúncia é anônima: não guardamos seu número." Os passos são os mesmos do chat web (no WhatsApp, use o clipe → Localização).

Se o WhatsApp não responder (número em modo de teste da Meta atende só telefones cadastrados), use o **chat web**: é o mesmo atendente.

### Portal do servidor

Abra **https://vps-testes-olho-no-busao.araxxs.easypanel.host/login** e entre com **e-mail e senha de servidor**. O acesso de demonstração foi enviado aos jurados por canal privado, junto com a entrega, como pedem as regras: o repositório é público e a senha não fica aqui. O login é pelo **Supabase Auth**; os usuários são criados só no painel do Supabase (não há cadastro aberto). A área do servidor fica em `/portal`; a página inicial (`/`), a consulta de protocolo (`/consulta`), o chat (`/chat`) e o WhatsApp são públicos e não pedem login. Nenhum dado de denúncia sai da API sem a sessão do servidor.

1. **Painel** (`/portal`): denúncias por tipo, horário e situação, e ranking de linhas e ônibus. O filtro **"Incluir dados de demonstração"** vem ligado; desligue para ver só dados reais.
2. **Denúncias** (lista): procure o protocolo que você gerou. Use o filtro de **origem** para ver também os **alertas do GPS** (protocolo `ev-NNNN`, selo "Alerta do GPS").
3. **Detalhe:** veja o resultado do GPS, a evidência, a confiança, a recomendação da IA e a justificativa. Decida com um dos quatro botões: **Procedente · só confirmar** (pontua contra a linha e o ônibus no ranking, sem equipe em campo; ex.: excesso de velocidade), **Procedente · enviar para fiscalização** (pontua e abre ação na página **Fiscalização**), **Improcedente** ou **Inconclusiva · arquivar** (não pontua nem gera ação). A recomendação da IA vem marcada; o portal registra se o servidor aceitou, rejeitou ou ajustou. A decisão fica registrada em nome do servidor logado (nome ou e-mail do usuário no Supabase) e com o horário.
4. Denúncias com o selo **Demonstração** vêm do `app/seed.py` (exemplos para o portal não ficar vazio). Não são reais e nunca entram nos CSVs.

### Exportação

No **Painel**, use os botões **Baixar eventos.csv** e **Baixar decisões.csv** (a API exige a sessão do servidor, então abrir `/api/exportar/*.csv` direto no navegador dá 401):

- `eventos.csv`: denúncias verificadas e alertas triados, no formato de `referencias/modelo-eventos.csv`.
- `decisoes.csv`: decisões humanas registradas, no formato de `referencias/modelo-decisoes.csv`.

Os dois saem **só com dados reais** (o padrão é `demonstracao=false`).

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
                          │                                ▼
                          │        Detector por regras regras-gps-v1 (app/motor/regras.py)
                          │        evidência + resultado_gps
                          ▼                                │
            Detector proativo (app/motor/eventos.py)       │
            comboio · buraco · desvio → eventos.csv        │
            os de maior confiança → fila de triagem ───────┤
                                                           ▼
                                   Agente verificador (MODELO_VERIFICADOR)
                                   confiança + recomendação + justificativa
                                                           │
                                                           ▼
                        Portal React: painel, ranking, lista, detalhe ──► servidor decide
                        (decisão registrada → decisoes.csv)
```

- **Backend:** FastAPI + SQLModel (SQLite local ou Postgres), 1 worker de propósito: a sessão do WhatsApp vive só em memória.
- **Portal:** React + Vite + TypeScript + Tailwind + TanStack Query + Recharts, servido pelo mesmo container.
- **Deploy:** Dockerfile único na raiz (portal + API na porta 8000, dataset da SMTR baixado no build, calibração em cerca de 2 s na subida), no Easypanel, com Supabase (Postgres e Auth). Ver [`docs/DEPLOY.md`](docs/DEPLOY.md).
- **Contrato da API:** [`docs/API.md`](docs/API.md). Swagger em `/docs`.

## Fluxo agêntico e decisão humana

| Etapa | Quem faz | O que decide | Onde no código |
| --- | --- | --- | --- |
| 1. Atendimento | Agente Claude `claude-sonnet-5-5` (`MODELO_ATENDIMENTO`) | Entende o pedido, escolhe e chama as ferramentas reais (ponto mais próximo, linhas, previsão, ônibus próximos, registrar, consultar protocolo), pergunta o que falta e **pede confirmação ao cidadão** antes de registrar | `app/agente/atendimento.py`, `app/agente/ferramentas.py` |
| 2. Detecção | Regras determinísticas `regras-gps-v1` | Calculam a evidência no GPS (passou direto, demora, desvio, velocidade) e o resultado: confirma, sem evidência, inconclusivo ou não verificável | `app/motor/regras.py`, `app/motor/eventos.py` |
| 3. Triagem | Agente verificador `claude-haiku-5-5` (`MODELO_VERIFICADOR`), outro modelo | Lê só a evidência calculada (nunca o GPS bruto) e dá confiança, recomendação e justificativa. **Só recomenda** | `app/agente/verificador.py`, `app/servicos/verificacao.py` |
| 4. Decisão | **Servidor da Prefeitura**, no portal | Decide procedente (só confirmar ou enviar para fiscalização em campo), improcedente ou inconclusiva (arquivar); fica registrado se aceitou, rejeitou ou ajustou a recomendação. Nenhuma denúncia ou alerta vira procedente ou improcedente sem essa decisão | `portal/src/pages/DetalheDenuncia.tsx`, `app/api/portal.py` (exige token) |

- O detector e o verificador são **de natureza diferente** (regras sobre o GPS × modelo de linguagem), como pede o desafio: um não confere o próprio trabalho. O modelo é gravado em cada verificação e nas colunas `modelo_detector` e `modelo_triagem`. Não há fallback: toda recomendação gravada vem do modelo. Se a IA falhar (3 tentativas), a triagem fica pendente, e o servidor vê só a evidência do GPS até ela ser refeita (`scripts/importar_alertas.py` refaz as pendentes).
- Todo evento é **candidato**, com evidência e confiança, nunca apresentado como fato. Na dúvida, o resultado é "inconclusivo", nunca "improcedente".
- Cada passo fica rastreável: denúncia, verificação (modelo, evidência, confiança) e decisão (nome do servidor e horário).

| Papel | Modelo | Detalhe |
| --- | --- | --- |
| Atendimento | `claude-sonnet-5-5` | Conversa, classifica o tipo, extrai linha, veículo, hora e local, chama as ferramentas e confirma antes de registrar |
| Detector | `regras-gps-v1` | Passou direto; demora ou não passou contra o intervalo programado do GTFS (`frequencies.txt`); desvio (a mais de 250 m de todos os traçados da linha em 3 registros seguidos, depois de andar pelo menos 500 m); velocidade acima de 70 km/h em 2 trechos; identificação do veículo |
| Verificador (triagem) | `claude-haiku-5-5` | Confiança, recomendação e justificativa a partir da evidência |

## Os 3 níveis do desafio

| Nível | Como atendemos | Entrega |
| --- | --- | --- |
| 1. Previsão | O mesmo motor que responde no chat e no WhatsApp gera os CSVs oficiais | `previsoes-caso-principal.csv` (42.480 de 42.480 pedidos respondidos) e `previsoes-caso-adicional.csv` (226 de 226) |
| 2. Eventos | As mesmas regras rodam sob demanda (verificar uma denúncia) e em modo proativo (varrer a rede) | `eventos.csv`: 539 eventos candidatos dos dois sábados do caso principal (03 e 10/01/2026) (231 comboios, 182 buracos de intervalo, 126 desvios) + as denúncias verificadas do dia |
| 3. Triagem | Verificador por modelo de linguagem, diferente do detector por regras; os alertas de maior confiança e as denúncias passam por ele; o servidor decide no portal | `decisoes.csv`: só decisões reais do dia (o seed nunca entra) |
| Bônus GTFS-rt | Fora do escopo | |

### Como as entregas são montadas

```bash
# Nível 1: ver "Como reproduzir" abaixo (gera previsoes-caso-principal.csv e previsoes-caso-adicional.csv)
# Nível 2: eventos proativos do GPS do caso principal (03 e 10/01/2026)
python scripts/gerar_eventos.py                 # eventos.csv com os 539 candidatos
# Nível 3: leva os 20 alertas de maior confiança para a fila de triagem (rodízio entre os tipos)
python scripts/importar_alertas.py --top 20     # com DATABASE_URL do banco de produção
#   ... o servidor decide no portal (alertas e denúncias reais) ...
python scripts/montar_entrega.py                # eventos.csv = proativos + denúncias e alertas do banco; decisoes.csv
# sem acesso ao banco: baixe os dois CSVs pelos botões do painel e junte localmente
python scripts/montar_entrega.py --do-portal eventos-baixado.csv decisoes-baixado.csv
python scripts/validar_entrega.py               # confere o formato dos 4 arquivos
```

Cada linha de `decisoes.csv` aponta para um `id_evento` que existe em `eventos.csv` (`ev-NNNN` para alertas do GPS, `FO-XXXXXX` para denúncias). O `montar_entrega.py` lê o banco com `demonstracao=False`: decisões do seed nunca entram.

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

**Como funciona:** projeta a última posição válida do veículo no traçado da linha (GTFS) e soma o **tempo típico de cada trecho entre pontos consecutivos**, a mediana observada em 222.870 chegadas de sábados anteriores (inclui o tempo parado no ponto). A calibração da entrega tem 15.834 trechos. Sem fine-tuning: o "treinamento" é estatística por trecho, gravada em `var/calibracao.json`.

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
- Usada pela previsão (`Previsor.prever` em [`app/motor/previsao.py`](app/motor/previsao.py) e `scripts/gerar_previsoes.py`), pelas regras de verificação (`_da_linha` em [`app/motor/regras.py`](app/motor/regras.py), com `ref` = instante da verificação) e pelo detector proativo ([`app/motor/eventos.py`](app/motor/eventos.py), cada evento só com o que estava disponível em `detectado_em`).
- Testada em `tests/test_motor.py` e `tests/test_regras.py`.

**Nota honesta:** o detector tem uma trava de qualidade, `sem_tracado_por_linha` em [`app/motor/eventos.py`](app/motor/eventos.py), que mede a fração de ônibus de cada linha sem traçado no GPS. No `eventos.csv` histórico ela usa **o dia todo** (inclusive registros posteriores a `detectado_em`); ao vivo, só o que já chegou. Ela nunca cria evento: só suprime linhas com mais da metade dos ônibus sem traçado e baixa a confiança dos buracos de intervalo dessas linhas.

O ID do veículo não é usado como característica entre dias (os códigos `SA-`/`SB-` não correspondem ao histórico). `servico`, `stop_id` e `id_veiculo` são lidos como texto.

## Privacidade e anonimato

- Nenhuma tabela, resposta, log ou arquivo guarda telefone, wa_id (o identificador do WhatsApp) ou nome do cidadão, nem em hash.
- O wa_id só existe na sessão em memória do WhatsApp (por isso 1 worker). Reiniciar zera as conversas, não as denúncias.
- Se o cidadão escrever um telefone ou e-mail no relato, o sistema **apaga antes de gravar** (`remover_contatos` em `app/whatsapp/privacidade.py`).
- A localização da denúncia é guardada **arredondada** (3 casas decimais, cerca de 100 m), para não gravar a casa de ninguém.
- Logs mascaram números (`5521*****1234`). O cidadão acompanha a denúncia só pelo protocolo.
- A primeira mensagem avisa: "Sua denúncia é anônima: não guardamos seu número."
- **Serviço externo:** o texto das mensagens e o relato são enviados à **API da Anthropic** (Claude) para o atendimento e a triagem. O número do telefone e o wa_id não são enviados; se o cidadão digitar um contato na mensagem, esse texto chega à API (o sistema só apaga o contato antes de gravar a denúncia).

## Decisões testadas e descartadas

- **Fator de ritmo recente do veículo** (corrigir o tempo típico pela velocidade dos últimos minutos, pesos 0,5 e 1): **piorou** a precisão nos exemplos. Ficou no código, desligado (`MOTOR_FATOR_PESO=0`, em `app/motor/previsao.py`).
- **Fine-tuning:** descartado. Mediana por trecho é auditável, roda em segundos e generaliza para a rede inteira.
- **Mesmo modelo com outro prompt na triagem:** descartado; o detector é por regras e o verificador é outro modelo.

## Limitações (honestas)

- A **chegada observada** usada para calibrar e medir é calculada pela organização a partir do GPS, não é um registro físico de chegada.
- Cerca de **22% dos registros não casam com um traçado** do GTFS; nesses casos a previsão cai para linha reta × 1,3 na velocidade típica (como a linha de base) e a verificação sai **inconclusiva**, nunca improcedente.
- **Evento não é fato:** GPS com relógio errado, registro duplicado ou ônibus sem traçado geram resultado inconclusivo. Lotação, conservação e conduta o GPS não enxerga (`nao_verificavel`): só contam para a recorrência.
- A precisão de 78,6% é dos 5 exemplos; a nota dos casos principal e adicional é dos jurados.
- O detector proativo cobre comboio, buraco de intervalo e desvio. **Atraso** e **viagem que não saiu** não foram implementados. O `eventos.csv` histórico é dos dois sábados do caso principal (03 e 10/01/2026); o tempo até o alerta ao vivo (meta de 2 min) não foi medido.
- A previsão e a verificação ao vivo dependem da API pública de GPS da SMTR: se ela ficar fora ou atrasar, as duas ficam prejudicadas.
- A sessão de conversa fica só na memória de 1 processo (escolha de anonimato): não escala horizontalmente sem um armazenamento de sessão que também não guarde o número.
- "Me avise" e regularidade por linha ficaram para depois.
- WhatsApp: se o número estiver em modo de teste da Meta, só responde a telefones cadastrados; o chat web (`/chat`) roda o mesmo atendente, sem essa limitação. O WhatsApp Web e o Desktop não exibem os botões interativos (o texto vai sempre em mensagem simples).

## Como rodar local

```bash
python -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt   # Windows (.venv/bin/python no Linux/macOS)
git clone --depth 1 https://github.com/jucmaluco/builders-day-rio data/builders-day-rio
cp .env.example .env                                   # ANTHROPIC_API_KEY para os agentes; META_* para o WhatsApp
.venv/Scripts/python -m app.motor.calibracao           # gera var/calibracao.json
.venv/Scripts/python -m app.seed                       # denúncias de demonstração
.venv/Scripts/python -m uvicorn app.main:app --reload  # API em http://localhost:8000 (Swagger em /docs)
.venv/Scripts/python -m pytest -q                      # 211 testes automatizados (16h)
cd portal && npm install && npm run dev                # portal em http://localhost:5173
```

Ou tudo num container: `docker build -t olho-no-busao . && docker run -p 8000:8000 --env-file .env olho-no-busao`.

## Como a IA foi usada para construir

Todo o código foi escrito no dia com o **Claude Code**, com agentes do repositório (`.claude/agents/`): `dev` (implementação com testes), `revisor` (confere as regras do hackathon e o plano antes de cada marco, com relatórios em `docs/revisoes/`) e `apresentador` (roteiro e números com fonte, em `docs/apresentacao/`). Planos e contrato da API em `docs/`.

## O que veio pronto

- **Dados e scripts da organização** (`data/builders-day-rio/`, SMTR, Prefeitura do Rio de Janeiro): GPS histórico, chegadas observadas, GTFS, casos principal e adicional, exemplos, modelos de CSV e os scripts `avaliar_previsao.py`, `baseline_previsao.py`, `chegadas_observadas.py`, `baixar_gps.py` e `exemplo_juncao.py`.
- **Bibliotecas:** FastAPI, Uvicorn, SQLModel, httpx, pydantic-settings, Anthropic SDK, NumPy, psycopg; React, Vite, TypeScript, Tailwind, Recharts, TanStack Query, React Router, supabase-js.
- **Serviços:** Meta WhatsApp Cloud API, API da Anthropic (Claude), API pública de GPS da SMTR, Supabase (Postgres e Auth para o login dos servidores).
- **Todo o resto** (motor, regras, agentes, API, portal, infra e documentação) foi escrito no dia, **a partir das 10h de 28/11/2026**, com a ajuda do Claude Code. O histórico de commits mostra a evolução.
