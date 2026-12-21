// I MARGINI DEL MODELLO (funzioni pure, cantiere: Nico 20/12 04:06-05:08). Un margine passa dove cambia la famiglia di
// pattern, dove il colore salta (la chiarezza pesa poco: è luce dipinta) o dove la forma fa una piega netta. Il cantiere
// li disegnava su un'immagine della texture e li rileggeva; qui stanno direttamente sui punti saldati (un byte per punto,
// coi motivi a bit), senza andata e ritorno dall'immagine. Servono a «🔳 Fino ai margini», «〰 Linea» e a fermare «💧 Cola».
import type { Superficie } from './superficie.ts'

export const VERSIONE_MARGINI = '1'
/** i motivi di un margine (si sommano) */
export const DA_FAMIGLIA = 1, DA_COLORE = 2, DA_PIEGA = 4
/** come il cantiere: salto di colore ΔE (L a metà) e piega in radianti sulle normali lisciate */
export const SALTO = 25, PIEGA = 0.9
const GIRI_LISCIA = 15

/** Le pieghe salvate: un byte per punto (0-255 = 0-180°), per i punti saldati di quel modello. */
export const inByte = (G: Float32Array) => Uint8Array.from(G, (g) => Math.min(255, Math.round(g / Math.PI * 255)))
export const daByte = (b: Uint8Array) => Float32Array.from(b, (x) => x / 255 * Math.PI)

/**
 * La piega di ogni punto: le normali dei punti lisciate 15 volte (restano le pieghe grandi, non il dettaglio scolpito),
 * poi l'angolo più forte verso i vicini. Radianti, 0 = piatto.
 */
export function pieghe (s: Superficie): Float32Array {
  const P = s.punti, N = new Float32Array(s.nv * 3)
  for (let t = 0; t < s.nt; t++) {
    const a = s.sald[t * 3] * 3, b = s.sald[t * 3 + 1] * 3, c = s.sald[t * 3 + 2] * 3
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], wx = P[c] - P[a], wy = P[c + 1] - P[a + 1], wz = P[c + 2] - P[a + 2]
    const nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, l = Math.hypot(nx, ny, nz) || 1
    for (const v of [a, b, c]) { N[v] += nx / l; N[v + 1] += ny / l; N[v + 2] += nz / l }
  }
  const norma = (A: Float32Array, v: number) => { const o = v * 3, l = Math.hypot(A[o], A[o + 1], A[o + 2]) || 1; A[o] /= l; A[o + 1] /= l; A[o + 2] /= l }
  for (let v = 0; v < s.nv; v++) norma(N, v)
  let A = N, B = new Float32Array(N.length)
  for (let it = 0; it < GIRI_LISCIA; it++) {
    for (let v = 0; v < s.nv; v++) {
      const j0 = s.deg[v], j1 = s.deg[v + 1], o = v * 3, k = 0.5 / ((j1 - j0) || 1); let x = 0, y = 0, z = 0
      for (let j = j0; j < j1; j++) { const q = s.adj[j] * 3; x += A[q]; y += A[q + 1]; z += A[q + 2] }
      B[o] = 0.5 * A[o] + k * x; B[o + 1] = 0.5 * A[o + 1] + k * y; B[o + 2] = 0.5 * A[o + 2] + k * z; norma(B, v)
    }
    const c = A; A = B; B = c
  }
  const G = new Float32Array(s.nv)
  for (let v = 0; v < s.nv; v++) {
    let mn = 1; const o = v * 3
    for (let j = s.deg[v]; j < s.deg[v + 1]; j++) { const q = s.adj[j] * 3, d = A[o] * A[q] + A[o + 1] * A[q + 1] + A[o + 2] * A[q + 2]; if (d < mn) mn = d }
    G[v] = Math.acos(Math.max(-1, Math.min(1, mn)))
  }
  return G
}

