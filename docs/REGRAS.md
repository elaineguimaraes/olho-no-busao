# Regras e critérios: checklist do revisor

Resumo verificável das regras do Builders Day Rio (Trilha Prefeitura do Rio, Desafio 10 da SMTR).
Fontes oficiais, que prevalecem sobre este resumo:

- `data/builders-day-rio/README.md` (regras gerais, rubrica e cálculo da nota)
- `data/builders-day-rio/mobilidade/README.md` (desafio, entregas, regra de corte)
- `data/builders-day-rio/mobilidade/DADOS.md` e `CHEGADAS.md` (dados e gabarito)

Cada item tem um ID para o relatório do revisor citar.

## Legenda de gravidade

- **[DQ]** O descumprimento desclassifica ou anula a entrega.
- **[NOTA]** Pesa na rubrica.
- **[BOA]** Boa prática que protege a nota.

## 1. Elegibilidade e prazos

| ID | Regra | Gravidade | Como verificar |
| --- | --- | --- | --- |
| E1 | Repositório criado e primeiro commit feitos **depois das 10h de 28/11/2026**. Não pode haver nenhum sinal de desenvolvimento anterior. | DQ | `git log --reverse --format='%ad %s' --date=iso` e data de criação do repo no GitHub |
| E2 | O projeto é inédito: não foi apresentado em outro hackathon, aceleradora ou demo day. | DQ | Pergunta ao time |
| E3 | Times de até 4 pessoas, com uma única entrega por time pelo formulário oficial. | DQ | README do time |
| E4 | **Prazo: 17h30.** Vale a versão mais recente enviada até lá. | DQ | Horário atual contra o plano |
| E5 | Repositório **público no GitHub**, com o histórico de commits visível. | DQ | `git remote -v` e visibilidade no GitHub |
| E6 | **Deploy funcionando**, testável por alguém de fora do time no próprio computador, sem ajuda. Rodar só em `localhost` desclassifica. | DQ | URL pública no README |
| E7 | **Nenhum resultado fixo no código apresentado como se fosse ao vivo.** Replay é permitido, mas o horário simulado precisa ficar visível. | DQ | Grep por respostas fixas e conferência do relógio simulado na UI |
| E8 | O deploy fica no ar até o fim da avaliação (por volta de 19h30). | DQ | Plano de hospedagem |

## 2. Dados

| ID | Regra | Gravidade | Como verificar |
| --- | --- | --- | --- |
| D1 | **Regra de corte:** a previsão feita em `feita_em` só usa registros com `datetime < feita_em` **e** `minuto_utc < feita_em`. Nos exemplos e no histórico os arquivos passam de `feita_em`, então o código precisa aplicar o filtro. | DQ (jurados leem o código) | Ler o código de previsão e o de geração de features |
| D2 | **Proibido** tentar descobrir as datas reais dos casos principal e adicional ou buscar as chegadas deles na API. | DQ | Grep por chamadas à API e por lógica de "desanonimização" |
| D3 | Os códigos `SA-`/`SB-` não correspondem a veículos do histórico. Não usar o ID do veículo como feature que cruza dias. | NOTA | Ler as features do modelo |
| D4 | Nada de scraping ou uso indevido de sistemas de terceiros. A API da SMTR aceita até 5 req/s. | DQ | Ler o código de download |
| D5 | Citar a fonte como "SMTR, Prefeitura do Rio de Janeiro". | BOA | README |
| D6 | Tratar `servico`, `stop_id` e `id_veiculo` como texto, para não perder zeros à esquerda (`006`). | NOTA | Ler a leitura dos CSVs (dtype=str) |
| D7 | Validação honesta: ao medir nos exemplos (que são de 21/11), não usar 21/11 na tabela de tempos ou no treino. | BOA | Ler o script de validação |
| D8 | **Anonimato do cidadão:** nenhum telefone, wa_id ou nome gravado em banco, arquivo ou log, nem em hash; o número só vive na sessão em memória; logs mascarados; aviso de anonimato no início da conversa. | NOTA | Ler `app/models.py`, `app/whatsapp/` e grep por gravação de wa_id |
| D9 | Denúncias de demonstração no portal são **marcadas como demonstração**. Nada pré-fabricado apresentado como se fosse real ou ao vivo (ver E7). | DQ | Ler o seed do banco e a UI |

## 2b. Acesso do jurado ao WhatsApp

