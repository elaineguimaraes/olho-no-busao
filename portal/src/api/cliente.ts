// ÚNICO ponto de acesso à API. Nenhuma tela chama fetch diretamente.
import { tokenDaSessao } from '../lib/supabase'
import type {
  AcaoFiscalizacao,
  AtualizacaoFiscalizacao,
  CorpoErro,
  FiltrosFiscalizacao,
  DenunciaDetalhe,
  FiltrosDenuncias,
  FiltrosMapa,
  FiltrosPainel,
  FiltrosRanking,
  MensagemChat,
  NovaDecisao,
  PaginaDenuncias,
  PontoMapa,
  ProtocoloPublico,
  RankingLinha,
  RankingVeiculo,
  RespostaChat,
  Resumo,
} from './tipos'

/** Vazio = chamadas relativas (/api/...): proxy do Vite em dev, Caddy em produção. */
const BASE = (import.meta.env.VITE_API_URL ?? '').replace(/\/+$/, '')

export class ErroApi extends Error {
  /** Status HTTP; 0 quando nem houve resposta (rede, backend desligado). */
  readonly status: number
  /** Campo `detail` da resposta (texto, ou lista no 422 do FastAPI). */
  readonly detail: CorpoErro['detail'] | null

  constructor(status: number, detail: CorpoErro['detail'] | null, mensagem?: string) {
    super(mensagem ?? mensagemDeErro(status, detail))
    this.name = 'ErroApi'
    this.status = status
    this.detail = detail
  }

  /** 401: sem login ou sessão expirada. A área do servidor manda para /login. */
  get semAutorizacao(): boolean {
    return this.status === 401
  }

  get naoEncontrado(): boolean {
    return this.status === 404
  }
}

export function ehErroApi(e: unknown): e is ErroApi {
  return e instanceof ErroApi
}

export function ehErro401(e: unknown): boolean {
  return e instanceof ErroApi && e.status === 401
}

function mensagemDeErro(status: number, detail: CorpoErro['detail'] | null): string {
  if (typeof detail === 'string' && detail) return detail
  if (status === 0 || status === 502 || status === 503 || status === 504)
    return 'Não foi possível falar com a API. O backend está rodando?'
  if (status === 401) return 'Sessão expirada. Entre de novo.'
  if (status === 404) return 'Não encontrado.'
  if (status === 422) return 'Dados inválidos.'
  if (status >= 500) return `Erro ${status} no servidor da API.`
  return `Erro ${status} na API.`
}

type ValorParam = string | number | boolean | readonly (string | number)[] | null | undefined
type Params = Record<string, ValorParam>

/** Serializa parâmetros. Arrays viram chaves repetidas (?tipo=a&tipo=b); vazios são omitidos. */
export function montarQuery(params: object): string {
  const sp = new URLSearchParams()
  for (const [chave, valor] of Object.entries(params as Params)) {
    if (valor === undefined || valor === null || valor === '') continue
    if (Array.isArray(valor)) {
      for (const v of valor) sp.append(chave, String(v))
    } else {
      sp.append(chave, String(valor))
    }
  }
  const s = sp.toString()
  return s ? `?${s}` : ''
}

export function urlApi(caminho: string, params: object = {}): string {
  return `${BASE}${caminho}${montarQuery(params)}`
}

interface OpcoesRequisicao extends RequestInit {
  params?: object
}

/** Disparado quando a API recusa o token (401): a área do servidor encerra a sessão e manda para /login. */
export const EVENTO_TOKEN_RECUSADO = 'olho:token-recusado'

