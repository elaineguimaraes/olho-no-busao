# Regras do portal (frontend)

Vale para qualquer pessoa ou Claude mexendo em `portal/`. Complementa o `CLAUDE.md` da raiz, que também vale e prevalece em caso de conflito. Especificação das telas: `docs/PORTAL.md`. Contrato da API: `docs/API.md`. Identidade visual: `docs/IDENTIDADE.md`.

## Antes de começar qualquer tarefa

1. `git pull --rebase` no `main` e crie um branch: `portal/<tela>` (ex.: `portal/painel`) ou `identidade/<assunto>`.
2. Leia `docs/PORTAL.md` (a seção da sua tela) e confira os tipos em `src/api/tipos.ts`.
3. Rode o backend com dados de demonstração (ver o `README.md` desta pasta). Nunca desenvolva contra dados inventados.

## Quem mexe em quê (para não haver conflito)

| Arquivos | Dona |
| --- | --- |
| `src/styles/tema.css`, `public/marca/`, `docs/IDENTIDADE.md` | Identidade |
| `src/components/` (componentes compartilhados) | Identidade, ou combinar no grupo antes |
| `src/pages/Painel.tsx` e o que só ele usa | Quem pegou o Painel |
| `src/pages/ListaDenuncias.tsx` | Quem pegou a Lista |
| `src/pages/DetalheDenuncia.tsx` | Quem pegou o Detalhe |
| `src/api/` (`tipos.ts`, `cliente.ts`, `hooks.ts`, `rotulos.ts`) | Só muda junto com `docs/API.md`; avise quem cuida do backend |
| Fora de `portal/` | Não mexa. Peça no grupo |

Componente que só uma tela usa fica junto da tela (`src/pages/painel/GraficoTipos.tsx`). Ele só vai para `src/components/` quando uma segunda tela precisar.

## Regras inegociáveis

1. **Dados só da API.** Toda chamada passa por `src/api/cliente.ts` e pelos hooks de `src/api/hooks.ts`. Proibido `fetch` direto numa tela e proibido dado fixo no código (desclassifica o time). Precisou de um campo que não existe? É mudança de contrato: `docs/API.md`, backend e `tipos.ts` juntos.
2. **Identidade visual só por tokens.** Cores, fontes e raios vêm de `src/styles/tema.css` (`bg-marca`, `text-texto-suave`, `border-borda`, `rounded-cartao`, `font-titulo`...). Nada de hex solto nem cores cruas do Tailwind (`blue-600`, `slate-50`) para a marca. Cor nova: peça à identidade, que adiciona o token.
3. **Rótulos em português** vêm de `src/api/rotulos.ts`. Não escreva o texto de um enum direto na tela.
4. **Horário do Rio** sempre por `src/lib/datas.ts`. A API manda UTC.
5. **Anonimato.** Não existe dado do cidadão. Nunca crie campo, coluna ou texto com nome, telefone ou contato de quem denunciou.
6. **Demonstração sempre visível.** Item com `demonstracao: true` mostra o `SeloDemonstracao`.
7. **Evento não é fato.** Use "GPS confirma o relato", "indício", "recomendação". Nunca "infração comprovada".
8. **Estados em toda tela:** `Carregando`, `Vazio` (com explicação) e `Erro` (com "tentar de novo"), de `src/components/Estados.tsx`.
9. **Acessível e legível na projeção:** contraste suficiente, texto de pelo menos 14 px, botões com rótulo claro, gráficos com legenda e título.
10. **Sem bibliotecas novas** sem combinar no grupo. Já temos React Router, TanStack Query, Recharts e Tailwind. O mapa (react-leaflet) é P1 e precisa ser combinado.

## Antes de abrir o PR

```bash
npm run build   # tem de passar sem erro de TypeScript
npm run lint    # sem erros
```

- Confira a tela no navegador com o backend rodando: carregando, vazio, erro e com dados.
- PR pequeno e com uma tela ou um assunto. Preencha o checklist do template.
- O CI precisa ficar verde antes do merge. Faça o merge assim que estiver verde: PR parado gera conflito.

## Pedidos típicos ao Claude (copie e adapte)

- "Implemente a tela Painel seguindo `docs/PORTAL.md`, a seção P0 1, usando os hooks de `src/api/hooks.ts` e os tokens de `src/styles/tema.css`. Rode build e lint no final."
- "Aplique a identidade de `docs/IDENTIDADE.md` em `src/styles/tema.css` e troque, em `src/components/`, as cores cruas do Tailwind pelos tokens."
