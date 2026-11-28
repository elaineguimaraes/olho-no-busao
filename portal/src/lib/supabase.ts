// Cliente do Supabase Auth: login dos servidores no portal (e-mail e senha).
// A sessão fica com o supabase-js (renova o access_token sozinho). Usuários são criados no painel do Supabase.
import { createClient, type Session } from '@supabase/supabase-js'

const URL_SUPABASE = import.meta.env.VITE_SUPABASE_URL ?? ''
const CHAVE_ANON = import.meta.env.VITE_SUPABASE_ANON_KEY ?? ''

/** null quando o build não recebeu VITE_SUPABASE_URL / VITE_SUPABASE_ANON_KEY: o login avisa. */
export const supabase = URL_SUPABASE && CHAVE_ANON ? createClient(URL_SUPABASE, CHAVE_ANON) : null

/** access_token da sessão atual, ou null sem login. */
export async function tokenDaSessao(): Promise<string | null> {
  if (!supabase) return null
  const { data } = await supabase.auth.getSession()
  return data.session?.access_token ?? null
}

/** Nome do servidor para exibir: user_metadata.nome ou e-mail. */
export function nomeDoServidor(sessao: Session | null): string {
  const nome = sessao?.user.user_metadata?.nome
  return (typeof nome === 'string' && nome.trim()) || sessao?.user.email || ''
}
