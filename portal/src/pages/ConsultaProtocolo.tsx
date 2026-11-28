// Consulta pública de protocolo (FO-XXXXXX) — sem login, sem cadastro.
// GET /api/protocolo/{protocolo} — retorna tipo, serviço, criada_em e status.
import { useState, type FormEvent } from 'react'
import { urlApi } from '../api/cliente'

type StatusPublico = {
  protocolo: string
  tipo: string
  servico: string
  criada_em: string
  status: string
}

const ROTULO_STATUS_PT: Record<string, string> = {
  recebida: 'Recebida',
  verificando: 'Em verificação',
  aguardando_decisao: 'Aguardando decisão',
  procedente: 'Procedente',
  improcedente: 'Improcedente',
  arquivada: 'Arquivada',
}

const COR_STATUS: Record<string, string> = {
  recebida: 'bg-neutro-fundo text-neutro',
  verificando: 'bg-alerta-fundo text-alerta',
  aguardando_decisao: 'bg-alerta-fundo text-alerta',
  procedente: 'bg-sucesso-fundo text-sucesso',
  improcedente: 'bg-perigo-fundo text-perigo',
  arquivada: 'bg-neutro-fundo text-neutro',
}

function formatarData(iso: string): string {
  try {
    return new Date(iso).toLocaleString('pt-BR', {
      timeZone: 'America/Sao_Paulo',
      day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit',
    })
  } catch {
    return iso
  }
}

export default function ConsultaProtocolo() {
  const [protocolo, setProtocolo] = useState('')
  const [resultado, setResultado] = useState<StatusPublico | null>(null)
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(false)

  async function buscar(e: FormEvent) {
    e.preventDefault()
    const p = protocolo.trim().toUpperCase()
    if (!p) return
    setErro(null)
    setResultado(null)
    setCarregando(true)
    try {
      const resp = await fetch(urlApi(`/api/protocolo/${encodeURIComponent(p)}`))
      if (resp.status === 404) {
        setErro(`Protocolo "${p}" não encontrado. Verifique se digitou corretamente.`)
      } else if (!resp.ok) {
        setErro(`Erro ao consultar o protocolo (código ${resp.status}).`)
      } else {
        setResultado(await resp.json() as StatusPublico)
      }
    } catch {
      setErro('Não foi possível conectar ao servidor. Tente de novo em instantes.')
    } finally {
      setCarregando(false)
    }
  }

  return (
    <section className="mx-auto max-w-xl space-y-6">
      <header>
        <h1 className="font-titulo text-2xl font-bold text-texto">Consultar protocolo</h1>
        <p className="mt-1 text-sm text-texto-suave">
          Acompanhe o andamento da sua denúncia sem precisar de cadastro.
          Informe o protocolo no formato <code className="font-mono">FO-XXXXXX</code>.
        </p>
      </header>

      <form onSubmit={buscar} className="flex flex-wrap gap-2">
        <label htmlFor="protocolo-input" className="sr-only">Protocolo</label>
        <input
          id="protocolo-input"
          type="text"
          value={protocolo}
          onChange={(e) => setProtocolo(e.target.value.toUpperCase())}
          placeholder="FO-7K3P9Q"
          maxLength={10}
          className="min-w-0 flex-1 rounded-cartao border border-borda bg-superficie px-4 py-2 font-mono text-base text-texto placeholder:text-texto-suave focus:border-marca focus:outline-none"
          autoComplete="off"
          spellCheck={false}
        />
        <button
          type="submit"
          disabled={carregando || !protocolo.trim()}
          className="rounded-cartao bg-marca px-5 py-2 text-sm font-semibold text-texto-invertido hover:bg-marca-escura disabled:opacity-50"
        >
          {carregando ? 'Consultando…' : 'Consultar'}
        </button>
      </form>

      {erro && (
        <p role="alert" className="rounded-cartao border border-perigo bg-perigo-fundo px-4 py-3 text-sm text-perigo">
          {erro}
        </p>
      )}

      {resultado && (
        <div className="rounded-cartao border border-borda bg-superficie p-5 shadow-xs">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <h2 className="font-mono text-lg font-semibold text-texto">{resultado.protocolo}</h2>
            <span className={`rounded-selo px-3 py-1 text-xs font-semibold ${COR_STATUS[resultado.status] ?? 'bg-neutro-fundo text-neutro'}`}>
              {ROTULO_STATUS_PT[resultado.status] ?? resultado.status}
            </span>
          </div>
          <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-texto-suave">Tipo</dt>
              <dd className="font-medium text-texto capitalize">{resultado.tipo.replace(/_/g, ' ')}</dd>
            </div>
            <div>
              <dt className="text-texto-suave">Linha</dt>
              <dd className="font-mono font-medium text-texto">{resultado.servico}</dd>
            </div>
            <div className="sm:col-span-2">
              <dt className="text-texto-suave">Registrada em</dt>
              <dd className="font-medium text-texto">{formatarData(resultado.criada_em)}</dd>
            </div>
          </dl>
          <p className="mt-4 text-xs text-texto-suave">
            Sua denúncia é anônima. Nenhum dado pessoal foi guardado.
          </p>
        </div>
      )}
    </section>
  )
}
