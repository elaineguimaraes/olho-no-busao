import { useEffect, useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { formatarRelogioRio } from '../lib/datas'
import { useDemonstracao } from '../lib/demonstracao'

function Relogio() {
  const [agora, setAgora] = useState(() => new Date())
  useEffect(() => {
    const id = window.setInterval(() => setAgora(new Date()), 1000)
    return () => window.clearInterval(id)
  }, [])
  return (
    <span className="font-mono text-sm tabular-nums text-blue-100" title="Horário do Rio de Janeiro">
      {formatarRelogioRio(agora)} <span className="text-blue-300">Rio</span>
    </span>
  )
}

function ToggleDemonstracao() {
  const { incluirDemonstracao, setIncluirDemonstracao } = useDemonstracao()
  return (
    <label className="flex cursor-pointer items-center gap-2 text-sm text-blue-50">
      <input
        type="checkbox"
        checked={incluirDemonstracao}
        onChange={(e) => setIncluirDemonstracao(e.target.checked)}
        className="size-4 accent-violet-400"
      />
      Incluir dados de demonstração
    </label>
  )
}

const classeLink = ({ isActive }: { isActive: boolean }) =>
  `rounded-md px-3 py-1.5 text-sm font-medium ${
    isActive ? 'bg-white/15 text-white' : 'text-blue-100 hover:bg-white/10 hover:text-white'
  }`

export function Layout() {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="bg-blue-900 text-white shadow">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <NavLink to="/" className="text-base font-semibold whitespace-nowrap">
            Olho no Busão · Portal da Prefeitura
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
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-3 text-xs text-slate-500">
          Olho no Busão · Saiba quando chega. Avise quando falha. · GPS: SMTR, Prefeitura do Rio de Janeiro
        </div>
      </footer>
    </div>
  )
}
