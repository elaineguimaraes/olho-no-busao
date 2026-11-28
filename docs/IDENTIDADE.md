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

## Tokens visuais (preencher)

Os valores ficam em `portal/src/styles/tema.css`. Mudou lá? Atualize esta tabela.

| Token | Uso | Valor atual (provisório) | Valor final |
| --- | --- | --- | --- |
| `marca` | Cabeçalho, botões principais | `#1d4ed8` | |
| `marca-escura` | Hover, fundo do cabeçalho | `#1e3a8a` | |
| `marca-clara` | Fundos de destaque suaves | `#dbeafe` | |
| `destaque` | Chamadas de atenção, números-chave | `#f59e0b` | |
| `fundo`, `superficie`, `borda` | Página, cartões, divisórias | `#f8fafc`, `#ffffff`, `#e2e8f0` | |
| `texto`, `texto-suave`, `texto-invertido` | Textos | `#0f172a`, `#475569`, `#ffffff` | |
| `sucesso` / `perigo` / `alerta` / `neutro` (+ `-fundo`) | Selos do GPS: confirma / não confirma / inconclusivo / não verificável | verde / vermelho / âmbar / cinza | |
| `demonstracao` (+ `-fundo`) | Selo "Demonstração" | `#7c3aed` | |
| `font-titulo`, `font-texto` | Tipografia | fonte do sistema | |
| `radius-cartao`, `radius-selo` | Cantos | `0.75rem`, total | |

**Regras para os valores:**

- Contraste de pelo menos 4,5:1 para texto (confira em https://webaim.org/resources/contrastchecker/).
- As cores semânticas não podem ser confundidas entre si nem com a marca: verde, vermelho e âmbar precisam continuar significando confirma, não confirma e inconclusivo.
- Fonte da web, se usar: no máximo 2 famílias, carregadas no `portal/index.html`.

## Arquivos da marca

- Coloque logotipo, ícone e imagens em `portal/public/marca/` (SVG de preferência, depois PNG).
- O favicon fica em `portal/public/favicon.svg`.
- Exportações para a apresentação ficam na mesma pasta, para a designer pegar.
