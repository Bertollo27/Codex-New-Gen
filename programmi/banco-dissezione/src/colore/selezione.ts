// LA SELEZIONE nella fase Colore (funzioni pure, cantiere: Nico 20/12 02:57-04:06). Si sceglie sui punti saldati
// (un byte per punto, 1 = preso); una zona registrata è fatta dei triangoli con almeno 2 punti presi.
import type { Lab } from './lab.ts'
import type { Superficie } from './superficie.ts'

export interface RegolaColore {
  /** il colore scelto (centro) e il raggio ΔE */
  seme: Lab; tol: number
  /** «💧 Cola»: dai punti presi si allarga sui vicini finché il colore non salta oltre «salto» rispetto al centro */
  cola?: boolean; salto?: number
  /** «✏ Ferma ai margini»: la colata non passa i punti segnati qui (i margini) */
  ferma?: Uint8Array | null
}

/** I punti col colore entro tol dal centro; con «Cola» anche i vicini collegati entro il salto. */
export function perColore (s: Superficie, L: Float32Array, r: RegolaColore): Uint8Array {
  const [l0, a0, b0] = r.seme, t2 = r.tol * r.tol, s2 = (r.salto ?? 25) ** 2, sel = new Uint8Array(s.nv), coda: number[] = []
  const d2 = (v: number) => { const x = L[v * 3] - l0, y = L[v * 3 + 1] - a0, z = L[v * 3 + 2] - b0; return x * x + y * y + z * z }
  for (let v = 0; v < s.nv; v++) if (d2(v) < t2) { sel[v] = 1; coda.push(v) }
  const F = r.ferma
  if (r.cola) while (coda.length) {
    const x = coda.pop()!
    for (let j = s.deg[x]; j < s.deg[x + 1]; j++) { const y = s.adj[j]; if (!sel[y] && d2(y) < s2 && !(F && F[y])) { sel[y] = 1; coda.push(y) } }
  }
  return sel
}

/** Pennello (val 1) o gomma (val 0): i punti entro r dal centro c. Restituisce quanti punti ha cambiato. */
export function pennella (s: Superficie, sel: Uint8Array, c: [number, number, number], r: number, val: 0 | 1): number {
  const r2 = r * r, P = s.punti; let n = 0
  for (let v = 0; v < s.nv; v++) {
    const dx = P[v * 3] - c[0], dy = P[v * 3 + 1] - c[1], dz = P[v * 3 + 2] - c[2]
    if (dx * dx + dy * dy + dz * dz < r2 && sel[v] !== val) { sel[v] = val; n++ }
  }
  return n
}

/** I triangoli presi da una scelta di punti: almeno 2 dei 3 angoli (un byte per triangolo). */
export function facceDa (s: Superficie, sel: Uint8Array): Uint8Array {
  const f = new Uint8Array(s.nt)
  for (let t = 0; t < s.nt; t++) if (sel[s.sald[t * 3]] + sel[s.sald[t * 3 + 1]] + sel[s.sald[t * 3 + 2]] >= 2) f[t] = 1
  return f
}

/** I punti di un insieme di triangoli (per riprendere una zona nella scelta). */
export function puntiDa (s: Superficie, facce: Uint8Array): Uint8Array {
  const sel = new Uint8Array(s.nv)
  for (let t = 0; t < s.nt; t++) if (facce[t]) { sel[s.sald[t * 3]] = 1; sel[s.sald[t * 3 + 1]] = 1; sel[s.sald[t * 3 + 2]] = 1 }
  return sel
}

export const conta = (a: Uint8Array) => { let n = 0; for (let i = 0; i < a.length; i++) n += a[i] ? 1 : 0; return n }

// IL PENNELLO SVELTO (Nico 24/12: «è lento quando uso il tool»): a ogni passata il pennello guardava tutti i punti del
// modello e la scelta si ridisegnava da capo. Con l'indice a cubetti guarda solo i punti vicini, e dice quali punti ha
// cambiato, così si aggiornano solo i loro triangoli.

