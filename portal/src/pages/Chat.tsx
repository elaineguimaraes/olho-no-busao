// Chat web com o mesmo agente do WhatsApp (POST /api/chat), para testar sem WhatsApp.
// Anônimo: a sessão fica só em memória (estado React aqui, memória do servidor lá).
import { useMutation } from '@tanstack/react-query'
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { ehErroApi, enviarChat } from '../api/cliente'
import type { MensagemChat } from '../api/tipos'

type Autor = 'cidadao' | 'agente'

interface Mensagem {
  id: number
  autor: Autor
  texto: string
}

const SUGESTOES = ['Quando chega meu ônibus?', 'Quero denunciar um ônibus', 'Consultar protocolo'] as const

const LIMITE_TEXTO = 2000

/** Converte *negrito* do WhatsApp em <strong>, sem HTML cru (split com grupo de captura). */
function comNegrito(texto: string): ReactNode[] {
  return texto
    .split(/\*([^*\n]+)\*/g)
    .map((parte, i) => (i % 2 === 1 ? <strong key={i}>{parte}</strong> : parte))
}

function mensagemErroGeo(erro: GeolocationPositionError): string {
  if (erro.code === erro.PERMISSION_DENIED)
    return 'Você não permitiu o acesso à localização. Libere nas configurações do navegador ou digite o nome da rua ou do ponto.'
  if (erro.code === erro.TIMEOUT) return 'A localização demorou demais. Tente de novo.'
  return 'Não foi possível obter sua localização. Tente de novo ou digite o nome da rua ou do ponto.'
}

function BalaoMensagem({ mensagem }: { mensagem: Mensagem }) {
  const doCidadao = mensagem.autor === 'cidadao'
  return (
    <li className={`flex ${doCidadao ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[85%] rounded-cartao px-4 py-2 text-base whitespace-pre-wrap break-words ${
          doCidadao
            ? 'bg-marca text-texto-invertido'
            : 'border border-borda bg-superficie text-texto'
        }`}
      >
        <span className="sr-only">{doCidadao ? 'Você: ' : 'Olho no Busão: '}</span>
        {comNegrito(mensagem.texto)}
      </div>
    </li>
  )
}

