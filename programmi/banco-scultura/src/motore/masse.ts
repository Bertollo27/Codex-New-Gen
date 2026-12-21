// LE MASSE come forme matematiche: si preparano una volta (centro, assi, semiassi) e danno la distanza di un punto.
// Funzioni pure: le usano il motore, le regole dello scultore e la pagina (per sapere quale muscolo c'è sotto il mouse).
import type { Massa, V3 } from '../forme/ricetta.ts'

export interface Preparata { C: V3; S: [V3, V3, V3]; R: V3; n: number; caps?: false }
export interface Capsula { A: V3; B: V3; r: number; caps: true }
export type Forma = Preparata | Capsula

export const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
export const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
export const len = (a: V3) => Math.hypot(a[0], a[1], a[2])
export const scala = (a: V3, s: number): V3 => [a[0] * s, a[1] * s, a[2] * s]
const croce = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const norm = (a: V3) => scala(a, 1 / (len(a) || 1))

/** smin polinomiale: fonde due distanze con un raccordo largo k (k = 0: unione netta). */
export function smin (a: number, b: number, k: number): number {
  if (k <= 0) return Math.min(a, b)
  let h = 0.5 + 0.5 * (b - a) / k; h = h < 0 ? 0 : h > 1 ? 1 : h
  return b * (1 - h) + a * h - k * h * (1 - h)
}

export function prepara (m: Massa): Forma {
  if (m.tipo === 'caps') return { A: m.A!, B: m.B!, r: m.r!, caps: true }
  if (m.tipo === 'ell') return { C: m.C!, S: [[1, 0, 0], [0, 1, 0], [0, 0, 1]], R: m.R!, n: m.n ?? 2 }
  const A = m.A!, B = m.B!, u = norm(sub(B, A))
  let f = m.fronte ?? [0, -1, 0]; f = norm(sub(f, scala(u, dot(f, u))))
  return { C: scala([A[0] + B[0], A[1] + B[1], A[2] + B[2]], 0.5), S: [croce(u, f), f, u], R: [m.rw!, m.rd!, len(sub(B, A)) / 2], n: m.n ?? 2 }
}

/** Distanza approssimata (come nello script dello scultore) di un punto da una massa preparata: < 0 dentro. */
export function dist (q: Forma, x: number, y: number, z: number): number {
  if (q.caps) {
    const d = sub(q.B, q.A), p: V3 = [x - q.A[0], y - q.A[1], z - q.A[2]]
    let t = dot(p, d) / dot(d, d); t = t < 0 ? 0 : t > 1 ? 1 : t
    return Math.hypot(p[0] - t * d[0], p[1] - t * d[1], p[2] - t * d[2]) - q.r
  }
  const dx = x - q.C[0], dy = y - q.C[1], dz = z - q.C[2], S = q.S, R = q.R, n = q.n
  const a = Math.abs((dx * S[0][0] + dy * S[0][1] + dz * S[0][2]) / R[0])
  const b = Math.abs((dx * S[1][0] + dy * S[1][1] + dz * S[1][2]) / R[1])
  const c = Math.abs((dx * S[2][0] + dy * S[2][1] + dz * S[2][2]) / R[2])
  const qq = n === 2 ? Math.sqrt(a * a + b * b + c * c) : n === 3 ? Math.cbrt(a * a * a + b * b * b + c * c * c) : (a ** n + b ** n + c ** n) ** (1 / n)
  return (qq - 1) * Math.min(R[0], R[1], R[2])
}

/** Scatola (in metri, lato sinistro) che contiene la massa più un margine. */
export function scatola (q: Forma, margine: number): { lo: V3; hi: V3 } {
  if (q.caps) {
    const m = q.r + margine
    return { lo: [0, 1, 2].map((i) => Math.min(q.A[i], q.B[i]) - m) as V3, hi: [0, 1, 2].map((i) => Math.max(q.A[i], q.B[i]) + m) as V3 }
  }
  const e = [0, 1, 2].map((i) => q.S.reduce((s, col, j) => s + Math.abs(col[i]) * (q.R[j] + margine), 0))
  return { lo: q.C.map((c, i) => c - e[i]) as V3, hi: q.C.map((c, i) => c + e[i]) as V3 }
}

/** Le masse preparate di una ricetta con la loro scatola, per chiedere spesso «quale massa c'è qui?». */
export function indiceMasse (masse: Massa[]) {
  return masse.map((m) => { const q = prepara(m); return { m, q, ...scatola(q, 0.012) } })
}
export type IndiceMasse = ReturnType<typeof indiceMasse>

/** La massa (indice) a cui appartiene un punto: la più vicina entro «entro» metri, altrimenti −1 (volumi di base). */
export function massaDi (ind: IndiceMasse, x: number, y: number, z: number, entro = 0.006, simmetrica = true): number {
  if (simmetrica) x = Math.abs(x)
  let best = -1, bd = entro
  for (let i = 0; i < ind.length; i++) {
    const s = ind[i]; if (s.m.spenta) continue
    if (x < s.lo[0] || x > s.hi[0] || y < s.lo[1] || y > s.hi[1] || z < s.lo[2] || z > s.hi[2]) continue
    const d = dist(s.q, x, y, z); if (d < bd) { bd = d; best = i }
  }
  return best
}

/** Fino a tre masse vicine a un punto, dalla più vicina (per la chat: «di quale muscolo parli»). */
export function masseVicine (masse: Massa[], p: V3, entro = 0.008, simmetrica = true): string[] {
  const x = simmetrica ? Math.abs(p[0]) : p[0], out: [number, string][] = []
  for (const m of masse) { if (m.spenta) continue; const d = dist(prepara(m), x, p[1], p[2]); if (d < entro) out.push([d, m.id]) }
  return out.sort((a, b) => a[0] - b[0]).slice(0, 3).map((x) => x[1])
}

export const centro = (m: Massa): V3 => m.tipo === 'ell' ? m.C! : m.tipo === 'fuso' ? scala([m.A![0] + m.B![0], m.A![1] + m.B![1], m.A![2] + m.B![2]], 0.5) : m.A!
