import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useFiscalizacao } from '../api/hooks'
import { ROTULO_FISCALIZACAO, ROTULO_TIPO, SEM_VALOR } from '../api/rotulos'
import { STATUS_FISCALIZACAO, type AcaoFiscalizacao, type StatusFiscalizacao } from '../api/tipos'
import { FOCO } from '../components/denuncias/formatos'
import { Carregando, Erro, Vazio } from '../components/Estados'
import { ControleFiscalizacao, SeloFiscalizacao } from '../components/fiscalizacao/ControleFiscalizacao'
import { SeloDemonstracao, SeloGps, SeloOrigem } from '../components/Selos'
import { formatarDataRio } from '../lib/datas'

// Fila de fiscalização em campo (/portal/fiscalizacao): denúncia procedente que o servidor enviou para fiscalização vira uma ação.
// Agrupada por linha, para a equipe abordar a empresa com todos os relatos da linha de uma vez.

function agruparPorLinha(acoes: AcaoFiscalizacao[]): [string, AcaoFiscalizacao[]][] {
  const grupos = new Map<string, AcaoFiscalizacao[]>()
  for (const a of acoes) grupos.set(a.servico, [...(grupos.get(a.servico) ?? []), a])
  // linhas com mais ações primeiro: é onde a abordagem à empresa rende mais
  return [...grupos.entries()].sort((x, y) => y[1].length - x[1].length || x[0].localeCompare(y[0]))
}

function Acao({ a }: { a: AcaoFiscalizacao }) {
  return (
    <li className="grid gap-3 border-t border-borda py-3 lg:grid-cols-[1fr_22rem]">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <Link
            to={`/portal/denuncias/${encodeURIComponent(a.protocolo)}`}
            className={`rounded font-mono text-sm font-semibold text-marca hover:underline ${FOCO}`}
          >
            {a.protocolo}
          </Link>
          <SeloFiscalizacao status={a.status} />
          <SeloGps resultado={a.resultado_gps} />
          <SeloOrigem origem={a.origem} />
          <SeloDemonstracao demonstracao={a.demonstracao} />
        </div>
        <p className="mt-1 text-base text-texto">
          {ROTULO_TIPO[a.tipo]} · ônibus <span className="font-mono">{a.id_veiculo ?? SEM_VALOR}</span>
          {a.stop_name && <> · {a.stop_name}</>}
        </p>
        <p className="text-sm text-texto-suave">
          Ocorreu em {formatarDataRio(a.ocorrido_em)} · na fila desde {formatarDataRio(a.criada_em)}
          {a.responsavel && <> · {a.responsavel}</>}
        </p>
      </div>
      <ControleFiscalizacao
        key={`${a.protocolo}-${a.atualizada_em}`}
        protocolo={a.protocolo}
        status={a.status}
        observacao={a.observacao}
        compacto
      />
    </li>
  )
}

export default function Fiscalizacao() {
  const [aba, setAba] = useState<StatusFiscalizacao | 'todas'>('pendente')
  const consulta = useFiscalizacao(aba === 'todas' ? {} : { status: [aba] })
  const todas = useFiscalizacao({})
  const contagem = (s: StatusFiscalizacao) => todas.data?.filter((a) => a.status === s).length

  return (
    <section aria-labelledby="titulo-fiscalizacao">
      <h1 id="titulo-fiscalizacao" className="font-titulo text-2xl font-semibold text-texto">
        Fiscalização em campo
      </h1>
      <p className="mt-1 text-sm text-texto-suave">
        Denúncias procedentes enviadas para fiscalização viram ações para a equipe de campo abordar a empresa da linha. Agrupadas por
        linha, da que tem mais relatos para a que tem menos.
      </p>

      <div role="tablist" aria-label="Etapa da fiscalização" className="mt-4 flex flex-wrap gap-2">
        {[...STATUS_FISCALIZACAO, 'todas' as const].map((s) => {
          const ativo = aba === s
          const n = s === 'todas' ? todas.data?.length : contagem(s)
          return (
            <button
              key={s}
              role="tab"
              aria-selected={ativo}
              onClick={() => setAba(s)}
              className={`rounded-md px-3 py-1.5 text-sm font-medium ${FOCO} ${
                ativo ? 'bg-marca text-texto-invertido' : 'border border-borda bg-superficie text-texto hover:bg-neutro-fundo'
              }`}
            >
              {s === 'todas' ? 'Todas' : ROTULO_FISCALIZACAO[s]}
              {n !== undefined && <span className="ml-1.5 opacity-80">({n})</span>}
            </button>
          )
        })}
      </div>

      <div className="mt-4">
        {consulta.isPending ? (
          <Carregando mensagem="Carregando ações de fiscalização…" />
        ) : consulta.isError ? (
          <Erro erro={consulta.error} aoTentarDeNovo={() => consulta.refetch()} />
        ) : consulta.data.length === 0 ? (
          <Vazio
            mensagem={
              aba === 'pendente'
                ? 'Nenhuma ação pendente. Denúncias procedentes enviadas para fiscalização aparecem aqui.'
                : 'Nenhuma ação nesta etapa.'
            }
          />
        ) : (
          <div className="space-y-4">
            {agruparPorLinha(consulta.data).map(([servico, acoes]) => (
              <section
                key={servico}
                aria-label={`Linha ${servico}`}
                className="rounded-cartao border border-borda bg-superficie px-5 pt-4 pb-1"
              >
                <div className="flex flex-wrap items-baseline justify-between gap-2 pb-2">
                  <h2 className="font-titulo text-lg font-semibold text-texto">
                    Linha <span className="font-mono">{servico}</span>
                  </h2>
                  <p className="text-sm text-texto-suave">
                    {acoes.length} {acoes.length === 1 ? 'ação' : 'ações'}
                  </p>
                </div>
                <ul>
                  {acoes.map((a) => (
                    <Acao key={a.protocolo} a={a} />
                  ))}
                </ul>
              </section>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}
