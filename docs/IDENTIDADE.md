# Identidade · Olho no Busão

Dona: a pessoa da identidade visual. Este documento é a referência da marca para o portal, para as mensagens do WhatsApp e para a apresentação final (a designer e o agente `apresentador` usam daqui).

## Marca

- **Nome:** Olho no Busão
- **Slogan:** Saiba quando chega. Avise quando falha.
- **Ideia central:** duplo sentido de "ficar de olho". Acompanhar o ônibus que vem (previsão de chegada) e acompanhar o serviço (denúncia anônima conferida pelo GPS).
- **O que NÃO somos:** canal oficial da Prefeitura. Usamos dados abertos da SMTR. Não use brasão, logotipo nem cores oficiais da Prefeitura, e não use o nome "1746". Fonte dos dados: "SMTR, Prefeitura do Rio de Janeiro".

## Tom de voz

- **Cidadão (WhatsApp):** próximo, carioca na medida, frases curtas, sem jargão. "Seu 483 chega em 4 min no ponto Visconde de Ouro Preto."
- **Servidor (portal):** claro e objetivo, termos de fiscalização, sem gíria. "GPS confirma o relato."
- **Sempre:** reforce o anonimato ("não guardamos seu número") e trate denúncia como relato a verificar, nunca como acusação.

## Tokens visuais

Os valores ficam em `portal/src/styles/tema.css`. Mudou lá? Atualize esta tabela.

| Token | Uso | Valor atual (provisório) | Valor final |
| --- | --- | --- | --- |
| `marca` | Cabeçalho, botões principais | `#1d4ed8` | `#1D4ED8` |
| `marca-escura` | Hover, fundo do cabeçalho | `#1e3a8a` | `#1E3A8A` |
| `marca-clara` | Fundos de destaque suaves | `#dbeafe` | `#DBEAFE` |
| `destaque` | Chamadas de atenção, números-chave | `#f59e0b` | `#0E7490` |
| `fundo`, `superficie`, `borda` | Página, cartões, divisórias | `#f8fafc`, `#ffffff`, `#e2e8f0` | `#F8FAFC`, `#FFFFFF`, `#CBD5E1` |
| `texto`, `texto-suave`, `texto-invertido` | Textos | `#0f172a`, `#475569`, `#ffffff` | `#0F172A`, `#475569`, `#FFFFFF` |
| `sucesso` / `perigo` / `alerta` / `neutro` (+ `-fundo`) | Selos do GPS: confirma / não confirma / inconclusivo / não verificável | verde / vermelho / âmbar / cinza | `#166534` (`#DCFCE7`) / `#B91C1C` (`#FEE2E2`) / `#92400E` (`#FEF3C7`) / `#374151` (`#F3F4F6`) |
| `demonstracao` (+ `-fundo`) | Selo "Demonstração" | `#7c3aed` | `#6D28D9` (`#EDE9FE`) |
| `font-titulo`, `font-texto` | Tipografia | fonte do sistema | `'Plus Jakarta Sans', sans-serif` / `'Inter', sans-serif` |
| `radius-cartao`, `radius-selo` | Cantos | `0.75rem`, total | `12px`, `9999px` |

### Fontes (Google Fonts em `portal/index.html`)

- **Títulos (`font-titulo`):** `'Plus Jakarta Sans', sans-serif` — pesos `700` e `800`.
- **Texto corrido (`font-texto`):** `'Inter', sans-serif` — pesos `400`, `500`, `600` e `700`.

### Contrastes verificados (WCAG AA ≥ 4,5:1)

| Combinação (texto sobre fundo) | Razão de contraste |
| --- | --- |
| `texto` (`#0F172A`) em `fundo` (`#F8FAFC`) / `superficie` (`#FFFFFF`) | `17,06:1` / `17,85:1` |
| `texto-suave` (`#475569`) em `fundo` (`#F8FAFC`) / `superficie` (`#FFFFFF`) | `7,24:1` / `7,58:1` |
| `texto-invertido` (`#FFFFFF`) em `marca` (`#1D4ED8`) / `marca-escura` (`#1E3A8A`) | `6,70:1` / `10,36:1` |
| `marca-clara` (`#DBEAFE`) em `marca-escura` (`#1E3A8A`) | `8,49:1` |
| `marca-escura` (`#1E3A8A`) em `marca-clara` (`#DBEAFE`) | `8,49:1` |
| `destaque` (`#0E7490`) em `superficie` (`#FFFFFF`) / `fundo` (`#F8FAFC`) | `5,36:1` / `5,12:1` |
| `sucesso` (`#166534`) em `sucesso-fundo` (`#DCFCE7`) | `6,49:1` |
| `perigo` (`#B91C1C`) em `perigo-fundo` (`#FEE2E2`) / `texto-invertido` em `perigo` | `5,30:1` / `6,47:1` |
| `alerta` (`#92400E`) em `alerta-fundo` (`#FEF3C7`) | `6,37:1` |
| `neutro` (`#374151`) em `neutro-fundo` (`#F3F4F6`) | `9,37:1` |
| `demonstracao` (`#6D28D9`) em `demonstracao-fundo` (`#EDE9FE`) | `5,98:1` |

**Regras para os valores:**

- Contraste de pelo menos 4,5:1 para texto (confira em https://webaim.org/resources/contrastchecker/).
- As cores semânticas não podem ser confundidas entre si nem com a marca: verde, vermelho e âmbar precisam continuar significando confirma, não confirma e inconclusivo.
- Fonte da web, se usar: no máximo 2 famílias, carregadas no `portal/index.html`.

## Arquivos da marca

- Coloque logotipo, ícone e imagens em `portal/public/marca/` (SVG de preferência, depois PNG).
- Arquivos criados: `portal/public/marca/icone.svg`, `portal/public/marca/logo-horizontal.svg`, `portal/public/marca/logo-vertical.svg`, `portal/public/marca/avatar-whatsapp.png` (640×640) e `portal/public/favicon.svg`.
- O favicon fica em `portal/public/favicon.svg`.
- Exportações para a apresentação ficam na mesma pasta, para a designer pegar.
