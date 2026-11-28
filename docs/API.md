# Contrato da API (v0)

Fonte da verdade entre o backend e o portal. **Mudou um campo? Atualize este arquivo no mesmo commit** e avise no canal do time. O modelo de dados está em `app/models.py`. A documentação interativa fica em `/docs` (Swagger) com o backend rodando.

- **Base:** `http://localhost:8000` em desenvolvimento, `https://<dominio>` em produção.
- **Datas:** sempre ISO 8601 em UTC com `Z` (`2026-11-28T14:05:00Z`). O portal converte para o horário do Rio (America/Sao_Paulo) só na hora de exibir.
- **Identificadores:** `servico`, `id_veiculo`, `stop_id` e `protocolo` são sempre texto (`"006"` não é `6`).
- **Anonimato:** nenhuma resposta traz telefone ou qualquer dado do cidadão. Não existe campo para isso.
- **Erros:** `{"detail": "mensagem"}` com 400 (entrada inválida), 401 (sem token), 404 (não encontrado), 422 (validação do FastAPI).

## Autenticação

- **Todas as rotas do portal** (leituras de denúncias, painel, mapa, exportação, a decisão e a fiscalização) exigem `Authorization: Bearer <token>`. Nenhum dado de denúncia sai sem token. O token aceito é:
  - o **`access_token` do Supabase Auth** do servidor logado no portal (e-mail e senha em `/login`, via `supabase-js`). O backend confere o token em `GET {SUPABASE_URL}/auth/v1/user` (com a chave anon) e guarda o resultado por 60 s em memória, indexado pelo hash do token. Usuários são criados só no painel do Supabase: não há cadastro pela API. O jurado recebe um usuário por canal privado;
  - o `PORTAL_ADMIN_TOKEN` estático, só para scripts e testes.
- Token ausente, inválido, expirado ou Supabase fora do ar: `401`.
- **Públicas (sem token):** `POST /api/denuncias`, `POST /api/chat` e `GET /api/protocolo/{protocolo}`, que devolve **só** `{"protocolo", "status"}` (sem alerta do GPS nem demonstração).
- Em produção (`APP_ENV=prod`) a API não sobe com token vazio, `troque-me` ou com menos de 24 caracteres.

## Enumerações

| Campo | Valores |
| --- | --- |
| `tipo` | `passou_direto`, `demora`, `nao_passou`, `desvio`, `velocidade`, `lotacao`, `conservacao`, `conduta`, `outro`, `comboio`, `buraco` (os dois últimos só em alertas do GPS) |
| `status` | `recebida`, `verificando`, `aguardando_decisao`, `procedente`, `improcedente`, `arquivada` |
| `resultado_gps` | `confirmada`, `sem_evidencia`, `inconclusiva`, `nao_verificavel` |
| `recomendacao` | `procedente`, `improcedente`, `inconclusiva`, `fiscalizar` (vistoria do veículo; usada quando o GPS não mede o relato) |
| `decisao_humana` | `aceitou`, `rejeitou`, `ajustou` |
| `canal` | `whatsapp`, `web`, `gps` (`gps` só em alertas do GPS) |
| `origem` | `cidadao` (denúncia anônima), `gps` (alerta do detector proativo) |
| `status_fiscalizacao` | `pendente`, `em_campo`, `concluida` (status da ação de fiscalização em campo) |

Rótulos em português para a tela ficam no portal (ex.: `passou_direto` → "Não parou no ponto").

## Objetos

### `DenunciaResumo` (item da lista)

```json
{
  "protocolo": "FO-7K3P9Q",
  "criada_em": "2026-11-28T14:05:00Z",
  "ocorrido_em": "2026-11-28T13:50:00Z",
  "canal": "whatsapp",
  "tipo": "passou_direto",
  "servico": "483",
  "id_veiculo": "B31003",
  "stop_name": "Visconde de Ouro Preto",
  "status": "aguardando_decisao",
  "resultado_gps": "confirmada",
  "recomendacao": "procedente",
  "demonstracao": false,
  "origem": "cidadao"
}
```

