# Revisão final · 28/11/2026 16h23 (faltam ~65 min para as 17h30)

**Veredito:** o produto está pronto por dentro (211 testes ok, build ok, regra de corte ok, CSVs aceitos), mas **hoje a entrega desclassifica**: não há URL de deploy nem nome do time no README, e o envio pelo formulário ainda não ocorreu.

## BLOQUEADORES [DQ]

| ID | Problema | Evidência | Correção |
| --- | --- | --- | --- |
| E6/R8 | URLs de deploy em `[PREENCHER]` | `README.md:12,20,22,75,89` | Elaine: publicar e preencher as 5 ocorrências |
| R1/E3 | Nome do time em `[PREENCHER]` | `README.md:9` (e `:14` vídeo, opcional) | Qualquer um, 2 min |
| W1 | Decisão sobre o número de teste da Meta em aberto | `README.md:85` | Elaine: preencher (chat web já é o fallback documentado em `README.md:73`) |
| E4 | Envio pelo formulário até 17h30 | `data/builders-day-rio/README.md:18` | Enviar links do repo e do deploy; entrega progressiva é aceita — **enviar uma versão já às ~17h00** |

## FALTA (pesa na nota, com dono e limite)

| Item | Evidência | Dono | Até |
| --- | --- | --- | --- |
| `decisoes.csv` não existe na raiz (T5/T7, Nível 3); banco tem 1 decisão real para exportar | `scripts/validar_entrega.py`: "decisoes.csv: não encontrado" | Pessoa 3/4 | 17h00 |
| 38 previsões >60 min depois de `feita_em` no caso principal (contam como erro) | aviso do validador | Pessoa 3 | 16h50 (se não der, ignorar: 38/42.480) |
| Testes citados como "185" (reais: **211 passed**) | `roteiro-base.md:122`, `numeros.md:54`; `pytest -q` desta revisão | Pessoa 4 (apresentador) | 17h00 |
| `[A PREENCHER]` na apresentação: prints (slides 6, 7, 9), concordância (slide 10 / `roteiro-base.md:104`), QR/link (slide 13), "onde está no ar" (`:121`) | `roteiro-base.md:70,75,97,104,121,126`; `numeros.md:46-47` | Pessoa 4, após o deploy | 17h15 |
| Concordância IA×servidor com **1** decisão não sustenta um %: decidir mais alertas reais no portal ou não citar o número | `numeros.md:47` | Pessoa 4 + quem decidir no portal | 17h15 |
| Roteiro soma ~5min40; cortar 10 s (o próprio roteiro sugere o slide 12) | `roteiro-base.md:3` | Pessoa 4 | antes do pitch |
| Custo da dor e limitações do WhatsApp em `[PREENCHER]` | `README.md:31,261` | Elaine | remover se não houver fonte |

## PODE IGNORAR (verificado, ok)

- **E1:** primeiro commit 28/11 11:47 BRT, todos depois das 10h (`git log --reverse`). Remoto GitHub existe (`origin`); visibilidade pública não verificada daqui — conferir no site ao enviar.
- **D1:** regra de corte implementada em `app/motor/gps.py:67-69` (`disponiveis`: `r.t < T and r.m < T`) e reaplicada em `app/motor/eventos.py`, `app/motor/regras.py`, `app/servicos/fila.py`, `app/servicos/verificacao.py`.
- **D2/D4:** `its.mobilidade.rio` só em `app/motor/aovivo.py` (GPS ao vivo do dia, com paginação igual ao script da organização); nada busca os casos principal/adicional na API.
- **D9/E7:** `app/seed.py` marca tudo com `demonstracao=True` e evidência "[demonstração]"; o banco tem 0 com `demonstracao=true`, logo as 24 denúncias são reais. Nenhum array fixo de denúncias/previsões no `portal/src` (grep limpo).
- **T2/T3/T4:** validador: "OK, formato aceito" (42.480/42.480, 226/226, 539 eventos). `modelo_detector=regras-gps-v1` ≠ verificador `claude-haiku-5-5` (T6 ok).
- **Pytest:** 211 passed. **Portal:** `npm run build` exit 0 (só aviso de chunk >500 kB).
- **"O que veio pronto":** README é a versão completa e o CLAUDE.md remete a ele; compatíveis.
- **Canal privado:** declarado em `README.md:22` e `:89`, como pede `data/builders-day-rio/README.md:79`.
- Divergências checklist × regras oficiais: nenhuma encontrada.

## Próximas 3 ações

1. **Elaine (agora):** deploy no ar + preencher os `[PREENCHER]` do README (linhas 9, 12, 20, 22, 75, 85, 89) + **enviar o formulário às ~17h00** (entrega progressiva; reenviar se atualizar).
2. **Pessoa 3/4 (até 17h00):** exportar `decisoes.csv` com a(s) decisão(ões) reais e rodar `validar_entrega.py` de novo; decidir mais alertas no portal para a concordância ter amostra.
3. **Pessoa 4 (até 17h15):** fechar a apresentação: 211 testes, prints, QR/link, concordância só se real, cortar 10 s.

## Para o apresentador

Pode afirmar (com fonte desta revisão, 16h23): 211 testes passando (`pytest -q`); 42.480/42.480 e 226/226 previsões, 539 eventos, formato aceito (`validar_entrega.py`); 24 denúncias reais no banco, 0 de demonstração; regra de corte em `app/motor/gps.py:67`. **Não afirmar ainda:** URL no ar, concordância IA×servidor em %, tempo até o alerta.
