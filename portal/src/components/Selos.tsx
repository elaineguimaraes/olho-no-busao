// Selos (badges). Textos e cores vêm de api/rotulos.ts.
// "Evento não é fato": o selo do GPS é um indício ("GPS confirma"), nunca "infração comprovada".
import type { ReactNode } from 'react'
import {
  COR_DEMONSTRACAO,
  COR_ORIGEM_GPS,
  COR_RESULTADO_GPS,
  COR_STATUS,
  ROTULO_DEMONSTRACAO,
  ROTULO_ORIGEM,
  ROTULO_RESULTADO_GPS,
  ROTULO_STATUS,
} from '../api/rotulos'
import type { Origem, ResultadoGps, Status } from '../api/tipos'

function Selo({ cor, children, titulo }: { cor: string; children: ReactNode; titulo?: string }) {
  return (
    <span
      title={titulo}
      className={`inline-flex items-center whitespace-nowrap rounded-selo px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${cor}`}
    >
      {children}
    </span>
  )
}

/** `null` = denúncia ainda sem verificação pelo GPS. */
export function SeloGps({ resultado }: { resultado: ResultadoGps | null }) {
  if (!resultado) {
    return <Selo cor="bg-superficie text-texto-suave ring-borda">Sem verificação</Selo>
  }
  return <Selo cor={COR_RESULTADO_GPS[resultado]}>{ROTULO_RESULTADO_GPS[resultado]}</Selo>
}

export function SeloStatus({ status }: { status: Status }) {
  return <Selo cor={COR_STATUS[status]}>{ROTULO_STATUS[status]}</Selo>
}

/** Só aparece quando `demonstracao` é true. Toda denúncia de demonstração precisa mostrar este selo. */
export function SeloDemonstracao({ demonstracao }: { demonstracao: boolean }) {
  if (!demonstracao) return null
  return (
    <Selo cor={COR_DEMONSTRACAO} titulo="Dado de exemplo gerado pelo seed, não é uma denúncia real">
      {ROTULO_DEMONSTRACAO}
    </Selo>
  )
}

/** Só aparece em alertas do detector proativo (origem "gps"): não há cidadão por trás deles. */
export function SeloOrigem({ origem }: { origem: Origem }) {
  if (origem !== 'gps') return null
  return (
    <Selo cor={COR_ORIGEM_GPS} titulo="Alerta gerado pelo detector sobre o GPS da SMTR, não é denúncia de cidadão">
      {ROTULO_ORIGEM.gps}
    </Selo>
  )
}
