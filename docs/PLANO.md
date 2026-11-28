# Plano do time: Olho no Busão

Slogan: "Saiba quando chega. Avise quando falha." Trilha Prefeitura do Rio (Desafio 10 da SMTR). Prazo: 17h30 de 28/11/2026.
Documento vivo: atualize quando o plano mudar e rode o revisor.

## A ideia em uma frase

O cidadão fiscaliza o ônibus pelo WhatsApp, e cada denúncia é **conferida automaticamente contra o GPS da SMTR** antes de chegar ao servidor da Prefeitura, que decide no portal. O mesmo WhatsApp responde quando o próximo ônibus chega ao ponto mais próximo.

## Usuários

- **Cidadão:** passageiro que quer saber quando o ônibus chega ou relatar um problema sem ligar para a central nem preencher formulário.
- **Servidor da SMTR (fiscalização):** hoje recebe reclamações soltas e sem prova. Com o portal, recebe denúncias com evidência do GPS, prioriza e decide.

## Fluxo

```
Cidadão no WhatsApp (Meta Cloud API) ──► Agente de atendimento (Claude + ferramentas)
  ├─ Previsão: localização → ponto mais próximo (GTFS) → linhas do ponto
  │            → próximos ônibus com tempo previsto (GPS ao vivo)
  └─ Denúncia: o agente pergunta só o que falta (linha, número do ônibus, local,
               horário, o que aconteceu), confirma com o cidadão e registra com protocolo
                    │
                    ▼
           Verificação pelo GPS (regras) ──► Agente verificador (outro modelo)
           Evidência: o ônibus estava lá?        confiança + recomendação:
           buraco de intervalo? fora do           procedente / improcedente /
           trajeto? velocidade?                   inconclusiva, com justificativa
                    │
                    ▼
           Portal da Prefeitura: painel, ranking, lista, detalhe com evidência
           O servidor aceita, rejeita ou ajusta → decisão registrada
           (o cidadão pode consultar o andamento pelo protocolo)
```

## Ligação com o desafio oficial

| Nível do desafio | Como atendemos |
| --- | --- |
| 1. Previsão de chegada | A previsão do WhatsApp usa o mesmo motor que gera os **CSVs obrigatórios** dos casos principal e adicional |
| 2. Detector de eventos | Cada denúncia vira um evento candidato com evidência do GPS (passou direto, buraco, desvio, velocidade). Exportado em `eventos.csv` |
| 3. Triagem com humano | O agente verificador (modelo diferente do detector) recomenda; o servidor decide no portal. Exportado em `decisoes.csv` |
| Bônus GTFS-realtime | Fora do escopo |

## Componentes

### 1. Motor de dados e previsão (Python)

- **GTFS:** pontos, traçados, sequência de pontos por traçado e linhas que passam em cada ponto.
- **GPS ao vivo:** consulta da API `its.mobilidade.rio` a cada minuto (até 5 req/s), com memória dos últimos 15 minutos. Limpeza: relógio errado, duplicados e registros sem `shape_id`.
- **Previsão:** posição projetada no traçado + tempo por trecho (mediana do histórico de 07, 14 e 21/11) × fator de velocidade do dia.
- **CSVs obrigatórios:** o mesmo motor sobre os arquivos dos casos, respeitando a regra de corte (`datetime` e `minuto_utc` anteriores a `feita_em`). Validação nos cinco exemplos com `avaliar_previsao.py`, com a meta de passar de 46%.

### 2. Agente de atendimento no WhatsApp

- Webhook da Meta Cloud API na VPS (precisa de HTTPS com certificado válido).
- Claude com ferramentas:
  - `ponto_mais_proximo(lat, lon)`
  - `linhas_do_ponto(stop_id)`
  - `prever_chegada(stop_id, servico)`
  - `registrar_denuncia(...)`, chamada só depois de o cidadão confirmar o resumo
  - `consultar_protocolo(protocolo)`
- O agente decide o fluxo: identifica a intenção, pergunta só o que falta e confirma antes de registrar.
- **Denúncia 100% anônima:** nenhum telefone é gravado, nem em hash. O número só existe na sessão em memória (30 min) para o agente responder. O cidadão acompanha pelo protocolo. A mensagem inicial avisa isso.

### 3. Verificação da denúncia

- **Regras sobre o GPS** (o detector): o veículo ou a linha estava perto do local no horário? Houve intervalo maior que 2× a mediana? O veículo saiu do traçado? Velocidade anormal? Passou pelo ponto sem reduzir?
- **Agente verificador** (outro modelo, registrado em cada linha): lê a evidência, dá a confiança e recomenda procedente, improcedente ou inconclusiva, com justificativa.
- Denúncia que o GPS não consegue checar (lotação, ar-condicionado, conduta) é marcada "não verificável pelo GPS" e segue para o servidor sem selo.

### 4. Portal da Prefeitura

- **Painel:** total de denúncias, por tipo, por situação de verificação, por horário.
- **Rankings:** linhas mais denunciadas e ônibus mais denunciados.
- **Lista com filtros:** linha, número do ônibus, tipo, horário, situação.
- **Detalhe:** relato, evidência do GPS no mapa, recomendação do agente, e os botões aceitar, rejeitar ou ajustar. A decisão fica registrada com operador e horário.
- **Exportação** de `eventos.csv` e `decisoes.csv`.
- **Recomendado:** um chat web com o mesmo agente, para o jurado testar mesmo sem WhatsApp à mão.

## Stack

- **Backend:** Python, FastAPI e SQLite, servindo a API, o webhook e o portal.
- **Portal:** Jinja, HTMX e Chart.js, sem build separado.
- **IA:** Claude no atendimento e um modelo diferente no verificador.
- **Deploy:** VPS do time com Docker Compose e Caddy (HTTPS automático), em domínio ou subdomínio próprio.

## Riscos

| Risco | Mitigação |
| --- | --- |
| Número de teste da Meta só fala com 5 telefones cadastrados | Confirmar se o número é de produção. Se não for, o chat web vira o caminho do jurado |
| Webhook da Meta exige HTTPS válido | Subir a VPS com Caddy e validar o webhook **antes das 12h30** |
| Portal vazio na demo | Denúncias de demonstração marcadas como tal, mais as denúncias reais feitas no dia |
| API ao vivo instável | Replay do histórico com o relógio simulado visível |
| Dados pessoais | Nada é gravado sobre o cidadão; número só em memória e mascarado nos logs |

## Cronograma

| Até | Entrega |
| --- | --- |
| 12h30 | VPS com HTTPS, webhook da Meta respondendo (eco), GTFS carregado, GPS ao vivo entrando |
| 14h00 | Agente no WhatsApp com previsão e registro de denúncia; banco de dados |
| 15h00 | Verificação pelo GPS e agente verificador; portal com lista, detalhe e decisão |
| 16h00 | Painel e rankings; CSVs de previsão gerados e validados |
| 16h45 | Deploy final, demonstração de ponta a ponta, chat web |
| 17h15 | README, revisor, apresentador, envio pelo formulário |

**Não pode cortar:** o deploy na VPS, os dois CSVs, o fluxo de denúncia de ponta a ponta com decisão do servidor.
**Corta primeiro:** fotos nas denúncias, mapa caprichado, chat web (só se o número da Meta for de produção), consulta de protocolo.
