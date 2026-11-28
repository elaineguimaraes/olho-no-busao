// Hooks TanStack Query. As telas usam estes hooks; nunca chamam o cliente nem fetch direto.
// Todos aplicam o toggle global de demonstração (desligado → demonstracao=false).
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { filtroDemonstracao, useDemonstracao } from '../lib/demonstracao'
import {
  atualizarFiscalizacao,
  consultarProtocolo,
  listarFiscalizacao,
  decidir,
  listarDenuncias,
  mapa,
  obterDenuncia,
  obterResumo,
  rankingLinhas,
  rankingVeiculos,
} from './cliente'
import type { AtualizacaoFiscalizacao, FiltrosDenuncias, FiltrosFiscalizacao, FiltrosMapa, FiltrosPainel, FiltrosRanking, NovaDecisao } from './tipos'

// TODO(portal): P1 "atualização automática a cada 15 s": passar `refetchInterval: INTERVALO_ATUALIZACAO_MS`
// em useDenuncias e useResumo (e rankings) quando for implementar.
export const INTERVALO_ATUALIZACAO_MS = 15_000

/** Chaves de cache. Use estas funções para invalidar, nunca arrays soltos. */
export const chaves = {
  denuncias: () => ['denuncias'] as const,
  listaDenuncias: (f: FiltrosDenuncias) => ['denuncias', 'lista', f] as const,
  denuncia: (protocolo: string) => ['denuncias', 'detalhe', protocolo] as const,
  painel: () => ['painel'] as const,
  resumo: (f: FiltrosPainel) => ['painel', 'resumo', f] as const,
  rankingLinhas: (f: FiltrosRanking) => ['painel', 'ranking-linhas', f] as const,
  rankingVeiculos: (f: FiltrosRanking) => ['painel', 'ranking-veiculos', f] as const,
  mapa: (f: FiltrosMapa) => ['painel', 'mapa', f] as const,
  protocolo: (p: string) => ['protocolo', p] as const,
  fiscalizacao: () => ['fiscalizacao'] as const,
  listaFiscalizacao: (f: FiltrosFiscalizacao) => ['fiscalizacao', 'lista', f] as const,
}

function useComDemonstracao<F extends FiltrosPainel>(filtros: F): F {
  const { incluirDemonstracao } = useDemonstracao()
  const demonstracao = filtroDemonstracao(incluirDemonstracao, filtros.demonstracao)
  return { ...filtros, demonstracao }
}

/** GET /api/denuncias. Mantém a página anterior na tela enquanto a próxima carrega. */
export function useDenuncias(filtros: FiltrosDenuncias = {}) {
  const f = useComDemonstracao(filtros)
  return useQuery({
    queryKey: chaves.listaDenuncias(f),
    queryFn: ({ signal }) => listarDenuncias(f, signal),
    placeholderData: keepPreviousData,
  })
}

/** GET /api/denuncias/{protocolo}. O detalhe sempre abre, mesmo de demonstração (tem selo). */
export function useDenuncia(protocolo: string | undefined) {
  return useQuery({
    queryKey: chaves.denuncia(protocolo ?? ''),
    queryFn: ({ signal }) => obterDenuncia(protocolo!, signal),
    enabled: !!protocolo,
  })
}

export function useResumo(filtros: FiltrosPainel = {}) {
  const f = useComDemonstracao(filtros)
  return useQuery({
    queryKey: chaves.resumo(f),
    queryFn: ({ signal }) => obterResumo(f, signal),
  })
}

export function useRankingLinhas(filtros: FiltrosRanking = {}) {
  const f = useComDemonstracao(filtros)
  return useQuery({
    queryKey: chaves.rankingLinhas(f),
    queryFn: ({ signal }) => rankingLinhas(f, signal),
  })
}

export function useRankingVeiculos(filtros: FiltrosRanking = {}) {
  const f = useComDemonstracao(filtros)
  return useQuery({
    queryKey: chaves.rankingVeiculos(f),
    queryFn: ({ signal }) => rankingVeiculos(f, signal),
  })
}

/** P1: mapa das denúncias. */
export function useMapa(filtros: FiltrosMapa = {}) {
  const f = useComDemonstracao(filtros)
  return useQuery({
    queryKey: chaves.mapa(f),
    queryFn: ({ signal }) => mapa(f, signal),
  })
}

/**
 * POST /api/denuncias/{protocolo}/decisao.
 * 401 (sessão expirada): o cliente dispara EVENTO_TOKEN_RECUSADO e a área do servidor manda para /login.
 * Em sucesso, grava o detalhe devolvido no cache e invalida lista, detalhe, resumo e rankings.
 */
export function useDecidir(protocolo: string) {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (corpo: NovaDecisao) => decidir(protocolo, corpo),
    onSuccess: async (detalhe) => {
      qc.setQueryData(chaves.denuncia(protocolo), detalhe)
      await Promise.all([
        qc.invalidateQueries({ queryKey: chaves.denuncias() }), // lista e detalhe
        qc.invalidateQueries({ queryKey: chaves.painel() }), // resumo (concordância), rankings, mapa
        qc.invalidateQueries({ queryKey: chaves.fiscalizacao() }), // procedente enviada vira ação de fiscalização
      ])
    },
  })
}

/** Consulta pública do protocolo (cidadão, sem login). Só busca quando houver protocolo. */
export function useConsultaProtocolo(protocolo: string) {
  return useQuery({
    queryKey: chaves.protocolo(protocolo),
    queryFn: ({ signal }) => consultarProtocolo(protocolo, signal),
    enabled: protocolo.length > 0,
  })
}

/** GET /api/fiscalizacao, atualizando a cada 15 s. */
export function useFiscalizacao(filtros: FiltrosFiscalizacao = {}) {
  const f = useComDemonstracao(filtros)
  return useQuery({
    queryKey: chaves.listaFiscalizacao(f),
    queryFn: ({ signal }) => listarFiscalizacao(f, signal),
    placeholderData: keepPreviousData,
    refetchInterval: INTERVALO_ATUALIZACAO_MS,
  })
}

/** POST /api/fiscalizacao/{protocolo} */
export function useAtualizarFiscalizacao() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ protocolo, corpo }: { protocolo: string; corpo: AtualizacaoFiscalizacao }) =>
      atualizarFiscalizacao(protocolo, corpo),
    onSuccess: async (_acao, { protocolo }) => {
      await Promise.all([
        qc.invalidateQueries({ queryKey: chaves.fiscalizacao() }),
        qc.invalidateQueries({ queryKey: chaves.denuncia(protocolo) }),
      ])
    },
  })
}
