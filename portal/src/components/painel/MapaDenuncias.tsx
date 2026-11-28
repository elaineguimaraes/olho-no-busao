// Mapa das denúncias (P1): react-leaflet com tiles do OpenStreetMap.
// Carregado sob demanda (React.lazy no Painel) para o Leaflet não pesar no resto do portal.
import 'leaflet/dist/leaflet.css'
import { useEffect, useRef } from 'react'
import { CircleMarker, MapContainer, Popup, TileLayer, useMap } from 'react-leaflet'
import { Link } from 'react-router-dom'
import { useMapa } from '../../api/hooks'
import { ROTULO_ETAPA, ROTULO_STATUS, ROTULO_TIPO } from '../../api/rotulos'
import { ETAPAS, type Etapa, type PontoMapa } from '../../api/tipos'
import { Carregando, Erro, Vazio } from '../Estados'
import { Bloco } from './Bloco'
import { formatarNumero } from './formatos'
import { COR_GRAFICO_STATUS } from './cores'

/** Centro do município do Rio, só para o enquadramento inicial antes dos pontos chegarem. */
const CENTRO_RIO: [number, number] = [-22.91, -43.35]

/** Enquadra os pontos uma única vez (não pula a cada atualização automática). */
function Enquadrar({ pontos }: { pontos: PontoMapa[] }) {
  const map = useMap()
  const feito = useRef(false)
  useEffect(() => {
    if (feito.current || pontos.length === 0) return
    feito.current = true
    map.fitBounds(
      pontos.map((p) => [p.latitude, p.longitude] as [number, number]),
      { padding: [24, 24], maxZoom: 14 },
    )
  }, [map, pontos])
  return null
}

export default function MapaDenuncias() {
  // Igual ao resumo: a fila inteira (denúncias de cidadãos e alertas do GPS).
  const q = useMapa({})
  const pontos = q.data ?? []
  return (
    <Bloco
      titulo="Mapa das denúncias"
      descricao={
        q.data
          ? `${formatarNumero(pontos.length)} denúncias com localização (cor = status). Clique num ponto para abrir.`
          : 'Denúncias com localização, coloridas por status.'
      }
    >
      {q.isPending ? (
        <Carregando />
      ) : q.isError ? (
        <Erro erro={q.error} aoTentarDeNovo={() => q.refetch()} />
      ) : pontos.length === 0 ? (
        <Vazio mensagem="Nenhuma denúncia com localização no período. A localização vem do ponto ou do envio pelo WhatsApp." />
      ) : (
        <>
          <div className="h-[420px] overflow-hidden rounded-cartao border border-borda">
            <MapContainer
              center={CENTRO_RIO}
              zoom={11}
              scrollWheelZoom={false}
              className="h-full w-full"
              aria-label="Mapa das denúncias no Rio de Janeiro"
            >
              <TileLayer
                url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                maxZoom={19}
              />
              <Enquadrar pontos={pontos} />
              {pontos.map((p) => (
                <CircleMarker
                  key={p.protocolo}
                  center={[p.latitude, p.longitude]}
                  radius={7}
                  pathOptions={{
                    color: COR_GRAFICO_STATUS[p.status],
                    fillColor: COR_GRAFICO_STATUS[p.status],
                    fillOpacity: 0.7,
                    weight: 2,
                  }}
                >
                  <Popup>
                    <div className="space-y-1 text-sm">
                      <Link to={`/portal/denuncias/${encodeURIComponent(p.protocolo)}`} className="font-mono font-semibold text-marca">
                        {p.protocolo}
                      </Link>
                      <div>{ROTULO_TIPO[p.tipo]}</div>
                      <div>{ROTULO_STATUS[p.status]}</div>
                    </div>
                  </Popup>
                </CircleMarker>
              ))}
            </MapContainer>
          </div>
          <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm text-texto-suave" aria-label="Legenda do mapa">
            {(Object.keys(ETAPAS) as Etapa[]).map((e) => (
              <li key={e} className="flex items-center gap-1.5">
                <span
                  aria-hidden
                  className="inline-block size-3 rounded-full"
                  style={{ background: COR_GRAFICO_STATUS[ETAPAS[e][0]] }}
                />
                {ROTULO_ETAPA[e]}
              </li>
            ))}
          </ul>
        </>
      )}
    </Bloco>
  )
}
