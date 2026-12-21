// 🧠 COMPLETA COL RICONOSCITORE (funzioni pure; cantiere: Nico 20/12 20:51 «qui sta la chiave», 21/12 00:10). Il pattern
// è preciso ma stretto, il riconoscitore capisce l'oggetto intero: dalla scelta azzurra (il campione) il riconoscitore
// dice per ogni triangolo in quante foto cade nella cosa intera (copertura); qui si prendono le ISOLE delle famiglie di
// pattern (triangoli della stessa famiglia che si toccano) coperte in media almeno al 60%. I bordi restano quelli del pattern.
import { FATTA, famiglieFacce } from './pattern.ts'
import type { Superficie } from './superficie.ts'

export const SOGLIA_COMPLETA = 0.6
/** copertura/1: 0-100 = % delle foto in cui il triangolo visto cade nella cosa, 255 = mai visto */
export const MAI_VISTO = 255

/** Le isole: per ogni triangolo la radice della sua isola (stessa famiglia, un punto saldato in comune). FATTA = -1. */
export function isoleFamiglie (s: Superficie, famT: Uint8Array): Int32Array {
  const par = new Int32Array(s.nt), trova = (x: number) => { while (par[x] !== x) { par[x] = par[par[x]]; x = par[x] } return x }
  for (let t = 0; t < s.nt; t++) par[t] = famT[t] === FATTA ? -1 : t
  // i triangoli per famiglia (un giro di conteggio), poi per ogni famiglia l'ultimo triangolo visto su ogni punto
  const quanti = new Int32Array(257); for (let t = 0; t < s.nt; t++) quanti[famT[t] + 1]++
  for (let c = 1; c < 257; c++) quanti[c] += quanti[c - 1]
  const ordine = new Int32Array(s.nt), pos = quanti.slice(0, 256); for (let t = 0; t < s.nt; t++) ordine[pos[famT[t]]++] = t
  const ultimo = new Int32Array(s.nv), timbro = new Int16Array(s.nv).fill(-1)
  for (let c = 0; c < 255; c++) for (let i = quanti[c]; i < quanti[c + 1]; i++) {
    const t = ordine[i]
    for (let k = 0; k < 3; k++) {
      const v = s.sald[t * 3 + k]
      if (timbro[v] === c) { const a = trova(ultimo[v]), b = trova(t); if (a !== b) par[a] = b } else timbro[v] = c
      ultimo[v] = t
    }
  }
  const radice = new Int32Array(s.nt); for (let t = 0; t < s.nt; t++) radice[t] = par[t] < 0 ? -1 : trova(t)
  return radice
}

/**
 * Le isole da aggiungere alla scelta: coperte in media ≥ soglia (sui triangoli visti), e non già per metà nella scelta.
 * famPunti = famiglia di ogni punto (come il pannello dei pattern), scelta = un byte per triangolo, cop = copertura/1.
 */
export function isoleCoperte (s: Superficie, famPunti: Uint8Array, scelta: Uint8Array, cop: Uint8Array, soglia = SOGLIA_COMPLETA): { facce: Uint8Array; isole: number; n: number } {
  const r = isoleFamiglie(s, famiglieFacce(s, famPunti)), tante = new Int32Array(s.nt), dentro = new Int32Array(s.nt), viste = new Int32Array(s.nt), somma = new Float64Array(s.nt)
  for (let t = 0; t < s.nt; t++) { const q = r[t]; if (q < 0) continue; tante[q]++; if (scelta[t]) dentro[q]++; if (cop[t] !== MAI_VISTO) { somma[q] += cop[t] / 100; viste[q]++ } }
  const prendi = new Uint8Array(s.nt); let isole = 0
  for (let q = 0; q < s.nt; q++) if (tante[q] && viste[q] && dentro[q] * 2 < tante[q] && somma[q] / viste[q] >= soglia) { prendi[q] = 1; isole++ }
  const facce = new Uint8Array(s.nt); let n = 0
  for (let t = 0; t < s.nt; t++) if (r[t] >= 0 && prendi[r[t]] && !scelta[t]) { facce[t] = 1; n++ }
  return { facce, isole, n }
}
