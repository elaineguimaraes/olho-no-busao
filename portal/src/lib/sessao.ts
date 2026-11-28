import type { Session } from '@supabase/supabase-js'
import { useEffect, useState } from 'react'
import { supabase } from './supabase'

/** Sessão do Supabase Auth, atualizada no login, no logout e na renovação do token. */
export function useSessao(): { sessao: Session | null; carregando: boolean } {
  const [sessao, setSessao] = useState<Session | null>(null)
  const [carregando, setCarregando] = useState(Boolean(supabase))
  useEffect(() => {
    if (!supabase) return
    let ativo = true
    void supabase.auth.getSession().then(({ data }) => {
      if (!ativo) return
      setSessao(data.session)
      setCarregando(false)
    })
    const { data } = supabase.auth.onAuthStateChange((_evento, nova) => setSessao(nova))
    return () => {
      ativo = false
      data.subscription.unsubscribe()
    }
  }, [])
  return { sessao, carregando }
}
