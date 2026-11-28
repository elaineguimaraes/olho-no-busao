import { useCallback, useMemo, useState, type ReactNode } from 'react'
import { CHAVE_DEMONSTRACAO, gravarLocal, lerLocal } from '../lib/armazenamento'
import { DemonstracaoContext } from '../lib/demonstracao'

/** Guarda o toggle "Incluir dados de demonstração" no contexto e no localStorage. */
export function ProvedorDemonstracao({ children }: { children: ReactNode }) {
  const [incluirDemonstracao, setEstado] = useState(() => lerLocal(CHAVE_DEMONSTRACAO) !== 'false')

  const setIncluirDemonstracao = useCallback((incluir: boolean) => {
    setEstado(incluir)
    gravarLocal(CHAVE_DEMONSTRACAO, incluir ? 'true' : 'false')
  }, [])

  const valor = useMemo(
    () => ({ incluirDemonstracao, setIncluirDemonstracao }),
    [incluirDemonstracao, setIncluirDemonstracao],
  )

  return <DemonstracaoContext.Provider value={valor}>{children}</DemonstracaoContext.Provider>
}