/** Authorization com o access_token do Supabase Auth (docs/API.md, Autenticação). Sem login, nada. */
async function cabecalhoToken(): Promise<Record<string, string>> {
  const token = await tokenDaSessao()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function requisitar<T>(caminho: string, opcoes: OpcoesRequisicao = {}): Promise<T> {
  const { params, headers, ...resto } = opcoes
  let resp: Response
  try {
    resp = await fetch(urlApi(caminho, params), {
      ...resto,
      headers: { Accept: 'application/json', ...(await cabecalhoToken()), ...headers },
    })
  } catch (e) {
    // cancelamento pelo TanStack Query não é erro de rede
    if (e instanceof DOMException && e.name === 'AbortError') throw e
    throw new ErroApi(0, null)
  }

  if (!resp.ok) {
    let detail: CorpoErro['detail'] | null = null
    try {
      const corpo = (await resp.json()) as Partial<CorpoErro>
      detail = corpo.detail ?? null
    } catch {
      // corpo não é JSON (ex.: proxy do Vite sem backend devolve texto)
    }
    if (resp.status === 401) window.dispatchEvent(new Event(EVENTO_TOKEN_RECUSADO))
    throw new ErroApi(resp.status, detail)
  }
  return (await resp.json()) as T
}

// ---------- Endpoints do portal (docs/API.md) ----------

/** GET /api/denuncias */
export function listarDenuncias(filtros: FiltrosDenuncias = {}, signal?: AbortSignal): Promise<PaginaDenuncias> {
  return requisitar('/api/denuncias', { params: filtros, signal })
}

/** GET /api/denuncias/{protocolo} (404 se não existir) */
export function obterDenuncia(protocolo: string, signal?: AbortSignal): Promise<DenunciaDetalhe> {
  return requisitar(`/api/denuncias/${encodeURIComponent(protocolo)}`, { signal })
}

/** POST /api/denuncias/{protocolo}/decisao. Requer login; o operador gravado é o servidor logado. */
export function decidir(protocolo: string, corpo: NovaDecisao): Promise<DenunciaDetalhe> {
  return requisitar(`/api/denuncias/${encodeURIComponent(protocolo)}/decisao`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(corpo),
  })
}

/** GET /api/fiscalizacao: ações de fiscalização em campo (denúncias procedentes enviadas para fiscalização). */
export function listarFiscalizacao(filtros: FiltrosFiscalizacao = {}, signal?: AbortSignal): Promise<AcaoFiscalizacao[]> {
  return requisitar('/api/fiscalizacao', { params: filtros, signal })
}

/** POST /api/fiscalizacao/{protocolo}: muda a etapa (pendente, em campo, concluída) e a observação. */
export function atualizarFiscalizacao(protocolo: string, corpo: AtualizacaoFiscalizacao): Promise<AcaoFiscalizacao> {
  return requisitar(`/api/fiscalizacao/${encodeURIComponent(protocolo)}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(corpo),
  })
}

/** GET /api/painel/resumo */
export function obterResumo(filtros: FiltrosPainel = {}, signal?: AbortSignal): Promise<Resumo> {
  return requisitar('/api/painel/resumo', { params: filtros, signal })
}

/** GET /api/painel/ranking/linhas (ordenado por total, decrescente) */
export function rankingLinhas(filtros: FiltrosRanking = {}, signal?: AbortSignal): Promise<RankingLinha[]> {
  return requisitar('/api/painel/ranking/linhas', { params: filtros, signal })
}

/** GET /api/painel/ranking/veiculos (ignora denúncias sem id_veiculo) */
export function rankingVeiculos(filtros: FiltrosRanking = {}, signal?: AbortSignal): Promise<RankingVeiculo[]> {
  return requisitar('/api/painel/ranking/veiculos', { params: filtros, signal })
}

/** GET /api/painel/mapa (máximo de 2.000 pontos, ignora denúncias sem coordenadas) */
export function mapa(filtros: FiltrosMapa = {}, signal?: AbortSignal): Promise<PontoMapa[]> {
  return requisitar('/api/painel/mapa', { params: filtros, signal })
}

/**
 * URL dos CSVs de entrega, para usar em <a href={...} download>.
 * A API exporta só dados reais: os de demonstração nunca vão para a entrega.
 */
export function urlExportacao(arquivo: 'eventos' | 'decisoes'): string {
  return urlApi(`/api/exportar/${arquivo}.csv`)
}

/** Baixa o CSV com o token (um link simples não manda o cabeçalho Authorization). */
export async function baixarExportacao(arquivo: 'eventos' | 'decisoes'): Promise<void> {
  const resp = await fetch(urlExportacao(arquivo), { headers: await cabecalhoToken() })
  if (!resp.ok) {
    if (resp.status === 401) window.dispatchEvent(new Event(EVENTO_TOKEN_RECUSADO))
    throw new ErroApi(resp.status, null)
  }
  const url = URL.createObjectURL(await resp.blob())
  const a = document.createElement('a')
  a.href = url
  a.download = `${arquivo}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

/** GET /api/protocolo/{protocolo} (público): só protocolo e situação. 404 se não existir. */
export function consultarProtocolo(protocolo: string, signal?: AbortSignal): Promise<ProtocoloPublico> {
  return requisitar(`/api/protocolo/${encodeURIComponent(protocolo)}`, { signal })
}

/** POST /api/chat (público, sem token). 400/422 entrada inválida; 503 atendente indisponível. */
export function enviarChat(corpo: MensagemChat): Promise<RespostaChat> {
  return requisitar('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(corpo),
  })
}
