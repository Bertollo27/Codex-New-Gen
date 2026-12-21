// LA PELLE NEL FASCICOLO (funzioni pure, uguali nella pagina e nel programma): quale pelle, cursori, ricette, grossezza per
// pezzo e lo spostamento lungo la normale che la tiene nel disegno (due byte per vertice, decimi di millimetro).
import { byteInTesto, testoInByte } from '../colore/bitset.ts'
import type { Xyz } from '../bambola/rif.ts'
import type { Grossezza } from '../bambola/spezzato.ts'
import type { Contieni, StatoPelle } from './pelle.ts'

/** La pelle che il Banco porta con sé (corpi/pelle-mh-donna.json). */
export const PELLE_DONNA = 'pelle-mh-donna-v1'
export interface PelleSalvata {
  formato: 'pelle-banco/1'; pelle: string; vertici: number
  cur: Record<string, number>; ric: Record<string, number>; adatta: Record<string, Grossezza>
  contieni: Contieni | null; corr: string | null
  /** com'è andata: punti fuori dal disegno prima e dopo, su quanti */
  esito: { fuoriPrima: number; fuoriDopo: number; punti: number } | null
}

const DECIMI = 10000
export function pelleInTesto (pelle: string, vertici: number, st: StatoPelle, contieni: Contieni | null, esito: PelleSalvata['esito']): PelleSalvata {
  let corr: string | null = null
  if (st.corr) { const d = new Int16Array(st.corr.length); for (let i = 0; i < d.length; i++) d[i] = Math.max(-32767, Math.min(32767, Math.round(st.corr[i] * DECIMI))); corr = byteInTesto(new Uint8Array(d.buffer)) }
  const ad = Object.fromEntries(Object.entries(st.adatta).map(([g, x]) => [g, { f: +x.f.toFixed(3), sposta: x.sposta ? x.sposta.map((v) => +v.toFixed(4)) as Xyz : null }]))
  return { formato: 'pelle-banco/1', pelle, vertici, cur: { ...st.cur }, ric: { ...st.ric }, adatta: ad, contieni, corr, esito }
}
export function pelleDaTesto (x: PelleSalvata): StatoPelle {
  let corr: Float32Array | null = null
  if (x.corr) { const b = testoInByte(x.corr, x.vertici * 2), d = new Int16Array(b.buffer, 0, x.vertici); corr = new Float32Array(x.vertici); for (let i = 0; i < x.vertici; i++) corr[i] = d[i] / DECIMI }
  return { cur: { ...x.cur }, ric: { ...x.ric }, adatta: { ...x.adatta }, corr }
}
