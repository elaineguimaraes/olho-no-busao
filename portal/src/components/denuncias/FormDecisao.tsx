// Ação do servidor no detalhe (docs/PORTAL.md, P0 3): aceitar, rejeitar ou ajustar a recomendação.
// POST /api/denuncias/{protocolo}/decisao exige token: sem token ou 401 → ModalToken e reenvio.
import { useState, type FormEvent } from 'react'
import { ehErro401 } from '../../api/cliente'
import { useDecidir } from '../../api/hooks'
import { ROTULO_DECISAO_HUMANA, ROTULO_STATUS } from '../../api/rotulos'
import {
  RESULTADOS_FINAIS,
  type DecisaoHumana,
  type NovaDecisao,
  type Recomendacao,
  type ResultadoFinal,
} from '../../api/tipos'
import { gravarOperador, lerOperador, lerToken } from '../../lib/armazenamento'
import { ModalToken } from '../ModalToken'
import { FOCO } from './formatos'

const MAX_OPERADOR = 80
const MAX_OBSERVACAO = 1000
const CLASSE_CAMPO = `mt-1 block w-full rounded-md border border-borda bg-superficie px-3 py-2 text-base text-texto ${FOCO}`

const OPOSTO: Record<'procedente' | 'improcedente', ResultadoFinal> = {
  procedente: 'improcedente',
  improcedente: 'procedente',
}

interface Props {
  protocolo: string
  /** Recomendação da verificação mais recente (null sem triagem). */
  recomendacao: Recomendacao | null
  /** Já existe decisão: o formulário começa recolhido para evitar decisão em dobro por engano. */
  jaDecidida: boolean
}

