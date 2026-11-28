// Rótulos em português e cores dos selos (docs/PORTAL.md, "Regras de interface").
// As classes do Tailwind ficam escritas por inteiro aqui para o Tailwind encontrá-las no build.
import type { Canal, DecisaoHumana, Etapa, Origem, Recomendacao, ResultadoGps, Status, StatusFiscalizacao, Tipo } from './tipos'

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
  comboio: 'Comboio (ônibus juntos)',
  buraco: 'Intervalo longo entre ônibus',
}

export const ROTULO_RESULTADO_GPS: Record<ResultadoGps, string> = {
  confirmada: 'GPS confirma',
  sem_evidencia: 'GPS não confirma',
  inconclusiva: 'Inconclusivo',
  nao_verificavel: 'Não verificável pelo GPS',
}

/** Cores do selo do GPS: verde, vermelho, âmbar e cinza, pelos tokens de tema.css. */
export const COR_RESULTADO_GPS: Record<ResultadoGps, string> = {
  confirmada: 'bg-sucesso-fundo text-sucesso ring-sucesso/30',
  sem_evidencia: 'bg-perigo-fundo text-perigo ring-perigo/30',
  inconclusiva: 'bg-alerta-fundo text-alerta ring-alerta/30',
  nao_verificavel: 'bg-neutro-fundo text-neutro ring-neutro/30',
}

/** Cores hexadecimais equivalentes, para gráficos (Recharts não usa classes do Tailwind). */
export const HEX_RESULTADO_GPS: Record<ResultadoGps, string> = {
  confirmada: '#16a34a',
  sem_evidencia: '#dc2626',
  inconclusiva: '#ca8a04',
  nao_verificavel: '#64748b',
}

export const ROTULO_STATUS: Record<Status, string> = {
  // as três primeiras são a mesma etapa para o servidor (ETAPAS.a_decidir)
  recebida: 'A decidir',
  verificando: 'A decidir',
  aguardando_decisao: 'A decidir',
  procedente: 'Procedente',
  improcedente: 'Improcedente',
  arquivada: 'Arquivada',
  fiscalizar: 'Em fiscalização',
}

// Cores dos selos de status mapeadas para os tokens de tema.css.
export const COR_STATUS: Record<Status, string> = {
  recebida: 'bg-alerta-fundo text-alerta ring-alerta/40',
  verificando: 'bg-alerta-fundo text-alerta ring-alerta/40',
  aguardando_decisao: 'bg-alerta-fundo text-alerta ring-alerta/40',
  procedente: 'bg-sucesso-fundo text-sucesso ring-sucesso/30',
  improcedente: 'bg-perigo-fundo text-perigo ring-perigo/30',
  arquivada: 'bg-borda/50 text-neutro ring-neutro/30',
  fiscalizar: 'bg-marca-clara text-marca ring-marca/30',
}

export const ROTULO_ETAPA: Record<Etapa, string> = {
  a_decidir: 'A decidir',
  procedente: 'Procedentes',
  improcedente: 'Improcedentes',
  arquivada: 'Arquivadas',
  fiscalizar: 'Em fiscalização',
}

export const ROTULO_FISCALIZACAO: Record<StatusFiscalizacao, string> = {
  pendente: 'Pendente',
  em_campo: 'Em campo',
  concluida: 'Concluída',
}

export const COR_FISCALIZACAO: Record<StatusFiscalizacao, string> = {
  pendente: 'bg-alerta-fundo text-alerta ring-alerta/40',
  em_campo: 'bg-marca-clara text-marca-escura ring-marca/30',
  concluida: 'bg-sucesso-fundo text-sucesso ring-sucesso/30',
}

// A recomendação é um indício do agente, não um fato ("Evento não é fato").
export const ROTULO_RECOMENDACAO: Record<Recomendacao, string> = {
  procedente: 'Procedente',
  improcedente: 'Improcedente',
  inconclusiva: 'Inconclusiva',
  fiscalizar: 'Fiscalizar o veículo',
}

export const ROTULO_DECISAO_HUMANA: Record<DecisaoHumana, string> = {
  aceitou: 'Aceitou a recomendação',
  rejeitou: 'Rejeitou a recomendação',
  ajustou: 'Ajustou',
}

export const ROTULO_CANAL: Record<Canal, string> = {
  whatsapp: 'WhatsApp',
  web: 'Web',
  gps: 'Detector do GPS',
}

export const ROTULO_ORIGEM: Record<Origem, string> = {
  cidadao: 'Cidadão',
  gps: 'Alerta do GPS',
}

/** Selo "Alerta do GPS": cheio, na cor de destaque, para não confundir com os selos de status (só tokens do tema). */
export const COR_ORIGEM_GPS = 'bg-destaque text-texto-invertido ring-destaque'

export const ROTULO_DEMONSTRACAO = 'Demonstração'
export const COR_DEMONSTRACAO = 'bg-demonstracao-fundo text-demonstracao ring-demonstracao/30'

/** Texto para o rótulo de um campo nulo (ex.: denúncia sem ônibus informado). */
export const SEM_VALOR = '—'
