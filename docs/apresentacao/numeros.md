# Números da apresentação, com fonte

Regra: **só entra no slide ou no README número que está nesta tabela, com fonte ou comando.** `[A PREENCHER]` = ainda não existe; não invente nem arredonde para cima. Fonte dos dados de mobilidade: "SMTR, Prefeitura do Rio de Janeiro".

Atualizado: 28/11/2026, por volta de 13h30.

## Contexto do problema

| Número | Valor | Fonte |
| --- | --- | --- |
| Passageiros por dia no transporte municipal do Rio | cerca de 3 milhões | `data/builders-day-rio/mobilidade/README.md`, linha 17 (SMTR, Prefeitura do Rio de Janeiro) |
| Registros de GPS no caso principal | 1,8 milhão (sábado A: 910.409 de 4.103 veículos; sábado B: 889.361 de 4.112) | `mobilidade/README.md`, tabela dos casos |
| Registros sem traçado (`shape_id` válido) | 22% | `mobilidade/DADOS.md` e `README.md` ("Veículos sem traçado") |
| Registros repetidos (mesmo veículo e horário) | cerca de 4% | `mobilidade/README.md` |
| Custo da dor para o cidadão / para a SMTR (tempo, dinheiro) | [A PREENCHER] | precisa de fonte pública; senão, não use |

## Nível 1: previsão de chegada

| Número | Valor | Fonte / comando |
| --- | --- | --- |
| Pedidos respondidos no caso principal | 42.480 de 42.480 (100%, 0 em branco) | `previsoes-caso-principal.csv` × `caso-principal/pedidos-de-previsao.csv` (`wc -l`; `python scripts/validar_entrega.py`) |
| Pedidos respondidos no caso adicional | 226 de 226 (100%, 0 em branco) | `previsoes-caso-adicional.csv` |
| Chegadas no histórico usadas para calibrar | 222.870 (07/11: 73.044; 14/11: 78.438; 21/11: 71.388) | contagem das linhas de `historico/chegadas-observadas-*.csv.gz`; bate com `mobilidade/README.md` |
| Trechos entre pontos calibrados (entrega) | 15.834 | `python -m app.motor.calibracao` (imprime o total; grava `var/calibracao.json`) |
| Dentro de 2 min nos 5 exemplos, calibrando só com 07 e 14/11 | **78,6%** no total (3.295 de 4.193 pedidos com resposta conhecida). 629: 82,0% (950/1.158) · 557: 79,4% (842/1.061) · 483: 65,7% (465/708) · 867: 88,2% (711/806) · 863: 71,1% (327/460) | Reproduzido às 13h30 com o código do `main` (`f301360`), `MOTOR_FATOR_PESO` desligado. Comandos: README, "Como reproduzir" (`app.motor.calibracao` com 07 e 14 → `scripts/gerar_previsoes.py` → `avaliar_previsao.py` da organização) |
| Linha de base oficial nos 5 exemplos | 629: 45,2% · 557: 38,3% · 483: 26,1% · 867: 46,9% · 863: 42,6% | `exemplos/linha-*/guia.md`, tabela "Dentro de 2 minutos" |
| Referências do caso principal | linha de base 41,4%; regra de bolso 46,0% | `mobilidade/README.md` |
| Linha de base do caso adicional | 29,0% | `mobilidade/README.md`, tabela dos casos |
| Meta da Prefeitura | 90% com erro de até 2 min | `mobilidade/README.md` |
| Fator de ritmo recente (pesos 0,5 e 1) | piorou nos 5 exemplos; desligado | comentário de `FATOR_PESO` em `app/motor/previsao.py`. Valores exatos: [A PREENCHER se for citar] |
| Nota nos casos principal e adicional | [não temos] | calculada pelos jurados; **não** cite número |

## Nível 2: eventos

| Número | Valor | Fonte / comando |
| --- | --- | --- |
| Eventos candidatos em `eventos.csv` (detector proativo, sábados 03 e 10/01/2026 do caso principal) | 539 | `python scripts/gerar_eventos.py` |
| Eventos por tipo | 231 comboios, 182 buracos de intervalo, 126 desvios (atraso e viagem que não saiu: não implementados) | idem |
| Tempo até o alerta (meta 2 min) | [A PREENCHER] | só com o GPS ao vivo funcionando |
| Limiares das regras `regras-gps-v1` | desvio: a mais de 250 m de todos os traçados da linha em 3 registros seguidos, depois de andar pelo menos 500 m; velocidade: acima de 70 km/h em 2 trechos; demora: intervalo real contra o programado (`frequencies.txt`) | `app/motor/regras.py` |

## Nível 3: triagem

| Número | Valor | Fonte / comando |
| --- | --- | --- |
| Denúncias reais recebidas no dia | **31** na fila: 11 denúncias de cidadãos + 20 alertas do GPS. Decididas: 25 procedentes, 2 improcedentes, 4 arquivadas; **9 viraram ação de fiscalização em campo** | banco de produção (Supabase), `demonstracao = false`, às 17h22 de 28/11 |
| Concordância IA × servidor (meta 85%) | **80,6%** (25 de 31 decisões aceitaram a recomendação; 6 ajustadas), abaixo da meta. Às 17h22 | `decisoes.csv`, **só decisões reais do dia**, nunca as de demonstração |
| Modelos | detector `regras-gps-v1`; verificador `claude-haiku-5-5`; atendimento `claude-sonnet-5-5` | `app/motor/regras.py` (`MODELO_DETECTOR`), `app/config.py` |

## Engenharia

| Número | Valor | Fonte / comando |
| --- | --- | --- |
| Testes automatizados | **232** às 17h22 | `python -m pytest -q` |
| Calibração na subida do container | cerca de 2 s | comentário do `Dockerfile` |
| Linhas e pontos do GTFS | [A PREENCHER se for citar] | `referencias/gtfs_schedule.zip` |

## Nota sobre o 78,6%

Reproduzido às 13h30 com o código atual: os mesmos números do commit `cb4d256`. Atenção: os arquivos antigos em `var/val/*.csv` (12h17) são de uma rodada de teste e dão números menores; não use. Se o motor mudar antes do envio, rode de novo o "Como reproduzir" e atualize esta tabela, o README e o slide 10.
