// PELLE, VESTITO E PEZZI DAL RICONOSCITORE (funzioni pure, cantiere: Nico 20/12 15:39, 16:33, 20:29). Il riconoscitore
// a zone (programma residente sul PC del master) dà un byte per triangolo; qui i triangoli che nessuna foto ha visto
// prendono l'etichetta dei vicini, e ne escono le zone da registrare. Nessuna etichetta imposta ai pezzi: «Pezzo N»,
// materiale «da taggare», Nico li rivede.
import type { Superficie } from './superficie.ts'

/** zone/1: 0 non visto, 1 non so, 2 pelle, 3 vestito */
export const NON_VISTO = 0, NON_SO = 1, PELLE = 2, VESTITO = 3

/**
 * I triangoli senza etichetta (0) prendono quella più frequente fra i triangoli che toccano i loro punti, a giri; poi
 * qualche giro di maggioranza su tutti, per togliere i puntini isolati. n = numero di etichette (1..n). Cambia lab.
 */
export function riempiVuoti (s: Superficie, lab: Uint8Array, n: number, giri = 12, lisciature = 0): Uint8Array {
  const C = new Uint16Array(s.nv * (n + 1))
  const conta = () => { C.fill(0); for (let t = 0; t < s.nt; t++) { const l = lab[t]; if (l) for (let k = 0; k < 3; k++) { const o = s.sald[t * 3 + k] * (n + 1) + l; if (C[o] < 65535) C[o]++ } } }
  const migliore = (t: number) => { let b = 0, bv = 0; for (let e = 1; e <= n; e++) { let x = 0; for (let k = 0; k < 3; k++) x += C[s.sald[t * 3 + k] * (n + 1) + e]; if (x > bv) { bv = x; b = e } } return b }
  for (let g = 0; g < giri; g++) {
    conta(); const N = lab.slice(); let cambi = 0
    for (let t = 0; t < s.nt; t++) if (!lab[t]) { const b = migliore(t); if (b) { N[t] = b; cambi++ } }
    lab.set(N); if (!cambi) break
  }
  for (let g = 0; g < lisciature; g++) { conta(); const N = lab.slice(); for (let t = 0; t < s.nt; t++) if (lab[t]) N[t] = migliore(t) || lab[t]; lab.set(N) }
  return lab
}

/** Le tre zone della pelle e del vestito (un byte per triangolo ciascuna), come nel cantiere: «non so» resta a sé. */
export function zonePelleVestito (s: Superficie, lab: Uint8Array): { pelle: Uint8Array; vestito: Uint8Array; nonSo: Uint8Array } {
  const B = new Uint8Array(s.nt)
  for (let t = 0; t < s.nt; t++) B[t] = lab[t] === PELLE ? 1 : lab[t] === VESTITO ? 2 : 0
  riempiVuoti(s, B, 2, 12, 3)
  const pelle = new Uint8Array(s.nt), vestito = new Uint8Array(s.nt), nonSo = new Uint8Array(s.nt)
  for (let t = 0; t < s.nt; t++) { if (lab[t] === NON_SO) nonSo[t] = 1; else if (B[t] === 1) pelle[t] = 1; else if (B[t] === 2) vestito[t] = 1 }
  return { pelle, vestito, nonSo }
}

/** pezzi/1: un byte per triangolo, 0 non visto, 1..n pezzo. I non visti vanno coi vicini (al massimo 30 giri). */
export function pezziDaEtichette (s: Superficie, lab: Uint8Array, n: number): Uint8Array[] {
  const L = riempiVuoti(s, lab.slice(), n, 30), out = Array.from({ length: n }, () => new Uint8Array(s.nt))
  for (let t = 0; t < s.nt; t++) if (L[t]) out[L[t] - 1][t] = 1
  return out
}

/** La voce «zone» (zone/1) come la scrive il riconoscitore: si controlla prima di usarla, viene da un altro programma. */
export interface ZoneRiconoscitore {
  formato: 'zone/1'
  /** un byte per triangolo (0 non visto, 1 non so, 2 pelle, 3 vestito), base64 */
  lab: string
  facce: number
  programma: { codice: string; versione: string }
  impronta: string
  conta?: Record<string, number>
  quando?: string
  [altro: string]: unknown
}

/** I pezzi del cantiere (pezzi/1): un byte per triangolo, 0 non visto, 1..n pezzo. */
export interface PezziCantiere { lab: string; n: number; programma?: unknown; quando?: string; indizi?: unknown[] }

/** Una zona proposta, pronta per la fase Colore (nome, materiale, triangoli, il passo che la ricorda). */
export interface ZonaProposta { nome: string; materiale: 'pelle' | 'tessuto' | 'altro' | 'da taggare'; facce: Uint8Array; colore_lab?: [number, number, number]; passi: Record<string, string | number | boolean | null>[] }

const conta = (f: Uint8Array) => { let n = 0; for (let i = 0; i < f.length; i++) n += f[i]; return n }

/** Pelle, vestito e «da decidere» dal riconoscitore (lab già controllato: un byte per triangolo). Vuote tolte. */
export function zoneDalRiconoscitore (s: Superficie, lab: Uint8Array, z: Pick<ZoneRiconoscitore, 'programma' | 'impronta' | 'quando'>): ZonaProposta[] {
  const { pelle, vestito, nonSo } = zonePelleVestito(s, lab)
  const passo = { azione: 'riconoscitore', programma: `${z.programma.codice} ${z.programma.versione}`, impronta: z.impronta, quando: z.quando ?? null }
  const tutte: ZonaProposta[] = [
    { nome: 'Pelle (riconoscitore)', materiale: 'pelle', facce: pelle, colore_lab: [70, 25, 25], passi: [passo] },
    { nome: 'Vestito (riconoscitore)', materiale: 'tessuto', facce: vestito, colore_lab: [50, 5, -35], passi: [passo] },
    { nome: 'Da decidere (riconoscitore)', materiale: 'altro', facce: nonSo, colore_lab: [60, 0, 0], passi: [passo] },
  ]
  return tutte.filter((q) => conta(q.facce))
}

/** «Pezzo N», materiale «da taggare»: Nico li rivede, li unisce, li rinomina e li tagga. */
export function zoneDaiPezzi (s: Superficie, lab: Uint8Array, p: Pick<PezziCantiere, 'n' | 'quando'>): ZonaProposta[] {
  return pezziDaEtichette(s, lab, p.n).map((facce, i) => ({ nome: `Pezzo ${i + 1}`, materiale: 'da taggare' as const, facce, passi: [{ azione: 'pezzi', pezzo: i + 1, quando: p.quando ?? null }] })).filter((q) => conta(q.facce))
}
