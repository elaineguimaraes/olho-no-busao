// Filtros da lista de denúncias na URL (query string), para o link ser compartilhável
// e para o ranking do painel abrir a lista já filtrada. Ex.: /portal/denuncias?servico=483&status=aguardando_decisao
import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import { montarQuery } from '../api/cliente'
import {
  ORDENS,
  ORIGENS,
  RESULTADOS_GPS,
  STATUS,
  TIPOS,
  type FiltrosDenuncias,
  type Ordem,
  type Origem,
} from '../api/tipos'

export const POR_PAGINA_PADRAO = 50

function texto(sp: URLSearchParams, chave: string): string | undefined {
  const v = sp.get(chave)?.trim()
  return v ? v : undefined
}

function lista<T extends string>(sp: URLSearchParams, chave: string, validos: readonly T[]): T[] | undefined {
  const v = sp.getAll(chave).filter((x): x is T => (validos as readonly string[]).includes(x))
  return v.length ? v : undefined
}

function inteiro(sp: URLSearchParams, chave: string): number | undefined {
  const n = Number(sp.get(chave))
  return Number.isInteger(n) && n > 0 ? n : undefined
}

function booleano(sp: URLSearchParams, chave: string): boolean | undefined {
  const v = sp.get(chave)
  if (v === 'true') return true
  if (v === 'false') return false
  return undefined
}

/** URLSearchParams → FiltrosDenuncias. Valores desconhecidos (enum inválido, página não numérica) são ignorados. */
export function lerFiltrosDaUrl(sp: URLSearchParams): FiltrosDenuncias {
  const ordem = sp.get('ordem')
  return {
    servico: texto(sp, 'servico'),
    id_veiculo: texto(sp, 'id_veiculo'),
    tipo: lista(sp, 'tipo', TIPOS),
    status: lista(sp, 'status', STATUS),
    resultado_gps: lista(sp, 'resultado_gps', RESULTADOS_GPS),
    desde: texto(sp, 'desde'),
    ate: texto(sp, 'ate'),
    demonstracao: booleano(sp, 'demonstracao'),
    origem: (ORIGENS as readonly string[]).includes(sp.get('origem') ?? '') ? (sp.get('origem') as Origem) : undefined,
    q: texto(sp, 'q'),
    ordem: (ORDENS as readonly string[]).includes(ordem ?? '') ? (ordem as Ordem) : undefined,
    pagina: inteiro(sp, 'pagina'),
    por_pagina: inteiro(sp, 'por_pagina'),
  }
}

/** FiltrosDenuncias → URLSearchParams (arrays como chaves repetidas; vazios omitidos). */
export function escreverFiltrosNaUrl(filtros: FiltrosDenuncias): URLSearchParams {
  return new URLSearchParams(montarQuery(filtros))
}

/** Link para a lista já filtrada. Ex.: linkDenuncias({ servico: '483' }) → "/portal/denuncias?servico=483". */
export function linkDenuncias(filtros: FiltrosDenuncias = {}): string {
  return `/portal/denuncias${montarQuery(filtros)}`
}

/** Forma canônica (chaves ordenadas, sem a página) para comparar dois conjuntos de filtros. */
function semPagina(f: FiltrosDenuncias): string {
  const sp = escreverFiltrosNaUrl({ ...f, pagina: undefined })
  sp.sort()
  return sp.toString()
}

/**
 * Hook da tela de lista: lê os filtros da URL e devolve um setter que grava de volta.
 * Mudar qualquer filtro (sem ser a página) volta para a página 1.
 */
export function useFiltrosDenunciasUrl(): [FiltrosDenuncias, (novos: FiltrosDenuncias) => void] {
  const [sp, setSp] = useSearchParams()
  const filtros = useMemo(() => lerFiltrosDaUrl(sp), [sp])

  const setFiltros = useCallback(
    (novos: FiltrosDenuncias) => {
      const mudouAlemDaPagina = semPagina(lerFiltrosDaUrl(sp)) !== semPagina(novos)
      const final = mudouAlemDaPagina ? { ...novos, pagina: undefined } : novos
      setSp(escreverFiltrosNaUrl(final))
    },
    [sp, setSp],
  )

  return [filtros, setFiltros]
}
