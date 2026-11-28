# Revisão de marco: 28/11/2026, 13h38 (envio às 17h30, faltam cerca de 3h50)

Revisor. Base: `main` em `61d68fe`, sincronizado com `origin/main`. Fontes lidas por inteiro: `data/builders-day-rio/README.md`, `data/builders-day-rio/mobilidade/README.md`, `docs/REGRAS.md`, `docs/PLANO.md`, `README.md`.

## 1. Veredito

**Ainda não dá para entregar.** Não existe deploy público e o README está cheio de `[PREENCHER]` (E6/R8 desclassificam). O código passa: regra de corte, formato dos CSVs, anonimato, sem segredo no git, commits depois das 10h. Há também uma armadilha: o `decisoes.csv` exportado do jeito padrão inclui decisões inventadas pelo seed.

## 2. Bloqueadores [DQ]

| ID | Problema | Evidência | Correção |
| --- | --- | --- | --- |
| E6, E8, W2, T1 | Não existe deploy público confirmado | `README.md:12` e `:35`, `:42` com `[PREENCHER: https://...]`; `docs/DEPLOY.md` só traz `https://<DOMINIO>` | Subir o `Dockerfile` da raiz agora, com `GPS_MODO=aovivo`, `ANTHROPIC_API_KEY` e `PORTAL_ADMIN_TOKEN` forte. Testar `/health`, `/api/chat` e o portal de outra rede/celular. Prazo: 15h |
| R1, R2, R4, R8 | Itens obrigatórios do README em branco: nome do time, integrantes, custo da dor, link e exemplo de teste | `README.md:9-13`, `:22`, `:33-45`, `:171` | Preencher. O custo (R4) pode ser qualitativo, sem número sem fonte |
| D9, E7, T7 | `/api/exportar/decisoes.csv` sem parâmetro **inclui as decisões do seed** (operadores fictícios, 88% "aceitou", que dá a meta de 85% de presente). O validador não barra isso | `app/api/portal.py:147` (`demonstracao=None`); `app/servicos/exportar.py:41-45`; `app/seed.py:196-210`; `scripts/validar_entrega.py:119-128` não olha `modelo_triagem=="demonstracao"` | Padrão `demonstracao=False` nos dois exports; o validador recusa `modelo_triagem=demonstracao` ou justificativa com `[demonstração]`. Exportar só depois de apagar o seed ou com `?demonstracao=false` |
| E7 (condicional) | Se o deploy rodar com `GPS_MODO=replay`: (a) o aviso de horário simulado depende do modelo lembrar de repetir; (b) o portal e o chat não mostram relógio simulado; (c) uma denúncia **real** é verificada contra o GPS de 21/11 e o verificador nem sabe que é replay | `app/agente/atendimento.py:30` ("Se a ferramenta trouxer aviso, repita"); `portal/src/pages/Chat.tsx` sem "simulado"; `app/servicos/verificacao.py:55-57` (o aviso vai só para `evidencia`); `app/agente/verificador.py:189-196` (`_mensagem` usa `achado.evidencia` sem o aviso) | Usar `GPS_MODO=aovivo` no deploy. Se o replay for necessário: código anexa o aviso à resposta (não o modelo), selo de relógio simulado no portal, e denúncia real em replay sai `inconclusiva` |

Formato (não desclassifica, mas anula o Nível 3): quando o `decisoes.csv` for exportado, **o validador vai reprovar**. O `id_evento` das decisões é o protocolo (`FO-...`, `exportar.py:1`), e o `eventos.csv` da raiz só tem `ev-0001...` (`validar_entrega.py:124-126`).

## 3. Verificações feitas