`resultado_gps` e `recomendacao` vêm da verificação mais recente e são `null` se ainda não houver verificação.

**Alertas do GPS (`origem: "gps"`).** Os eventos proativos de maior confiança de `eventos.csv` (comboio, buraco, desvio) entram no mesmo fluxo das denúncias com `scripts/importar_alertas.py`: `protocolo` = `id_evento` (`"ev-0001"`), `canal` = `gps`, `ocorrido_em` = `detectado_em` do evento, `descricao` = descrição do evento, uma verificação com o achado do detector (`resultado_gps: confirmada`, evidência e confiança do CSV) e a triagem do agente verificador; status `aguardando_decisao`. São dados reais do GPS histórico da SMTR (`demonstracao: false`) e não têm cidadão por trás.

### `DenunciaDetalhe`

Todos os campos de `DenunciaResumo`, mais:

```json
{
  "descricao": "O ônibus passou direto pelo ponto, eu estava dando sinal.",
  "latitude": -22.9519,
  "longitude": -43.1824,
  "stop_id": "2020O00082C0",
  "verificacoes": [
    {
      "criada_em": "2026-11-28T14:05:20Z",
      "resultado_gps": "confirmada",
      "evidencia": "B31003 passou a 18 m do ponto às 13:51:12Z a 34 km/h, sem registro abaixo de 5 km/h entre 13:50:40Z e 13:51:40Z.",
      "modelo_detector": "regras-gps-v1",
      "confianca_detector": 0.82,
      "modelo_triagem": "claude-haiku-5-5",
      "confianca_triagem": 0.78,
      "recomendacao": "procedente",
      "justificativa": "O GPS mostra o veículo passando pelo ponto sem reduzir no horário relatado."
    }
  ],
  "decisoes": [
    {
      "decisao_humana": "aceitou",
      "resultado_final": "procedente",
      "operador": "Ana (SMTR)",
      "observacao": "",
      "decidido_em": "2026-11-28T14:10:02Z"
    }
  ],
  "fiscalizacao": {
    "status": "pendente",
    "responsavel": "Ana (SMTR)",
    "observacao": "",
    "criada_em": "2026-11-28T14:10:02Z",
    "atualizada_em": "2026-11-28T14:10:02Z"
  }
}
```

`verificacoes` e `decisoes` vêm em ordem cronológica. A decisão vigente é a última.

`fiscalizacao` é a ação de fiscalização em campo (`status` em `status_fiscalizacao`). Vem `null` se não houver ação ou se a denúncia não estiver `procedente` no momento.

### `AcaoFiscalizacao`

Item de `GET /api/fiscalizacao`. Dados da ação e da denúncia; nada do cidadão (`responsavel` é o servidor da Prefeitura).

```json
{
  "protocolo": "FO-7K3P9Q",
  "status": "em_campo",
  "responsavel": "Ana (SMTR)",
  "observacao": "Notificação enviada ao consórcio.",
  "criada_em": "2026-11-28T14:10:02Z",
  "atualizada_em": "2026-11-28T15:02:40Z",
  "servico": "483",
  "id_veiculo": "B31003",
  "tipo": "passou_direto",
  "ocorrido_em": "2026-11-28T13:51:00Z",
  "stop_name": "Rua Visconde de Ouro Preto",
  "resultado_gps": "confirmada",
  "demonstracao": false,
  "origem": "cidadao"
}
```

`resultado_gps` é o da verificação mais recente (`null` se não houver).

## Endpoints do portal

### `GET /api/denuncias`

Lista paginada. Todos os filtros são opcionais e combináveis.