/** I punti saldati in cubetti di lato fisso (forma compatta: punti[inizio[c]..inizio[c+1]] stanno nel cubetto c). */
export interface IndiceSpaziale { lato: number; min: [number, number, number]; dim: [number, number, number]; inizio: Uint32Array; punti: Uint32Array }

export function indiceSpaziale (s: Superficie, lato = 0.02): IndiceSpaziale {
  const P = s.punti, min: [number, number, number] = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity]
  for (let v = 0; v < s.nv; v++) for (let k = 0; k < 3; k++) { const x = P[v * 3 + k]; if (x < min[k]) min[k] = x; if (x > max[k]) max[k] = x }
  if (!s.nv) return { lato, min: [0, 0, 0], dim: [1, 1, 1], inizio: new Uint32Array(2), punti: new Uint32Array(0) }
  // non più di ~2 milioni di cubetti: su un modello grande il lato cresce
  const ext = max.map((x, k) => x - min[k] + 1e-9)
  while (ext.reduce((p, e) => p * (Math.floor(e / lato) + 1), 1) > 2e6) lato *= 1.5
  const dim = ext.map((e) => Math.floor(e / lato) + 1) as [number, number, number]
  const cella = new Uint32Array(s.nv), inizio = new Uint32Array(dim[0] * dim[1] * dim[2] + 1)
  for (let v = 0; v < s.nv; v++) {
    const i = Math.floor((P[v * 3] - min[0]) / lato), j = Math.floor((P[v * 3 + 1] - min[1]) / lato), k = Math.floor((P[v * 3 + 2] - min[2]) / lato)
    cella[v] = (k * dim[1] + j) * dim[0] + i; inizio[cella[v] + 1]++
  }
  for (let c = 0; c < inizio.length - 1; c++) inizio[c + 1] += inizio[c]
  const pos = inizio.slice(0, -1), punti = new Uint32Array(s.nv)
  for (let v = 0; v < s.nv; v++) punti[pos[cella[v]]++] = v
  return { lato, min, dim, inizio, punti }
}

/** Come pennella, ma solo sui punti dei cubetti vicini; i punti cambiati vanno in «cambiati» (se c'è). */
export function pennellaVeloce (s: Superficie, ind: IndiceSpaziale, sel: Uint8Array, c: [number, number, number], r: number, val: 0 | 1, cambiati?: number[]): number {
  const r2 = r * r, P = s.punti, { lato, min, dim, inizio, punti } = ind
  const da = [0, 1, 2].map((k) => Math.max(0, Math.floor((c[k] - r - min[k]) / lato))), a = [0, 1, 2].map((k) => Math.min(dim[k] - 1, Math.floor((c[k] + r - min[k]) / lato)))
  let n = 0
  for (let k = da[2]; k <= a[2]; k++) for (let j = da[1]; j <= a[1]; j++) for (let i = da[0]; i <= a[0]; i++) {
    const q = (k * dim[1] + j) * dim[0] + i
    for (let x = inizio[q]; x < inizio[q + 1]; x++) {
      const v = punti[x], dx = P[v * 3] - c[0], dy = P[v * 3 + 1] - c[1], dz = P[v * 3 + 2] - c[2]
      if (dx * dx + dy * dy + dz * dz < r2 && sel[v] !== val) { sel[v] = val; n++; cambiati?.push(v) }
    }
  }
  return n
}

/** I triangoli di ogni punto saldato (forma compatta: tri[inizio[v]..inizio[v+1]]). */
export function triangoliDiPunto (s: Superficie): { inizio: Uint32Array; tri: Uint32Array } {
  const inizio = new Uint32Array(s.nv + 1)
  for (let i = 0; i < s.nt * 3; i++) inizio[s.sald[i] + 1]++
  for (let v = 0; v < s.nv; v++) inizio[v + 1] += inizio[v]
  const pos = inizio.slice(0, -1), tri = new Uint32Array(s.nt * 3)
  for (let i = 0; i < s.nt * 3; i++) tri[pos[s.sald[i]]++] = (i / 3) | 0
  return { inizio, tri }
}
