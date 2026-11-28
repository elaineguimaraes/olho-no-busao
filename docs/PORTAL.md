# Especificação do portal da Prefeitura (v0)

**Para quem:** o servidor da SMTR que fiscaliza o serviço de ônibus (e o jurado, no papel dele).
**O que resolve:** hoje as reclamações chegam soltas e sem prova. No portal, cada denúncia anônima chega com a conferência do GPS e a recomendação do agente, e o servidor decide em poucos cliques.
**Contrato de dados:** `docs/API.md`. Não invente campos. Se faltar algo, combine com quem cuida do backend e atualize o contrato.

## Stack e configuração

- **Stack:** React, Vite e TypeScript na pasta `portal/`. Tailwind para estilo, Recharts para gráficos, React Router para as rotas e TanStack Query para os dados.
- **URL da API:** a variável `VITE_API_URL`, vazia por padrão. As chamadas são relativas (`/api/...`): em desenvolvimento, o proxy do Vite repassa para `localhost:8000`; em produção, o Caddy serve o portal no mesmo domínio da API. Só preencha para apontar o portal local para outra API (ex.: a da VPS).
- **Rodar localmente:**
  - backend: `.venv/Scripts/python -m app.seed` (gera denúncias de demonstração) e depois `.venv/Scripts/python -m uvicorn app.main:app --reload`;
  - portal: `cd portal && npm install && npm run dev`, que abre em http://localhost:5173.
- **Tipos:** `portal/src/api/tipos.ts` espelha `docs/API.md`, e `portal/src/api/cliente.ts` concentra as chamadas. Nenhuma tela chama `fetch` diretamente.

## Regras de interface

- **Horário:** a API manda UTC. Exiba no horário do Rio (`America/Sao_Paulo`) no formato `28/11 10:50`.
- **Anonimato:** não existe dado do cidadão para mostrar. Nunca crie campo de nome ou telefone.
- **Selo "Demonstração":** toda denúncia com `demonstracao: true` mostra um selo visível. No cabeçalho, um filtro global "Incluir dados de demonstração" (ligado por padrão).
- **Evento não é fato:** a verificação pelo GPS e a recomendação são **indícios**. Use textos como "GPS confirma o relato", nunca "infração comprovada".
- **Rótulos em português** para os enums (ficam em `portal/src/api/rotulos.ts`):
  - `tipo`: passou_direto → "Não parou no ponto", demora → "Demora / intervalo longo", nao_passou → "Ônibus não passou", desvio → "Fora do itinerário", velocidade → "Direção perigosa", lotacao → "Lotação", conservacao → "Conservação / ar-condicionado", conduta → "Conduta da tripulação", outro → "Outro".
  - `resultado_gps`: confirmada → "GPS confirma" (verde), sem_evidencia → "GPS não confirma" (vermelho), inconclusiva → "Inconclusivo" (amarelo), nao_verificavel → "Não verificável pelo GPS" (cinza).
  - `status`: recebida → "Recebida", verificando → "Verificando", aguardando_decisao → "Aguardando decisão", procedente → "Procedente", improcedente → "Improcedente", arquivada → "Arquivada". As cores dos selos de status são a proposta que já está em `portal/src/api/rotulos.ts`.
- **Estados obrigatórios** em toda tela: carregando, vazio (com explicação) e erro (com botão "tentar de novo").
- **Desktop primeiro** (projeção e computador do jurado), mas sem quebrar no celular.

## Telas

### P0: obrigatórias para a demo

**1. Painel (`/`)**
- **Cartões:** total de denúncias, últimas 24 horas, a decidir e concordância IA × servidor (em %, ou "sem decisões ainda").
- **Gráficos:**
  - denúncias por tipo (barras horizontais);
  - por hora do dia (barras, de 0 a 23 h);
  - resultado da verificação pelo GPS (barras ou rosca com as 4 categorias).
- **Rankings:** linhas mais denunciadas (top 10: linha, total, procedentes, confirmadas pelo GPS) e ônibus mais denunciados (top 10: número do ônibus, linha, total, procedentes).
- **Navegação:** clicar numa linha ou num ônibus do ranking abre a lista já filtrada.
- **Endpoints:** `/api/painel/resumo`, `/api/painel/ranking/linhas`, `/api/painel/ranking/veiculos`.

