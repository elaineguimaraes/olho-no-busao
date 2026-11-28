import type { ReactNode } from 'react'

/** Cartão com título, usado por gráficos, rankings e mapa do painel. */
export function Bloco({
  titulo,
  descricao,
  children,
  className = '',
}: {
  titulo: string
  descricao?: string
  children: ReactNode
  className?: string
}) {
  return (
    <section className={`rounded-cartao border border-borda bg-superficie p-4 shadow-xs ${className}`}>
      <h2 className="font-titulo text-lg font-bold text-texto">{titulo}</h2>
      {descricao && <p className="mt-0.5 text-sm text-texto-suave">{descricao}</p>}
      <div className="mt-3">{children}</div>
    </section>
  )
}

