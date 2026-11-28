// Filtros da lista de denúncias (docs/PORTAL.md, P0 2). O estado vive na URL (lib/filtrosUrl.ts).
// Campos de texto e período aplicam ao enviar o formulário; seleções múltiplas aplicam no clique.
import { useState, type FormEvent } from 'react'
import { ROTULO_ORIGEM, ROTULO_RESULTADO_GPS, ROTULO_STATUS, ROTULO_TIPO } from '../../api/rotulos'
import {
  ORDENS,
  ORIGENS,
  RESULTADOS_GPS,
  STATUS,
  TIPOS,
  type FiltrosDenuncias,
  type Ordem,
  type Origem,
} from '../../api/tipos'
import { campoRioParaUtc, FOCO, temFiltroAtivo, utcParaCampoRio } from './formatos'

const ROTULO_ORDEM: Record<Ordem, string> = {
  '-criada_em': 'Recebidas mais recentes primeiro',
  criada_em: 'Recebidas mais antigas primeiro',
  '-ocorrido_em': 'Ocorridas mais recentes primeiro',
  ocorrido_em: 'Ocorridas mais antigas primeiro',
}

const CLASSE_CAMPO = `mt-1 block w-full rounded-md border border-borda bg-superficie px-3 py-2 text-sm text-texto ${FOCO}`

interface Props {
  filtros: FiltrosDenuncias
  aoMudar: (novos: FiltrosDenuncias) => void
}

function alternar<T extends string>(lista: T[] | undefined, valor: T): T[] | undefined {
  const atual = lista ?? []
  const nova = atual.includes(valor) ? atual.filter((v) => v !== valor) : [...atual, valor]
  return nova.length ? nova : undefined
}