| Parâmetro | Exemplo | Observação |
| --- | --- | --- |
| `servico` | `483` | exato |
| `id_veiculo` | `B31003` | exato |
| `tipo` | `passou_direto` | pode repetir: `?tipo=demora&tipo=nao_passou` |
| `status` | `aguardando_decisao` | pode repetir |
| `resultado_gps` | `confirmada` | pode repetir |
| `desde`, `ate` | `2026-11-28T13:00:00Z` | filtram `ocorrido_em` |
| `demonstracao` | `false` | omitido = todas |
| `origem` | `gps` | `cidadao` ou `gps`; omitido = todas |
| `q` | `ouro preto` | busca em `descricao` e `stop_name` |
| `ordem` | `-criada_em` | `criada_em`, `-criada_em`, `ocorrido_em`, `-ocorrido_em` |
| `pagina`, `por_pagina` | `1`, `50` | `por_pagina` máximo 200 (acima disso é reduzido a 200) |

Resposta: `{"itens": [DenunciaResumo], "total": 128, "pagina": 1, "por_pagina": 50}`

Valor fora das enumerações, `ordem` desconhecida ou data inválida devolvem 422; `desde` posterior a `ate` devolve 400.

### `GET /api/denuncias/{protocolo}`

Resposta: `DenunciaDetalhe` (denúncia ou alerta do GPS). Devolve 404 se o protocolo não existir. `FO-...` é lido em maiúsculas e `ev-...` em minúsculas.

### `POST /api/denuncias/{protocolo}/decisao` (requer token)

Corpo:

```json
{ "decisao_humana": "ajustou", "resultado_final": "improcedente", "operador": "Ana (SMTR)", "observacao": "Veículo estava em outra linha.", "enviar_fiscalizacao": false }
```

- `resultado_final` aceita `procedente`, `improcedente` ou `arquivada`. Quando a IA recomenda `fiscalizar` (o GPS não mede o relato: lotação, conservação, conduta, acessibilidade), aceitar é decidir `procedente` com `enviar_fiscalizacao: true`; no `decisoes.csv` conta como `aceitou`. Quando a IA recomenda `inconclusiva`, aceitar é decidir `arquivada` (não pontua nem abre ação).
- `enviar_fiscalizacao` (booleano, padrão `false`, só vale com `procedente`): nem toda denúncia procedente pede equipe em campo (ex.: excesso de velocidade). Procedente, com ou sem envio, pontua contra a linha e o carro nos rankings do painel.
- Com o token do Supabase, o `operador` gravado é o servidor logado (`user_metadata.nome` ou o e-mail), não o do corpo. Com o token estático, vale o `operador` do corpo.
- Grava uma nova `Decisao`, sem apagar as anteriores (trilha de auditoria), e atualiza o `status` da denúncia para `resultado_final`.
- `procedente` com `enviar_fiscalizacao: true` abre a ação de fiscalização em campo (`pendente`, `responsavel` = operador da decisão), uma só por denúncia: enviar de novo não duplica. `procedente` sem envio retira a ação que ainda estiver `pendente` (a que já está `em_campo` ou `concluida` fica). Outra decisão não apaga a ação; ela só some da lista e do detalhe enquanto a denúncia não estiver `procedente`.
- Resposta: `DenunciaDetalhe` atualizado.

### `GET /api/fiscalizacao` (requer token)

Ações de fiscalização em campo das denúncias com `status` `procedente` que o servidor enviou para fiscalização. Filtros opcionais e combináveis:

| Parâmetro | Exemplo | Observação |
| --- | --- | --- |
| `status` | `pendente` | `status_fiscalizacao`; pode repetir |
| `servico` | `483` | exato |
| `demonstracao` | `false` | omitido = todas |

Resposta: `[AcaoFiscalizacao]`, ordenada por `servico` e depois `criada_em` (mais recente primeiro), no máximo 500. Valor fora da enumeração devolve 422.

### `POST /api/fiscalizacao/{protocolo}` (requer token)

Corpo:

```json
{ "status": "em_campo", "observacao": "Notificação enviada ao consórcio." }
```

