// Filtros da lista de denúncias. O estado vive na URL (lib/filtrosUrl.ts).
// Etapa em abas (agrupa os status do banco); o resto numa linha só. Seleções aplicam na hora;
// campos de texto aplicam com Enter ou ao sair do campo.
import type { FormEvent } from 'react'
import { ROTULO_ETAPA, ROTULO_ORIGEM, ROTULO_RESULTADO_GPS, ROTULO_TIPO } from '../../api/rotulos'
import {
  ETAPAS,
  ORIGENS,
  RESULTADOS_GPS,
  TIPOS,
  type Etapa,
  type FiltrosDenuncias,
  type Origem,
  type ResultadoGps,
  type Status,
  type Tipo,
} from '../../api/tipos'
import { FOCO, temFiltroAtivo } from './formatos'

const CLASSE_CAMPO = `mt-1 block w-full rounded-md border border-borda bg-superficie px-3 py-2 text-sm text-texto ${FOCO}`

const HORA_MS = 3_600_000
const PERIODOS = { '24h': 24 * HORA_MS, '7d': 7 * 24 * HORA_MS, '30d': 30 * 24 * HORA_MS } as const
type Periodo = keyof typeof PERIODOS
const ROTULO_PERIODO: Record<Periodo, string> = { '24h': 'Últimas 24 horas', '7d': 'Últimos 7 dias', '30d': 'Últimos 30 dias' }

/** Etapa ativa a partir dos status da URL (undefined = todas; null = combinação avulsa vinda de um link). */
function etapaDosFiltros(status: Status[] | undefined): Etapa | undefined | null {
  if (!status?.length) return undefined
  const chave = [...status].sort().join(',')
  const achada = (Object.keys(ETAPAS) as Etapa[]).find((e) => [...ETAPAS[e]].sort().join(',') === chave)
  return achada ?? null
}

function periodoDosFiltros(f: FiltrosDenuncias): Periodo | '' | 'outro' {
  if (!f.desde && !f.ate) return ''
  if (f.ate) return 'outro'
  const janela = Date.now() - new Date(f.desde!).getTime()
  const achado = (Object.keys(PERIODOS) as Periodo[]).find((p) => Math.abs(janela - PERIODOS[p]) < 2 * HORA_MS)
  return achado ?? 'outro'
}

interface Props {
  filtros: FiltrosDenuncias
  aoMudar: (novos: FiltrosDenuncias) => void
}

export function AbasEtapa({ filtros, aoMudar }: Props) {
  const ativa = etapaDosFiltros(filtros.status)
  const abas: (Etapa | 'todas')[] = ['a_decidir', 'procedente', 'improcedente', 'fiscalizar', 'arquivada', 'todas']
  return (
    <div role="tablist" aria-label="Etapa da denúncia" className="flex flex-wrap gap-2">
      {abas.map((e) => {
        const selecionada = e === 'todas' ? ativa === undefined : ativa === e
        return (
          <button
            key={e}
            type="button"
            role="tab"
            aria-selected={selecionada}
            onClick={() => aoMudar({ ...filtros, status: e === 'todas' ? undefined : [...ETAPAS[e]] })}
            className={`rounded-md px-3 py-1.5 text-sm font-medium ${FOCO} ${
              selecionada
                ? 'bg-marca text-texto-invertido'
                : 'border border-borda bg-superficie text-texto hover:bg-neutro-fundo'
            }`}
          >
            {e === 'todas' ? 'Todas' : ROTULO_ETAPA[e]}
          </button>
        )
      })}
    </div>
  )
}

