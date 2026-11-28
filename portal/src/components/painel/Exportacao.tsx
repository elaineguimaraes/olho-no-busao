// Botões dos CSVs de entrega. Os endpoints são GET abertos (docs/API.md) e, por padrão,
// exportam só dados reais: a demonstração nunca vai para a entrega, mesmo com o toggle ligado.
import { urlExportacao } from '../../api/cliente'

const botao =
  'inline-flex items-center gap-2 rounded-md border border-marca bg-superficie px-3 py-2 text-sm font-medium text-marca hover:bg-marca-clara focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-marca'

export function Exportacao() {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <a href={urlExportacao('eventos')} download="eventos.csv" className={botao}>
        <span aria-hidden>⬇</span> Baixar eventos.csv
      </a>
      <a href={urlExportacao('decisoes')} download="decisoes.csv" className={botao}>
        <span aria-hidden>⬇</span> Baixar decisões.csv
      </a>
      <span className="text-sm text-texto-suave">Só dados reais (sem demonstração).</span>
    </div>
  )
}