export interface Ingressi {
  /** la famiglia di ogni punto (se ci sono i pattern: allora il colore non conta, come nel cantiere) */
  fam?: Uint8Array | null
  /** il colore Lab di ogni punto */
  lab?: Float32Array | null
  /** la piega di ogni punto (da pieghe) */
  piega?: Float32Array | null
  salto?: number; soglia?: number
}

/**
 * I margini: un byte per punto, 0 = libero, altrimenti la somma dei motivi. Fra due famiglie si segna un lato solo
 * (quello col numero più basso), così la linea è sottile; i punti già in una zona (FATTA, 255) contano come una famiglia
 * a sé, così attorno a una zona registrata passa sempre un margine. Si rifanno in un attimo: si salvano solo le pieghe.
 */
export function margini (s: Superficie, x: Ingressi): Uint8Array {
  const M = new Uint8Array(s.nv), F = x.fam, L = x.lab, G = x.piega, sa = (x.salto ?? SALTO) ** 2, sp = x.soglia ?? PIEGA
  for (let v = 0; v < s.nv; v++) {
    let m = G && G[v] > sp ? DA_PIEGA : 0
    if (F) {
      const f = F[v]
      for (let j = s.deg[v]; j < s.deg[v + 1]; j++) if (F[s.adj[j]] > f) { m |= DA_FAMIGLIA; break }
    } else if (L) {
      const o = v * 3
      for (let j = s.deg[v]; j < s.deg[v + 1]; j++) {
        const q = s.adj[j] * 3, dl = (L[o] - L[q]) * 0.5, da = L[o + 1] - L[q + 1], db = L[o + 2] - L[q + 2]
        if (dl * dl + da * da + db * db > sa) { m |= DA_COLORE; break }
      }
    }
    M[v] = m
  }
  return M
}

/**
 * «🔳 Fino ai margini»: dal punto cliccato si allarga sui vicini senza passare i margini e senza allontanarsi dal colore
 * cliccato oltre tol (la chiarezza a un quarto): così non scappa dai buchi delle linee. Un byte per punto, 1 = preso.
 */
export function finoAiMargini (s: Superficie, M: Uint8Array, L: Float32Array, v0: number, tol: number): Uint8Array {
  const l0 = L[v0 * 3], a0 = L[v0 * 3 + 1], b0 = L[v0 * 3 + 2], t2 = tol * tol
  const dentro = (v: number) => { if (M[v]) return false; const x = L[v * 3] - l0, y = L[v * 3 + 1] - a0, z = L[v * 3 + 2] - b0; return x * x * 0.25 + y * y + z * z <= t2 }
  return allaga(s, v0, dentro)
}

/** «〰 Linea»: la linea di margine più vicina al clic (entro 6 anelli di vicini) e tutta la linea collegata. null se non c'è. */
export function linea (s: Superficie, M: Uint8Array, v0: number, anelli = 6): Uint8Array | null {
  let parti = -1
  if (M[v0]) parti = v0
  else {
    const d = new Map([[v0, 0]]), coda = [v0]
    for (let i = 0; i < coda.length && parti < 0; i++) {
      const x = coda[i], dx = d.get(x)!; if (dx >= anelli) continue
      for (let j = s.deg[x]; j < s.deg[x + 1]; j++) { const y = s.adj[j]; if (d.has(y)) continue; if (M[y]) { parti = y; break } d.set(y, dx + 1); coda.push(y) }
    }
  }
  return parti < 0 ? null : allaga(s, parti, (v) => M[v] > 0)
}

function allaga (s: Superficie, v0: number, dentro: (v: number) => boolean): Uint8Array {
  const sel = new Uint8Array(s.nv), coda = [v0]; sel[v0] = 1
  while (coda.length) {
    const x = coda.pop()!
    for (let j = s.deg[x]; j < s.deg[x + 1]; j++) { const y = s.adj[j]; if (!sel[y] && dentro(y)) { sel[y] = 1; coda.push(y) } }
  }
  return sel
}