function GrupoMarcacao<T extends string>({
  legenda,
  valores,
  rotulos,
  marcados,
  aoAlternar,
}: {
  legenda: string
  valores: readonly T[]
  rotulos: Record<T, string>
  marcados: T[] | undefined
  aoAlternar: (valor: T) => void
}) {
  return (
    <fieldset className="min-w-0">
      <legend className="text-sm font-medium text-texto">{legenda}</legend>
      <div className="mt-1 flex flex-wrap gap-1.5">
        {valores.map((v) => {
          const ativo = marcados?.includes(v) ?? false
          return (
            <label
              key={v}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded-selo border px-2.5 py-1 text-sm has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-marca ${
                ativo
                  ? 'border-marca bg-marca-clara font-medium text-marca-escura'
                  : 'border-borda bg-superficie text-texto-suave hover:border-marca'
              }`}
            >
              <input
                type="checkbox"
                checked={ativo}
                onChange={() => aoAlternar(v)}
                className="size-4 accent-marca"
              />
              {rotulos[v]}
            </label>
          )
        })}
      </div>
    </fieldset>
  )
}

export function FiltrosLista({ filtros, aoMudar }: Props) {
  const [erroPeriodo, setErroPeriodo] = useState<string | null>(null)
  // remonta o formulário quando a URL muda por fora (ex.: "Limpar filtros", link do painel)
  const chaveForm = [filtros.servico, filtros.id_veiculo, filtros.q, filtros.desde, filtros.ate].join('|')

  function aplicarTexto(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const dados = new FormData(e.currentTarget)
    const valor = (nome: string) => String(dados.get(nome) ?? '').trim() || undefined
    const desdeCampo = valor('desde')
    const ateCampo = valor('ate')
    const desde = desdeCampo ? campoRioParaUtc(desdeCampo) : undefined
    const ate = ateCampo ? campoRioParaUtc(ateCampo) : undefined
    if ((desdeCampo && !desde) || (ateCampo && !ate)) {
      setErroPeriodo('Data inválida. Use dia, mês, ano, hora e minuto.')
      return
    }
    if (desde && ate && desde > ate) {
      setErroPeriodo('O início do período é depois do fim.')
      return
    }
    setErroPeriodo(null)
    aoMudar({
      ...filtros,
      servico: valor('servico'),
      id_veiculo: valor('id_veiculo')?.toUpperCase(),
      q: valor('q'),
      desde,
      ate,
    })
  }

  function limpar() {
    setErroPeriodo(null)
    aoMudar({ ordem: filtros.ordem, por_pagina: filtros.por_pagina })
  }

  return (
    <div className="rounded-cartao border border-borda bg-superficie p-4">
      <form key={chaveForm} onSubmit={aplicarTexto} aria-label="Filtros por texto e período">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <label className="text-sm font-medium text-texto">
            Linha
            <input name="servico" defaultValue={filtros.servico ?? ''} placeholder="Ex.: 483" className={CLASSE_CAMPO} />
          </label>
          <label className="text-sm font-medium text-texto">
            Número do ônibus
            <input
              name="id_veiculo"
              defaultValue={filtros.id_veiculo ?? ''}
              placeholder="Ex.: B31003"
              className={CLASSE_CAMPO}
            />
          </label>
          <label className="text-sm font-medium text-texto lg:col-span-2">
            Busca na descrição ou no ponto
            <input
              name="q"
              type="search"
              maxLength={200}
              defaultValue={filtros.q ?? ''}
              placeholder="Ex.: ouro preto"
              className={CLASSE_CAMPO}
            />
          </label>
          <label className="text-sm font-medium text-texto">
            Ocorrida desde (Rio)
            <input
              name="desde"
              type="datetime-local"
              defaultValue={utcParaCampoRio(filtros.desde)}
              className={CLASSE_CAMPO}
            />
          </label>
          <label className="text-sm font-medium text-texto">
            Ocorrida até (Rio)
            <input
              name="ate"
              type="datetime-local"
              defaultValue={utcParaCampoRio(filtros.ate)}
              className={CLASSE_CAMPO}
            />
          </label>
        </div>
        {erroPeriodo && (
          <p role="alert" className="mt-2 text-sm text-perigo">
            {erroPeriodo}
          </p>
        )}
        <div className="mt-3 flex flex-wrap items-end gap-3">
          <button
            type="submit"
            className={`rounded-md bg-marca px-4 py-2 text-sm font-medium text-texto-invertido hover:bg-marca-escura ${FOCO}`}
          >
            Aplicar filtros
          </button>
          {temFiltroAtivo(filtros) && (
            <button
              type="button"
              onClick={limpar}
              className={`rounded-md border border-borda px-4 py-2 text-sm font-medium text-texto hover:bg-neutro-fundo ${FOCO}`}
            >
              Limpar filtros
            </button>
          )}
          <label className="ml-auto text-sm font-medium text-texto">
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
            Ordenar
            <select
              value={filtros.ordem ?? '-criada_em'}
              onChange={(e) => aoMudar({ ...filtros, ordem: e.target.value as Ordem })}
              className={CLASSE_CAMPO}
            >
              {ORDENS.map((o) => (
                <option key={o} value={o}>
                  {ROTULO_ORDEM[o]}
                </option>
              ))}
            </select>
          </label>
        </div>
      </form>

      <div className="mt-4 grid gap-4 border-t border-borda pt-4">
        <GrupoMarcacao
          legenda="Status"
          valores={STATUS}
          rotulos={ROTULO_STATUS}
          marcados={filtros.status}
          aoAlternar={(v) => aoMudar({ ...filtros, status: alternar(filtros.status, v) })}
        />
        <GrupoMarcacao
          legenda="Resultado do GPS"
          valores={RESULTADOS_GPS}
          rotulos={ROTULO_RESULTADO_GPS}
          marcados={filtros.resultado_gps}
          aoAlternar={(v) => aoMudar({ ...filtros, resultado_gps: alternar(filtros.resultado_gps, v) })}
        />
        <GrupoMarcacao
          legenda="Tipo"
          valores={TIPOS}
          rotulos={ROTULO_TIPO}
          marcados={filtros.tipo}
          aoAlternar={(v) => aoMudar({ ...filtros, tipo: alternar(filtros.tipo, v) })}
        />
      </div>
    </div>
  )
}
