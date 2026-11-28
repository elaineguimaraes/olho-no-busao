// Formatos usados pela lista e pelo detalhe de denúncias.
import type { FiltrosDenuncias } from '../../api/tipos'

const fmtPercentual = new Intl.NumberFormat('pt-BR', { style: 'percent', maximumFractionDigits: 0 })

/** 0.82 → "82%". null → undefined (a tela mostra SEM_VALOR). */
export function formatarConfianca(valor: number | null | undefined): string | undefined {
  if (valor === null || valor === undefined || Number.isNaN(valor)) return undefined
  return fmtPercentual.format(valor)
}

/** Há algum filtro de conteúdo ativo (ignora página, ordem e tamanho da página)? */
export function temFiltroAtivo(f: FiltrosDenuncias): boolean {
  return Boolean(
    f.servico ||
      f.id_veiculo ||
      f.q ||
      f.desde ||
      f.ate ||
      f.origem ||
      f.demonstracao !== undefined ||
      f.tipo?.length ||
      f.status?.length ||
      f.resultado_gps?.length,
  )
}

/** Classes de foco visível (teclado), iguais em todos os controles da lista e do detalhe. */
export const FOCO = 'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-marca'
