# Revisão de conformidade: 28/11/2026, 15h28 (envio às 17h30, faltam 2h02)

Revisor. Base: `main` em `11a088e`, limpo. Li por inteiro as regras oficiais (`data/builders-day-rio/README.md` e `mobilidade/README.md`) e `docs/REGRAS.md`. Olhei o diff desde a última revisão (`562c45f..11a088e`: Supabase Auth, site público, `montar_entrega.py --do-portal`). O `.env` não foi lido.

## 1. Veredito

**Ainda não pode entregar.** O código está conforme: regra de corte ok, seed marcado, anonimato ok, modelo registrado, sem segredo no git, CSVs aceitos, **192 testes passando** e build do portal ok. O que desclassifica continua sendo o README sem a URL do deploy (E6/R8). Há um risco novo de segurança: qualquer conta do Supabase entra no portal.

## 2. Bloqueadores [DQ]

| ID | Problema | Evidência | Correção |
| --- | --- | --- | --- |
| E6, R8, T1 | Não há URL do deploy. Não consegui testar o deploy | `README.md:12`, `:20`, `:22`, `:75`, `:89` com `[PREENCHER: https://...]` | Pôr a URL real e testar `/`, `/chat`, `/consulta` e `/login` numa aba anônima, de outra rede |
| E6 (condicional) | O passo 3 do jurado depende de um usuário de demonstração no Supabase, enviado "por canal privado". Não vi evidência de que o usuário exista nem de qual é o canal | `README.md:22`, `:89` | Criar o usuário (com `user_metadata.nome`) e combinar o canal com a organização. O README já diz que os passos 1 e 2 não pedem login: manter assim |
| W1 | Tipo do número do WhatsApp não informado | `README.md:13`, `:83`, `:85`, `:261` | Se for número de teste, escrever "use o chat web". O `/chat` público cobre o W1 |

**Conforme (verificado):**

- **E1:** 40 commits, o primeiro em `2026-11-28 11:47:24 -0300`; `.git` criado às 11:17:54. Há commits da Agatha Ribeiro (`cfebe6f`, `46799c9`).
- **E5:** o remoto é `github.com/elaineguimaraes/olho-no-busao`. A visibilidade pública não foi verificada.
- **D1:** `app/motor/gps.py:67-69` (`r.t < T and r.m < T`). Nada do motor mudou desde a última revisão.
- **D9/E7:** `app/seed.py:1-9`, `:189` (`demonstracao=True`, `modelo_triagem="demonstracao"`). O selo existe no portal (`ProvedorDemonstracao.tsx`, `TabelaDenuncias.tsx`). As páginas novas (`LandingPage.tsx`, `ConsultaProtocolo.tsx`, `Login.tsx`) não têm número nem estatística fixos.
- **D8 (anonimato):** `app/models.py:81-125` não tem campo de telefone, wa_id ou nome. Nenhum log grava número sem máscara. O Supabase guarda só as contas dos servidores (`app/servicos/supabase_auth.py:1-6`). O cache usa o SHA-256 do token de sessão do servidor, não de dado do cidadão.
- **T6:** detector `regras-gps-v1` (`models.py:108`), verificador `claude-haiku-5-5` (`config.py:32`), gravado em cada verificação (`servicos/verificacao.py:97`).
- **Segredos:** `git ls-files` mostra só `.env.example` e `portal/.env.example`. Nenhuma chave (`eyJ…`, `sk-ant-`, `EAA…`) no repositório. A anon key do Supabase vai para o JS por build arg e é pública por desenho (`Dockerfile:12-17`).
- **T2 a T4:** `validar_entrega.py` mostra principal 42.480/42.480, adicional 226/226, 539 eventos e "OK, formato aceito". Avisos: 38 previsões a mais de 60 min e `decisoes.csv` não encontrado.

## 3. Riscos de nota

