// Painel (/) segundo docs/PORTAL.md, P0 1 + P1 (mapa, exportação e atualização a cada 15 s).
// O resumo e o mapa contam a fila inteira (denúncias de cidadãos e alertas do GPS); os rankings, só cidadãos.
import { lazy, Suspense } from 'react'
import { useResumo } from '../api/hooks'
import { useAtualizacaoAutomaticaPainel } from '../api/hooksPainel'
import { Carregando, Erro, Vazio } from '../components/Estados'
import { SeloDemonstracao } from '../components/Selos'
import { CartoesResumo } from '../components/painel/CartoesResumo'
import { Exportacao } from '../components/painel/Exportacao'
import { LimiteErroMapa } from '../components/painel/LimiteErroMapa'
import { GraficoHoras, GraficoResultadoGps, GraficoStatus, GraficoTipos } from '../components/painel/Graficos'
import { RankingLinhas, RankingVeiculos } from '../components/painel/Rankings'
import { useDemonstracao } from '../lib/demonstracao'

const MapaDenuncias = lazy(() => import('../components/painel/MapaDenuncias'))

export default function Painel() {
  const resumo = useResumo()
  const { incluirDemonstracao } = useDemonstracao()
  useAtualizacaoAutomaticaPainel()

  return (
    <section className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="font-titulo text-2xl font-extrabold text-texto">Painel</h1>
          <p className="mt-1 text-sm text-texto-suave">
            Denúncias anônimas de cidadãos e alertas do GPS da SMTR, na mesma fila do servidor. Atualiza a cada 15 s.
          </p>
        </div>
        <Exportacao />
      </header>

      {incluirDemonstracao && (
        <p className="flex flex-wrap items-center gap-2 rounded-cartao border border-demonstracao/30 bg-demonstracao-fundo px-4 py-2 text-sm text-demonstracao">
          <SeloDemonstracao demonstracao />
          Os números incluem dados de demonstração gerados pelo seed. Desligue “Incluir dados de demonstração” no
          cabeçalho para ver só dados reais.
        </p>
      )}

      {resumo.isPending ? (
        <Carregando mensagem="Carregando o resumo…" />
      ) : resumo.isError ? (
        <Erro erro={resumo.error} aoTentarDeNovo={() => resumo.refetch()} />
      ) : resumo.data.total === 0 ? (
        <Vazio
          mensagem={
            incluirDemonstracao
              ? 'Nenhuma denúncia ainda. Faça uma denúncia pelo WhatsApp ou rode o seed (python -m app.seed) para ver dados de demonstração.'
              : 'Nenhuma denúncia real ainda. Ligue “Incluir dados de demonstração” no cabeçalho ou faça uma denúncia pelo WhatsApp.'
          }
        />
      ) : (
        <>
          <CartoesResumo resumo={resumo.data} />
          <div className="grid gap-4 lg:grid-cols-2">
            <GraficoTipos resumo={resumo.data} />
            <GraficoHoras resumo={resumo.data} />
            <GraficoResultadoGps resumo={resumo.data} />
            <GraficoStatus resumo={resumo.data} />
          </div>
        </>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <RankingLinhas />
        <RankingVeiculos />
      </div>

      <LimiteErroMapa>
        <Suspense fallback={<Carregando mensagem="Carregando o mapa…" />}>
          <MapaDenuncias />
        </Suspense>
      </LimiteErroMapa>
    </section>
  )
}
