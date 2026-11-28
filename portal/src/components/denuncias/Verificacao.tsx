// Verificação pelo GPS e recomendação do agente (docs/PORTAL.md, P0 3).
// "Evento não é fato": o resultado do GPS é um indício, a recomendação é só recomendação.
import type { ReactNode } from 'react'
import { ROTULO_RECOMENDACAO, SEM_VALOR } from '../../api/rotulos'
import type { Verificacao } from '../../api/tipos'
import { formatarDataRio } from '../../lib/datas'
import { SeloGps } from '../Selos'
import { formatarConfianca } from './formatos'

const FRASE_GPS = {
  confirmada: 'O GPS confirma o relato (indício, não prova).',
  sem_evidencia: 'O GPS não confirma o relato.',
  inconclusiva: 'O GPS não permite concluir.',
  nao_verificavel: 'Este tipo de relato não pode ser conferido pelo GPS.',
} as const

export function Campo({ rotulo, children }: { rotulo: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-sm font-medium text-texto-suave">{rotulo}</dt>
      <dd className="mt-0.5 text-base text-texto">{children}</dd>
    </div>
  )
}

export function Cartao({ titulo, children, id }: { titulo: string; children: ReactNode; id: string }) {
  return (
    <section aria-labelledby={id} className="rounded-cartao border border-borda bg-superficie p-5">
      <h2 id={id} className="font-titulo text-lg font-semibold text-texto">
        {titulo}
      </h2>
      <div className="mt-3">{children}</div>
    </section>
  )
}

function BlocoGps({ v }: { v: Verificacao }) {
  return (
    <div>
      <div className="flex flex-wrap items-center gap-2">
        <SeloGps resultado={v.resultado_gps} />
        <span className="text-sm text-texto">{FRASE_GPS[v.resultado_gps]}</span>
      </div>
      <p className="mt-3 whitespace-pre-line text-base text-texto">{v.evidencia || SEM_VALOR}</p>
      <dl className="mt-3 grid gap-3 sm:grid-cols-3">
        <Campo rotulo="Confiança do detector">{formatarConfianca(v.confianca_detector) ?? SEM_VALOR}</Campo>
        <Campo rotulo="Modelo do detector">
          <span className="font-mono text-sm">{v.modelo_detector || SEM_VALOR}</span>
        </Campo>
        <Campo rotulo="Verificado em">{formatarDataRio(v.criada_em)}</Campo>
      </dl>
    </div>
  )
}

/** Última verificação em destaque; as anteriores ficam recolhidas (trilha). */
export function CartaoVerificacao({ verificacoes }: { verificacoes: Verificacao[] }) {
  const ultima = verificacoes.at(-1)
  const anteriores = verificacoes.slice(0, -1).reverse()
  return (
    <Cartao titulo="Verificação pelo GPS" id="titulo-verificacao">
      {!ultima ? (
        <p className="text-base text-texto-suave">Ainda sem verificação pelo GPS. Ela roda logo depois do registro.</p>
      ) : (
        <>
          <BlocoGps v={ultima} />
          {anteriores.length > 0 && (
            <details className="mt-4 border-t border-borda pt-3">
              <summary className="cursor-pointer text-sm font-medium text-marca">
                Verificações anteriores ({anteriores.length})
              </summary>
              <ul className="mt-3 space-y-4">
                {anteriores.map((v) => (
                  <li key={v.criada_em} className="border-l-2 border-borda pl-3">
                    <BlocoGps v={v} />
                  </li>
                ))}
              </ul>
            </details>
          )}
        </>
      )}
    </Cartao>
  )
}

export function CartaoRecomendacao({ verificacao }: { verificacao: Verificacao | undefined }) {
  return (
    <Cartao titulo="Recomendação do agente" id="titulo-recomendacao">
      {!verificacao || (!verificacao.recomendacao && !verificacao.justificativa) ? (
        <p className="text-base text-texto-suave">O agente ainda não fez a triagem desta denúncia.</p>
      ) : (
        <>
          <dl className="grid gap-3 sm:grid-cols-3">
            <Campo rotulo="Recomendação">
              <span className="font-semibold">
                {verificacao.recomendacao ? ROTULO_RECOMENDACAO[verificacao.recomendacao] : SEM_VALOR}
              </span>
            </Campo>
            <Campo rotulo="Confiança">{formatarConfianca(verificacao.confianca_triagem) ?? SEM_VALOR}</Campo>
            <Campo rotulo="Modelo da triagem">
              <span className="font-mono text-sm">{verificacao.modelo_triagem ?? SEM_VALOR}</span>
            </Campo>
          </dl>
          <div className="mt-3">
            <p className="text-sm font-medium text-texto-suave">Justificativa</p>
            <p className="mt-0.5 whitespace-pre-line text-base text-texto">{verificacao.justificativa || SEM_VALOR}</p>
          </div>
          <p className="mt-3 text-sm text-texto-suave">É uma recomendação. Quem decide é o servidor.</p>
        </>
      )}
    </Cartao>
  )
}
