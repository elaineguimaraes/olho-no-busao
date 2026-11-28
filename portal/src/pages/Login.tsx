// Acesso da Prefeitura — tela de login com e-mail e senha (POST /api/auth/login).
// Após autenticação JWT, redireciona para /painel.
// Token e nome do operador são gravados no localStorage (mesmos do ModalToken).
import { useState, type FormEvent } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { urlApi } from '../api/cliente'
import { gravarToken, gravarOperador } from '../lib/armazenamento'

export default function Login() {
  const navegar = useNavigate()
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState<string | null>(null)

  async function aoEnviar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setCarregando(true)
    try {
      const resp = await fetch(urlApi('/api/auth/login'), {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify({ email: email.trim().toLowerCase(), senha }),
      })
      if (resp.status === 401) {
        setErro('E-mail ou senha incorretos, ou usuário inativo.')
      } else if (!resp.ok) {
        setErro(`Erro ao autenticar (código ${resp.status}). Tente novamente.`)
      } else {
        const dados = await resp.json() as { token: string; nome: string; perfil: string }
        gravarToken(dados.token)
        gravarOperador(dados.nome)
        navegar('/painel')
      }
    } catch {
      setErro('Não foi possível conectar ao servidor. Tente de novo.')
    } finally {
      setCarregando(false)
    }
  }

  const CAMPO = 'mt-1 block w-full rounded-md border border-borda bg-superficie px-3 py-2 text-base text-texto placeholder:text-texto-suave focus:border-marca focus:outline-none'

  return (
    <div className="mx-auto max-w-sm">
      <header className="text-center">
        <h1 className="font-titulo text-2xl font-bold text-texto">Acesso Prefeitura</h1>
        <p className="mt-1 text-sm text-texto-suave">
          Portal SMTR — Olho no Busão
        </p>
      </header>

      <form onSubmit={aoEnviar} className="mt-8 space-y-4 rounded-cartao border border-borda bg-superficie p-6 shadow-xs">
        <label className="block text-sm font-medium text-texto">
          E-mail institucional
          <input
            type="email"
            required
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="servidor@smtr.rio"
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
          disabled={carregando}
          className="w-full rounded-md bg-marca py-2 text-sm font-semibold text-texto-invertido hover:bg-marca-escura disabled:opacity-60"
        >
          {carregando ? 'Entrando…' : 'Entrar'}
        </button>
      </form>

      <p className="mt-4 text-center text-xs text-texto-suave">
        <Link to="/" className="text-marca hover:underline">← Voltar para a página inicial</Link>
      </p>

      <p className="mt-6 rounded-cartao border border-alerta/30 bg-alerta-fundo px-4 py-3 text-xs text-alerta">
        <strong>Apenas para servidores da SMTR.</strong> Se você é cidadão e quer denunciar ou
        consultar o status de uma denúncia, use o{' '}
        <a href="https://wa.me/5521990874921?text=Oi" className="underline" target="_blank" rel="noopener noreferrer">
          WhatsApp
        </a>{' '}
        ou o <Link to="/chat" className="underline">Chat Web</Link>.
      </p>
    </div>
  )
}
