// Botões dos CSVs de entrega. Os endpoints exigem o token do servidor (docs/API.md), então o download
// é feito por fetch com o cabeçalho. Por padrão, exportam só dados reais: a demonstração nunca vai para a entrega.
import { useState } from 'react'
import { baixarExportacao } from '../../api/cliente'

const botao =
  'inline-flex items-center gap-2 rounded-md border border-marca bg-superficie px-3 py-2 text-sm font-medium text-marca hover:bg-marca-clara focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-marca disabled:opacity-60'

export function Exportacao() {
  const [erro, setErro] = useState(false)
  const baixar = (arquivo: 'eventos' | 'decisoes') => {
    setErro(false)
    baixarExportacao(arquivo).catch(() => setErro(true))
  }
  return (
    <div className="flex flex-wrap items-center gap-2">
      <button type="button" onClick={() => baixar('eventos')} className={botao}>
        <span aria-hidden>⬇</span> Baixar eventos.csv
      </button>
      <button type="button" onClick={() => baixar('decisoes')} className={botao}>
        <span aria-hidden>⬇</span> Baixar decisões.csv
      </button>
      <span className="text-sm text-texto-suave">Só dados reais (sem demonstração).</span>
      {erro && <span className="text-sm text-perigo">Não foi possível baixar. Confira o token e tente de novo.</span>}
    </div>
  )
}
