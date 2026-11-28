// Página inicial pública (/): o que é o Olho no Busão e como o cidadão usa (chat, WhatsApp, consulta).
// Projeto independente: não usa brasão nem se apresenta como canal oficial da Prefeitura.
import { Link } from 'react-router-dom'

/** Número do atendente no WhatsApp (E.164 sem +), vindo do build. Vazio = sem botão do WhatsApp. */
const WHATSAPP = (import.meta.env.VITE_WHATSAPP_NUMERO ?? '').replace(/\D/g, '')
const LINK_WHATSAPP = WHATSAPP ? `https://wa.me/${WHATSAPP}?text=${encodeURIComponent('Oi')}` : ''

const BOTAO = 'inline-flex items-center justify-center rounded-cartao px-5 py-2.5 text-sm font-semibold'

function Passo({ numero, titulo, children }: { numero: number; titulo: string; children: string }) {
  return (
    <li className="flex gap-4">
      <span
        aria-hidden="true"
        className="flex size-9 shrink-0 items-center justify-center rounded-full bg-marca font-titulo text-sm font-bold text-texto-invertido"
      >
        {numero}
      </span>
      <div>
        <h3 className="font-titulo font-semibold text-texto">{titulo}</h3>
        <p className="mt-0.5 text-sm text-texto-suave">{children}</p>
      </div>
    </li>
  )
}

export default function LandingPage() {
  return (
    <div className="space-y-12 pb-10">
      <section className="rounded-cartao bg-marca-escura px-6 py-12 text-center text-texto-invertido shadow-md md:px-16">
        <h1 className="font-titulo text-3xl font-extrabold md:text-5xl">Olho no Busão</h1>
        <p className="mx-auto mt-3 max-w-xl text-lg font-medium text-marca-clara">
          Saiba quando chega. Avise quando falha.
        </p>
        <p className="mx-auto mt-3 max-w-2xl text-base text-marca-clara">
          Pergunte quando o ônibus chega no seu ponto ou denuncie um problema, de forma{' '}
          <strong className="text-texto-invertido">anônima</strong>: sem cadastro, sem app e sem guardar seu
          telefone.
        </p>
        <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
          <Link to="/chat" className={`${BOTAO} bg-superficie text-marca-escura hover:bg-marca-clara`}>
            Abrir o chat
          </Link>
          {LINK_WHATSAPP && (
            <a
              href={LINK_WHATSAPP}
              target="_blank"
              rel="noopener noreferrer"
              className={`${BOTAO} border border-marca-clara text-texto-invertido hover:bg-superficie/10`}
            >
              Falar pelo WhatsApp
            </a>
          )}
          <Link
            to="/consulta"
            className={`${BOTAO} border border-marca-clara text-texto-invertido hover:bg-superficie/10`}
          >
            Consultar protocolo
          </Link>
        </div>
      </section>

      <section className="mx-auto max-w-3xl">
        <h2 className="font-titulo text-2xl font-bold text-texto">Como funciona</h2>
        <ol className="mt-6 space-y-5">
          <Passo numero={1} titulo="Previsão de chegada">
            Mande sua localização e veja o ponto mais próximo, as linhas que passam e em quantos minutos chega o
            próximo ônibus, pelo GPS da SMTR.
          </Passo>
          <Passo numero={2} titulo="Denúncia anônima">
            Passou direto, demorou, desviou, correu demais? Conte o que houve e receba um protocolo. Não guardamos
            telefone nem nome.
          </Passo>
          <Passo numero={3} titulo="Conferida pelo GPS">
            Regras automáticas comparam o relato com o GPS dos ônibus. Um modelo de linguagem recomenda, e uma
            pessoa da equipe decide.
          </Passo>
          <Passo numero={4} titulo="Acompanhe pelo protocolo">
            Consulte a situação da denúncia quando quiser, só com o protocolo.
          </Passo>
        </ol>
      </section>

      <section className="mx-auto max-w-3xl rounded-cartao border border-borda bg-superficie p-6 text-sm text-texto-suave shadow-xs">
        <h2 className="font-titulo text-lg font-bold text-texto">Sobre o projeto</h2>
        <p className="mt-2">
          O Olho no Busão é um projeto independente, feito no Builders Day Rio. Não é canal oficial da Prefeitura
          do Rio. Usa dados abertos de GPS e GTFS da SMTR.
        </p>
        <p className="mt-2">
          Trabalha na equipe que analisa as denúncias?{' '}
          <Link to="/login" className="font-medium text-marca underline">
            Entre na área do servidor
          </Link>
          .
        </p>
      </section>
    </div>
  )
}
