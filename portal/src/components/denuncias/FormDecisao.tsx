// Decisão do servidor no detalhe: procedente (só confirmar ou enviar para fiscalização), improcedente ou arquivar.
// As duas procedentes contam contra a linha e o carro no ranking; só "enviar" abre a ação em campo (/portal/fiscalizacao).
// O "aceitou / rejeitou / ajustou" exigido na auditoria é calculado aqui, comparando com a recomendação do agente.
// POST /api/denuncias/{protocolo}/decisao exige login: o operador gravado é o servidor logado (Supabase Auth).
import { useState, type FormEvent } from 'react'
import { ehErro401 } from '../../api/cliente'
import { useDecidir } from '../../api/hooks'
import { ROTULO_RECOMENDACAO } from '../../api/rotulos'
import type { DecisaoHumana, Recomendacao, ResultadoFinal } from '../../api/tipos'
import { useSessao } from '../../lib/sessao'
import { nomeDoServidor } from '../../lib/supabase'
import { FOCO } from './formatos'

const MAX_OBSERVACAO = 1000

/** Escolha na tela: as duas primeiras gravam `procedente`, e só a segunda abre a fiscalização em campo. */
type Escolha = 'confirmar' | 'fiscalizar' | 'improcedente' | 'arquivada'

const RESULTADO: Record<Escolha, ResultadoFinal> = {
  confirmar: 'procedente',
  fiscalizar: 'procedente',
  improcedente: 'improcedente',
  arquivada: 'arquivada',
}

const OPCOES: { valor: Escolha; titulo: string; explicacao: string; cor: string }[] = [
  {
    valor: 'confirmar',
    titulo: 'Procedente · só confirmar',
    explicacao: 'Pontua contra a linha e a empresa no ranking, sem equipe em campo (ex.: excesso de velocidade).',
    cor: 'border-sucesso bg-sucesso-fundo text-sucesso',
  },
  {
    valor: 'fiscalizar',
    titulo: 'Procedente · enviar para fiscalização',
    explicacao: 'Pontua no ranking e vira ação de fiscalização em campo junto à empresa.',
    cor: 'border-sucesso bg-sucesso-fundo text-sucesso',
  },
  {
    valor: 'improcedente',
    titulo: 'Improcedente',
    explicacao: 'O relato não se sustenta.',
    cor: 'border-perigo bg-perigo-fundo text-perigo',
  },
  {
    valor: 'arquivada',
    titulo: 'Inconclusiva · arquivar',
    explicacao: 'Não dá para confirmar nem descartar (ou duplicada, incompleta). Não pontua e não gera ação.',
    cor: 'border-neutro bg-neutro-fundo text-neutro',
  },
]

/** Opção marcada como "recomendado": procedente → só confirmar; fiscalizar (o GPS não mede o relato) → enviar;
 *  inconclusiva → arquivar como inconclusiva. */
function escolhaRecomendada(rec: Recomendacao | null): Escolha | null {
  if (rec === 'fiscalizar') return 'fiscalizar'
  if (rec === 'procedente') return 'confirmar'
  if (rec === 'inconclusiva') return 'arquivada'
  return rec === 'improcedente' ? rec : null
}

/** Compara o resultado com a recomendação do agente (trilha de auditoria e concordância IA × servidor).
 *  aceitou = mesmo resultado; rejeitou = lado oposto (procedente ↔ improcedente); ajustou = o resto, inclusive
 *  quando a IA ficou inconclusiva e o servidor decidiu (a ação sai, e a métrica mostra que a IA não resolveu). */
