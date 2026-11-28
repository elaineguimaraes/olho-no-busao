import { useDenunciasAoVivo } from '../api/hooksDenuncias'
import type { FiltrosDenuncias } from '../api/tipos'
import { FiltrosLista } from '../components/denuncias/FiltrosLista'
import { FOCO, temFiltroAtivo } from '../components/denuncias/formatos'
import { Paginacao, TabelaDenuncias } from '../components/denuncias/TabelaDenuncias'
import { Carregando, Erro, Vazio } from '../components/Estados'
import { useDemonstracao } from '../lib/demonstracao'
import { POR_PAGINA_PADRAO, useFiltrosDenunciasUrl } from '../lib/filtrosUrl'

// Lista de denúncias (/portal/denuncias), docs/PORTAL.md P0 2. Filtros na URL; atualiza sozinha a cada 15 s.

const ORDEM_PADRAO = '-criada_em'

export default function ListaDenuncias() {
  const [filtros, setFiltros] = useFiltrosDenunciasUrl()
  const { incluirDemonstracao } = useDemonstracao()
  const ordem = filtros.ordem ?? ORDEM_PADRAO
  const consulta = useDenunciasAoVivo({ ...filtros, ordem, por_pagina: filtros.por_pagina ?? POR_PAGINA_PADRAO })

  const soAguardando = filtros.status?.length === 1 && filtros.status[0] === 'aguardando_decisao'
  const comFiltro = temFiltroAtivo(filtros)

  function mudar(novos: FiltrosDenuncias) {
    setFiltros(novos)
  }

  return (
    <section aria-labelledby="titulo-lista">
      <div className="flex flex-wrap items-center gap-3">
        <h1 id="titulo-lista" className="font-titulo text-2xl font-semibold text-texto">
          Denúncias
        </h1>
        <div role="group" aria-label="Atalhos da fila" className="flex gap-2">
          <button
            type="button"
            aria-pressed={soAguardando}
            onClick={() => mudar({ ...filtros, status: soAguardando ? undefined : ['aguardando_decisao'] })}
            className={`rounded-md px-3 py-1.5 text-sm font-medium ${FOCO} ${
              soAguardando
                ? 'bg-alerta text-texto-invertido'
                : 'border border-alerta/40 bg-alerta-fundo text-alerta hover:bg-alerta/15'
            }`}
          >
            Aguardando decisão
          </button>
        </div>
        <p className="ml-auto text-sm text-texto-suave" aria-live="polite">
          {consulta.data ? `${consulta.data.total} no total` : ''}
          {consulta.isFetching && !consulta.isPending ? ' · atualizando…' : ''}
        </p>
      </div>
      <p className="mt-1 text-sm text-texto-suave">
        Denúncias anônimas de cidadãos e alertas detectados pelo GPS, com a conferência do GPS da SMTR e a recomendação
        do agente. A lista se atualiza sozinha a cada 15 segundos.
      </p>

      <div className="mt-4">
        <FiltrosLista filtros={filtros} aoMudar={mudar} />
      </div>

      <div className="mt-4">
        {consulta.isPending ? (
          <Carregando mensagem="Carregando denúncias…" />
        ) : consulta.isError ? (
          <Erro erro={consulta.error} aoTentarDeNovo={() => consulta.refetch()} />
        ) : consulta.data.total === 0 ? (
          <Vazio
            mensagem={
              comFiltro
                ? 'Nenhuma denúncia com esses filtros.'
                : incluirDemonstracao
                  ? 'Ainda não há denúncias. Elas aparecem aqui assim que chegam pelo WhatsApp ou pelo chat.'
                  : 'Ainda não há denúncias reais. Ligue "Incluir dados de demonstração" no topo para ver os exemplos.'
            }
          >
            {comFiltro && (
              <button
                type="button"
                onClick={() => mudar({ ordem: filtros.ordem })}
                className={`rounded-md border border-borda px-3 py-1.5 text-sm font-medium text-texto hover:bg-neutro-fundo ${FOCO}`}
              >
                Limpar filtros
              </button>
            )}
          </Vazio>
        ) : consulta.data.itens.length === 0 ? (
          <Vazio mensagem={`A página ${consulta.data.pagina} não tem denúncias (a lista mudou).`}>
            <button
              type="button"
              onClick={() => mudar({ ...filtros, pagina: undefined })}
              className={`rounded-md border border-borda px-3 py-1.5 text-sm font-medium text-texto hover:bg-neutro-fundo ${FOCO}`}
            >
              Voltar para a primeira página
            </button>
          </Vazio>
        ) : (
          <>
            <TabelaDenuncias
              itens={consulta.data.itens}
              ordem={ordem}
              aoOrdenarOcorrencia={() =>
                mudar({ ...filtros, ordem: ordem === '-ocorrido_em' ? 'ocorrido_em' : '-ocorrido_em' })
              }
            />
            <Paginacao
              pagina={consulta.data.pagina}
              porPagina={consulta.data.por_pagina}
              total={consulta.data.total}
              aoIrPara={(p) => {
                mudar({ ...filtros, pagina: p > 1 ? p : undefined })
                window.scrollTo({ top: 0 })
              }}
            />
          </>
        )}
      </div>
    </section>
  )
}
