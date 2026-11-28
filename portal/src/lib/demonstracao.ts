// Filtro global "Incluir dados de demonstração" (docs/PORTAL.md). Ligado por padrão.
// O provedor fica em components/ProvedorDemonstracao.tsx; os hooks de api/hooks.ts leem daqui.
import { createContext, useContext } from 'react'

export interface ContextoDemonstracao {
  incluirDemonstracao: boolean
  setIncluirDemonstracao: (incluir: boolean) => void
}

export const DemonstracaoContext = createContext<ContextoDemonstracao>({
  incluirDemonstracao: true,
  setIncluirDemonstracao: () => {},
})

export function useDemonstracao(): ContextoDemonstracao {
  return useContext(DemonstracaoContext)
}

/**
 * Parâmetro `demonstracao` a mandar para a API.
 * Toggle desligado → `false` (só dados reais). Ligado → omitido (todas), salvo se a tela pedir um valor explícito.
 */
export function filtroDemonstracao(incluir: boolean, explicito?: boolean): boolean | undefined {
  if (!incluir) return false
  return explicito
}
