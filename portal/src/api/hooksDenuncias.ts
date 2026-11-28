// Hooks da lista de denúncias que não estão em hooks.ts.
// Mesma chave de cache de useDenuncias: a invalidação de useDecidir também atualiza esta lista.
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { filtroDemonstracao, useDemonstracao } from '../lib/demonstracao'
import { listarDenuncias } from './cliente'
import { chaves, INTERVALO_ATUALIZACAO_MS } from './hooks'
import type { FiltrosDenuncias } from './tipos'

/**
 * GET /api/denuncias com atualização automática a cada 15 s (P1 de docs/PORTAL.md),
 * para a denúncia feita no WhatsApp durante a demo aparecer sozinha na fila.
 * Aplica o toggle global de demonstração, como os hooks de hooks.ts.
 */
export function useDenunciasAoVivo(filtros: FiltrosDenuncias = {}) {
  const { incluirDemonstracao } = useDemonstracao()
  const f = { ...filtros, demonstracao: filtroDemonstracao(incluirDemonstracao, filtros.demonstracao) }
  return useQuery({
    queryKey: chaves.listaDenuncias(f),
    queryFn: ({ signal }) => listarDenuncias(f, signal),
    placeholderData: keepPreviousData,
    refetchInterval: INTERVALO_ATUALIZACAO_MS,
  })
}