| ID | Resultado | Evidência |
| --- | --- | --- |
| E1 | OK | 10 commits, o primeiro em `2026-11-28 11:47:24 -0300`. `.git` criado às `11:17:54`. O repositório no GitHub foi criado às `2026-11-28T14:37:57Z` (11h37 BRT), consultado pela API pública. **Risco de leitura:** um só autor, e o motor com os CSVs caiu num commit único às 12h48 (1h depois do primeiro). As colegas do portal devem commitar com o próprio nome, em commits pequenos |
| E4 | 13h38. O cronograma está adiantado nos itens 3 a 6 e **atrasado no deploy** (era para 12h30) | `date`; `docs/PLANO.md:116-124` |
| E5 | OK, público | `origin https://github.com/elaineguimaraes/olho-no-busao.git`, `"visibility": "public"` |
| Segredos | OK | varredura do `git log -p` por `sk-ant`, token `EAA...` e URL com senha: só os exemplos de `.env.example`. **Atenção:** `app/config.py:16` traz `portal_admin_token="troque-me"` como padrão. Se faltar no deploy, qualquer pessoa decide no portal |
| D1 | **OK** | `app/motor/gps.py:67-69` (`r.t < T and r.m < T`); previsão em `previsao.py:115` e `scripts/gerar_previsoes.py:51`; regras em `regras.py:70` (`_da_linha`) e `:155`; eventos em `eventos.py:100` (`disponivel_em = max(t, m)`), `:138`, `:166-167`, `:200`; ferramentas em `ferramentas.py:123` e `:159`; verificação com `ref=T` em `verificacao.py:60,67`; ao vivo e replay em `aovivo.py:116`, `:246`. Os exemplos passam de `feita_em`, então o filtro está de fato em uso |
| D1 (nuance) | Ressalva para os jurados | `eventos.py:219-228` e `:241-246`, `:143`: `sem_tracado_por_linha` usa o arquivo **inteiro**, inclusive registros posteriores a `detectado_em`, para descartar linhas e baixar a confiança. Não cria evento com dado futuro, mas a confiança usa dado futuro. Calcular com `r.m < detectado_em` ou declarar no README |
| D2, D4 | OK | A única URL da API é `aovivo.py:37`, que só busca os minutos de agora (`:166-190`), a 0,3 s por página. Nada busca os casos principal ou adicional |
| D3, D6, D7 | OK | calibração por par de pontos (`calibracao.py:29-35`); `csv.DictReader` mantém o texto; validação só com 07 e 14/11 (reproduzida abaixo) |
| D8 | OK, com 2 observações | Sem telefone ou wa_id em `models.py`, `schemas.py` ou `infra/schema-postgres.sql`; `remover_contatos` em `denuncias.py:176`; logs com `mascarar_telefone` (`dispatcher.py:130,142`, `webhook.py:65`, `meta.py:38,62`). (1) `Denuncia.latitude/longitude` (`models.py:79-80`) grava a localização que o cidadão compartilhou, que pode ser a casa dele: trocar pela do ponto ou arredondar. (2) O texto do cidadão vai para a API da Anthropic (não fica gravado): declarar no README |
| T2, T3, T4 | OK | `validar_entrega.py`: principal com 42.480 de 42.480 respondidos, adicional com 226 de 226, `eventos.csv` com 539. Avisos: 38 previsões com mais de 60 min e `decisoes.csv` ausente. "OK, formato aceito." |
| T5, T7 | Faltando | Não existe `decisoes.csv` e não há decisão real registrada |
| T6 | OK no código | detector `regras-gps-v1` (`regras.py:20`), triagem `MODELO_VERIFICADOR=claude-haiku-5-5`, fallback gravado como `regra-fallback` (`verificador.py:148`). Ambos ficam em `Verificacao` |
| T8 | Fraco | `eventos.csv` com `descricao` em tom de fato ("Dois veículos da linha 2336 ... com 0 s de diferença"). O `ev-0001` com 0 s parece duplicata de GPS. Prefixar "Possível ..." e filtrar diferença < 5 s |
| Testes | OK | `pytest -q`: 160 passed |
| Nível 3 x desafio | Lacuna | O desafio pede triagem **de cada alerta**. Os 539 eventos proativos não passam pelo verificador: só as denúncias passam |

## 4. Riscos de nota

| Critério | Nota hoje | Por quê | Ação que sobe 1 ponto |
| --- | --- | --- | --- |
| Impacto Real (x6) | 3 | 78,6% nos exemplos (reproduzido), contra 26 a 47% da linha de base e 46% da regra de bolso. Ainda sem deploy, sem denúncia real decidida e sem custo da dor | Deploy com GPS **ao vivo** e 15 ou mais denúncias reais decididas, com a concordância medida |
| Fluxo Agêntico (x4) | 3 | O agente de atendimento escolhe as ferramentas (6 reais) e pede confirmação; o verificador é outro modelo; tudo fica rastreável em `Verificacao`. Falta a decisão humana funcionando e os alertas proativos não têm triagem | Portal com decisão + `decisoes.csv` real + verificador nos 20 eventos de maior confiança (com `id_evento` ligado) |
| Produto (x3) | 2 | O jurado não consegue começar: sem link, "Como testar" em `[PREENCHER]` | Link e um roteiro de 3 passos no topo do README, com a entrada exata e onde ver o resultado |
| Engenharia (x3) | 3 | Trata relógio errado, duplicados e falta de traçado (sai `inconclusiva`); 160 testes, CI, resultado reproduzível. Ressalva do `sem_tracado` futuro; 1 worker com sessão em memória | Corrigir a nuance do D1 e mostrar no README a tabela de limpeza (`stats` do `ler_gps`) |
| Ideia (x2) | 3 | Cruzar a denúncia do cidadão com o GPS é um ângulo bom, mas o "denúncia + evento = confiança alta" (`PLANO.md:91`) não existe | Implementar ou mostrar esse cruzamento num caso |
| Apresentação (x2) | 2 (projetada) | O roteiro estoura o tempo e usa print no lugar de demo ao vivo (seção 6) | Cortar para 5min15 e fazer demo ao vivo do chat web e da decisão no portal |

