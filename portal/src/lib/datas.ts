// A API manda UTC (ISO 8601 com "Z"). Na tela, sempre o horário do Rio.

export const FUSO_RIO = 'America/Sao_Paulo'

const fmtDataHora = new Intl.DateTimeFormat('pt-BR', {
  timeZone: FUSO_RIO,
  day: '2-digit',
  month: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

const fmtRelogio = new Intl.DateTimeFormat('pt-BR', {
  timeZone: FUSO_RIO,
  day: '2-digit',
  month: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hourCycle: 'h23',
})

function partes(fmt: Intl.DateTimeFormat, data: Date): Record<string, string> {
  const r: Record<string, string> = {}
  for (const p of fmt.formatToParts(data)) r[p.type] = p.value
  return r
}

/** "2026-11-28T13:50:00Z" → "28/11 10:50" (horário do Rio). Devolve "—" para vazio ou inválido. */
export function formatarDataRio(iso: string | null | undefined): string {
  if (!iso) return '—'
  const data = new Date(iso)
  if (Number.isNaN(data.getTime())) return '—'
  const p = partes(fmtDataHora, data)
  return `${p.day}/${p.month} ${p.hour}:${p.minute}`
}

/** Relógio do cabeçalho: "28/11 10:50:07" no horário do Rio. */
export function formatarRelogioRio(data: Date): string {
  const p = partes(fmtRelogio, data)
  return `${p.day}/${p.month} ${p.hour}:${p.minute}:${p.second}`
}
