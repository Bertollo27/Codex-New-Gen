// I MUSICISTI (regole dell'esecuzione, thread «Suonare dal vivo la libreria musicale», 17/12/2026): un'orchestra vera
// non attacca mai tutta nello stesso campione. Senza questi scarti due strumenti all'unisono si sommano come copie
// e il tutti diventa ruvido (il «ronzio» dei battimenti sentito da Nico il 17/12).
//  E1 ogni musicista ha il suo posto nel tempo: i gravi un filo in ritardo, come in sala; gli altri ±4 ms a caso.
//  E2 ogni attacco non legato ha un piccolo scarto casuale (6 ms di deviazione): il legato resta intatto.
//  E3 ogni musicista ha il suo posto nello spazio (panorama da -1 sinistra a +1 destra), come un'orchestra vista dal pubblico.
import type { NotaDaSuonare } from './resa.ts'

export const POSTO_MS: Record<string, number> = {
  contrabbasso: 14, 'contrabbasso-pizz': 10, tuba: 16, 'trombone-basso': 12, trombone: 8, fagotto: 6, violoncello: 6,
  'violoncello-pizz': 4, 'clarinetto-basso': 6, corno: 10, pianoforte: -3,
}
export const PANORAMA: Record<string, number> = {
  violino: -0.55, 'violino-pizz': -0.55, viola: 0.15, 'viola-pizz': 0.15, violoncello: 0.45, 'violoncello-pizz': 0.45,
  contrabbasso: 0.7, 'contrabbasso-pizz': 0.7, flauto: -0.2, 'flauto-contralto': -0.2, 'flauto-basso': -0.2, oboe: 0.1,
  clarinetto: -0.1, 'clarinetto-piccolo': -0.15, 'clarinetto-basso': -0.05, fagotto: 0.2, corno: -0.4, tromba: 0.3,
  trombone: 0.45, 'trombone-basso': 0.5, tuba: 0.55, pianoforte: -0.7, chitarra: -0.6, arpa: -0.75,
}

/** Generatore a seme: la stessa esecuzione si può rifare uguale (prove, confronti). */
export function seme(s: number) {
  let a = s >>> 0 || 1
  const u = () => { a ^= a << 13; a ^= a >>> 17; a ^= a << 5; return ((a >>> 0) % 1e9) / 1e9 }
  return { u, normale: () => Math.sqrt(-2 * Math.log(u() + 1e-12)) * Math.cos(2 * Math.PI * u()) }
}

export interface Musicista { strumento: string; posto: number; panorama: number }
export function musicista(strumento: string, r = seme(7)): Musicista {
  return { strumento, posto: (POSTO_MS[strumento] ?? (r.u() * 8 - 4)) / 1000, panorama: PANORAMA[strumento] ?? 0 }
}

/** E1+E2: le note come le suona questo musicista. */
export function esegui(m: Musicista, note: NotaDaSuonare[], r = seme(7)): NotaDaSuonare[] {
  return note.map((n) => ({ ...n, inizio: n.inizio + m.posto + (n.legatoIn ? 0 : r.normale() * 0.006) }))
}
