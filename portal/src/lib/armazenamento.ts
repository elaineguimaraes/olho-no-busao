// Acesso ao localStorage com try/catch (modo privado ou storage bloqueado não podem quebrar a tela).

export const CHAVE_TOKEN = 'portal_token'
export const CHAVE_OPERADOR = 'portal_operador'
export const CHAVE_DEMONSTRACAO = 'portal_incluir_demonstracao'

export function lerLocal(chave: string): string | null {
  try {
    return window.localStorage.getItem(chave)
  } catch {
    return null
  }
}

export function gravarLocal(chave: string, valor: string | null): void {
  try {
    if (valor === null || valor === '') window.localStorage.removeItem(chave)
    else window.localStorage.setItem(chave, valor)
  } catch {
    // sem storage: o valor vale só enquanto a página estiver aberta
  }
}

export const lerToken = () => lerLocal(CHAVE_TOKEN)
export const gravarToken = (token: string | null) => gravarLocal(CHAVE_TOKEN, token)
export const lerOperador = () => lerLocal(CHAVE_OPERADOR)
export const gravarOperador = (nome: string | null) => gravarLocal(CHAVE_OPERADOR, nome)
