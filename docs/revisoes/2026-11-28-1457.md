# Revisão de marco: 28/11/2026, 14h57 (envio às 17h30, faltam 2h33)

Revisor. Base: `main` em `562c45f`, igual a `origin/main`. Li por inteiro as regras oficiais (`data/builders-day-rio/README.md`, `mobilidade/README.md`), `docs/REGRAS.md`, o README, os 3 arquivos de `docs/apresentacao/`, o status de `docs/PLANO.md` e `docs/revisoes/seguranca-ultima.md`. O `.env` não foi lido.

## 1. Veredito

**Ainda não pode entregar.** O README tem 15 `[PREENCHER]`, incluindo o link do deploy (E6/R8, desclassifica). O `decisoes.csv` não existe, e o caminho para gerá-lo a partir do banco de produção não foi ensaiado. O código está ok: regra de corte, nada de dado fixo, formato dos CSVs, 185 testes passando.

## 2. Bloqueadores [DQ]

| ID | Problema | Evidência | Correção |
| --- | --- | --- | --- |
| E6, R8, T1 | Não há link do deploy nem exemplo com URL no README. Não consegui testar o deploy: a URL não está no repositório | `README.md:12`, `:20`, `:22`, `:75`, `:89`, `:100-101` com `[PREENCHER: https://...]`; `PLANO.md:21` com "Deploy público [A PREENCHER]" | Pôr a URL real e testar `/health`, `/chat` e o portal numa aba anônima, de outra rede |
| R1, R2 | Nome do time e integrantes em branco | `README.md:9-10` | Preencher. Se as colegas não commitaram, o README precisa dizer o papel de cada uma (os 32 commits são todos da Elaine) |
| E6 (condicional) | O portal inteiro pede token ao abrir (`Layout.tsx:45-62`). A regra permite login, mas só com o acesso "enviado aos jurados por um canal privado" (README oficial, "Deploy"). Hoje não há canal definido | `README.md:93` ("token [PREENCHER: enviado aos jurados por canal privado]"); `docs/API.md:13` | Perguntar agora à organização por onde mandar o token (campo do formulário, mentor). O README tem de dizer que os passos 1 e 2 (chat) não pedem login. Plano B, se não houver canal: leitura sem token mostrando só `demonstracao=True`, como a revisão de segurança sugeriu (achado 1) |
| D9, E7 (procedimento) | O `montar_entrega.py` lê o banco por `DATABASE_URL` e **sobrescreve** o `eventos.csv` da raiz. Se o Postgres for interno do painel, o script roda dentro do container e os CSVs ficam lá, fora do git | `scripts/montar_entrega.py:7`, `:38-44`; `docs/DEPLOY.md:22` (Postgres interno) | Ensaiar **agora**, com 1 decisão real, o caminho container → repositório (console: `python scripts/montar_entrega.py && cat decisoes.csv`, ou Postgres acessível de fora). Não deixar para 16h45 |

Também verifiquei, e está ok:

- **E1:** 32 commits, o primeiro em `2026-11-28 11:47:24 -0300`; `.git` criado às 11:17:54.
- **E5:** remoto `github.com/elaineguimaraes/olho-no-busao`.
- **D1:** `app/motor/gps.py:67-69` (`r.t < T and r.m < T`), usado em `previsao.py:115`, `scripts/gerar_previsoes.py:51`, `regras.py:70` e `:155`, `aovivo.py:116` e `:246`. A ressalva do `sem_tracado` com dado futuro está declarada em `README.md:229`.
- **D2, D4:** a única URL da API está em `aovivo.py:37`, só para o minuto atual.
- **D9:** o `validar_entrega.py:124-125` recusa decisões de demonstração; os exports usam `demonstracao=False` por padrão (`portal.py:144`, `:149`).
- **Sem fallback:** `verificador.py:116-125` faz 3 tentativas e deixa a triagem pendente; `dispatcher.py:28` manda só o aviso de instabilidade; `decisoes_csv` pula decisão sem triagem (`exportar.py:82`).
- **Token fraco:** a API não sobe em produção com token fraco (`main.py:18-25`).
- **Entregas:** `pytest -q` dá **185 passed**. `validar_entrega.py` mostra principal 42.480/42.480, adicional 226/226, `eventos.csv` com 539 e "OK, formato aceito". Avisos: 38 previsões a mais de 60 min e `decisoes.csv: não encontrado`.