export function FormDecisao({ protocolo, recomendacao, jaDecidida }: Props) {
  const mutacao = useDecidir(protocolo)
  const [aberto, setAberto] = useState(!jaDecidida)
  const [modo, setModo] = useState<DecisaoHumana | null>(null)
  const [ajuste, setAjuste] = useState<ResultadoFinal | null>(null)
  const [observacao, setObservacao] = useState('')
  const [operador, setOperador] = useState(() => lerOperador() ?? '')
  const [erroLocal, setErroLocal] = useState<string | null>(null)
  const [sucesso, setSucesso] = useState<ResultadoFinal | null>(null)
  const [modal, setModal] = useState<{ aberto: boolean; invalido: boolean }>({ aberto: false, invalido: false })
  const [pendente, setPendente] = useState<NovaDecisao | null>(null)

  const recConclusiva = recomendacao === 'procedente' || recomendacao === 'improcedente' ? recomendacao : null
  const resultado: ResultadoFinal | null =
    modo === 'aceitou' ? recConclusiva : modo === 'rejeitou' ? (recConclusiva && OPOSTO[recConclusiva]) : ajuste
  const observacaoObrigatoria = modo === 'ajustou'

  function enviar(corpo: NovaDecisao) {
    setErroLocal(null)
    setSucesso(null)
    const tinhaToken = !!lerToken()
    mutacao.mutate(corpo, {
      onSuccess: () => {
        setPendente(null)
        setSucesso(corpo.resultado_final)
        setModo(null)
        setAjuste(null)
        setObservacao('')
        setAberto(false)
      },
      onError: (erro) => {
        if (ehErro401(erro)) {
          setPendente(corpo)
          setModal({ aberto: true, invalido: tinhaToken })
        }
      },
    })
  }

  function aoEnviar(e: FormEvent) {
    e.preventDefault()
    const nome = operador.trim()
    const obs = observacao.trim()
    if (!modo || !resultado) return setErroLocal('Escolha aceitar, rejeitar ou ajustar e o resultado final.')
    if (!nome) return setErroLocal('Informe o seu nome (servidor).')
    if (observacaoObrigatoria && !obs) return setErroLocal('Ao ajustar, escreva uma observação explicando a decisão.')
    gravarOperador(nome)
    enviar({ decisao_humana: modo, resultado_final: resultado, operador: nome, observacao: obs })
  }

  const erroApi = mutacao.isError && !ehErro401(mutacao.error) ? mutacao.error.message : null
  const classeModo = (ativo: boolean) =>
    `rounded-md border px-3 py-2 text-sm font-medium disabled:cursor-not-allowed disabled:opacity-50 ${FOCO} ${
      ativo ? 'border-marca bg-marca text-texto-invertido' : 'border-borda bg-superficie text-texto hover:bg-neutro-fundo'
    }`

  return (
    <section aria-labelledby="titulo-decisao" className="rounded-cartao border-2 border-marca/40 bg-superficie p-5">
      <h2 id="titulo-decisao" className="font-titulo text-lg font-semibold text-texto">
        Decisão do servidor
      </h2>

      {sucesso && (
        <p role="status" className="mt-3 rounded-md bg-sucesso-fundo px-3 py-2 text-sm font-medium text-sucesso">
          Decisão registrada: {ROTULO_STATUS[sucesso]}. Ela já está no histórico.
        </p>
      )}

      {!aberto ? (
        <div className="mt-3">
          <p className="text-sm text-texto-suave">
            {jaDecidida
              ? 'Esta denúncia já tem decisão. Uma nova decisão entra no histórico sem apagar as anteriores.'
              : 'Registre a decisão sobre esta denúncia.'}
          </p>
          <button
            type="button"
            onClick={() => {
              setAberto(true)
              setSucesso(null)
            }}
            className={`mt-3 rounded-md border border-marca px-3 py-2 text-sm font-medium text-marca hover:bg-marca-clara ${FOCO}`}
          >
            Registrar nova decisão
          </button>
        </div>
      ) : (
        <form onSubmit={aoEnviar} className="mt-3 space-y-4" noValidate>
          <fieldset>
            <legend className="text-sm font-medium text-texto">O que fazer com a recomendação</legend>
            <div className="mt-2 flex flex-wrap gap-2">
              <button
                type="button"
                aria-pressed={modo === 'aceitou'}
                aria-describedby={!recConclusiva ? 'aviso-inconclusiva' : undefined}
                disabled={!recConclusiva}
                onClick={() => setModo('aceitou')}
                className={classeModo(modo === 'aceitou')}
              >
                Aceitar recomendação
              </button>
              <button
                type="button"
                aria-pressed={modo === 'rejeitou'}
                aria-describedby={!recConclusiva ? 'aviso-inconclusiva' : undefined}
                disabled={!recConclusiva}
                onClick={() => setModo('rejeitou')}
                className={classeModo(modo === 'rejeitou')}
              >
                Rejeitar
              </button>
              <button
                type="button"
                aria-pressed={modo === 'ajustou'}
                onClick={() => setModo('ajustou')}
                className={classeModo(modo === 'ajustou')}
              >
                Ajustar
              </button>
            </div>
            {!recConclusiva && (
              <p id="aviso-inconclusiva" className="mt-2 text-sm text-alerta">
                O agente não conseguiu concluir; decida pelo Ajustar.
              </p>
            )}
          </fieldset>

          {modo === 'ajustou' && (
            <fieldset>
              <legend className="text-sm font-medium text-texto">Resultado final</legend>
              <div className="mt-2 flex flex-wrap gap-3">
                {RESULTADOS_FINAIS.map((r) => (
                  <label key={r} className="inline-flex cursor-pointer items-center gap-2 text-base text-texto">
                    <input
                      type="radio"
                      name="resultado_final"
                      value={r}
                      checked={ajuste === r}
                      onChange={() => setAjuste(r)}
                      className="size-4 accent-marca"
                    />
                    {ROTULO_STATUS[r]}
                  </label>
                ))}
              </div>
            </fieldset>
          )}

          <label className="block text-sm font-medium text-texto">
            Observação {observacaoObrigatoria ? '(obrigatória ao ajustar)' : '(opcional)'}
            <textarea
              rows={3}
              maxLength={MAX_OBSERVACAO}
              value={observacao}
              onChange={(e) => setObservacao(e.target.value)}
              className={CLASSE_CAMPO}
            />
          </label>

          <label className="block text-sm font-medium text-texto">
            Seu nome (servidor)
            <input
              type="text"
              required
              maxLength={MAX_OPERADOR}
              placeholder="Ex.: Ana (SMTR)"
              value={operador}
              onChange={(e) => setOperador(e.target.value)}
              className={CLASSE_CAMPO}
            />
          </label>

          {modo && resultado && (
            <p className="rounded-md bg-fundo px-3 py-2 text-sm text-texto">
              Será registrado: <strong>{ROTULO_DECISAO_HUMANA[modo]}</strong>, resultado final{' '}
              <strong>{ROTULO_STATUS[resultado]}</strong>.
            </p>
          )}

          {(erroLocal || erroApi) && (
            <p role="alert" className="rounded-md bg-perigo-fundo px-3 py-2 text-sm text-perigo">
              {erroLocal ?? `Não foi possível registrar a decisão: ${erroApi}`}
            </p>
          )}

          <div className="flex flex-wrap gap-2">
            <button
              type="submit"
              disabled={mutacao.isPending}
              className={`rounded-md bg-marca px-4 py-2 text-sm font-semibold text-texto-invertido hover:bg-marca-escura disabled:cursor-wait disabled:opacity-60 ${FOCO}`}
            >
              {mutacao.isPending ? 'Registrando…' : 'Registrar decisão'}
            </button>
            {jaDecidida && (
              <button
                type="button"
                onClick={() => {
                  setAberto(false)
                  setErroLocal(null)
                }}
                className={`rounded-md px-3 py-2 text-sm font-medium text-texto-suave hover:bg-neutro-fundo ${FOCO}`}
              >
                Cancelar
              </button>
            )}
          </div>
        </form>
      )}

      <ModalToken
        aberto={modal.aberto}
        tokenInvalido={modal.invalido}
        aoFechar={() => setModal({ aberto: false, invalido: false })}
        aoSalvar={(nome) => {
          setOperador(nome)
          if (pendente) enviar({ ...pendente, operador: nome })
        }}
      />
    </section>
  )
}
