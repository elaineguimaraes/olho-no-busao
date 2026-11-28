// Rótulos em português e cores dos selos (docs/PORTAL.md, "Regras de interface").
// As classes do Tailwind ficam escritas por inteiro aqui para o Tailwind encontrá-las no build.
import type { Canal, DecisaoHumana, Recomendacao, ResultadoGps, Status, Tipo } from './tipos'

export const ROTULO_TIPO: Record<Tipo, string> = {
  passou_direto: 'Não parou no ponto',
  demora: 'Demora / intervalo longo',
  nao_passou: 'Ônibus não passou',
  desvio: 'Fora do itinerário',
  velocidade: 'Direção perigosa',
  lotacao: 'Lotação',
  conservacao: 'Conservação / ar-condicionado',
  conduta: 'Conduta da tripulação',
  outro: 'Outro',
}

export const ROTULO_RESULTADO_GPS: Record<ResultadoGps, string> = {
  confirmada: 'GPS confirma',
  sem_evidencia: 'GPS não confirma',
  inconclusiva: 'Inconclusivo',
  nao_verificavel: 'Não verificável pelo GPS',
}

/** Cores do selo do GPS: verde, vermelho, amarelo e cinza, como em docs/PORTAL.md. */
export const COR_RESULTADO_GPS: Record<ResultadoGps, string> = {
  confirmada: 'bg-green-100 text-green-800 ring-green-600/30',
  sem_evidencia: 'bg-red-100 text-red-800 ring-red-600/30',
  inconclusiva: 'bg-yellow-100 text-yellow-800 ring-yellow-600/30',
  nao_verificavel: 'bg-slate-100 text-slate-700 ring-slate-500/30',
}

/** Cores hexadecimais equivalentes, para gráficos (Recharts não usa classes do Tailwind). */
export const HEX_RESULTADO_GPS: Record<ResultadoGps, string> = {
  confirmada: '#16a34a',
  sem_evidencia: '#dc2626',
  inconclusiva: '#ca8a04',
  nao_verificavel: '#64748b',
}

export const ROTULO_STATUS: Record<Status, string> = {
  recebida: 'Recebida',
  verificando: 'Verificando',
  aguardando_decisao: 'Aguardando decisão',
  procedente: 'Procedente',
  improcedente: 'Improcedente',
  arquivada: 'Arquivada',
}

// docs/PORTAL.md não define cores de status; estas são uma proposta do esqueleto.
export const COR_STATUS: Record<Status, string> = {
  recebida: 'bg-slate-100 text-slate-700 ring-slate-500/30',
  verificando: 'bg-sky-100 text-sky-800 ring-sky-600/30',
  aguardando_decisao: 'bg-amber-100 text-amber-900 ring-amber-600/40',
  procedente: 'bg-emerald-100 text-emerald-800 ring-emerald-600/30',
  improcedente: 'bg-rose-100 text-rose-800 ring-rose-600/30',
  arquivada: 'bg-zinc-200 text-zinc-700 ring-zinc-500/30',
}

// A recomendação é um indício do agente, não um fato ("Evento não é fato").
export const ROTULO_RECOMENDACAO: Record<Recomendacao, string> = {
  procedente: 'Procedente',
  improcedente: 'Improcedente',
  inconclusiva: 'Inconclusiva',
}

export const ROTULO_DECISAO_HUMANA: Record<DecisaoHumana, string> = {
  aceitou: 'Aceitou a recomendação',
  rejeitou: 'Rejeitou a recomendação',
  ajustou: 'Ajustou',
}

export const ROTULO_CANAL: Record<Canal, string> = {
  whatsapp: 'WhatsApp',
  web: 'Web',
}

export const ROTULO_DEMONSTRACAO = 'Demonstração'
export const COR_DEMONSTRACAO = 'bg-violet-100 text-violet-800 ring-violet-600/30'

/** Texto para o rótulo de um campo nulo (ex.: denúncia sem ônibus informado). */
export const SEM_VALOR = '—'
