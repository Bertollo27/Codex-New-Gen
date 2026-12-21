// I PUNTI DELLA MANO nello scheletro (nomi, ossa, quale punto è della mano). Senza three.js: li usano pagina e programma.

export const DITA = ['pollice', 'indice', 'medio', 'anulare', 'mignolo'] as const
export const PARTI_DITO = ['nocca', 'giunto2', 'giunto3', 'apice'] as const
/** Le ossa della mano, per lato (dal polso al palmo, dal palmo a ogni nocca, lungo ogni dito). */
export function ossaMano (l: string): [string, string][] {
  const o: [string, string][] = [['polso' + l, 'palmo' + l]]
  for (const d of DITA) { const k = PARTI_DITO.map((p) => `${p}_${d}${l}`); o.push(['palmo' + l, k[0]], [k[0], k[1]], [k[1], k[2]], [k[2], k[3]]) }
  return o
}
/** È un punto della mano? (palmo, nocche, giunti e punte delle dita) */
export const eMano = (k: string) => /^(palmo|nocca_|giunto[23]_|apice_)/.test(k)

const NOMI_DITO: Record<string, string> = { nocca: 'nocca', giunto2: '2° giunto', giunto3: '3° giunto', apice: 'punta' }
/** I nomi da leggere dei punti della mano (es. «nocca indice sx»). */
export const NOMI_MANO: Record<string, string> = {}
for (const [l, n] of [['_S', 'sx'], ['_D', 'dx']]) {
  NOMI_MANO['palmo' + l] = 'palmo ' + n
  for (const d of DITA) for (const p of PARTI_DITO) NOMI_MANO[`${p}_${d}${l}`] = `${NOMI_DITO[p]} ${d} ${n}`
}