**2. Lista de denúncias (`/denuncias`)**
- **Etapas em abas:** A decidir (`recebida` + `verificando` + `aguardando_decisao`, que para o servidor são a mesma coisa), Procedentes, Improcedentes, Arquivadas e Todas.
- **Filtros numa linha só:** linha, ônibus, tipo, resultado do GPS, origem, período (24 h, 7 dias, 30 dias) e busca. Seleções aplicam na hora; texto com Enter ou ao sair do campo. Os filtros ficam na URL (query string), para o link ser compartilhável e para o ranking poder abrir a lista filtrada.
- **Tabela:**
  - colunas: protocolo, quando ocorreu, linha, ônibus, tipo, ponto, selo do GPS, recomendação da IA, status, selo de demonstração;
  - ordenação por data;
  - paginação de 50 em 50;
  - clicar na linha abre o detalhe.
- **Endpoint:** `/api/denuncias`.

**3. Detalhe da denúncia (`/denuncias/:protocolo`)**
- **Relato:** tipo, descrição, linha, ônibus, ponto, quando ocorreu, quando foi recebida, canal.
- **Verificação pelo GPS:** selo, evidência (texto legível), confiança do detector. O modelo fica gravado (CSV e API), mas não aparece na tela.
- **Recomendação do agente:** recomendação, confiança e justificativa.
- **Histórico de decisões** (trilha de auditoria): quem, quando, decisão, resultado e observação.
- **Ação do servidor:** quatro botões diretos: **Procedente · só confirmar** (pontua contra a linha e a empresa no ranking, sem equipe em campo; ex.: excesso de velocidade), **Procedente · enviar para fiscalização** (pontua no ranking e vira ação de campo), **Improcedente** e **Inconclusiva · arquivar** (não pontua nem gera ação), com a recomendação do agente marcada (`procedente` → só confirmar, `fiscalizar` → enviar, `inconclusiva` → arquivar). Observação opcional. O portal calcula `decisao_humana` comparando com a recomendação: igual = `aceitou` (IA `inconclusiva` + **Inconclusiva · arquivar** também), o oposto (procedente ↔ improcedente) = `rejeitou`, o resto = `ajustou` (inclusive IA inconclusiva e servidor decidindo: a ação sai e a métrica mostra que a IA não resolveu sozinha). O operador é o servidor logado.
- **Fiscalização em campo:** quando procedente e enviada para fiscalização, cartão com a etapa (pendente, em campo, concluída), o registro da equipe e os botões para avançar.
- **Endpoints:** `GET /api/denuncias/{protocolo}` e `POST /api/denuncias/{protocolo}/decisao`.

**4. Fiscalização em campo (`/portal/fiscalizacao`)**
- Só a denúncia decidida **Procedente · enviar para fiscalização** vira ação para a equipe de campo abordar a empresa. **Procedente · só confirmar** pontua no ranking, mas não entra aqui.
- Abas: Pendente, Em campo, Concluída e Todas, com contagem. Ações agrupadas por linha (a com mais ações primeiro).
- Cada ação: protocolo (abre o detalhe), selos, tipo, ônibus, ponto, quando ocorreu, registro da equipe e botões para mudar de etapa.
- **Endpoints:** `GET /api/fiscalizacao` e `POST /api/fiscalizacao/{protocolo}`.

### P1: se der tempo

- **Mapa** das denúncias no painel e da posição no detalhe (react-leaflet com tiles do OpenStreetMap). Endpoint: `/api/painel/mapa`.
- **Botões de exportação** "Baixar eventos.csv" e "Baixar decisões.csv" (links para `/api/exportar/...`).
- **Atualização automática** do painel e da lista a cada 15 s (refetchInterval), para a denúncia feita no WhatsApp durante a demo aparecer sozinha.

### P2: só no fim

- Página por linha (`/linhas/:servico`) com o histórico da linha.
- Página "Sobre os dados": fonte "SMTR, Prefeitura do Rio de Janeiro", anonimato e o que é demonstração.

## Critérios de aceite da v0

1. Com o backend local e o seed rodado, as três telas P0 mostram dados reais da API, sem nenhum dado fixo no código do portal.
2. Uma decisão feita no detalhe aparece no histórico, muda o status e altera a concordância no painel.
3. Filtros na URL: abrir `/denuncias?servico=483&status=aguardando_decisao` mostra só essas denúncias.
4. `npm run build` passa sem erro de TypeScript.
5. Os dados de demonstração estão sempre identificados como tal.

## Divisão sugerida do trabalho no portal

1. Layout, rotas, cliente da API e rótulos. Já vem pronto no esqueleto.
2. Lista com filtros na URL.
3. Detalhe com a decisão.
4. Painel com gráficos e rankings.
5. P1.