## 3. Riscos de nota

| Critério | Nota | Por quê | Ação que sobe 1 ponto |
| --- | --- | --- | --- |
| Impacto Real (×6) | 3 | 78,6% nos exemplos contra 26 a 47% da linha de base. Ainda sem deploy confirmado e sem denúncia real decidida. O custo da dor está em branco (`README.md:31`) | Deploy no ar + 15 a 20 decisões reais com a concordância medida |
| Fluxo Agêntico (×4) | 3 | O agente escolhe entre 6 ferramentas reais e pede confirmação; o verificador é outro modelo; o humano decide e fica registrado. Porém `texto_sugerido` sai sempre vazio (`exportar.py:87`), e o desafio pede "se vale avisar o público e com que texto" | O verificador devolver `texto_sugerido` e `avisar_publico`, preenchidos no CSV |
| Produto (×3) | 2 | O jurado não tem link. O portal pede token sem que ele saiba de onde vem. O export "no navegador" dá 401 (`README.md:98-103`; `portal.py:143`, `:148` exigem token) | URL + token pelo canal + README coerente com o token |
| Engenharia (×3) | 3 | Dado sujo tratado, regra de corte num lugar só, sem fallback, 185 testes, travas de segurança. Docstring desatualizada em `portal.py:3` ("Leituras abertas") | Corrigir a docstring e o T8 do `eventos.csv` (abaixo) |
| Ideia (×2) | 3 | Cruzar a denúncia com o GPS é um bom ângulo, mas o cruzamento denúncia + alerta no mesmo trecho não existe no código | Só falar disso como próximo passo |
| Apresentação (×2) | 2 (projetada) | O roteiro ainda soma 5min40 e tem itens de próximo passo como prontos (seção 5) | Cortar para 5min15 e fazer a demo ao vivo |

Outro ponto (T8): o `eventos.csv` continua com descrição em tom de fato, e o `ev-0001` é um comboio com "0 s de diferença", provável duplicata de GPS (`eventos.csv:2`). Prefixar com "Possível" e descartar comboios com menos de 5 s, se der tempo.

## 4. Divergências entre o plano e as regras oficiais

- **Status desatualizado:** `PLANO.md:6-21` é das 13h e ainda traz agente, verificador, detector e portal como "em andamento".
- **Nível 3:** o desafio pede texto sugerido para o público (`mobilidade/README.md:35`), e a coluna sai vazia.
- `docs/REGRAS.md` está coerente com as regras oficiais.

## 5. Apresentação

| Arquivo / trecho | Problema | Correção |
| --- | --- | --- |
| `roteiro-base.md:3` e os tempos dos slides 1 a 13 | Soma de 340 s (5min40). O texto pede para cortar 10 s, o que deixa no limite de 5min30 | Cortar de fato para 5min15 ou menos (slide 5 de 40 para 25 s) |
| Slide 9: "ao lado da **regularidade medida pelo GPS**" | Regularidade é próximo passo (`README.md:67`) | Tirar |
| Slide 12: "num container com HTTPS" | Não verificado | Só depois de abrir o link |
| Slide 12, `numeros.md:54`, `README.md:270`: "176 testes" | Hoje são **185** | Atualizar os três |
| Slide 11: "Duas IAs diferentes: uma regra detecta" | Regra não é IA. Um jurado pode questionar | "Regras detectam, uma IA avalia, a pessoa decide" |
| Slides 6, 7, 9 e 13: prints, QR e link `[A PREENCHER]` | Faltam | Tirar os prints depois do deploy |
| Slide 10, Nível 3 `[A PREENCHER]%` | Só com decisões reais (o validador imprime a concordância) | Rodar o `validar_entrega.py` depois do `montar_entrega.py` |
| Roteiro e `funcionalidades.md` | Não dizem que o portal pede token nem como a demo entra (token já salvo no navegador da apresentação) | Incluir uma linha na preparação da demo |
| `funcionalidades.md` e `numeros.md` | Não citam o "sem fallback" nem as travas de segurança; `numeros.md:5` está "atualizado às 13h30" | Opcional: uma linha no slide 11 ("se a IA falhar, a triagem fica pendente: nenhuma resposta inventada") |