| ID | Regra | Gravidade | Como verificar |
| --- | --- | --- | --- |
| W1 | O jurado precisa conseguir falar com o agente sozinho (E6). O número de teste da Meta Cloud API só fala com até 5 telefones cadastrados. Se o número não for de produção, é preciso outro caminho (chat web com o mesmo agente). | DQ | Tipo do número na Meta e instruções no README |
| W2 | O webhook roda na VPS com HTTPS válido e fica no ar até o fim da avaliação (E8). | DQ | URL do webhook e do portal |

## 3. Entregas da trilha

| ID | Entrega | Obrigatória | Formato |
| --- | --- | --- | --- |
| T1 | Produto publicado, com link e exemplo de uso no README | Sim | Ver E6 |
| T2 | `previsoes-caso-principal.csv` | Sim. Pedido em branco conta como erro. | `feita_em,id_veiculo,stop_id,chegada_prevista`, horários em UTC ISO 8601 (`2026-01-03T14:13:30Z`) |
| T3 | `previsoes-caso-adicional.csv` | Sim | Idem |
| T4 | `eventos.csv` (Nível 2) | Não, mas pesa | Colunas de `referencias/modelo-eventos.csv`: `id_evento,detectado_em,tipo,servico,id_veiculo,stop_id,descricao,evidencia,confianca,modelo_detector` |
| T5 | `decisoes.csv` (Nível 3) | Não, mas pesa | Colunas de `referencias/modelo-decisoes.csv`: `id_evento,avaliado_em,modelo_triagem,confianca_triagem,recomendacao,texto_sugerido,justificativa,decisao_humana,operador,decidido_em,texto_final` |
| T6 | A triagem usa um **modelo diferente** do que gerou o evento. O mesmo modelo com outro prompt **não** vale e, nesse caso, o README tem que dizer isso. | NOTA | Coluna `modelo_detector` diferente de `modelo_triagem` |
| T7 | Na triagem há uma pessoa decidindo de verdade, e a decisão fica registrada (`decisao_humana`, `operador`, `decidido_em`). | NOTA | `decisoes.csv` e o fluxo da UI |
| T8 | Todo evento é um **candidato**, com evidência e grau de confiança. Nunca é apresentado como fato. | NOTA | Textos da UI e do CSV |

Use `python scripts/validar_entrega.py` para conferir o formato de T2 a T5.

## 4. README obrigatório do time

| ID | Seção |
| --- | --- |
| R1 | Nome do time |
| R2 | Integrantes |
| R3 | Trilha: Prefeitura do Rio |
| R4 | Problema: quem tem a dor, como resolve hoje e quanto isso custa |
| R5 | Resumo da solução |
| R6 | Arquitetura e abordagem: como os agentes atuam, onde entra a decisão humana e como a IA foi usada para construir |
| R7 | O que veio pronto: bibliotecas, templates, dados e os scripts da organização reaproveitados |
| R8 | Link do deploy e exemplo para o jurado: o que fazer, que entrada usar, onde conferir o resultado |
| R9 | Vídeo demo (opcional, até 60 s) |

## 5. Rubrica (100 pontos)

| Critério | Peso | O que dá nota alta |
| --- | --- | --- |
| Impacto Real | 30 (×6) | O cidadão e o servidor usariam hoje. O impacto é mensurável, com a precisão medida contra a linha de base de 41,4% e a regra de bolso de 46%, tendo como alvo a meta de 90% dentro de 2 min. |
| Fluxo Agêntico | 20 (×4) | Agentes fazem a tarefa de ponta a ponta, usam ferramentas reais, conferem o próprio resultado, cada decisão é rastreável e sabem quando chamar o humano. **Não conta:** chat sobre um prompt, sequência fixa de prompts, IA que só gera o texto da tela. |
| Produto | 15 (×3) | O jurado entende como começar, conclui a tarefa na primeira tentativa e sabe usar o resultado. |
| Engenharia | 15 (×3) | Robusto com dado sujo, auditável, reprodutível, com caminho claro para produção. |
| Ideia | 10 (×2) | Ângulo original que destrava o problema. |
| Apresentação | 10 (×2) | São 6 minutos, cortados na hora. Demo ao vivo e honestidade sobre o que está pronto hoje e o que vem depois. |

Desempate: maior nota em Impacto Real.

## 6. Metas da Prefeitura (referência, não nota de corte)

| Nível | Meta |
| --- | --- |
| 1. Previsão | Erro de até 2 min em 90% dos casos |
| 2. Detector | Alerta disponível em até 2 min |
| 3. Triagem | 85% de concordância entre a IA e o operador |
| Bônus | Feed GTFS-realtime (Trip Updates, Vehicle Positions, Service Alerts) |
