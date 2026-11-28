// Landing page pública do Olho no Busão (/).
// Foco: encaminhar o cidadão para o WhatsApp e explicar o serviço de forma clara.
// Número oficial: +55 (21) 99087-4921 / https://wa.me/5521990874921?text=Oi
import { Link } from 'react-router-dom'

const WA_NUMERO = '+55 (21) 99087-4921'
const WA_LINK = 'https://wa.me/5521990874921?text=Oi'
const WA_TEXTO_CURTO = '5521990874921'

// QR Code inline em SVG simples (módulos representados por caminho).
// Em produção, gerar com qrcode.js ou substituir por imagem gerada.
// Este SVG é gerado a partir da URL https://wa.me/5521990874921?text=Oi
function QrCodeWhatsApp() {
  return (
    <div className="flex flex-col items-center gap-2">
      <div className="rounded-xl border-4 border-marca bg-white p-2 shadow-md">
        {/* QR Code simples via serviço externo (carregado na rede) */}
        <img
          src={`https://api.qrserver.com/v1/create-qr-code/?size=160x160&data=${encodeURIComponent(WA_LINK)}`}
          alt={`QR Code para abrir o WhatsApp no número ${WA_NUMERO}`}
          width={160}
          height={160}
          className="rounded-lg"
          loading="lazy"
        />
      </div>
      <p className="text-center text-xs text-texto-suave">
        Aponte a câmera para abrir o WhatsApp
      </p>
    </div>
  )
}

function PassoItem({ numero, titulo, descricao }: { numero: number; titulo: string; descricao: string }) {
  return (
    <div className="flex gap-4">
      <div
        className="flex size-9 shrink-0 items-center justify-center rounded-full bg-marca font-titulo text-sm font-bold text-texto-invertido"
        aria-hidden="true"
      >
        {numero}
      </div>
      <div>
        <h3 className="font-titulo font-semibold text-texto">{titulo}</h3>
        <p className="mt-0.5 text-sm text-texto-suave">{descricao}</p>
      </div>
    </div>
  )
}

function CardRecurso({ icone, titulo, descricao }: { icone: string; titulo: string; descricao: string }) {
  return (
    <div className="rounded-cartao border border-borda bg-superficie p-5 shadow-xs">
      <span className="text-3xl" role="img" aria-hidden="true">{icone}</span>
      <h3 className="mt-3 font-titulo font-semibold text-texto">{titulo}</h3>
      <p className="mt-1 text-sm text-texto-suave">{descricao}</p>
    </div>
  )
}

