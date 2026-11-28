import { Link } from 'react-router-dom'
import { useDenuncias } from '../api/hooks'
import { Carregando, Erro, Vazio } from '../components/Estados'
import { ROTULO_ORIGEM } from '../api/rotulos'
import { ORIGENS, type Origem } from '../api/tipos'
import { SeloDemonstracao, SeloOrigem, SeloStatus } from '../components/Selos'
import { POR_PAGINA_PADRAO, useFiltrosDenunciasUrl } from '../lib/filtrosUrl'

// STUB: prova a fiação (filtros na URL → hook → estados). A tela completa é da pessoa do portal.
//
// Filtros na URL já prontos: useFiltrosDenunciasUrl() devolve [filtros, setFiltros].
//   setFiltros({ ...filtros, servico: '483' }) grava ?servico=483 e volta para a página 1.
//   Ex.: /denuncias?servico=483&status=aguardando_decisao
//
// TODO(portal): Lista de denúncias (/denuncias) segundo docs/PORTAL.md, P0:
// - Filtros: linha (servico), número do ônibus (id_veiculo), tipo (múltiplo), status (múltiplo),
//   resultado do GPS (múltiplo), período (desde/ate em UTC ISO com "Z") e busca livre (q).
// - Atalho "Aguardando decisão" no topo: setFiltros({ ...filtros, status: ['aguardando_decisao'] }).
// - Tabela: protocolo, quando ocorreu (formatarDataRio), linha, ônibus, tipo (ROTULO_TIPO), ponto
//   (stop_name), SeloGps, recomendação da IA (ROTULO_RECOMENDACAO), SeloStatus, SeloDemonstracao.
// - Ordenação por data (ordem: '-ocorrido_em' | 'ocorrido_em' | ...), paginação de 50 em 50
//   (pagina, total), clicar na linha abre /denuncias/:protocolo.
// - Vazio com explicação diferente quando há filtros ("nenhuma denúncia com esses filtros").
// TODO(portal): P1: refetchInterval de 15 s (INTERVALO_ATUALIZACAO_MS em hooks.ts).

export default function ListaDenuncias() {
  const [filtros, setFiltros] = useFiltrosDenunciasUrl()
  const consulta = useDenuncias({ ordem: '-criada_em', por_pagina: POR_PAGINA_PADRAO, ...filtros })

  return (
    <section>
      <h1 className="text-2xl font-semibold">Denúncias</h1>

      <label className="mt-3 inline-flex items-center gap-2 text-sm text-texto-suave">
        Origem
        <select
          value={filtros.origem ?? ''}
          onChange={(e) => setFiltros({ ...filtros, origem: (e.target.value || undefined) as Origem | undefined })}
          className="rounded-cartao border border-borda bg-superficie px-2 py-1 text-texto"
        >
          <option value="">Todas</option>
          {ORIGENS.map((o) => (
            <option key={o} value={o}>
              {ROTULO_ORIGEM[o]}
            </option>
          ))}
        </select>
      </label>

      <div className="mt-4">
        {consulta.isPending ? (
          <Carregando />
        ) : consulta.isError ? (
          <Erro erro={consulta.error} aoTentarDeNovo={() => consulta.refetch()} />
        ) : consulta.data.total === 0 ? (
          <Vazio mensagem="Nenhuma denúncia encontrada com esses filtros." />
        ) : (
          <>
            <p className="text-slate-700">{consulta.data.total} denúncias</p>
            <ul className="mt-3 space-y-1">
              {consulta.data.itens.map((d) => (
                <li key={d.protocolo} className="flex items-center gap-2">
                  <Link to={`/denuncias/${d.protocolo}`} className="font-mono text-blue-700 hover:underline">
                    {d.protocolo}
                  </Link>
                  <SeloStatus status={d.status} />
                  <SeloOrigem origem={d.origem} />
                  <SeloDemonstracao demonstracao={d.demonstracao} />
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </section>
  )
}
