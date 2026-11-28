// Espelho EXATO de docs/API.md. Mudou o contrato? Atualize os dois na mesma tarefa.
// Datas: string ISO 8601 em UTC com "Z". Converta para o horário do Rio só na tela (lib/datas.ts).
// Identificadores (servico, id_veiculo, stop_id, protocolo) são sempre texto.

// ---------- Enumerações ----------

export const TIPOS = [
  'passou_direto',
  'demora',
  'nao_passou',
  'desvio',
  'velocidade',
  'lotacao',
  'conservacao',
  'conduta',
  'outro',
  // só em alertas do GPS (origem "gps"); o cidadão não escolhe
  'comboio',
  'buraco',
] as const
export type Tipo = (typeof TIPOS)[number]

export const STATUS = [
  'recebida',
  'verificando',
  'aguardando_decisao',
  'procedente',
  'improcedente',
  'arquivada',
] as const
export type Status = (typeof STATUS)[number]

export const RESULTADOS_GPS = ['confirmada', 'sem_evidencia', 'inconclusiva', 'nao_verificavel'] as const
export type ResultadoGps = (typeof RESULTADOS_GPS)[number]

export const RECOMENDACOES = ['procedente', 'improcedente', 'inconclusiva', 'fiscalizar'] as const
export type Recomendacao = (typeof RECOMENDACOES)[number]

export const DECISOES_HUMANAS = ['aceitou', 'rejeitou', 'ajustou'] as const
export type DecisaoHumana = (typeof DECISOES_HUMANAS)[number]

/** "gps" só em alertas do GPS (origem "gps"). */
export const CANAIS = ['whatsapp', 'web', 'gps'] as const
export type Canal = (typeof CANAIS)[number]

/** "cidadao" = denúncia anônima; "gps" = alerta do detector proativo (protocolo = id_evento, ex.: "ev-0001"). */
export const ORIGENS = ['cidadao', 'gps'] as const
export type Origem = (typeof ORIGENS)[number]

/** Valores aceitos em `resultado_final` no POST de decisão. */
export const RESULTADOS_FINAIS = ['procedente', 'improcedente', 'arquivada'] as const
export type ResultadoFinal = (typeof RESULTADOS_FINAIS)[number]

/** Etapa da ação de fiscalização em campo (criada quando a denúncia procedente é enviada para fiscalização). */
export const STATUS_FISCALIZACAO = ['pendente', 'em_campo', 'concluida'] as const
export type StatusFiscalizacao = (typeof STATUS_FISCALIZACAO)[number]

/**
 * Etapas da tela (agrupam os status do banco). "recebida", "verificando" e "aguardando_decisao" são, para o servidor,
 * a mesma coisa: ainda falta decidir.
 */
export const ETAPAS = {
  a_decidir: ['recebida', 'verificando', 'aguardando_decisao'],
  procedente: ['procedente'],
  improcedente: ['improcedente'],
  arquivada: ['arquivada'],
} as const satisfies Record<string, readonly Status[]>
export type Etapa = keyof typeof ETAPAS

export const ORDENS = ['criada_em', '-criada_em', 'ocorrido_em', '-ocorrido_em'] as const
export type Ordem = (typeof ORDENS)[number]

// ---------- Objetos ----------

export interface DenunciaResumo {
  protocolo: string
  criada_em: string
  ocorrido_em: string
  canal: Canal
  tipo: Tipo
  servico: string
  id_veiculo: string | null
  stop_name: string | null
  status: Status
  /** Da verificação mais recente; null se ainda não houver verificação. */
  resultado_gps: ResultadoGps | null
  /** Da verificação mais recente; null se ainda não houver verificação ou triagem. */
  recomendacao: Recomendacao | null
  demonstracao: boolean
  origem: Origem
}

export interface Verificacao {
  criada_em: string
  resultado_gps: ResultadoGps
  evidencia: string
  modelo_detector: string
  /** 0 a 1 */
  confianca_detector: number
  modelo_triagem: string | null
  /** 0 a 1 */
  confianca_triagem: number | null
  recomendacao: Recomendacao | null
  justificativa: string | null
}

export interface Decisao {
  decisao_humana: DecisaoHumana
  resultado_final: ResultadoFinal
  operador: string
  observacao: string
  decidido_em: string
}

export interface DenunciaDetalhe extends DenunciaResumo {
  descricao: string
  latitude: number | null
  longitude: number | null
  stop_id: string | null
  /** Ordem cronológica. */
  verificacoes: Verificacao[]
  /** Ordem cronológica. A decisão vigente é a última. */
  decisoes: Decisao[]
  /** Ação de fiscalização em campo; existe quando a denúncia procedente foi enviada para fiscalização. */
  fiscalizacao: FiscalizacaoResumo | null
}