| Critério | Nota | Por quê | Ação que sobe 1 ponto |
| --- | --- | --- | --- |
| Engenharia (×3) / segurança | 3 | **Novo:** `exigir_token` aceita **qualquer** usuário válido do Supabase (`app/api/portal.py:31-46`; `supabase_auth.py:26-30` não confere papel). O cadastro do Supabase vem **aberto por padrão**, e a anon key está no JS. Qualquer pessoa pode chamar `/auth/v1/signup`, entrar, ler todas as denúncias e decidir. O `README.md:89` afirma "não há cadastro aberto", o que depende do painel e não foi verificado | Desligar "Allow new users to sign up" no Supabase **e** exigir `app_metadata.role == "servidor"` (ou uma lista de e-mails no `.env`) em `supabase_auth._operador`, com um teste |
| Impacto Real (×6) | 3 | 78,6% nos exemplos (revisão das 13h38), contra 41,4% e 46%. Ainda sem deploy confirmado e sem decisão real | Deploy no ar e 15 a 20 decisões reais com a concordância medida |
| Fluxo Agêntico (×4) | 3 | Agente com ferramentas, verificador de outro modelo, humano decide e o operador fica registrado pelo login (`portal.py:101-103`, um ganho de rastreabilidade). Mas `decisoes.csv` não existe, e `texto_sugerido` sai vazio | Gerar `decisoes.csv` com decisões reais; preencher `texto_sugerido` |
| Produto (×3) | 2 | Sem link. Site público, consulta de protocolo e login deixam o fluxo mais claro do que antes | URL e usuário de demonstração funcionando |
| R7 (o que veio pronto) | — | README e CLAUDE.md estão iguais nas bibliotecas e incluem o Supabase. **Faltam nos dois:** Leaflet e react-leaflet (`portal/package.json`), os tiles do OpenStreetMap (`MapaDenuncias.tsx:63`), Google Fonts Inter e Plus Jakarta Sans (`portal/index.html:7`), tzdata, pytest e oxlint | Acrescentar em `README.md:285-286` e `CLAUDE.md:77-78` |
| Privacidade do servidor | — | Sem `user_metadata.nome`, o operador registrado é o **e-mail** (`supabase_auth.py:29`), que vai para o `decisoes.csv` de um repositório público | Preencher `nome` em cada usuário do Supabase |

## 4. Divergências

- `README.md:272` fala em "185 testes", mas hoje são 192.
- `README.md:89` afirma "não há cadastro aberto", o que não é garantido pelo código (ver acima).
- O `PLANO.md` não foi reconferido nesta revisão.

## 5. Apresentação

| Arquivo / trecho | Problema | Correção |
| --- | --- | --- |
| `roteiro-base.md:3` e os tempos | O roteiro ainda soma 340 s (5min40), acima do limite de 5min30 | Cortar 25 s ou mais |
| `funcionalidades.md:85`, `:87`; `roteiro-base.md:114` | O texto ainda fala em "token" salvo no navegador. Agora o acesso é por login de servidor (Supabase) | Trocar por "login de servidor" e deixar a sessão aberta no navegador da demo |
| `roteiro-base.md:122`, `numeros.md:54` | Dizem 185 testes; hoje são 192 | Atualizar com o número final |
| `roteiro-base.md:121` | "Container com HTTPS" não foi verificado | Só depois de abrir o link |
| Slides com `[A PREENCHER]` (`:70`, `:75`, `:97`, `:104`, `:126`) | Faltam prints, a concordância, o QR e o link | Depois do deploy e das decisões reais |

## 6. Ações (em ordem)

1. **Até 15h50 (Elaine):** deploy no ar (`APP_ENV=prod`, build args `VITE_SUPABASE_*`). URL em `README.md:12`, `:20`, `:22`, `:75`, `:89`. No Supabase: **desligar o cadastro aberto**, criar o usuário de demonstração com `nome`, testar o login numa aba anônima e combinar o canal privado.
2. **Até 16h10 (dev):** em `app/servicos/supabase_auth.py:26-30`, aceitar só quem tem `app_metadata.role == "servidor"`, com um teste em `tests/test_supabase_auth.py`. Corrigir R7 (`README.md:285-286`, `CLAUDE.md:77-78`) e o número de testes (`README.md:272`).
3. **16h10 às 16h50 (time):** denúncias reais pelo chat e decisões no portal. Baixar os CSVs pelo painel, rodar `montar_entrega.py --do-portal …`, depois `validar_entrega.py`, e commitar `eventos.csv` e `decisoes.csv`. Depois: roteiro em até 5min15, "token" trocado por "login" e o número de testes final.

## 7. Para o apresentador

**Pode usar:**

- **192 testes automatizados passando.** Fonte: `.venv/Scripts/python -m pytest -q`, às 15h28, em `11a088e`.
- **42.480/42.480 e 226/226 pedidos respondidos; 539 eventos candidatos.** Fonte: `scripts/validar_entrega.py`, às 15h28.
- **O servidor entra com login próprio, e a decisão fica registrada em nome de quem está logado.** Fonte: `app/api/portal.py:101-103`.
- **Nenhum telefone ou nome do cidadão fica guardado:** o Supabase guarda só as contas dos servidores. Fonte: `app/models.py:81-125`, `app/servicos/supabase_auth.py:1-6`.

**Ainda não pode afirmar:**

- Que o produto está no ar ou com HTTPS.
- Que "só servidores autorizados entram": isso depende do cadastro fechado no Supabase, ainda não verificado.
- Concordância IA × servidor e número de denúncias reais.
- Texto sugerido pela IA para o aviso ao público.
