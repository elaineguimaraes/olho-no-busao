// Formatos usados pela lista e pelo detalhe de denúncias.
// Período: a tela mostra o horário do Rio; a URL e a API recebem UTC ISO com "Z".
import { FUSO_RIO } from '../../lib/datas'
import type { FiltrosDenuncias } from '../../api/tipos'

const fmtPartes = new Intl.DateTimeFormat('en-CA', {
  timeZone: FUSO_RIO,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

function partesRio(data: Date): Record<string, string> {
  const r: Record<string, string> = {}
  for (const p of fmtPartes.formatToParts(data)) r[p.type] = p.value
  return r
}

/** UTC ISO → "AAAA-MM-DDTHH:mm" no horário do Rio (valor de <input type="datetime-local">). */
export function utcParaCampoRio(iso: string | undefined): string {
  if (!iso) return ''
  const data = new Date(iso)
  if (Number.isNaN(data.getTime())) return ''
  const p = partesRio(data)
  return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`
}

/** "AAAA-MM-DDTHH:mm" digitado no horário do Rio → UTC ISO com "Z". Vazio ou inválido → undefined. */
export function campoRioParaUtc(valor: string): string | undefined {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::\d{2})?$/.exec(valor.trim())
  if (!m) return undefined
  const [ano, mes, dia, hora, minuto] = m.slice(1).map(Number)
  const comoUtc = Date.UTC(ano, mes - 1, dia, hora, minuto)
  // diferença entre o relógio do Rio e o UTC nesse instante (calculada pelo Intl, sem fixar -03:00)
  const p = partesRio(new Date(comoUtc))
  const rioComoUtc = Date.UTC(+p.year, +p.month - 1, +p.day, +p.hour, +p.minute)
  const instante = new Date(comoUtc - (rioComoUtc - comoUtc))
  return instante.toISOString().replace('.000Z', 'Z')
}

const fmtPercentual = new Intl.NumberFormat('pt-BR', { style: 'percent', maximumFractionDigits: 0 })

/** 0.82 → "82%". null → undefined (a tela mostra SEM_VALOR). */
export function formatarConfianca(valor: number | null | undefined): string | undefined {
  if (valor === null || valor === undefined || Number.isNaN(valor)) return undefined
  return fmtPercentual.format(valor)
}

/** Há algum filtro de conteúdo ativo (ignora página, ordem e tamanho da página)? */
export function temFiltroAtivo(f: FiltrosDenuncias): boolean {
  return Boolean(
    f.servico ||
      f.id_veiculo ||
      f.q ||
      f.desde ||
      f.ate ||
      f.origem ||
      f.demonstracao !== undefined ||
      f.tipo?.length ||
      f.status?.length ||
      f.resultado_gps?.length,
  )
}

/** Classes de foco visível (teclado), iguais em todos os controles da lista e do detalhe. */
export const FOCO = 'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-marca'