export function FiltrosLista({ filtros, aoMudar }: Props) {
  // remonta os campos de texto quando a URL muda por fora (ex.: "Limpar", link do painel)
  const chaveForm = [filtros.servico, filtros.id_veiculo, filtros.q].join('|')
  const periodo = periodoDosFiltros(filtros)

  function aplicarTexto(form: HTMLFormElement) {
    const dados = new FormData(form)
    const valor = (nome: string) => String(dados.get(nome) ?? '').trim() || undefined
    const novos = {
      servico: valor('servico'),
      id_veiculo: valor('id_veiculo')?.toUpperCase(),
      q: valor('q'),
    }
    if (novos.servico === filtros.servico && novos.id_veiculo === filtros.id_veiculo && novos.q === filtros.q) return
    aoMudar({ ...filtros, ...novos })
  }

  function aoEnviar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    aplicarTexto(e.currentTarget)
  }

  // um valor só por seleção; links antigos com vários valores continuam funcionando (mostram o primeiro)
  const tipo = filtros.tipo?.[0] ?? ''
  const gps = filtros.resultado_gps?.[0] ?? ''

  return (
    <form
      key={chaveForm}
      onSubmit={aoEnviar}
      onBlur={(e) => {
        if (e.target instanceof HTMLInputElement) aplicarTexto(e.currentTarget)
      }}
      aria-label="Filtros"
      className="rounded-cartao border border-borda bg-superficie p-4"
    >
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-7">
        <label className="text-sm font-medium text-texto">
          Linha
          <input name="servico" defaultValue={filtros.servico ?? ''} placeholder="Ex.: 483" className={CLASSE_CAMPO} />
        </label>
        <label className="text-sm font-medium text-texto">
          Ônibus
          <input
            name="id_veiculo"
            defaultValue={filtros.id_veiculo ?? ''}
            placeholder="Ex.: B31003"
            className={CLASSE_CAMPO}
          />
        </label>
        <label className="text-sm font-medium text-texto">
          Tipo
          <select
            value={tipo}
            onChange={(e) => aoMudar({ ...filtros, tipo: e.target.value ? [e.target.value as Tipo] : undefined })}
            className={CLASSE_CAMPO}
          >
            <option value="">Todos</option>
            {TIPOS.map((t) => (
              <option key={t} value={t}>
                {ROTULO_TIPO[t]}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm font-medium text-texto">
          GPS
          <select
            value={gps}
            onChange={(e) =>
              aoMudar({ ...filtros, resultado_gps: e.target.value ? [e.target.value as ResultadoGps] : undefined })
            }
            className={CLASSE_CAMPO}
          >
            <option value="">Todos</option>
            {RESULTADOS_GPS.map((r) => (
              <option key={r} value={r}>
                {ROTULO_RESULTADO_GPS[r]}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm font-medium text-texto">
          Origem
          <select
            value={filtros.origem ?? ''}
            onChange={(e) => aoMudar({ ...filtros, origem: (e.target.value || undefined) as Origem | undefined })}
            className={CLASSE_CAMPO}
          >
            <option value="">Todas</option>
            {ORIGENS.map((o) => (
              <option key={o} value={o}>
                {ROTULO_ORIGEM[o]}
              </option>
            ))}
          </select>
        </label>
        <label className="text-sm font-medium text-texto">
          Quando ocorreu
          <select
            value={periodo}
            onChange={(e) => {
              const p = e.target.value as Periodo | '' | 'outro'
              if (p === 'outro') return
              const desde = p
                ? new Date(Date.now() - PERIODOS[p]).toISOString().replace(/\.\d{3}Z$/, 'Z')
                : undefined
              aoMudar({ ...filtros, desde, ate: undefined })
            }}
            className={CLASSE_CAMPO}
          >
            <option value="">Qualquer data</option>
            {(Object.keys(PERIODOS) as Periodo[]).map((p) => (
              <option key={p} value={p}>
                {ROTULO_PERIODO[p]}
              </option>
            ))}
            {periodo === 'outro' && <option value="outro">Período do link</option>}
          </select>
        </label>
        <label className="text-sm font-medium text-texto">
          Busca
          <input
            name="q"
            type="search"
            maxLength={200}
            defaultValue={filtros.q ?? ''}
            placeholder="Descrição ou ponto"
            className={CLASSE_CAMPO}
          />
        </label>
      </div>
      {/* Enter aplica os campos de texto */}
      <button type="submit" className="sr-only">
        Aplicar
      </button>
      {temFiltroAtivo({ ...filtros, status: undefined }) && (
        <button
          type="button"
          onClick={() => aoMudar({ status: filtros.status, ordem: filtros.ordem, por_pagina: filtros.por_pagina })}
          className={`mt-3 rounded text-sm font-medium text-marca hover:underline ${FOCO}`}
        >
          Limpar filtros
        </button>
      )}
    </form>
  )
}
