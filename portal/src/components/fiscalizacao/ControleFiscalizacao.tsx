// Etapa da ação de fiscalização em campo (pendente → em campo → concluída), usada no detalhe e na fila.
import { useState } from 'react'
import { ehErro401 } from '../../api/cliente'
import { useAtualizarFiscalizacao } from '../../api/hooks'
import { COR_FISCALIZACAO, ROTULO_FISCALIZACAO } from '../../api/rotulos'
import { STATUS_FISCALIZACAO, type StatusFiscalizacao } from '../../api/tipos'
import { FOCO } from '../denuncias/formatos'

export function SeloFiscalizacao({ status }: { status: StatusFiscalizacao }) {
  return (
    <span
      className={`inline-flex items-center rounded-selo px-2 py-0.5 text-sm font-medium ring-1 ring-inset ${COR_FISCALIZACAO[status]}`}
    >
      {ROTULO_FISCALIZACAO[status]}
    </span>
  )
}

const ACAO: Record<StatusFiscalizacao, string> = {
  pendente: 'Voltar para pendente',
  em_campo: 'Enviar equipe a campo',
  concluida: 'Concluir fiscalização',
}

interface Props {
  protocolo: string
  status: StatusFiscalizacao
  observacao: string
  /** Versão compacta para a linha da fila. */
  compacto?: boolean
}

export function ControleFiscalizacao({ protocolo, status, observacao, compacto = false }: Props) {
  const mutacao = useAtualizarFiscalizacao()
  const [texto, setTexto] = useState(observacao)
  const proximas = STATUS_FISCALIZACAO.filter((s) => s !== status)
  const erro = mutacao.isError && !ehErro401(mutacao.error) ? mutacao.error.message : null

  function mudar(novo: StatusFiscalizacao) {
    mutacao.mutate({ protocolo, corpo: { status: novo, observacao: texto.trim() } })
  }

  return (
    <div className="space-y-2">
      <label className="block text-sm font-medium text-texto">
        {compacto ? <span className="sr-only">Registro da fiscalização</span> : 'Registro da fiscalização'}
        <textarea
          rows={compacto ? 1 : 2}
          maxLength={1000}
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          placeholder="Ex.: empresa notificada; fiscal no ponto às 17h"
          className={`mt-1 block w-full rounded-md border border-borda bg-superficie px-3 py-1.5 text-sm text-texto ${FOCO}`}
        />
      </label>
      <div className="flex flex-wrap gap-2">
        {proximas
          .filter((s) => !(status === 'concluida' && s === 'pendente'))
          .map((s) => (
            <button
              key={s}
              type="button"
              disabled={mutacao.isPending}
              onClick={() => mudar(s)}
              className={`rounded-md px-3 py-1.5 text-sm font-medium disabled:opacity-60 ${FOCO} ${
                s === 'pendente'
                  ? 'border border-borda text-texto-suave hover:bg-neutro-fundo'
                  : 'bg-marca text-texto-invertido hover:bg-marca-escura'
              }`}
            >
              {status === 'concluida' && s === 'em_campo' ? 'Reabrir' : ACAO[s]}
            </button>
          ))}
        {texto.trim() !== observacao && (
          <button
            type="button"
            disabled={mutacao.isPending}
            onClick={() => mudar(status)}
            className={`rounded-md border border-marca px-3 py-1.5 text-sm font-medium text-marca hover:bg-marca-clara ${FOCO}`}
          >
            Salvar registro
          </button>
        )}
      </div>
      {erro && (
        <p role="alert" className="text-sm text-perigo">
          Não foi possível atualizar: {erro}
        </p>
      )}
    </div>
  )
}
