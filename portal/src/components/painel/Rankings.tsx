// Rankings top 10 (linhas e ônibus) em tabelas acessíveis. Clicar abre a lista já filtrada.
// O ranking conta só denúncias de cidadãos, então o link também filtra origem=cidadao (os totais batem).
import { Link } from 'react-router-dom'
import { useRankingLinhas, useRankingVeiculos } from '../../api/hooks'
import { Carregando, Erro, Vazio } from '../Estados'
import { linkDenuncias } from '../../lib/filtrosUrl'
import { Bloco } from './Bloco'
import { formatarNumero } from './formatos'

const LIMITE = 10

const th = 'px-3 py-2 text-left text-sm font-semibold text-texto-suave'
const thNum = 'px-3 py-2 text-right text-sm font-semibold text-texto-suave'
const td = 'px-3 py-2 text-sm text-texto'
const tdNum = 'px-3 py-2 text-right text-sm tabular-nums text-texto'
const link = 'font-medium text-marca underline-offset-2 hover:underline focus-visible:underline'

export function RankingLinhas() {
  const q = useRankingLinhas({ limite: LIMITE })
  return (
    <Bloco titulo="Linhas mais denunciadas" descricao={`Top ${LIMITE}. Clique na linha para ver as denúncias.`}>
      {q.isPending ? (
        <Carregando />
      ) : q.isError ? (
        <Erro erro={q.error} aoTentarDeNovo={() => q.refetch()} />
      ) : q.data.length === 0 ? (
        <Vazio mensagem="Nenhuma linha com denúncia no período." />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse">
            <caption className="sr-only">Linhas de ônibus mais denunciadas, top {LIMITE}</caption>
            <thead className="border-b border-borda">
              <tr>
                <th scope="col" className={thNum}>#</th>
                <th scope="col" className={th}>Linha</th>
                <th scope="col" className={thNum}>Total</th>
                <th scope="col" className={thNum}>Procedentes</th>
                <th scope="col" className={thNum}>GPS confirma</th>
              </tr>
            </thead>
            <tbody>
              {q.data.map((l, i) => (
                <tr key={l.servico} className="border-b border-borda/60 last:border-0">
                  <td className={tdNum}>{i + 1}</td>
                  <th scope="row" className={`${td} text-left`}>
                    <Link
                      to={linkDenuncias({ servico: l.servico, origem: 'cidadao' })}
                      className={link}
                      aria-label={`Ver denúncias da linha ${l.servico}`}
                    >
                      {l.servico}
                    </Link>
                  </th>
                  <td className={tdNum}>{formatarNumero(l.total)}</td>
                  <td className={tdNum}>{formatarNumero(l.procedentes)}</td>
                  <td className={tdNum}>{formatarNumero(l.confirmadas_gps)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Bloco>
  )
}

export function RankingVeiculos() {
  const q = useRankingVeiculos({ limite: LIMITE })
  return (
    <Bloco titulo="Ônibus mais denunciados" descricao={`Top ${LIMITE}. Só denúncias com o número do ônibus.`}>
      {q.isPending ? (
        <Carregando />
      ) : q.isError ? (
        <Erro erro={q.error} aoTentarDeNovo={() => q.refetch()} />
      ) : q.data.length === 0 ? (
        <Vazio mensagem="Nenhuma denúncia com o número do ônibus no período." />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse">
            <caption className="sr-only">Ônibus mais denunciados, top {LIMITE}</caption>
            <thead className="border-b border-borda">
              <tr>
                <th scope="col" className={thNum}>#</th>
                <th scope="col" className={th}>Ônibus</th>
                <th scope="col" className={th}>Linha</th>
                <th scope="col" className={thNum}>Total</th>
                <th scope="col" className={thNum}>Procedentes</th>
              </tr>
            </thead>
            <tbody>
              {q.data.map((v, i) => (
                <tr key={`${v.id_veiculo}-${v.servico}`} className="border-b border-borda/60 last:border-0">
                  <td className={tdNum}>{i + 1}</td>
                  <th scope="row" className={`${td} text-left`}>
                    <Link
                      to={linkDenuncias({ id_veiculo: v.id_veiculo, origem: 'cidadao' })}
                      className={`${link} font-mono`}
                      aria-label={`Ver denúncias do ônibus ${v.id_veiculo}`}
                    >
                      {v.id_veiculo}
                    </Link>
                  </th>
                  <td className={td}>
                    <Link to={linkDenuncias({ servico: v.servico, origem: 'cidadao' })} className={link}>
                      {v.servico}
                    </Link>
                  </td>
                  <td className={tdNum}>{formatarNumero(v.total)}</td>
                  <td className={tdNum}>{formatarNumero(v.procedentes)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Bloco>
  )
}
