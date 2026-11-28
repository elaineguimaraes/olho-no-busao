// Entrada dos servidores (e-mail e senha no Supabase Auth). Usuários são criados no painel do Supabase.
// Depois do login, volta para a página da área do servidor que pediu (?volta=/portal/...).
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useSearchParams } from 'react-router-dom'
import { Carregando } from '../components/Estados'
import { useSessao } from '../lib/sessao'
import { supabase } from '../lib/supabase'

const CAMPO =
  'mt-1 block w-full rounded-md border border-borda bg-superficie px-3 py-2 text-base text-texto placeholder:text-texto-suave focus:border-marca focus:outline-none'

/** Só caminhos da área do servidor: evita redirecionamento para fora do site. */
function destinoSeguro(volta: string | null): string {
  return volta && volta.startsWith('/portal') && !volta.startsWith('//') ? volta : '/portal'
}

export default function Login() {
  const [params] = useSearchParams()
  const destino = destinoSeguro(params.get('volta'))
  const { sessao, carregando } = useSessao()
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  if (carregando) return <Carregando mensagem="Conferindo o acesso…" />
  if (sessao) return <Navigate to={destino} replace />

  async function aoEnviar(e: FormEvent) {
    e.preventDefault()
    if (!supabase) return
    setErro(null)
    setEnviando(true)
    const { error } = await supabase.auth.signInWithPassword({ email: email.trim(), password: senha })
    setEnviando(false)
    if (error) {
      setErro(
        error.status === 400 || error.status === 401
          ? 'E-mail ou senha incorretos.'
          : 'Não foi possível entrar agora. Tente de novo em instantes.',
      )
    }
    // com sucesso, a sessão muda e o <Navigate> acima leva ao destino
  }

  return (
    <div className="mx-auto max-w-sm py-6">
      <header className="text-center">
        <h1 className="font-titulo text-2xl font-bold text-texto">Área do servidor</h1>
        <p className="mt-1 text-sm text-texto-suave">Painel de denúncias do Olho no Busão</p>
      </header>

      {!supabase ? (
        <p role="alert" className="mt-8 rounded-md bg-perigo-fundo px-3 py-2 text-sm text-perigo">
          Login indisponível: o portal foi publicado sem VITE_SUPABASE_URL e VITE_SUPABASE_ANON_KEY.
        </p>
      ) : (
        <form
          onSubmit={aoEnviar}
          className="mt-8 space-y-4 rounded-cartao border border-borda bg-superficie p-6 shadow-xs"
        >
          <label className="block text-sm font-medium text-texto">
            E-mail
            <input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className={CAMPO}
            />
          </label>
          <label className="block text-sm font-medium text-texto">
            Senha
            <input
              type="password"
              required
              autoComplete="current-password"
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              className={CAMPO}
            />
          </label>
          {erro && (
            <p role="alert" className="rounded-md bg-perigo-fundo px-3 py-2 text-sm text-perigo">
              {erro}
            </p>
          )}
          <button
            type="submit"
            disabled={enviando}
            className="w-full rounded-md bg-marca py-2 text-sm font-semibold text-texto-invertido hover:bg-marca-escura disabled:opacity-60"
          >
            {enviando ? 'Entrando…' : 'Entrar'}
          </button>
        </form>
      )}

      <p className="mt-6 rounded-cartao border border-borda bg-fundo px-4 py-3 text-sm text-texto-suave">
        Quer denunciar ou acompanhar uma denúncia? Use o <Link to="/chat" className="text-marca underline">chat</Link>{' '}
        ou <Link to="/consulta" className="text-marca underline">consulte o protocolo</Link>. Não precisa de login.
      </p>
    </div>
  )
}
