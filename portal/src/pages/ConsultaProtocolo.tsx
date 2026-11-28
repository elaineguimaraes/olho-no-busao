// Consulta pública do protocolo (/consulta), sem login: GET /api/protocolo/{p} devolve só protocolo e situação.
// O protocolo fica na URL (?p=FO-XXXXXX) para dar para compartilhar o link.
import { useState, type FormEvent } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ehErroApi } from '../api/cliente'
import { useConsultaProtocolo } from '../api/hooks'
import { Carregando, Erro, Vazio } from '../components/Estados'
import { SeloStatus } from '../components/Selos'

/** FO-XXXXXX (denúncia de cidadão). Ignora espaços e aceita minúsculas. */
function normalizar(p: string): string {
  return p.replace(/\s+/g, '').toUpperCase()
}

export default function ConsultaProtocolo() {
  const [params, setParams] = useSearchParams()
  const protocolo = normalizar(params.get('p') ?? '')
  const [texto, setTexto] = useState(protocolo)
  const consulta = useConsultaProtocolo(protocolo)

  function buscar(e: FormEvent) {
    e.preventDefault()
    const p = normalizar(texto)
    if (p) setParams({ p })
  }

  return (
    <section className="mx-auto max-w-xl space-y-6">
      <header>
        <h1 className="font-titulo text-2xl font-bold text-texto">Consultar protocolo</h1>
        <p className="mt-1 text-sm text-texto-suave">
          Veja a situação da sua denúncia. Sem cadastro: basta o protocolo que você recebeu, no formato{' '}
          <code className="font-mono">FO-XXXXXX</code>.
        </p>
      </header>

      <form onSubmit={buscar} className="flex flex-wrap gap-2">
        <label htmlFor="protocolo" className="sr-only">
          Protocolo
        </label>
        <input
          id="protocolo"
          type="text"
          value={texto}
          onChange={(e) => setTexto(e.target.value.toUpperCase())}
          placeholder="FO-XXXXXX"
          maxLength={12}
          autoComplete="off"
          spellCheck={false}
          className="min-w-0 flex-1 rounded-cartao border border-borda bg-superficie px-4 py-2 font-mono text-base text-texto placeholder:text-texto-suave focus:border-marca focus:outline-none"
        />
        <button
          type="submit"
          disabled={!texto.trim()}
          className="rounded-cartao bg-marca px-5 py-2 text-sm font-semibold text-texto-invertido hover:bg-marca-escura disabled:opacity-50"
        >
          Consultar
        </button>
      </form>

      {!protocolo ? (
        <Vazio mensagem="Digite o protocolo para ver a situação da denúncia." />
      ) : consulta.isPending ? (
        <Carregando mensagem="Consultando…" />
      ) : consulta.isError ? (
        ehErroApi(consulta.error) && consulta.error.naoEncontrado ? (
          <Vazio mensagem={`Protocolo ${protocolo} não encontrado. Confira se digitou certo.`} />
        ) : (
          <Erro erro={consulta.error} aoTentarDeNovo={() => void consulta.refetch()} />
        )
      ) : (
        <div className="rounded-cartao border border-borda bg-superficie p-5 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="font-mono text-lg font-semibold text-texto">{consulta.data.protocolo}</h2>
            <SeloStatus status={consulta.data.status} />
          </div>
          <p className="mt-4 text-sm text-texto-suave">
            A denúncia é anônima: nenhum dado seu foi guardado, só o protocolo. Cada relato é conferido com o GPS
            dos ônibus e decidido por uma pessoa da equipe.
          </p>
        </div>
      )}
    </section>
  )
}
