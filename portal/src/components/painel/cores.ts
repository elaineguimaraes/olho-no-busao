// Cores dos gráficos e do mapa: só variáveis CSS dos tokens de styles/tema.css
// (o Tailwind v4 expõe cada token como --color-<nome>). Recharts e Leaflet aceitam var(...).
import type { ResultadoGps, Status } from '../../api/tipos'

export const COR_TOKEN = {
  marca: 'var(--color-marca)',
  destaque: 'var(--color-destaque)',
  borda: 'var(--color-borda)',
  texto: 'var(--color-texto)',
  textoSuave: 'var(--color-texto-suave)',
  superficie: 'var(--color-superficie)',
} as const

export const COR_GRAFICO_RESULTADO_GPS: Record<ResultadoGps, string> = {
  confirmada: 'var(--color-sucesso)',
  sem_evidencia: 'var(--color-perigo)',
  inconclusiva: 'var(--color-alerta)',
  nao_verificavel: 'var(--color-neutro)',
}

export const COR_GRAFICO_STATUS: Record<Status, string> = {
  // mesma etapa para o servidor (ETAPAS.a_decidir): mesma cor
  recebida: 'var(--color-alerta)',
  verificando: 'var(--color-alerta)',
  aguardando_decisao: 'var(--color-alerta)',
  procedente: 'var(--color-sucesso)',
  improcedente: 'var(--color-perigo)',
  arquivada: 'var(--color-texto-suave)',
  fiscalizar: 'var(--color-marca)',
}

/** Eixos e rótulos legíveis na projeção (mínimo de 14 px). */
export const TICK = { fontSize: 14, fill: COR_TOKEN.textoSuave } as const