export default function LandingPage() {
  return (
    <div className="space-y-16 pb-16">
      {/* ===== HERO ===== */}
      <section className="rounded-cartao bg-gradient-to-br from-marca-escura to-marca px-6 py-14 text-center text-texto-invertido shadow-md md:px-16">
        <h1 className="font-titulo text-3xl font-extrabold leading-tight md:text-5xl">
          Olho no Busão
        </h1>
        <p className="mx-auto mt-4 max-w-xl text-lg font-medium text-marca-clara md:text-xl">
          Saiba quando chega. Avise quando falha.
        </p>
        <p className="mx-auto mt-3 max-w-2xl text-sm text-marca-clara/80">
          Consulte a previsão de chegada do ônibus no seu ponto e registre denúncias de forma{' '}
          <strong className="text-texto-invertido">100% anônima</strong>, pelo WhatsApp — sem app,
          sem cadastro, sem identificação.
        </p>

        {/* CTA principal */}
        <div className="mt-8 flex flex-col items-center gap-4 sm:flex-row sm:justify-center">
          <a
            href={WA_LINK}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 rounded-cartao bg-[#25D366] px-6 py-3 text-base font-bold text-white shadow-lg transition hover:bg-[#1ebe59] focus:outline-none focus:ring-2 focus:ring-white"
          >
            <svg className="size-6" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
              <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z" />
            </svg>
            Falar pelo WhatsApp
          </a>
          <div className="text-sm text-marca-clara/80">
            Número:{' '}
            <span className="font-mono font-bold text-texto-invertido">{WA_NUMERO}</span>
          </div>
        </div>
      </section>

      {/* ===== QR Code + Número ===== */}
      <section className="flex flex-col items-center gap-8 md:flex-row md:justify-center md:gap-16">
        <QrCodeWhatsApp />
        <div className="text-center md:text-left">
          <h2 className="font-titulo text-xl font-bold text-texto">Escaneie para abrir o WhatsApp</h2>
          <p className="mt-2 text-texto-suave">
            Ou salve o número oficial nos seus contatos:
          </p>
          <p className="mt-1 font-mono text-2xl font-bold text-marca">{WA_NUMERO}</p>
          <a
            href={WA_LINK}
            target="_blank"
            rel="noopener noreferrer"
            className="mt-3 inline-block rounded-cartao border border-marca px-4 py-2 text-sm font-medium text-marca hover:bg-marca-clara focus:outline-none focus:ring-2 focus:ring-marca"
          >
            Abrir no WhatsApp
          </a>
        </div>
      </section>

      {/* ===== O que você pode fazer ===== */}
      <section className="mx-auto max-w-3xl">
        <h2 className="font-titulo text-2xl font-bold text-texto">O que fazer no WhatsApp</h2>
        <p className="mt-2 text-texto-suave">
          Após enviar "Oi" para{' '}
          <span className="font-mono font-semibold text-texto">{WA_NUMERO}</span>, o atendente te guia:
        </p>
        <div className="mt-6 space-y-5">
          <PassoItem
            numero={1}
            titulo="Previsão de chegada em tempo real"
            descricao="Envie sua localização e receba em segundos: qual o ponto mais próximo, quais linhas passam e em quantos minutos o próximo ônibus chega — com base no GPS ao vivo da SMTR."
          />
          <PassoItem
            numero={2}
            titulo="Denúncia 100% anônima com protocolo"
            descricao="Relate: ônibus que passou direto, demora ou atraso, desvio de rota, excesso de velocidade, lotação, conservação ou conduta. O GPS verifica automaticamente e você recebe um protocolo (FO-XXXXXX) para acompanhar."
          />
          <PassoItem
            numero={3}
            titulo="Consultar o andamento da sua denúncia"
            descricao="A qualquer momento, envie 'Consultar protocolo' e informe o FO-XXXXXX. Nenhum dado seu é guardado — só o protocolo."
          />
        </div>
      </section>

      {/* ===== Links complementares ===== */}
      <section className="mx-auto max-w-3xl">
        <h2 className="font-titulo text-xl font-bold text-texto">Outras formas de usar</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <CardRecurso
            icone="💬"
            titulo="Chat Web"
            descricao="Mesmo atendente do WhatsApp direto no navegador, sem app. Útil se o número tiver limite de destinatários."
          />
          <CardRecurso
            icone="🔍"
            titulo="Consultar Protocolo"
            descricao="Acompanhe o status da sua denúncia sem precisar de cadastro. Basta informar o FO-XXXXXX."
          />
          <CardRecurso
            icone="📊"
            titulo="Painel da Prefeitura"
            descricao="Veja o painel de denúncias, ranking de linhas e mapa ao vivo (acesso para servidores da SMTR)."
          />
        </div>

        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            to="/chat"
            className="inline-flex items-center gap-2 rounded-cartao border border-marca px-4 py-2 text-sm font-medium text-marca hover:bg-marca-clara focus:outline-none focus:ring-2 focus:ring-marca"
          >
            💬 Abrir Chat Web
          </Link>
          <Link
            to="/consultar"
            className="inline-flex items-center gap-2 rounded-cartao border border-borda bg-superficie px-4 py-2 text-sm font-medium text-texto-suave hover:bg-fundo focus:outline-none focus:ring-2 focus:ring-marca"
          >
            🔍 Consultar Protocolo
          </Link>
        </div>
      </section>

      {/* ===== Como funciona (técnico) ===== */}
      <section className="mx-auto max-w-3xl rounded-cartao border border-borda bg-superficie p-6 shadow-xs">
        <h2 className="font-titulo text-xl font-bold text-texto">Como funciona por dentro</h2>
        <ol className="mt-4 space-y-3 text-sm text-texto-suave">
          <li>
            <strong className="text-texto">1. Você denuncia</strong> — via WhatsApp ou Chat Web. O agente
            extrai linha, local e horário e confirma antes de registrar.
          </li>
          <li>
            <strong className="text-texto">2. O GPS verifica</strong> — as regras <code>regras-gps-v1</code>{' '}
            cruzam o relato com o GPS ao vivo da SMTR: "confirmada", "sem evidência" ou "inconclusiva".
          </li>
          <li>
            <strong className="text-texto">3. A IA recomenda</strong> — um modelo de linguagem diferente
            analisa a evidência e recomenda (nunca decide).
          </li>
          <li>
            <strong className="text-texto">4. O servidor decide</strong> — um fiscal da SMTR vê tudo no portal
            e registra a decisão. Nenhuma denúncia vira "procedente" sem essa decisão humana.
          </li>
        </ol>
        <p className="mt-4 text-xs text-texto-suave">
          GPS e dados de mobilidade: <strong>SMTR, Prefeitura do Rio de Janeiro</strong>.{' '}
          Suas denúncias são anônimas: nenhum dado pessoal é guardado.
        </p>
      </section>
    </div>
  )
}
