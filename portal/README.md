# Olho no Busão · Portal da Prefeitura

*Saiba quando chega. Avise quando falha.*

Portal do servidor da SMTR: as denúncias anônimas chegam com a conferência do GPS e a recomendação do agente, e o servidor decide.
Especificação das telas: [`docs/PORTAL.md`](../docs/PORTAL.md). Contrato da API: [`docs/API.md`](../docs/API.md).

Stack: React 19, Vite, TypeScript, Tailwind CSS v4, React Router, TanStack Query e Recharts.

## Como rodar

```bash
# backend (na raiz do repositório)
.venv/Scripts/python -m app.seed                        # denúncias de demonstração
.venv/Scripts/python -m uvicorn app.main:app --reload   # API em http://localhost:8000

# portal
cd portal
npm install
npm run dev      # http://localhost:5173
npm run build    # checagem de tipos + build de produção (precisa passar antes do push)
npm run lint
```

Em dev, o `vite.config.ts` faz proxy de `/api` e `/health` para `http://localhost:8000`, então **não precisa de `.env`**.
`VITE_API_URL` só é necessário para apontar para uma API em outro endereço (ver `.env.example`). Em produção fica vazio: o Caddy serve o portal e a API no mesmo domínio.

## Estrutura

```
src/
  api/
    tipos.ts       tipos espelhando docs/API.md (enums como union types + listas TIPOS, STATUS...)
    cliente.ts     uma função por endpoint, ErroApi (status + detail), urlExportacao()
    hooks.ts       hooks TanStack Query (useDenuncias, useDenuncia, useResumo, useRanking*, useMapa, useDecidir)
    rotulos.ts     rótulos em português e cores dos selos
  lib/
    datas.ts        formatarDataRio(iso) → "28/11 10:50" (America/Sao_Paulo)
    filtrosUrl.ts   filtros da lista na query string (useFiltrosDenunciasUrl, linkDenuncias)
    demonstracao.ts contexto do toggle "Incluir dados de demonstração"
    armazenamento.ts localStorage seguro (portal_token, portal_operador)
  components/
    Layout.tsx      cabeçalho (nome, navegação, toggle de demonstração, relógio do Rio) + rodapé
    Estados.tsx     Carregando, Vazio, Erro (com "Tentar de novo")
    Selos.tsx       SeloGps, SeloStatus, SeloDemonstracao
    ModalToken.tsx  pede token e nome do servidor
    ProvedorDemonstracao.tsx
  pages/            Painel (/), ListaDenuncias (/denuncias), DetalheDenuncia (/denuncias/:protocolo), NaoEncontrado
  App.tsx           rotas + QueryClient
```

As páginas são **stubs**: já buscam os dados certos e mostram os estados. O que falta está em comentários `// TODO(portal):` em cada página (busque por `TODO(portal)`).

## Onde cada coisa fica

- **Nova chamada à API:** função em `api/cliente.ts` + hook em `api/hooks.ts`. Mudou o contrato: atualize `docs/API.md` e `api/tipos.ts` juntos.
- **Texto de enum na tela:** `api/rotulos.ts` (nunca escreva "Procedente" solto no JSX).
- **Data na tela:** sempre `formatarDataRio` de `lib/datas.ts`.
- **Link para a lista filtrada** (ranking do painel): `linkDenuncias({ servico: '483' })`.
- **Decisão:** `useDecidir(protocolo)`. Se `ehErro401(mutation.error)` ou não houver token, abra `<ModalToken />` e reenvie. O hook já atualiza detalhe, lista e painel.

## Regras

1. **Toda chamada passa por `api/cliente.ts`** (via hooks). Nenhuma tela chama `fetch`.
2. **Nenhum dado fixo no código.** Tudo vem da API; dado de exemplo só pelo seed do backend.
3. **Selo de demonstração** em toda denúncia com `demonstracao: true` (`<SeloDemonstracao />`). O toggle do cabeçalho já filtra todos os hooks (`demonstracao=false` quando desligado).
4. **Horário do Rio na tela**; a API manda UTC. Para filtrar por período, mande `desde`/`ate` em UTC ISO com `Z`.
5. **Evento não é fato:** "GPS confirma o relato", nunca "infração comprovada".
6. **Estados obrigatórios** em toda tela: carregando, vazio (com explicação) e erro (com "Tentar de novo").
7. **Anonimato:** não existe dado do cidadão; nunca crie campo de nome ou telefone do cidadão.
