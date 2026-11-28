// Gráficos do painel (Recharts). Cores só por var(--color-...) dos tokens; rótulos de api/rotulos.ts.
// Cada gráfico tem título (Bloco), legenda/eixos legíveis e um resumo em texto para leitor de tela.
import { Bar, BarChart, CartesianGrid, Rectangle, ResponsiveContainer, Tooltip, XAxis, YAxis, type BarShapeProps } from 'recharts'
import { ROTULO_ETAPA, ROTULO_RESULTADO_GPS, ROTULO_TIPO } from '../../api/rotulos'
import { ETAPAS, RESULTADOS_GPS, TIPOS, type Etapa, type Resumo, type Tipo } from '../../api/tipos'
import { Bloco } from './Bloco'
import { formatarNumero } from './formatos'
import { COR_GRAFICO_RESULTADO_GPS, COR_GRAFICO_STATUS, COR_TOKEN, TICK } from './cores'

/** Tipos que só existem em alertas do GPS: o resumo conta só denúncias de cidadão, então vêm sempre 0. */
const TIPOS_SO_GPS: readonly Tipo[] = ['comboio', 'buraco']

interface Item {
  chave: string
  rotulo: string
  total: number
  cor: string
}

/** Barra que pinta cada item com a sua cor (substitui o <Cell>, obsoleto no Recharts 3). */
function BarraColorida(props: BarShapeProps) {
  const item = props.payload as Item | undefined
  return <Rectangle {...props} fill={item?.cor ?? COR_TOKEN.marca} />
}

const estiloTooltip = {
  contentStyle: {
    fontSize: 14,
    borderRadius: 8,
    borderColor: COR_TOKEN.borda,
    background: COR_TOKEN.superficie,
    color: COR_TOKEN.texto,
  },
  cursor: { fill: COR_TOKEN.borda, fillOpacity: 0.3 },
} as const

function resumoTexto(itens: Item[]): string {
  return itens.map((i) => `${i.rotulo}: ${formatarNumero(i.total)}`).join('; ')
}