## 5. Divergências entre o plano e as regras oficiais

- **Nível 3:** o `PLANO.md:53` triagem denúncias. O desafio (`mobilidade/README.md:35`) pede triagem de **alertas**. As decisões precisam apontar para linhas do `eventos.csv` entregue. Opções: juntar ao `eventos.csv` da raiz as linhas de `/api/exportar/eventos.csv?demonstracao=false`, ou triar uma amostra dos eventos proativos.
- **Status desatualizado:** `PLANO.md:6-21` (13h) ainda traz agente, verificador e eventos como "em andamento". O deploy (12h30) está atrasado.
- **Tipos de evento:** o plano e o slide 5 citam "atraso" e "viagem que não saiu", mas `eventos.py` só detecta buraco, comboio e desvio.
- **Limiar de desvio:** `README.md:147`, `numeros.md` e o slide 8 dizem "andando a mais de 500 m de todos os traçados". O código usa **mais de 250 m** de todos os traçados, em 3 registros seguidos, depois de andar 500 m (`regras.py:26-28`). No evento proativo, o afastamento máximo é de 500 m ou mais (`eventos.py:36`).
- `docs/REGRAS.md` está coerente com as regras oficiais. Não achei divergência.

## 6. Apresentação

Material encontrado: `docs/apresentacao/numeros.md` e `roteiro-base.md`. **Não existem** `slides.md` nem `roteiro.md`.

| Arquivo / trecho | Problema | Correção |
| --- | --- | --- |
| `roteiro-base.md`, tempos dos slides 1 a 13 | Soma: 10+30+15+30+40+35+35+30+30+25+20+20+20 = **340 s (5min40)**, acima do teto de 5min30 | Cortar 25 s ou mais (slide 5 de 40 para 25 s, slide 12 de 20 para 10 s) |
| Slides 6 e 7: "print ou vídeo curto" | A rubrica pede demo **ao vivo**, e o README indica o chat web | Demo ao vivo do chat web e da decisão no portal; print só como plano B |
| Slide 5: "Regularidade", "Me avise"; slide 9: "regularidade medida pelo GPS" | Não iniciados (`PLANO.md:20`) | Selo "Próximo passo" ou tirar |
| Slide 5: detector de "atraso" e "viagem que não saiu" | Não implementados | Listar só buraco, comboio e desvio |
| Slide 8: "Desvio: mais de 500 m" | Diferente do código (ver seção 5) | "Mais de 250 m do trajeto, por 3 registros seguidos, andando" |
| Slide 10, Nível 2 `[A PREENCHER]` / `numeros.md` "Eventos detectados" | Já existe: 539 (182 buracos, 231 comboios, 126 desvios), todos **candidatos** | Atualizar `numeros.md` com a fonte `validar_entrega.py` + `cut -d, -f3 eventos.csv \| sort \| uniq -c` |
| `numeros.md`, "Testes automatizados 102" | Hoje são 160 | Atualizar |
| Slide 10, Nível 3 / print do painel | O toggle de demonstração vem ligado por padrão (`portal/src/lib/demonstracao.ts:11`), então a concordância do painel inclui o seed (88% inventado) | Só citar a concordância com o toggle desligado e decisões reais |
| Slide 12: "num container com HTTPS" | Não verificado | Só depois do deploy |
| Slide 4: "aceita, rejeita ou ajusta" x `README.md:45` "aceitar, rejeitar" | Incoerência pequena (o portal prevê `ajustou`) | Alinhar o README |

## 7. Ações em ordem (até 17h30)