- `status` em `status_fiscalizacao` (obrigatório); `observacao` até 1000 caracteres, padrão `""` (substitui a anterior).
- Atualiza `status`, `observacao` e `atualizada_em`. Com o token do Supabase, `responsavel` passa a ser o servidor logado; com o token estático, mantém o atual.
- 404 se o protocolo não existir, não tiver ação ou a denúncia não estiver `procedente`; 422 corpo inválido.
- Resposta: `AcaoFiscalizacao` atualizada.

### `GET /api/painel/resumo`

Parâmetros opcionais: `desde`, `ate`, `demonstracao`. O resumo conta **tudo o que está na fila do servidor**: denúncias de cidadãos e alertas do GPS, com a divisão em `por_origem`. Assim os totais batem com a lista e com `decisoes.csv`. Os rankings de linhas e ônibus contam **só denúncias de cidadãos**.

```json
{
  "total": 128,
  "ultimas_24h": 37,
  "por_origem": { "cidadao": 108, "gps": 20 },
  "por_status": { "aguardando_decisao": 12, "procedente": 40, "improcedente": 21, "...": 0 },
  "por_tipo": { "passou_direto": 33, "demora": 41, "...": 0 },
  "por_resultado_gps": { "confirmada": 50, "sem_evidencia": 18, "inconclusiva": 30, "nao_verificavel": 30 },
  "por_hora": [ { "hora": 0, "total": 1 }, { "hora": 1, "total": 0 } ],
  "concordancia_ia_operador": 0.86
}
```

- `ultimas_24h` conta as denúncias recebidas (`criada_em`) nas últimas 24 horas.
- `por_status`, `por_tipo` e `por_resultado_gps` trazem todas as chaves da enumeração (0 quando não há). `por_resultado_gps` usa a verificação mais recente e não conta denúncias sem verificação.
- `por_hora` tem as 24 horas, no horário do Rio, contadas por `ocorrido_em`.
- `concordancia_ia_operador` é a fração das linhas de `decisoes.csv` (mesma base: denúncias **e alertas do GPS**, decisão vigente, só com triagem do agente) em que `decisao_humana == "aceitou"`, filtrada por `demonstracao` e pelo período (`ocorrido_em`). Assim o número da tela é o mesmo que se calcula no arquivo. É `null` se não houver nenhuma decisão. Meta da Prefeitura: 85%.

### `GET /api/painel/ranking/linhas`

Parâmetros opcionais: `limite` (padrão 10), `desde`, `ate`, `demonstracao`.

```json
[ { "servico": "483", "total": 21, "procedentes": 9, "confirmadas_gps": 11 } ]
```

Ordenado por `total`, do maior para o menor.

### `GET /api/painel/ranking/veiculos`

Mesmos parâmetros.

```json
[ { "id_veiculo": "B31003", "servico": "483", "total": 6, "procedentes": 3 } ]
```

Ignora as denúncias sem `id_veiculo`.

### `GET /api/painel/mapa`

Mesmos filtros de `/api/denuncias`, sem paginação, máximo de 2.000 pontos.

```json
[ { "protocolo": "FO-7K3P9Q", "latitude": -22.95, "longitude": -43.18, "tipo": "passou_direto", "status": "procedente" } ]
```

Ignora as denúncias sem coordenadas.

### `GET /api/exportar/eventos.csv` e `GET /api/exportar/decisoes.csv`

São os arquivos de entrega do desafio (denúncias e alertas do GPS), nos formatos de `referencias/modelo-eventos.csv` e `modelo-decisoes.csv`, com `id_evento = protocolo`. Por padrão exporta **só dados reais** (`demonstracao=false`), para o seed nunca ir para a entrega; `demonstracao=true` exporta só os de demonstração. Datas em UTC com `Z`; confianças com 2 casas.