/** Barras horizontais com uma categoria por linha (tipo, resultado do GPS, status). */
function BarrasHorizontais({ itens, rotuloAria, larguraEixo = 210 }: {
  itens: Item[]
  rotuloAria: string
  larguraEixo?: number
}) {
  const altura = Math.max(160, itens.length * 40 + 30)
  return (
    <figure>
      <div role="img" aria-label={`${rotuloAria}. ${resumoTexto(itens)}`} style={{ height: altura }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={itens} layout="vertical" margin={{ top: 0, right: 40, bottom: 0, left: 0 }}>
            <CartesianGrid horizontal={false} stroke={COR_TOKEN.borda} strokeDasharray="3 3" />
            <XAxis type="number" allowDecimals={false} tick={TICK} stroke={COR_TOKEN.borda} />
            <YAxis
              type="category"
              dataKey="rotulo"
              width={larguraEixo}
              tick={TICK}
              stroke={COR_TOKEN.borda}
              interval={0}
            />
            <Tooltip {...estiloTooltip} />
            <Bar
              dataKey="total"
              name="Denúncias"
              shape={BarraColorida}
              radius={[0, 4, 4, 0]}
              label={{ position: 'right', fontSize: 14, fill: COR_TOKEN.texto }}
              isAnimationActive={false}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </figure>
  )
}

export function GraficoTipos({ resumo }: { resumo: Resumo }) {
  const itens: Item[] = TIPOS.filter((t) => !TIPOS_SO_GPS.includes(t))
    .map((t) => ({ chave: t, rotulo: ROTULO_TIPO[t], total: resumo.por_tipo[t] ?? 0, cor: COR_TOKEN.destaque }))
    .sort((a, b) => b.total - a.total)
  return (
    <Bloco titulo="Denúncias por tipo" descricao="Relatos dos cidadãos, do mais ao menos frequente.">
      <BarrasHorizontais itens={itens} rotuloAria="Gráfico de barras: denúncias por tipo" />
    </Bloco>
  )
}

export function GraficoResultadoGps({ resumo }: { resumo: Resumo }) {
  const itens: Item[] = RESULTADOS_GPS.map((r) => ({
    chave: r,
    rotulo: ROTULO_RESULTADO_GPS[r],
    total: resumo.por_resultado_gps[r] ?? 0,
    cor: COR_GRAFICO_RESULTADO_GPS[r],
  }))
  return (
    <Bloco
      titulo="Verificação pelo GPS"
      descricao="Indício da verificação mais recente de cada denúncia. Não conta as ainda sem verificação."
    >
      <BarrasHorizontais itens={itens} rotuloAria="Gráfico de barras: resultado da verificação pelo GPS" />
      <Legenda itens={itens} />
    </Bloco>
  )
}

export function GraficoStatus({ resumo }: { resumo: Resumo }) {
  const itens: Item[] = (Object.keys(ETAPAS) as Etapa[]).map((e) => ({
    chave: e,
    rotulo: ROTULO_ETAPA[e],
    total: ETAPAS[e].reduce((soma, s) => soma + (resumo.por_status[s] ?? 0), 0),
    cor: COR_GRAFICO_STATUS[ETAPAS[e][0]],
  }))
  return (
    <Bloco titulo="Denúncias por etapa" descricao="Andamento de cada denúncia: a decidir, procedente, improcedente ou arquivada.">
      <BarrasHorizontais itens={itens} rotuloAria="Gráfico de barras: denúncias por status" larguraEixo={170} />
      <Legenda itens={itens} />
    </Bloco>
  )
}

export function GraficoHoras({ resumo }: { resumo: Resumo }) {
  // por_hora já vem no horário do Rio (docs/API.md); garante as 24 horas mesmo se faltar alguma.
  const porHora = new Map(resumo.por_hora.map((h) => [h.hora, h.total]))
  const dados = Array.from({ length: 24 }, (_, hora) => ({ hora: `${hora}h`, total: porHora.get(hora) ?? 0 }))
  const pico = dados.reduce((a, b) => (b.total > a.total ? b : a), dados[0])
  const aria =
    `Gráfico de barras: denúncias por hora do dia, horário do Rio. ` +
    (pico.total > 0 ? `Pico às ${pico.hora}, com ${formatarNumero(pico.total)}. ` : '') +
    dados.filter((d) => d.total > 0).map((d) => `${d.hora}: ${d.total}`).join('; ')
  return (
    <Bloco titulo="Denúncias por hora do dia" descricao="Pela hora em que o fato ocorreu, no horário do Rio (0 a 23 h).">
      <figure>
        <div role="img" aria-label={aria} style={{ height: 260 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={dados} margin={{ top: 10, right: 8, bottom: 0, left: -16 }}>
              <CartesianGrid vertical={false} stroke={COR_TOKEN.borda} strokeDasharray="3 3" />
              <XAxis dataKey="hora" tick={TICK} stroke={COR_TOKEN.borda} interval={1} />
              <YAxis allowDecimals={false} tick={TICK} stroke={COR_TOKEN.borda} />
              <Tooltip {...estiloTooltip} />
              <Bar dataKey="total" name="Denúncias" fill={COR_TOKEN.marca} radius={[4, 4, 0, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        {pico.total > 0 && (
          <figcaption className="mt-2 text-sm text-texto-suave">
            Pico às {pico.hora} ({formatarNumero(pico.total)} denúncias).
          </figcaption>
        )}
      </figure>
    </Bloco>
  )
}

function Legenda({ itens }: { itens: Item[] }) {
  return (
    <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm text-texto-suave" aria-label="Legenda">
      {itens.map((i) => (
        <li key={i.chave} className="flex items-center gap-1.5">
          <span aria-hidden className="inline-block size-3 rounded-sm" style={{ background: i.cor }} />
          {i.rotulo}
        </li>
      ))}
    </ul>
  )
}
