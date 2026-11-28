import { useRankingLinhas, useRankingVeiculos, useResumo } from '../api/hooks'
import { Carregando, Erro, Vazio } from '../components/Estados'

// STUB: prova a fiação (hooks + estados). A tela completa é da pessoa do portal.
//
// TODO(portal): Painel (/) segundo docs/PORTAL.md, P0:
// - Cartões: total, últimas 24 h, aguardando decisão (resumo.por_status.aguardando_decisao) e
//   concordância IA × servidor (resumo.concordancia_ia_operador em %, ou "sem decisões ainda" se null).
// - Gráficos (Recharts): por tipo (barras horizontais, ROTULO_TIPO), por hora 0–23 (resumo.por_hora,
//   já no horário do Rio) e resultado do GPS (4 categorias, ROTULO_RESULTADO_GPS + HEX_RESULTADO_GPS).
// - Rankings top 10: linhas (linha, total, procedentes, confirmadas pelo GPS) e ônibus
//   (número, linha, total, procedentes). Clicar abre a lista filtrada: linkDenuncias({ servico })
//   ou linkDenuncias({ id_veiculo }) de lib/filtrosUrl.ts.
// - Estados de carregando / vazio / erro em cada bloco.
// TODO(portal): P1: mapa (useMapa + react-leaflet), botões "Baixar eventos.csv" / "Baixar decisões.csv"
//   (urlExportacao em cliente.ts) e refetchInterval de 15 s (INTERVALO_ATUALIZACAO_MS em hooks.ts).

export default function Painel() {
  const resumo = useResumo()
  const linhas = useRankingLinhas()
  const veiculos = useRankingVeiculos()

  return (
    <section>
      <h1 className="text-2xl font-semibold">Painel</h1>

      <div className="mt-4">
        {resumo.isPending ? (
          <Carregando />
        ) : resumo.isError ? (
          <Erro erro={resumo.error} aoTentarDeNovo={() => resumo.refetch()} />
        ) : resumo.data.total === 0 ? (
          <Vazio mensagem="Nenhuma denúncia ainda. Rode o seed (python -m app.seed) ou faça uma denúncia pelo WhatsApp." />
        ) : (
          <p className="text-slate-700">
            {resumo.data.total} denúncias · {resumo.data.ultimas_24h} nas últimas 24 h ·{' '}
            {linhas.data?.length ?? '…'} linhas e {veiculos.data?.length ?? '…'} ônibus no ranking
          </p>
        )}
      </div>
    </section>
  )
}