- **`eventos.csv`**: uma linha por denúncia com pelo menos uma verificação, usando a mais recente. `detectado_em` = `criada_em` da verificação (nos alertas do GPS, `ocorrido_em`, o instante da detecção original); `tipo`, `servico`, `id_veiculo`, `stop_id` e `descricao` da denúncia; `evidencia`, `confianca` (= `confianca_detector`) e `modelo_detector` da verificação.
- **`decisoes.csv`**: uma linha por denúncia com decisão vigente (a última) e verificação com `modelo_triagem`, para a concordância bater com a do painel (a trilha completa fica no detalhe). Usa a verificação mais recente até `decidido_em`: `avaliado_em` = `criada_em` dela, `modelo_triagem`, `confianca_triagem`, `recomendacao` e `justificativa`. `texto_sugerido` fica vazio (não há texto sugerido na triagem de denúncias). `decisao_humana`, `operador` e `decidido_em` vêm da decisão; `texto_final` = `resultado_final` seguido de `: observacao` quando houver (ex.: `improcedente: Veículo estava em outra linha.`).
- Nos dados de demonstração, `modelo_triagem` é `demonstracao` e a evidência começa com `[demonstração]`.

## Endpoints públicos (cidadão e agente)

### `GET /api/protocolo/{protocolo}`

Andamento para o cidadão, sem dados internos. Alerta do GPS (`origem: "gps"`) devolve 404: não é denúncia de cidadão.

```json
{ "protocolo": "FO-7K3P9Q", "status": "procedente" }
```

### `POST /api/denuncias`

Usado pelo chat web e pelos testes. O agente do WhatsApp chama a mesma função de serviço por dentro.

```json
{ "canal": "web", "tipo": "passou_direto", "descricao": "...", "servico": "483", "id_veiculo": "B31003",
  "ocorrido_em": "2026-11-28T13:50:00Z", "latitude": -22.95, "longitude": -43.18, "stop_id": null, "stop_name": null }
```

- `tipo` `comboio`/`buraco` e `canal` `gps` são exclusivos dos alertas do GPS e devolvem 422.
- Opcionais: `canal` (padrão `web`), `descricao`, `id_veiculo` (gravado em maiúsculas), `ocorrido_em` (omitido = agora; qualquer fuso é convertido para UTC, sem fuso = UTC; mais de 10 min no futuro devolve 422), `latitude`, `longitude`, `stop_id` e `stop_name`.
- `servico` e `id_veiculo` têm de ser texto (`483` como número devolve 422).

Resposta 201: `{"protocolo": "FO-7K3P9Q", "status": "recebida"}`. A verificação pelo GPS roda depois e muda o status para `aguardando_decisao`.

### `POST /api/chat`

Chat web com o mesmo agente de atendimento do WhatsApp (para testar sem WhatsApp). Público, sem token.

Entrada (todos opcionais, mas é preciso mandar `texto` ou `lat`+`lon`):

```json
{ "sessao": "3f2a9c...", "texto": "quando chega o 483?", "lat": -22.9068, "lon": -43.1729 }
```

- `sessao`: id devolvido pela resposta anterior. Ausente, desconhecido ou expirado (30 min sem uso) = conversa nova.
- `texto`: até 2000 caracteres. `lat`/`lon`: localização do cidadão (vão juntos; o agente recebe como texto).

Resposta 200:

```json
{ "sessao": "3f2a9c0d1e...", "respostas": ["Opa! O ponto mais perto é ...", "Sua denúncia é anônima: não guardamos seu número."] }
```

- `sessao`: uuid hex (32 caracteres) gerado no servidor. Guarde e reenvie na próxima mensagem.
- `respostas`: uma ou mais mensagens do agente, na ordem (texto simples, pode ter `*negrito*`).
- Erros: 400 sem `texto` nem localização, ou `lat` sem `lon`; 422 campo inválido (`lat` fora de -90..90, texto longo); 503 atendente indisponível (sem `ANTHROPIC_API_KEY` ou erro na API da Anthropic). Sempre `{"detail": ...}`.
- Anonimato: o histórico fica só na memória do servidor (30 min). Nada vai para o banco além da denúncia que o cidadão confirmar (gravada com `canal: "web"`).

### `GET /health`

Resposta: `{"status": "ok", "env": "prod"}`
