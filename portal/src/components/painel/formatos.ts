/** Número no formato brasileiro (1.234). */
export function formatarNumero(n: number): string {
  return n.toLocaleString('pt-BR')
}
