import { Link, useParams } from 'react-router-dom'
import { ehErroApi } from '../api/cliente'
import { useDenuncia } from '../api/hooks'
import { Carregando, Erro, Vazio } from '../components/Estados'
import { SeloDemonstracao, SeloGps, SeloOrigem, SeloStatus } from '../components/Selos'

// STUB: prova a fiação (rota → hook → estados). A tela completa é da pessoa do portal.
//
// TODO(portal): Detalhe (/denuncias/:protocolo) segundo docs/PORTAL.md, P0:
// - Relato: tipo (ROTULO_TIPO), descrição, linha, ônibus, ponto, quando ocorreu e quando foi
//   recebida (formatarDataRio), canal (ROTULO_CANAL). Campos null → SEM_VALOR.
// - Verificação pelo GPS (última de `verificacoes`): SeloGps, evidência, confianca_detector, modelo_detector.
//   Texto de indício ("GPS confirma o relato"), nunca "infração comprovada".
// - Recomendação do agente: recomendacao, confianca_triagem, justificativa, modelo_triagem (podem ser null).
// - Histórico de decisões (trilha de auditoria, `decisoes` em ordem cronológica; a vigente é a última).
// - Ação do servidor com useDecidir(protocolo):
//   * Aceitar → { decisao_humana: 'aceitou', resultado_final: <recomendação> } (só se a recomendação
//     for procedente/improcedente; "inconclusiva" não é resultado_final válido).
//   * Rejeitar → 'rejeitou' com o resultado contrário. Ajustar → 'ajustou' + procedente/improcedente/arquivada + observação.
//   * Campo "Seu nome (servidor)" lembrado no localStorage (lerOperador/gravarOperador em lib/armazenamento.ts).
//   * Sem token (lerToken() vazio) ou erro 401 (ehErro401(mutation.error)) → abrir <ModalToken /> e reenviar.
//   * Depois de decidir, os hooks já atualizam detalhe, lista e painel (invalidação em useDecidir).
// - Alerta do GPS (origem === 'gps', protocolo "ev-NNNN"): mostrar <SeloOrigem />; não há cidadão por trás,
//   então o texto de anonimato ("denúncia anônima") não aparece e o relato é a descrição do detector.
// TODO(portal): P1: mapa com a posição (latitude/longitude) usando react-leaflet.

export default function DetalheDenuncia() {
  const { protocolo } = useParams<{ protocolo: string }>()
  const consulta = useDenuncia(protocolo)

  return (
    <section>
      <Link to="/denuncias" className="text-sm text-blue-700 hover:underline">
        ← Voltar para a lista
      </Link>

      <div className="mt-4">
        {consulta.isPending ? (
          <Carregando />
        ) : consulta.isError ? (
          ehErroApi(consulta.error) && consulta.error.naoEncontrado ? (
            <Vazio mensagem={`Não existe denúncia com o protocolo ${protocolo}.`} />
          ) : (
            <Erro erro={consulta.error} aoTentarDeNovo={() => consulta.refetch()} />
          )
        ) : (
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="font-mono text-2xl font-semibold">{consulta.data.protocolo}</h1>
            <SeloStatus status={consulta.data.status} />
            <SeloGps resultado={consulta.data.resultado_gps} />
            <SeloOrigem origem={consulta.data.origem} />
            <SeloDemonstracao demonstracao={consulta.data.demonstracao} />
          </div>
        )}
      </div>
    </section>
  )
}
