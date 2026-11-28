// Estados obrigatórios de toda tela (docs/PORTAL.md): carregando, vazio (com explicação) e erro (com "tentar de novo").
import type { ReactNode } from 'react'

export function Carregando({ mensagem = 'Carregando…' }: { mensagem?: string }) {
  return (
    <div role="status" aria-live="polite" className="flex items-center gap-3 py-10 text-slate-500">
      <span className="size-5 animate-spin rounded-full border-2 border-slate-300 border-t-blue-600" />
      {mensagem}
    </div>
  )
}

export function Vazio({ mensagem, children }: { mensagem: string; children?: ReactNode }) {
  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-white px-6 py-10 text-center text-slate-600">
      <p>{mensagem}</p>
      {children && <div className="mt-3">{children}</div>}
    </div>
  )
}

export function Erro({ erro, aoTentarDeNovo }: { erro: unknown; aoTentarDeNovo?: () => void }) {
  const mensagem = erro instanceof Error ? erro.message : 'Algo deu errado.'
  return (
    <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-6 py-6 text-red-800">
      <p className="font-medium">Não foi possível carregar os dados.</p>
      <p className="mt-1 text-sm">{mensagem}</p>
      {aoTentarDeNovo && (
        <button
          type="button"
          onClick={aoTentarDeNovo}
          className="mt-4 rounded-md bg-red-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-red-800"
        >
          Tentar de novo
        </button>
      )}
    </div>
  )
}
