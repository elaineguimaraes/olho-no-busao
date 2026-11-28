import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useState, type ReactNode } from 'react'
import { Navigate, NavLink, Outlet, useLocation } from 'react-router-dom'
import { EVENTO_TOKEN_RECUSADO } from '../api/cliente'
import { formatarRelogioRio } from '../lib/datas'
import { useDemonstracao } from '../lib/demonstracao'
import { useSessao } from '../lib/sessao'
import { nomeDoServidor, supabase } from '../lib/supabase'
import { Carregando } from './Estados'
function Relogio() {
  const [agora, setAgora] = useState(() => new Date())
  useEffect(() => {
    const id = window.setInterval(() => setAgora(new Date()), 1000)
    return () => window.clearInterval(id)
  }, [])
  return (
    <span className="font-mono text-sm tabular-nums text-marca-clara" title="Horário do Rio de Janeiro">
      {formatarRelogioRio(agora)} <span className="text-marca-clara/75">Rio</span>
    </span>
  )
}

function ToggleDemonstracao() {
  const { incluirDemonstracao, setIncluirDemonstracao } = useDemonstracao()
  return (
    <label className="flex cursor-pointer items-center gap-2 text-sm text-texto-invertido">
      <input
        type="checkbox"
        checked={incluirDemonstracao}
        onChange={(e) => setIncluirDemonstracao(e.target.checked)}
        className="size-4 accent-demonstracao"
      />
      Incluir dados de demonstração
    </label>
  )
}

const classeLink = ({ isActive }: { isActive: boolean }) =>
  `rounded-md px-3 py-1.5 text-sm font-medium ${
    isActive
      ? 'bg-superficie/15 text-texto-invertido'
      : 'text-marca-clara hover:bg-superficie/10 hover:text-texto-invertido'
  }`

function Cabecalho({ inicio, children }: { inicio: string; children: ReactNode }) {
  return (
    <header className="bg-marca-escura text-texto-invertido shadow">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
        <NavLink to={inicio} className="inline-flex items-center rounded-cartao bg-superficie px-2.5 py-1 shadow-xs">
          <img src="/marca/logo-horizontal.svg" alt="Olho no Busão" className="h-8 w-auto" />
        </NavLink>
        {children}
      </div>
    </header>
  )
}

function Rodape() {
  return (
    <footer className="border-t border-borda bg-superficie">
      <div className="mx-auto max-w-7xl px-4 py-3 text-xs text-texto-suave">
        Olho no Busão · Saiba quando chega. Avise quando falha. · Projeto independente, não é canal oficial da
        Prefeitura. · Dados abertos de GPS da SMTR (Prefeitura do Rio de Janeiro)
      </div>
    </footer>
  )
}

/** Páginas do cidadão (/, /consulta, /chat, /login): sem login. */
export function LayoutPublico() {
  return (
    <div className="flex min-h-screen flex-col">
      <Cabecalho inicio="/">
        <nav className="flex flex-wrap gap-1">
          <NavLink to="/" end className={classeLink}>
            Início
          </NavLink>
          <NavLink to="/consulta" className={classeLink}>
            Consultar protocolo
          </NavLink>
          <NavLink to="/chat" className={classeLink}>
            Chat
          </NavLink>
        </nav>
        <div className="ml-auto">
          <NavLink to="/portal" className={classeLink}>
            Área do servidor
          </NavLink>
        </div>
      </Cabecalho>
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
        <Outlet />
      </main>
      <Rodape />
    </div>
  )
}

/** Área do servidor (/portal/...): exige login no Supabase Auth; sem sessão ou com 401 da API, vai para /login. */
export function LayoutServidor() {
  const { sessao, carregando } = useSessao()
  const { pathname, search } = useLocation()
  const queryClient = useQueryClient()

  useEffect(() => {
    const aoRecusar = () => void supabase?.auth.signOut()
    window.addEventListener(EVENTO_TOKEN_RECUSADO, aoRecusar)
    return () => window.removeEventListener(EVENTO_TOKEN_RECUSADO, aoRecusar)
  }, [])

  useEffect(() => {
    if (!carregando && !sessao) queryClient.clear() // nada de dado de denúncia em cache sem sessão
  }, [carregando, sessao, queryClient])

  if (carregando) return <Carregando mensagem="Conferindo o acesso…" />
  if (!sessao) return <Navigate to={`/login?volta=${encodeURIComponent(pathname + search)}`} replace />

  async function sair() {
    await supabase?.auth.signOut()
  }

  return (
    <div className="flex min-h-screen flex-col">
      <Cabecalho inicio="/portal">
        <nav className="flex gap-1">
          <NavLink to="/portal" end className={classeLink}>
            Painel
          </NavLink>
          <NavLink to="/portal/denuncias" className={classeLink}>
            Denúncias
          </NavLink>
          <NavLink to="/portal/fiscalizacao" className={classeLink}>
            Fiscalização
          </NavLink>
        </nav>
        <div className="ml-auto flex flex-wrap items-center gap-x-5 gap-y-1">
          <ToggleDemonstracao />
          <Relogio />
          <span className="text-sm text-marca-clara" title="Servidor logado">
            {nomeDoServidor(sessao)}
          </span>
          <button
            type="button"
            onClick={() => void sair()}
            className="rounded-md px-3 py-1.5 text-sm font-medium text-marca-clara hover:bg-superficie/10 hover:text-texto-invertido"
          >
            Sair
          </button>
        </div>
      </Cabecalho>
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
        <Outlet />
      </main>
      <Rodape />
    </div>
  )
}
