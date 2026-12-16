// Geometria del progetto delle zone (in metri): punti nei poligoni, distanze da linee, curve morbide, rettangoli
// ruotati. Ripresa dalla demo approvata da Nico il 16/12/2026 (editor di zone delle BM unificate).
import type { PuntoM } from '../../../../condiviso/tipi.ts'

/** Numeri casuali ripetibili da un seme (mulberry32): lo stesso seme rifà lo stesso progetto. */
export function rng(seme: number): () => number {
  let a = seme
  return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296 }
}
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t
export const limita = (v: number, a: number, b: number) => Math.max(a, Math.min(b, v))
export const dist = (a: PuntoM, b: PuntoM) => Math.hypot(a[0] - b[0], a[1] - b[1])

export function dentro(p: PuntoM, poly: PuntoM[]): boolean {
  let c = false
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const a = poly[i], b = poly[j]
    if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) c = !c
  }
  return c
}
export function dSeg(p: PuntoM, a: PuntoM, b: PuntoM): [number, PuntoM] {
  const dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy
  const t = limita(l ? ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l : 0, 0, 1)
  const q: PuntoM = [a[0] + t * dx, a[1] + t * dy]
  return [dist(p, q), q]
}
/** Distanza da una linea spezzata, punto più vicino e indice del tratto. */
export function dLinea(p: PuntoM, pts: PuntoM[]): [number, PuntoM, number] {
  let m = 1e9, q: PuntoM = pts[0], k = 0
  for (let i = 1; i < pts.length; i++) { const [d, c] = dSeg(p, pts[i - 1], pts[i]); if (d < m) { m = d; q = c; k = i } }
  return [m, q, k]
}
export const chiusa = (poly: PuntoM[]): PuntoM[] => [...poly, poly[0]]
export function areaFirmata(poly: PuntoM[]): number {
  let s = 0
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) s += (poly[j][0] + poly[i][0]) * (poly[j][1] - poly[i][1])
  return s / 2
}
export const area = (poly: PuntoM[]) => Math.abs(areaFirmata(poly))
export function centro(poly: PuntoM[]): PuntoM {
  let x = 0, y = 0, a = 0
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const f = poly[j][0] * poly[i][1] - poly[i][0] * poly[j][1]
    x += (poly[j][0] + poly[i][0]) * f; y += (poly[j][1] + poly[i][1]) * f; a += f
  }
  return Math.abs(a) < 1e-6 ? poly[0] : [x / (3 * a), y / (3 * a)]
}
export function riquadro(poly: PuntoM[]): [number, number, number, number] {
  let a = 1e9, b = 1e9, c = -1e9, d = -1e9
  for (const [x, y] of poly) { a = Math.min(a, x); b = Math.min(b, y); c = Math.max(c, x); d = Math.max(d, y) }
  return [a, b, c, d]
}
/** Curva morbida (Catmull-Rom) che passa per le maniglie, un punto ogni «passo» metri. */
export function curva(cp: PuntoM[], passo = 3): PuntoM[] {
  const o: PuntoM[] = []
  for (let i = 0; i < cp.length - 1; i++) {
    const p0 = cp[i - 1] ?? cp[i], p1 = cp[i], p2 = cp[i + 1], p3 = cp[i + 2] ?? p2
    const n = Math.max(1, Math.ceil(dist(p1, p2) / passo))
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t
      const c = (j: 0 | 1) => .5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3)
      o.push([c(0), c(1)])
    }
  }
  o.push([cp[cp.length - 1][0], cp[cp.length - 1][1]])
  return o
}
/** Gli angoli di un rettangolo ruotato (centro, fronte, profondità, angolo), allargato di m metri. */
export function angoli(x: number, y: number, w: number, h: number, a: number, m = 0): PuntoM[] {
  const c = Math.cos(a), s = Math.sin(a), W = w / 2 + m, H = h / 2 + m
  return ([[-W, -H], [W, -H], [W, H], [-W, H]] as PuntoM[]).map(([u, v]) => [x + u * c - v * s, y + u * s + v * c])
}
/** Due poligoni convessi si toccano? (assi separatori) */
export function siToccano(A: PuntoM[], B: PuntoM[]): boolean {
  for (const P of [A, B]) for (let i = 0; i < P.length; i++) {
    const p = P[i], q = P[(i + 1) % P.length], nx = q[1] - p[1], ny = p[0] - q[0]
    let a1 = 1e9, a2 = -1e9, b1 = 1e9, b2 = -1e9
    for (const v of A) { const d = v[0] * nx + v[1] * ny; a1 = Math.min(a1, d); a2 = Math.max(a2, d) }
    for (const v of B) { const d = v[0] * nx + v[1] * ny; b1 = Math.min(b1, d); b2 = Math.max(b2, d) }
    if (a2 < b1 || b2 < a1) return false
  }
  return true
}
/** Dove si incrociano due tratti (o null). */
export function incrocio(a: PuntoM, b: PuntoM, c: PuntoM, d: PuntoM): PuntoM | null {
  const r = [b[0] - a[0], b[1] - a[1]], s = [d[0] - c[0], d[1] - c[1]], den = r[0] * s[1] - r[1] * s[0]
  if (Math.abs(den) < 1e-9) return null
  const t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / den, u = ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / den
  return t >= 0 && t <= 1 && u >= 0 && u <= 1 ? [a[0] + t * r[0], a[1] + t * r[1]] : null
}
/** Il poligono spostato verso l'esterno di m metri (per il fossato). */
export function allarga(poly: PuntoM[], m: number): PuntoM[] {
  const verso = areaFirmata(poly) > 0 ? 1 : -1, n = poly.length
  return poly.map((p, i) => {
    const a = poly[(i - 1 + n) % n], b = poly[(i + 1) % n]
    const n1 = norm([p[1] - a[1], a[0] - p[0]]), n2 = norm([b[1] - p[1], p[0] - b[0]])
    const bx = n1[0] + n2[0], by = n1[1] + n2[1], l = Math.hypot(bx, by) || 1, cos = Math.max(.35, (bx * n1[0] + by * n1[1]) / l)
    return [p[0] - verso * bx / l * m / cos, p[1] - verso * by / l * m / cos]
  })
}
const norm = (v: PuntoM): PuntoM => { const l = Math.hypot(v[0], v[1]) || 1; return [v[0] / l, v[1] / l] }
/** Punti lungo una linea a passo fisso, con la direzione del tratto. */
export function lungo(pts: PuntoM[], passo: number, inizio = 0): { p: PuntoM; a: number }[] {
  const o: { p: PuntoM; a: number }[] = []
  let dove = inizio
  for (let i = 1, fatto = 0; i < pts.length; i++) {
    const l = dist(pts[i - 1], pts[i]), a = Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])
    while (dove <= fatto + l && l > 0) { const u = (dove - fatto) / l; o.push({ p: [lerp(pts[i - 1][0], pts[i][0], u), lerp(pts[i - 1][1], pts[i][1], u)], a }); dove += passo }
    fatto += l
  }
  return o
}
export const lunghezza = (pts: PuntoM[]) => pts.reduce((s, p, i) => i ? s + dist(pts[i - 1], p) : 0, 0)
