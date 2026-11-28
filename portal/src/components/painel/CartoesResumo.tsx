import { useFiscalizacao } from '../../api/hooks'
import { ETAPAS, type Resumo } from '../../api/tipos'
import { formatarNumero } from './formatos'

function Cartao({ rotulo, valor, detalhe, destaque = false }: {
  rotulo: string
  valor: string
  detalhe?: string
  destaque?: boolean
}) {
  return (
    <div
      className={`rounded-cartao border bg-superficie p-4 shadow-xs ${destaque ? 'border-alerta/50' : 'border-borda'}`}
    >
      <dt className="text-sm font-medium text-texto-suave">{rotulo}</dt>
      <dd className={`mt-1 font-titulo text-3xl font-extrabold tabular-nums ${destaque ? 'text-alerta' : 'text-texto'}`}>
        {valor}
      </dd>
      {detalhe && <dd className="mt-1 text-sm text-texto-suave">{detalhe}</dd>}
    </div>
  )
}

/** Meta da Prefeitura para a concordância IA × servidor (docs/REGRAS.md, triagem). */
const META_CONCORDANCIA = 0.85

/** Cartões do topo do painel: tudo o que está na fila (denúncias de cidadãos e alertas do GPS). */
export function CartoesResumo({ resumo }: { resumo: Resumo }) {
  const fiscalizacao = useFiscalizacao({})
  const acoes = fiscalizacao.data ?? []
  const contar = (s: string) => acoes.filter((a) => a.status === s).length
  const verificadas = Object.values(resumo.por_resultado_gps).reduce((a, b) => a + b, 0)
  const concordancia = resumo.concordancia_ia_operador
  const aDecidir = ETAPAS.a_decidir.reduce((soma, s) => soma + (resumo.por_status[s] ?? 0), 0)
  return (
    <dl className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
      <Cartao
        rotulo="Na fila"
        valor={formatarNumero(resumo.total)}
        detalhe={`${formatarNumero(resumo.por_origem.cidadao)} de cidadãos · ${formatarNumero(resumo.por_origem.gps)} alertas do GPS`}
      />
      <Cartao
        rotulo="A decidir"
        valor={formatarNumero(aDecidir)}
        detalhe="Fila do servidor"
        destaque={aDecidir > 0}
      />
      <Cartao
        rotulo="Procedentes"
        valor={formatarNumero(resumo.por_status.procedente)}
        detalhe="Decididas pelo servidor"
      />
      <Cartao
        rotulo="Fiscalização em campo"
        valor={fiscalizacao.data ? formatarNumero(acoes.length) : '—'}
        detalhe={
          fiscalizacao.data
            ? `${contar('pendente')} pendentes · ${contar('em_campo')} em campo · ${contar('concluida')} concluídas`
            : 'Carregando…'
        }
      />
      <Cartao
        rotulo="GPS confirma o relato"
        valor={formatarNumero(resumo.por_resultado_gps.confirmada)}
        detalhe={`de ${formatarNumero(verificadas)} verificadas`}
      />
      <Cartao
        rotulo="Concordância IA × servidor"
        valor={concordancia === null ? '—' : `${Math.round(concordancia * 100)}%`}
        detalhe={
          concordancia === null
            ? `Sem decisões ainda · meta ${Math.round(META_CONCORDANCIA * 100)}%`
            : `Recomendações aceitas · meta ${Math.round(META_CONCORDANCIA * 100)}% ${concordancia >= META_CONCORDANCIA ? '(atingida)' : '(abaixo)'}`
        }
        destaque={concordancia !== null && concordancia < META_CONCORDANCIA}
      />
    </dl>
  )
}
