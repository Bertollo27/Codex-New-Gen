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
