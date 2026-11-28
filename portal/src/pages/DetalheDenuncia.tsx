import { Link, useNavigate, useParams } from 'react-router-dom'
import { ehErroApi } from '../api/cliente'
import { useDenuncia } from '../api/hooks'
import { ROTULO_CANAL, ROTULO_TIPO, SEM_VALOR } from '../api/rotulos'
import type { DenunciaDetalhe } from '../api/tipos'
import { Carregando, Erro, Vazio } from '../components/Estados'
import { FOCO } from '../components/denuncias/formatos'
import { FormDecisao } from '../components/denuncias/FormDecisao'
import { ControleFiscalizacao, SeloFiscalizacao } from '../components/fiscalizacao/ControleFiscalizacao'
import { HistoricoDecisoes } from '../components/denuncias/HistoricoDecisoes'
import { Campo, Cartao, CartaoRecomendacao, CartaoVerificacao } from '../components/denuncias/Verificacao'
import { SeloDemonstracao, SeloGps, SeloOrigem, SeloStatus } from '../components/Selos'
import { formatarDataRio } from '../lib/datas'

// Detalhe (/portal/denuncias/:protocolo), docs/PORTAL.md P0 3: relato, verificação do GPS, recomendação,
// decisão do servidor e histórico. Alerta do GPS (origem "gps") não tem cidadão por trás.

function Relato({ d }: { d: DenunciaDetalhe }) {
  const ehGps = d.origem === 'gps'
  return (
    <Cartao titulo={ehGps ? 'Alerta' : 'Relato'} id="titulo-relato">
      <p className="whitespace-pre-line text-base text-texto">
        {d.descricao || (ehGps ? 'Sem descrição do detector.' : 'O cidadão não escreveu descrição.')}
      </p>
      <dl className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <Campo rotulo="Tipo">{ROTULO_TIPO[d.tipo]}</Campo>
        <Campo rotulo="Linha">
          <span className="font-mono">{d.servico || SEM_VALOR}</span>
        </Campo>
        <Campo rotulo="Ônibus">
          <span className="font-mono">{d.id_veiculo ?? SEM_VALOR}</span>
        </Campo>
        <Campo rotulo="Ponto">
          {d.stop_name ?? SEM_VALOR}
          {d.stop_id && <span className="ml-2 font-mono text-sm text-texto-suave">({d.stop_id})</span>}
        </Campo>
        <Campo rotulo={ehGps ? 'Detectado em' : 'Quando ocorreu'}>{formatarDataRio(d.ocorrido_em)}</Campo>
        <Campo rotulo={ehGps ? 'Entrou na fila em' : 'Recebida em'}>{formatarDataRio(d.criada_em)}</Campo>
        <Campo rotulo="Canal">{ROTULO_CANAL[d.canal]}</Campo>
        {d.latitude !== null && d.longitude !== null && (
          <Campo rotulo="Posição">
            <span className="font-mono text-sm">
              {d.latitude.toFixed(5)}, {d.longitude.toFixed(5)}
            </span>
          </Campo>
        )}
      </dl>
    </Cartao>
  )
}

function CartaoFiscalizacao({ d }: { d: DenunciaDetalhe }) {
  const f = d.fiscalizacao
  if (!f || d.status !== 'procedente') return null
  return (
    <section aria-labelledby="titulo-fisc" className="rounded-cartao border-2 border-sucesso/40 bg-superficie p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id="titulo-fisc" className="font-titulo text-lg font-semibold text-texto">
          Fiscalização em campo
        </h2>
        <SeloFiscalizacao status={f.status} />
      </div>
      <p className="mt-1 text-sm text-texto-suave">
        Atualizada em {formatarDataRio(f.atualizada_em)}
        {f.responsavel && <> por {f.responsavel}</>}.{' '}
        <Link to="/portal/fiscalizacao" className={`rounded font-medium text-marca hover:underline ${FOCO}`}>
          Ver a fila
        </Link>
      </p>
      <div className="mt-3">
        <ControleFiscalizacao
          key={f.atualizada_em}
          protocolo={d.protocolo}
          status={f.status}
          observacao={f.observacao}
        />
      </div>
    </section>
  )
}

function Conteudo({ d }: { d: DenunciaDetalhe }) {
  const ehGps = d.origem === 'gps'
  const ultima = d.verificacoes.at(-1)
  return (
    <>
      <div className="flex flex-wrap items-center gap-2">
        <h1 className="font-mono text-2xl font-semibold text-texto">{d.protocolo}</h1>
        <SeloStatus status={d.status} />
        <SeloGps resultado={d.resultado_gps} />
        <SeloOrigem origem={d.origem} />
        <SeloDemonstracao demonstracao={d.demonstracao} />
      </div>
      <p className="mt-1 text-base text-texto-suave">
        {ehGps
          ? 'Alerta detectado pelo GPS: gerado pelo detector sobre os dados de GPS da SMTR, sem cidadão por trás.'
          : `Denúncia anônima do cidadão, recebida pelo canal ${ROTULO_CANAL[d.canal]}. Nenhum dado de quem denunciou é guardado.`}
      </p>
      {d.demonstracao && (
        <p className="mt-2 rounded-md bg-demonstracao-fundo px-3 py-2 text-sm text-demonstracao">
          Dado de demonstração gerado pelo seed. Não é uma denúncia real.
        </p>
      )}

      <div className="mt-5 grid gap-5 lg:grid-cols-3">
        <div className="space-y-5 lg:col-span-2">
          <Relato d={d} />
          <CartaoVerificacao verificacoes={d.verificacoes} />
          <CartaoRecomendacao verificacao={ultima} />
        </div>
        <div className="space-y-5">
          <CartaoFiscalizacao d={d} />
          <FormDecisao
            key={d.protocolo}
            protocolo={d.protocolo}
            recomendacao={ultima?.recomendacao ?? null}
            jaDecidida={d.decisoes.length > 0}
          />
          <HistoricoDecisoes decisoes={d.decisoes} />
        </div>
      </div>
    </>
  )
}

export default function DetalheDenuncia() {
  const { protocolo } = useParams<{ protocolo: string }>()
  const consulta = useDenuncia(protocolo)
  const navegar = useNavigate()

  return (
    <section>
      <Link
        to="/portal/denuncias"
        onClick={(e) => {
          // veio da lista: volta para ela com os mesmos filtros e a mesma página
          const idx = (window.history.state as { idx?: number } | null)?.idx ?? 0
          if (idx > 0) {
            e.preventDefault()
            navegar(-1)
          }
        }}
        className={`rounded text-sm font-medium text-marca hover:underline ${FOCO}`}>
        ← Voltar para a lista
      </Link>

      <div className="mt-4">
        {consulta.isPending ? (
          <Carregando mensagem="Carregando denúncia…" />
        ) : consulta.isError ? (
          ehErroApi(consulta.error) && consulta.error.naoEncontrado ? (
            <Vazio mensagem={`Não existe denúncia com o protocolo ${protocolo}.`}>
              <Link to="/portal/denuncias" className={`rounded text-sm font-medium text-marca hover:underline ${FOCO}`}>
                Ver a lista de denúncias
              </Link>
            </Vazio>
          ) : (
            <Erro erro={consulta.error} aoTentarDeNovo={() => consulta.refetch()} />
          )
        ) : (
          <Conteudo d={consulta.data} />
        )}
      </div>
    </section>
  )
}