function decisaoHumana(escolha: ResultadoFinal, recIa: Recomendacao | null): DecisaoHumana {
  const recEscolha = escolhaRecomendada(recIa)
  const rec = recEscolha ? RESULTADO[recEscolha] : null
  if (!rec) return 'ajustou'
  if (escolha === rec) return 'aceitou'
  const opostos = (escolha === 'procedente' && rec === 'improcedente') || (escolha === 'improcedente' && rec === 'procedente')
  return opostos ? 'rejeitou' : 'ajustou'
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
  const [escolha, setEscolha] = useState<Escolha | null>(null)
  const [observacao, setObservacao] = useState('')
  const operador = nomeDoServidor(useSessao().sessao)
  const [erroLocal, setErroLocal] = useState<string | null>(null)
  const [sucesso, setSucesso] = useState<Escolha | null>(null)

  function aoEnviar(e: FormEvent) {
    e.preventDefault()
    const nome = operador.trim()
    if (!escolha) return setErroLocal('Escolha procedente, improcedente ou arquivar.')
    if (!nome) return setErroLocal('Sessão sem identificação. Saia e entre de novo.')
    setErroLocal(null)
    setSucesso(null)
    const resultado = RESULTADO[escolha]
    const corpo = {
      decisao_humana: decisaoHumana(resultado, recomendacao),
      resultado_final: resultado,
      operador: nome,
      observacao: observacao.trim(),
      enviar_fiscalizacao: escolha === 'fiscalizar',
    }
    mutacao.mutate(corpo, {
      onSuccess: () => {
        setSucesso(escolha)
        setEscolha(null)
        setObservacao('')
        setAberto(false)
      },
    })
  }

  const erroApi = mutacao.isError && !ehErro401(mutacao.error) ? mutacao.error.message : null

  return (
    <section aria-labelledby="titulo-decisao" className="rounded-cartao border-2 border-marca/40 bg-superficie p-5">
      <h2 id="titulo-decisao" className="font-titulo text-lg font-semibold text-texto">
        Decisão do servidor
      </h2>

      {sucesso && (
        <p role="status" className="mt-3 rounded-md bg-sucesso-fundo px-3 py-2 text-sm font-medium text-sucesso">
          {sucesso === 'fiscalizar'
            ? 'Decisão registrada. A denúncia entrou na fila de fiscalização em campo.'
            : sucesso === 'confirmar'
              ? 'Decisão registrada como procedente. Ela pontua contra a linha no ranking, sem ação em campo.'
              : 'Decisão registrada. Ela já está no histórico.'}
        </p>
      )}

      {!aberto ? (
        <div className="mt-3">
          <p className="text-sm text-texto-suave">
            Esta denúncia já tem decisão. Uma nova decisão entra no histórico sem apagar as anteriores.
          </p>
          <button
            type="button"
            onClick={() => {
              setAberto(true)
              setSucesso(null)
            }}
            className={`mt-3 rounded-md border border-marca px-3 py-2 text-sm font-medium text-marca hover:bg-marca-clara ${FOCO}`}
          >
            Mudar a decisão
          </button>
        </div>
      ) : (
        <form onSubmit={aoEnviar} className="mt-3 space-y-4" noValidate>
          <p className="text-sm text-texto-suave">
            Recomendação do agente:{' '}
            <strong className="text-texto">
              {recomendacao ? ROTULO_RECOMENDACAO[recomendacao] : 'sem triagem'}
            </strong>
            . Quem decide é você.
          </p>

          <fieldset>
            <legend className="sr-only">Resultado</legend>
            <div className="grid gap-2">
              {OPCOES.map((o) => {
                const ativo = escolha === o.valor
                const recomendada = escolhaRecomendada(recomendacao) === o.valor
                return (
                  <button
                    key={o.valor}
                    type="button"
                    aria-pressed={ativo}
                    onClick={() => setEscolha(o.valor)}
                    className={`rounded-md border-2 px-3 py-2 text-left ${FOCO} ${
                      ativo ? o.cor : 'border-borda bg-superficie text-texto hover:bg-neutro-fundo'
                    }`}
                  >
                    <span className="flex items-center gap-2 text-base font-semibold">
                      {o.titulo}
                      {recomendada && (
                        <span className="rounded-selo bg-marca-clara px-2 py-0.5 text-xs font-medium text-marca-escura">
                          recomendado
                        </span>
                      )}
                    </span>
                    <span className="block text-sm opacity-90">{o.explicacao}</span>
                  </button>
                )
              })}
            </div>
          </fieldset>

          <label className="block text-sm font-medium text-texto">
            {escolha === 'fiscalizar' ? 'Orientação para a equipe de campo (opcional)' : 'Observação (opcional)'}
            <textarea
              rows={3}
              maxLength={MAX_OBSERVACAO}
              value={observacao}
              onChange={(e) => setObservacao(e.target.value)}
              className={`mt-1 block w-full rounded-md border border-borda bg-superficie px-3 py-2 text-base text-texto ${FOCO}`}
            />
          </label>

          <p className="text-sm text-texto-suave">
            Registrada em nome de <strong className="text-texto">{operador || '—'}</strong>.
          </p>

          {(erroLocal || erroApi) && (
            <p role="alert" className="rounded-md bg-perigo-fundo px-3 py-2 text-sm text-perigo">
              {erroLocal ?? `Não foi possível registrar a decisão: ${erroApi}`}
            </p>
          )}

          <div className="flex flex-wrap gap-2">
            <button
              type="submit"
              disabled={mutacao.isPending || !escolha}
              className={`rounded-md bg-marca px-4 py-2 text-sm font-semibold text-texto-invertido hover:bg-marca-escura disabled:cursor-not-allowed disabled:opacity-60 ${FOCO}`}
            >
              {mutacao.isPending
                ? 'Registrando…'
                : escolha === 'fiscalizar'
                  ? 'Confirmar e enviar para fiscalização'
                  : 'Confirmar decisão'}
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
    </section>
  )
}