export default function Chat() {
  const [sessao, setSessao] = useState<string | undefined>(undefined)
  const [mensagens, setMensagens] = useState<Mensagem[]>([])
  const [texto, setTexto] = useState('')
  const [erroGeo, setErroGeo] = useState<string | null>(null)
  const [buscandoGeo, setBuscandoGeo] = useState(false)
  // último corpo enviado, para o "tentar de novo" sem duplicar a mensagem do cidadão
  const [ultimoEnvio, setUltimoEnvio] = useState<MensagemChat | null>(null)
  const proximoId = useRef(0)
  const fimDaLista = useRef<HTMLLIElement>(null)

  const envio = useMutation({ mutationFn: enviarChat })

  useEffect(() => {
    fimDaLista.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [mensagens, envio.isPending])

  function adicionar(autor: Autor, textos: string[]) {
    setMensagens((atuais) => [
      ...atuais,
      ...textos.map((t) => ({ id: proximoId.current++, autor, texto: t })),
    ])
  }

  function despachar(corpo: Omit<MensagemChat, 'sessao'>) {
    const completo: MensagemChat = { ...corpo, sessao }
    setUltimoEnvio(corpo)
    envio.mutate(completo, {
      onSuccess: (resp) => {
        setSessao(resp.sessao)
        adicionar('agente', resp.respostas)
        setUltimoEnvio(null)
      },
    })
  }

  function enviarTexto(valor: string) {
    const limpo = valor.trim()
    if (!limpo || envio.isPending) return
    adicionar('cidadao', [limpo])
    setTexto('')
    setErroGeo(null)
    despachar({ texto: limpo })
  }

  function aoEnviar(e: FormEvent) {
    e.preventDefault()
    enviarTexto(texto)
  }

  function enviarLocalizacao() {
    setErroGeo(null)
    if (!('geolocation' in navigator)) {
      setErroGeo('Seu navegador não permite compartilhar a localização. Digite o nome da rua ou do ponto.')
      return
    }
    setBuscandoGeo(true)
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setBuscandoGeo(false)
        adicionar('cidadao', ['Minha localização foi enviada.'])
        despachar({ lat: pos.coords.latitude, lon: pos.coords.longitude })
      },
      (erro) => {
        setBuscandoGeo(false)
        setErroGeo(mensagemErroGeo(erro))
      },
      { enableHighAccuracy: true, timeout: 15_000, maximumAge: 60_000 },
    )
  }

  function tentarDeNovo() {
    if (ultimoEnvio) despachar(ultimoEnvio)
  }

  function novaConversa() {
    envio.reset()
    setSessao(undefined)
    setMensagens([])
    setUltimoEnvio(null)
    setErroGeo(null)
    setTexto('')
  }

  const ocupado = envio.isPending || buscandoGeo
  const erro = envio.isError ? envio.error : null
  const indisponivel = ehErroApi(erro) && erro.status === 503

  return (
    <section className="mx-auto flex max-w-3xl flex-col gap-4 text-texto">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="font-titulo text-2xl font-semibold">Converse com o Olho no Busão</h1>
          <p className="mt-1 text-sm text-texto-suave">
            Teste aqui o mesmo atendimento do WhatsApp. Anônimo: não guardamos nenhum dado seu.
          </p>
        </div>
        {mensagens.length > 0 && (
          <button
            type="button"
            onClick={novaConversa}
            disabled={envio.isPending}
            className="rounded-cartao border border-borda bg-superficie px-3 py-1.5 text-sm font-medium text-texto-suave hover:bg-fundo disabled:opacity-50"
          >
            Nova conversa
          </button>
        )}
      </header>

      <div className="flex min-h-[24rem] flex-col rounded-cartao border border-borda bg-fundo">
        <ol
          aria-live="polite"
          aria-label="Mensagens da conversa"
          className="flex max-h-[60vh] flex-1 flex-col gap-3 overflow-y-auto p-4"
        >
          {mensagens.length === 0 && !envio.isPending && (
            <li className="m-auto max-w-md text-center text-sm text-texto-suave">
              Nenhuma mensagem ainda. Escreva abaixo, envie sua localização para saber quando o ônibus chega no
              ponto mais perto ou escolha uma sugestão.
            </li>
          )}
          {mensagens.map((m) => (
            <BalaoMensagem key={m.id} mensagem={m} />
          ))}
          {envio.isPending && (
            <li className="flex justify-start" role="status">
              <span className="rounded-cartao border border-borda bg-superficie px-4 py-2 text-sm text-texto-suave italic">
                Olho no Busão está digitando…
              </span>
            </li>
          )}
          <li ref={fimDaLista} aria-hidden="true" />
        </ol>

        {erro && (
          <div
            role="alert"
            className="mx-4 mb-3 flex flex-wrap items-center justify-between gap-3 rounded-cartao border border-perigo bg-perigo-fundo px-4 py-3 text-sm text-perigo"
          >
            <p>
              {indisponivel
                ? 'Atendente indisponível agora, tente de novo em instantes.'
                : `Não foi possível enviar a mensagem. ${erro.message}`}
            </p>
            {ultimoEnvio && (
              <button
                type="button"
                onClick={tentarDeNovo}
                className="rounded-cartao bg-perigo px-3 py-1.5 text-sm font-medium text-texto-invertido hover:opacity-90"
              >
                Tentar de novo
              </button>
            )}
          </div>
        )}

        {erroGeo && (
          <p role="alert" className="mx-4 mb-3 rounded-cartao bg-alerta-fundo px-4 py-3 text-sm text-alerta">
            {erroGeo}
          </p>
        )}

        <div className="border-t border-borda bg-superficie p-4">
          <div className="mb-3 flex flex-wrap gap-2" aria-label="Sugestões de mensagem">
            {SUGESTOES.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => enviarTexto(s)}
                disabled={ocupado}
                className="rounded-selo border border-marca bg-marca-clara px-3 py-1 text-sm text-marca-escura hover:bg-superficie disabled:opacity-50"
              >
                {s}
              </button>
            ))}
          </div>

          <form onSubmit={aoEnviar} className="flex flex-wrap gap-2">
            <label htmlFor="chat-texto" className="sr-only">
              Sua mensagem
            </label>
            <input
              id="chat-texto"
              type="text"
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              maxLength={LIMITE_TEXTO}
              placeholder="Escreva sua mensagem…"
              autoComplete="off"
              className="min-w-0 flex-1 rounded-cartao border border-borda bg-superficie px-3 py-2 text-base text-texto placeholder:text-texto-suave focus:border-marca focus:outline-none"
            />
            <button
              type="submit"
              disabled={ocupado || !texto.trim()}
              className="rounded-cartao bg-marca px-4 py-2 text-base font-medium text-texto-invertido hover:bg-marca-escura disabled:opacity-50"
            >
              Enviar
            </button>
            <button
              type="button"
              onClick={enviarLocalizacao}
              disabled={ocupado}
              className="rounded-cartao border border-marca bg-superficie px-4 py-2 text-base font-medium text-marca hover:bg-marca-clara disabled:opacity-50"
            >
              {buscandoGeo ? 'Buscando localização…' : 'Enviar minha localização'}
            </button>
          </form>
        </div>
      </div>
    </section>
  )
}
