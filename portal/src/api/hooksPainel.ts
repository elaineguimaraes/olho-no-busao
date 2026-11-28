// Hooks só do painel. Os de dados ficam em hooks.ts; aqui, só o que o painel precisa a mais.
import { useEffect } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { chaves, INTERVALO_ATUALIZACAO_MS } from './hooks'

/**
 * Atualização automática (P1): a cada 15 s recarrega resumo, rankings e mapa, para a denúncia
 * feita no WhatsApp durante a demo aparecer sozinha. Só refaz as consultas ativas e pula
 * quando a aba está escondida.
 */
export function useAtualizacaoAutomaticaPainel(intervaloMs: number = INTERVALO_ATUALIZACAO_MS) {
  const qc = useQueryClient()
  useEffect(() => {
    const id = window.setInterval(() => {
      if (document.visibilityState === 'hidden') return
      void qc.invalidateQueries({ queryKey: chaves.painel() })
    }, intervaloMs)
    return () => window.clearInterval(id)
  }, [qc, intervaloMs])
}
