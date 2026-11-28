// Histórico de decisões (trilha de auditoria). A API manda em ordem cronológica; a vigente é a última.
import { ROTULO_DECISAO_HUMANA } from '../../api/rotulos'
import type { Decisao } from '../../api/tipos'
import { formatarDataRio } from '../../lib/datas'
import { SeloStatus } from '../Selos'
import { Cartao } from './Verificacao'

export function HistoricoDecisoes({ decisoes }: { decisoes: Decisao[] }) {
  return (
    <Cartao titulo="Histórico de decisões" id="titulo-historico">
      {decisoes.length === 0 ? (
        <p className="text-base text-texto-suave">Nenhuma decisão ainda. A primeira decisão aparece aqui.</p>
      ) : (
        <ol className="space-y-3">
          {decisoes.map((d, i) => {
            const vigente = i === decisoes.length - 1
            return (
              <li
                key={`${d.decidido_em}-${i}`}
                className={`rounded-md border p-3 ${vigente ? 'border-marca/50 bg-marca-clara/30' : 'border-borda'}`}
              >
                <div className="flex flex-wrap items-center gap-2">
                  <SeloStatus status={d.resultado_final} />
                  <span className="text-sm font-medium text-texto">{ROTULO_DECISAO_HUMANA[d.decisao_humana]}</span>
                  {vigente && (
                    <span className="text-sm font-semibold text-marca-escura">· decisão vigente</span>
                  )}
                </div>
                <p className="mt-1 text-sm text-texto-suave">
                  {formatarDataRio(d.decidido_em)} · {d.operador}
                </p>
                {d.observacao && <p className="mt-1 whitespace-pre-line text-base text-texto">{d.observacao}</p>}
              </li>
            )
          })}
        </ol>
      )}
    </Cartao>
  )
}