1. **[Elaine, até 15h]** Deploy público pelo `Dockerfile`, com `GPS_MODO=aovivo`, `PORTAL_ADMIN_TOKEN` forte e `APP_ENV=prod`, `META_APP_SECRET` e a chave da Anthropic. Testar de fora da rede do time.
2. **[Elaine, junto]** Confirmar se o número da Meta é de teste (W1). Se for, o README manda o jurado para o chat web.
3. **[Pessoa 3/4, até 15h]** `app/api/portal.py:142,147`: padrão `demonstracao=False` nos exports. `scripts/validar_entrega.py`: recusar `modelo_triagem=demonstracao` e `[demonstração]`.
4. **[Pessoa 3/4, até 15h30]** Ligar `decisoes.csv` ao `eventos.csv`: o script final junta os eventos proativos com as linhas de denúncia (`FO-...`) de `/api/exportar/eventos.csv?demonstracao=false`. De preferência, triar também os 20 eventos proativos de maior confiança.
5. **[Pessoa 2, até 16h]** Portal: decisão funcionando com token e selo **Demonstração**. Na tela de chat e no topo, mostrar "GPS ao vivo" ou "Horário simulado HH:MM" (dá para expor `aovivo.estado()` no `/health`).
6. **[Time, 16h-16h45]** Uma pessoa do time registra 15 a 20 denúncias **reais** pelo chat web (ao vivo) e decide no portal com o próprio nome. Exportar `decisoes.csv` e rodar `validar_entrega.py`.
7. **[Elaine, até 16h45]** README: preencher time, integrantes, custo da dor (R4), deploy, "Como testar" com a entrada exata, limitações do WhatsApp, e declarar o envio do texto à Anthropic.
8. **[Pessoa 3]** `app/motor/eventos.py:241`: calcular `sem_tracado` só com registros disponíveis em `detectado_em`, ou declarar no README. Regerar o `eventos.csv`.
9. **[Pessoa 3]** `eventos.py:146,176`: descrição começando com "Possível buraco/comboio/desvio"; descartar comboio com diferença < 5 s (provável duplicata).
10. **[Elaine]** `app/agente/atendimento.py` e `app/api/chat.py`: em replay, o código anexa o aviso, sem depender do modelo. `verificacao.py`: denúncia real em replay sai `inconclusiva`.
11. **[Elaine]** `app/agente/ferramentas.py:178-186`: gravar a coordenada do ponto (ou arredondada), não a localização do cidadão.
12. **[Pessoa 4]** `roteiro-base.md`: cortar para 5min15 ou menos, demo ao vivo, tirar regularidade, "me avise", atraso e viagem que não saiu, e corrigir o limiar de desvio.
13. **[Pessoa 4]** `numeros.md`: 539 eventos por tipo e 160 testes. Os dois hashes citados existem (`cb4d256`, `f301360`).
14. **[Elaine]** `README.md:147`: corrigir a descrição do desvio (250 m + 3 registros + andou 500 m).
15. **[Time, 17h]** Rodar `pytest -q`, `npm run build` e `validar_entrega.py`, e reabrir o link do deploy numa aba anônima antes de enviar o formulário.

## 8. Para o apresentador

**Confirmado nesta revisão (pode usar):**

- **78,6% dentro de 2 min nos 5 exemplos** (3.295 de 4.193). Por linha: 629 com 82,0% (950/1.158), 557 com 79,4% (842/1.061), 483 com 65,7% (465/708), 867 com 88,2% (711/806), 863 com 71,1% (327/460). Fonte: rodei de novo às 13h38 a calibração só com 07 e 14/11 (13.901 trechos), `scripts/gerar_previsoes.py` e o `avaliar_previsao.py` da organização. Os números batem com `numeros.md`.
- **Até 5 min à frente, de 94,7% a 98,9% dentro de 2 min** nas 5 linhas (mesma saída do `avaliar_previsao.py`, faixa "até 5 min à frente").
- **42.480 de 42.480 e 226 de 226 pedidos respondidos**, formato aceito. Fonte: `python scripts/validar_entrega.py`.
- **539 eventos candidatos**: 182 buracos de intervalo, 231 comboios e 126 desvios, cada um com evidência, confiança e `modelo_detector=regras-gps-v1`. Fonte: `eventos.csv` (`cut -d, -f3 eventos.csv | sort | uniq -c`).
- **160 testes automatizados passando.** Fonte: `pytest -q` às 13h38 (`61d68fe`).
- O aviso "Sua denúncia é anônima: não guardamos seu número." está no código (`app/whatsapp/dispatcher.py:33`, `app/agente/atendimento.py:37`).
- Modelos diferentes: detector `regras-gps-v1` e triagem `claude-haiku-5-5`, gravados em cada verificação (`app/models.py:95-98`).

**Não pode afirmar ainda:**

- Que está "no ar", "com HTTPS" ou "no WhatsApp para qualquer pessoa": não há deploy confirmado, e o número da Meta não foi verificado.
- Concordância IA x servidor e número de denúncias reais: não existem. Nunca use o painel com o toggle de demonstração ligado.
- Tempo até o alerta (meta de 2 min): não medido.
- Regularidade por linha, "me avise", detecção de atraso e de viagem que não saiu: não implementados.
- Nota dos casos principal e adicional: só os jurados calculam.
- Desvio "a mais de 500 m": está errado. O critério é mais de 250 m, 3 registros seguidos, depois de andar 500 m.
