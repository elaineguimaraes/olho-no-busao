import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { EVENTO_TOKEN_RECUSADO } from '../api/cliente'
import { gravarToken, lerToken } from '../lib/armazenamento'
import { ModalToken } from './ModalToken'
import { formatarRelogioRio } from '../lib/datas'
import { useDemonstracao } from '../lib/demonstracao'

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

/** Todo o portal (menos o /chat do cidadão) exige o token do servidor: pede ao abrir e quando a API recusar. */
function PortaoToken() {
  const { pathname } = useLocation()
  const queryClient = useQueryClient()
  const [temToken, setTemToken] = useState(() => Boolean(lerToken()))
  const [recusado, setRecusado] = useState(false)
  useEffect(() => {
    const aoRecusar = () => {
      gravarToken(null)
      setRecusado(true)
      setTemToken(false)
    }
    window.addEventListener(EVENTO_TOKEN_RECUSADO, aoRecusar)
    return () => window.removeEventListener(EVENTO_TOKEN_RECUSADO, aoRecusar)
  }, [])
  return (
    <ModalToken
      aberto={!temToken && !pathname.startsWith('/chat')}
      tokenInvalido={recusado}
      aoFechar={() => undefined}
      aoSalvar={() => {
        setTemToken(true)
        setRecusado(false)
        void queryClient.invalidateQueries()
      }}
    />
  )
}

export function Layout() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="bg-marca-escura text-texto-invertido shadow">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <NavLink
            to="/"
            className="inline-flex items-center rounded-cartao bg-superficie px-2.5 py-1 shadow-xs"
          >
            <img src="/marca/logo-horizontal.svg" alt="Olho no Busão" className="h-8 w-auto" />
          </NavLink>
          <nav className="flex gap-1">
            <NavLink to="/" end className={classeLink}>
              Painel
            </NavLink>
            <NavLink to="/denuncias" className={classeLink}>
              Denúncias
            </NavLink>
            <NavLink to="/chat" className={classeLink} title="Converse com o agente">
              Chat
            </NavLink>
          </nav>
          <div className="ml-auto flex flex-wrap items-center gap-x-5 gap-y-1">
            <ToggleDemonstracao />
            <Relogio />
          </div>
        </div>
      </header>
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
        <PortaoToken />
        <Outlet />
      </main>
      <footer className="border-t border-borda bg-superficie">
        <div className="mx-auto max-w-7xl px-4 py-3 text-xs text-texto-suave">
          Olho no Busão · Saiba quando chega. Avise quando falha. · GPS: SMTR, Prefeitura do Rio de Janeiro
        </div>
      </footer>
    </div>
  )
}
