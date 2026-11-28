// Pede o token do servidor (PORTAL_ADMIN_TOKEN) e o nome do servidor; guarda no localStorage.
// Uso no detalhe: abrir quando não houver token ou quando a decisão voltar 401 (ehErro401 em cliente.ts).
import { useState, type FormEvent } from 'react'
import { gravarOperador, gravarToken, lerOperador, lerToken } from '../lib/armazenamento'

interface Props {
  aberto: boolean
  aoFechar: () => void
  /** Chamado depois de salvar, com o nome do servidor (ex.: para reenviar a decisão). */
  aoSalvar?: (operador: string) => void
  /** Mostra o aviso de token inválido (resposta 401). */
  tokenInvalido?: boolean
}

export function ModalToken({ aberto, aoFechar, aoSalvar, tokenInvalido }: Props) {
  if (!aberto) return null
  return <Conteudo aoFechar={aoFechar} aoSalvar={aoSalvar} tokenInvalido={tokenInvalido} />
}

function Conteudo({ aoFechar, aoSalvar, tokenInvalido }: Omit<Props, 'aberto'>) {
  // remonta a cada abertura, então o estado inicial relê o localStorage
  const [token, setToken] = useState(() => (tokenInvalido ? '' : (lerToken() ?? '')))
  const [operador, setOperador] = useState(() => lerOperador() ?? '')

  function enviar(e: FormEvent) {
    e.preventDefault()
    const t = token.trim()
    const o = operador.trim()
    if (!t || !o) return
    gravarToken(t)
    gravarOperador(o)
    aoSalvar?.(o)
    aoFechar()
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-texto/50 p-4"
      onClick={aoFechar}
      role="presentation"
    >
      <form
        role="dialog"
        aria-modal="true"
        aria-labelledby="titulo-modal-token"
        onSubmit={enviar}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-md rounded-cartao bg-superficie p-6 shadow-xl"
      >
        <h2 id="titulo-modal-token" className="font-titulo text-lg font-semibold text-texto">
          Acesso do servidor
        </h2>
        <p className="mt-1 text-sm text-texto-suave">
          Para ver e decidir as denúncias, informe o token do portal e o seu nome. Eles ficam guardados só neste navegador.
        </p>
        {tokenInvalido && (
          <p className="mt-3 rounded-md bg-perigo-fundo px-3 py-2 text-sm text-perigo">
            O token informado foi recusado pela API. Confira e tente de novo.
          </p>
        )}

        <label className="mt-4 block text-sm font-medium text-texto">
          Token do portal
          <input
            type="password"
            autoComplete="off"
            required
            autoFocus
            value={token}
            onChange={(e) => setToken(e.target.value)}
            className="mt-1 block w-full rounded-md border border-borda bg-superficie px-3 py-2 text-texto focus:border-marca focus:outline-none"
          />
        </label>

        <label className="mt-3 block text-sm font-medium text-texto">
          Seu nome (servidor)
          <input
            type="text"
            required
            placeholder="Ex.: Ana (SMTR)"
            value={operador}
            onChange={(e) => setOperador(e.target.value)}
            className="mt-1 block w-full rounded-md border border-borda bg-superficie px-3 py-2 text-texto focus:border-marca focus:outline-none"
          />
        </label>

        <div className="mt-6 flex justify-end gap-2">
          <button
            type="button"
            onClick={aoFechar}
            className="rounded-md px-3 py-2 text-sm font-medium text-texto-suave hover:bg-neutro-fundo"
          >
            Cancelar
          </button>
          <button
            type="submit"
            className="rounded-md bg-marca px-3 py-2 text-sm font-medium text-texto-invertido hover:bg-marca-escura"
          >
            Salvar
          </button>
        </div>
      </form>
    </div>
  )
}