export interface FiscalizacaoResumo {
  status: StatusFiscalizacao
  /** servidor da Prefeitura, nunca o cidadão */
  responsavel: string
  observacao: string
  criada_em: string
  atualizada_em: string
}

/** Item de GET /api/fiscalizacao. */
export interface AcaoFiscalizacao extends FiscalizacaoResumo {
  protocolo: string
  servico: string
  id_veiculo: string | null
  tipo: Tipo
  ocorrido_em: string
  stop_name: string | null
  resultado_gps: ResultadoGps | null
  demonstracao: boolean
  origem: Origem
}

/** Corpo de POST /api/fiscalizacao/{protocolo} */
export interface AtualizacaoFiscalizacao {
  status: StatusFiscalizacao
  observacao: string
}

export interface FiltrosFiscalizacao {
  status?: StatusFiscalizacao[]
  servico?: string
  demonstracao?: boolean
}

export interface PaginaDenuncias {
  itens: DenunciaResumo[]
  total: number
  pagina: number
  por_pagina: number
}

export interface Resumo {
  total: number
  ultimas_24h: number
  /** cidadao = denúncias anônimas; gps = alertas do detector. O resumo conta os dois. */
  por_origem: Record<Origem, number>
  por_status: Record<Status, number>
  por_tipo: Record<Tipo, number>
  por_resultado_gps: Record<ResultadoGps, number>
  /** 24 entradas (0 a 23), horário do Rio, por ocorrido_em. */
  por_hora: { hora: number; total: number }[]
  /** Fração (0 a 1) das decididas com decisao_humana == "aceitou"; null sem decisões. */
  concordancia_ia_operador: number | null
}

export interface RankingLinha {
  servico: string
  total: number
  procedentes: number
  confirmadas_gps: number
}

export interface RankingVeiculo {
  id_veiculo: string
  servico: string
  total: number
  procedentes: number
}

export interface PontoMapa {
  protocolo: string
  latitude: number
  longitude: number
  tipo: Tipo
  status: Status
}

/** Corpo de POST /api/denuncias/{protocolo}/decisao */
export interface NovaDecisao {
  decisao_humana: DecisaoHumana
  resultado_final: ResultadoFinal
  operador: string
  observacao: string
  /** Só com procedente: abre a ação de fiscalização em campo. Sem ele, a denúncia fica só confirmada. */
  enviar_fiscalizacao?: boolean
}

/** Erro padrão da API: {"detail": ...}. No 422 do FastAPI, detail é uma lista. */
/** GET /api/protocolo/{protocolo} (público): só a situação, nenhum outro dado da denúncia. */
export interface ProtocoloPublico {
  protocolo: string
  status: Status
}

export interface CorpoErro {
  detail: string | unknown[]
}

// ---------- Filtros (query string) ----------

/** Filtros de período e demonstração, comuns ao painel e aos rankings. */
export interface FiltrosPainel {
  desde?: string
  ate?: string
  /** omitido = todas */
  demonstracao?: boolean
}

/** Parâmetros de GET /api/denuncias. Todos opcionais e combináveis. */
export interface FiltrosDenuncias extends FiltrosPainel {
  servico?: string
  id_veiculo?: string
  /** repetível: ?tipo=a&tipo=b */
  tipo?: Tipo[]
  /** repetível */
  status?: Status[]
  /** repetível */
  resultado_gps?: ResultadoGps[]
  /** omitido = todas */
  origem?: Origem
  /** busca em descricao e stop_name */
  q?: string
  ordem?: Ordem
  pagina?: number
  /** máximo 200 */
  por_pagina?: number
}

/** GET /api/painel/mapa aceita os filtros da lista, sem paginação. */
export type FiltrosMapa = Omit<FiltrosDenuncias, 'pagina' | 'por_pagina'>

export interface FiltrosRanking extends FiltrosPainel {
  /** padrão 10 */
  limite?: number
}

// ---------- Chat web (POST /api/chat) ----------

/** Corpo de POST /api/chat. Mande `texto` ou `lat`+`lon` (juntos). */
export interface MensagemChat {
  /** id devolvido pela resposta anterior; ausente = conversa nova */
  sessao?: string
  /** até 2000 caracteres */
  texto?: string
  lat?: number
  lon?: number
}

export interface RespostaChat {
  /** uuid hex gerado no servidor; reenvie na próxima mensagem */
  sessao: string
  /** mensagens do agente, na ordem (texto simples, pode ter *negrito*) */
  respostas: string[]
}
