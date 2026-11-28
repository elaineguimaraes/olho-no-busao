// Tabela da lista de denúncias. Clicar na linha (ou no protocolo, pelo teclado) abre o detalhe.
import { Link, useNavigate } from 'react-router-dom'
import { ROTULO_RECOMENDACAO, ROTULO_TIPO, SEM_VALOR } from '../../api/rotulos'
import type { DenunciaResumo, Ordem } from '../../api/tipos'
import { formatarDataRio } from '../../lib/datas'
import { SeloDemonstracao, SeloGps, SeloOrigem, SeloStatus } from '../Selos'
import { FOCO } from './formatos'

interface Props {
  itens: DenunciaResumo[]
  ordem: Ordem
  aoOrdenarOcorrencia: () => void
}

const TH = 'px-3 py-2 text-left text-sm font-semibold text-texto'
const TD = 'px-3 py-2 text-sm text-texto align-top'

export function TabelaDenuncias({ itens, ordem, aoOrdenarOcorrencia }: Props) {
  const navegar = useNavigate()
  const ordemOcorrido = ordem === 'ocorrido_em' ? 'ascending' : ordem === '-ocorrido_em' ? 'descending' : 'none'

  return (
    <div className="overflow-x-auto rounded-cartao border border-borda bg-superficie">
      <table className="min-w-full divide-y divide-borda">
        <caption className="sr-only">Denúncias e alertas do GPS. Clique numa linha para abrir o detalhe.</caption>
        <thead className="bg-fundo">
          <tr>
            <th scope="col" className={TH}>
              Protocolo
            </th>
            <th scope="col" className={TH} aria-sort={ordemOcorrido}>
              <button
                type="button"
                onClick={aoOrdenarOcorrencia}
                className={`inline-flex items-center gap-1 rounded hover:text-marca ${FOCO}`}
                title="Ordenar pela data em que ocorreu"
              >
                Quando ocorreu
                <span aria-hidden="true">
                  {ordemOcorrido === 'ascending' ? '↑' : ordemOcorrido === 'descending' ? '↓' : '↕'}
                </span>
              </button>
            </th>
            <th scope="col" className={TH}>
              Linha
            </th>
            <th scope="col" className={TH}>
              Ônibus
            </th>
            <th scope="col" className={TH}>
              Tipo
            </th>
            <th scope="col" className={TH}>
              Ponto
            </th>
            <th scope="col" className={TH}>
              Confirmação pelo GPS
            </th>
            <th scope="col" className={TH}>
              Recomendação da IA
            </th>
            <th scope="col" className={TH}>
              Status
            </th>
            <th scope="col" className={TH}>
              <span className="sr-only">Selos de origem e demonstração</span>
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-borda">
          {itens.map((d) => (
            <tr
              key={d.protocolo}
              onClick={() => navegar(`/portal/denuncias/${encodeURIComponent(d.protocolo)}`)}
              className="cursor-pointer hover:bg-marca-clara/40"
            >
              <td className={`${TD} whitespace-nowrap`}>
                <Link
                  to={`/portal/denuncias/${encodeURIComponent(d.protocolo)}`}
                  onClick={(e) => e.stopPropagation()}
                  className={`rounded font-mono font-medium text-marca hover:underline ${FOCO}`}
                >
                  {d.protocolo}
                </Link>
              </td>
              <td className={`${TD} whitespace-nowrap tabular-nums`}>{formatarDataRio(d.ocorrido_em)}</td>
              <td className={`${TD} whitespace-nowrap font-mono`}>{d.servico || SEM_VALOR}</td>
              <td className={`${TD} whitespace-nowrap font-mono`}>{d.id_veiculo ?? SEM_VALOR}</td>
              <td className={TD}>{ROTULO_TIPO[d.tipo]}</td>
              <td className={`${TD} max-w-56`}>{d.stop_name ?? SEM_VALOR}</td>
              <td className={TD}>
                <SeloGps resultado={d.resultado_gps} />
              </td>
              <td className={TD}>{d.recomendacao ? ROTULO_RECOMENDACAO[d.recomendacao] : SEM_VALOR}</td>
              <td className={TD}>
                <SeloStatus status={d.status} />
              </td>
              <td className={TD}>
                <div className="flex flex-wrap gap-1">
                  <SeloOrigem origem={d.origem} />
                  <SeloDemonstracao demonstracao={d.demonstracao} />
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function Paginacao({
  pagina,
  porPagina,
  total,
  aoIrPara,
}: {
  pagina: number
  porPagina: number
  total: number
  aoIrPara: (pagina: number) => void
}) {
  const paginas = Math.max(1, Math.ceil(total / porPagina))
  const inicio = total === 0 ? 0 : (pagina - 1) * porPagina + 1
  const fim = Math.min(total, pagina * porPagina)
  const classeBotao = `rounded-md border border-borda px-3 py-1.5 text-sm font-medium text-texto hover:bg-neutro-fundo disabled:cursor-not-allowed disabled:opacity-50 ${FOCO}`

  return (
    <nav aria-label="Paginação" className="mt-3 flex flex-wrap items-center gap-3 text-sm text-texto-suave">
      <span>
        Mostrando {Math.min(inicio, fim)}–{fim} de {total}
      </span>
      <div className="ml-auto flex items-center gap-2">
        <button type="button" className={classeBotao} disabled={pagina <= 1} onClick={() => aoIrPara(pagina - 1)}>
          ← Anterior
        </button>
        <span aria-current="page">
          Página {pagina} de {paginas}
        </span>
        <button type="button" className={classeBotao} disabled={pagina >= paginas} onClick={() => aoIrPara(pagina + 1)}>
          Próxima →
        </button>
      </div>
    </nav>
  )
}