## 6. Ações até 17h30 (em ordem)

| Hora | Dono | Ação |
| --- | --- | --- |
| até 15h15 | Elaine | Deploy final com `APP_ENV=prod`, `GPS_MODO=aovivo` e token forte. URL no README (todas as ocorrências). Testar o `/chat` numa aba anônima, de fora da rede do time |
| até 15h15 | Elaine | Perguntar à organização qual canal privado usar para o token. Ajustar `README.md:22`, `:89-103`: o portal pede o token ao abrir, os passos 1 e 2 não pedem, e o export é pelo botão do painel (o link direto dá 401) |
| até 15h30 | Elaine | No container: `python scripts/importar_alertas.py --top 20`. Fazer **1 decisão de teste** e ensaiar `montar_entrega.py` → copiar `eventos.csv` e `decisoes.csv` para o repositório → `validar_entrega.py` |
| até 15h45 | Pessoa 4 | `roteiro-base.md`: 5min15, tirar a regularidade do slide 9, 185 testes, corrigir o slide 11. Também `numeros.md:54` e `README.md:270` |
| até 16h | Elaine | README: time, integrantes, WhatsApp (número ou "use o chat web"), `:31` custo da dor (qualitativo, ou apagar o `[PREENCHER]`), `:259` |
| 16h-16h40 | Time | 15 a 20 denúncias reais pelo chat (ao vivo) + decidir os 20 alertas no portal, com o nome de quem decide |
| 16h45 | Elaine | `montar_entrega.py` e `validar_entrega.py`; commit de `eventos.csv` e `decisoes.csv`; concordância em `numeros.md` |
| 17h | Pessoa 4 | Prints da demo; `[A PREENCHER]` zerados nos 3 arquivos |
| 17h10 | Time | `pytest -q`, `npm run build`, `grep -n PREENCHER README.md` vazio, link do deploy numa aba anônima, enviar o formulário até 17h20 |
| se sobrar | Pessoa 3 | `texto_sugerido` no verificador; "Possível ..." e filtro de 5 s no comboio; atualizar o status do `PLANO.md`; docstring de `portal.py:3` |

## 7. Para o apresentador

**Confirmado nesta revisão (pode usar):**

- **185 testes automatizados passando.** Fonte: `.venv/Scripts/python -m pytest -q` às 14h57, `562c45f`.
- **42.480/42.480 e 226/226 pedidos respondidos; 539 eventos candidatos** (231 comboios, 182 buracos, 126 desvios). Fonte: `scripts/validar_entrega.py` e `cut -d, -f3 eventos.csv | sort | uniq -c`, às 14h57.
- **78,6% dentro de 2 min nos 5 exemplos**, confirmado na revisão das 13h38. O motor de previsão não mudou desde então: os commits depois disso não tocam em `app/motor/previsao.py` (não rodei de novo).
- **Sem resposta inventada:** se o modelo falhar 3 vezes, a triagem fica pendente (`app/agente/verificador.py:116-125`), e o WhatsApp manda só um aviso de instabilidade (`app/whatsapp/dispatcher.py:28`).
- **Nenhum dado sai sem token:** o portal e os exports exigem o token. A consulta pública de protocolo devolve só a situação (`app/api/portal.py:96-101`, `docs/API.md:13-15`). Em produção, a API não sobe com token fraco (`app/main.py:18-25`).

**Ainda não pode afirmar:**

- Que está "no ar", com HTTPS ou no WhatsApp para qualquer pessoa (o deploy não foi verificado, e o tipo do número da Meta também não).
- Concordância IA x servidor e número de denúncias reais (ainda não existem).
- Tempo até o alerta, "me avise", regularidade, atraso e viagem que não saiu.
- Que a IA sugere o texto do aviso ao público (`texto_sugerido` sai vazio).
