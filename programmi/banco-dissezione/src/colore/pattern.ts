// I PATTERN DELLA TEXTURE (funzioni pure, cantiere: Nico 20/12 04:27-04:33, 06:08). Per ogni punto una «firma» della
// pittura attorno (colore medio, contrasto, variazione di colore, fittezza del dettaglio), stesa sui vicini; le firme
// simili diventano famiglie (k-medie con seme fisso: stesso modello, stesse famiglie). Nico corregge: nomi, materiali,
// unisci, dividi con due esempi; una famiglia alla volta diventa zona.
import { LINEARE, labDaLineare, type Lab } from './lab.ts'
import type { Superficie } from './superficie.ts'

export const VERSIONE_PATTERN = '1'
/** quanto conta ogni misura: L (poco: è la luce dipinta), a, b, contrasto, variazione di colore, fittezza */
export const PESI = [0.15, 1, 1, 1, 1, 1.2]
/** il punto è già in una zona registrata */
export const FATTA = 255
const D = 6

export interface Pixel { D: Uint8ClampedArray | Uint8Array; W: number; H: number }

/**
 * La firma di ogni angolo dalla sua immagine (al massimo 1024 px di lato, come il cantiere): media di L, a, b,
 * deviazione di L e del colore, gradiente medio in un quadrato attorno alla sua UV. Immagini integrali: un colpo per
 * angolo. uv = 2 numeri per angolo; giu = la texture ha flipY.
 */
export function firmeAngoli (im: Pixel, uv: Float32Array, giu: boolean): Float32Array {
  const { W, H } = im, W1 = W + 1, N = W1 * (H + 1), I = Array.from({ length: 6 }, () => new Float64Array(N)), Lp = new Float32Array(W * H), Ap = new Float32Array(W * H), Bp = new Float32Array(W * H)
  for (let i = 0; i < W * H; i++) { const l = labDaLineare(LINEARE[im.D[i * 4]], LINEARE[im.D[i * 4 + 1]], LINEARE[im.D[i * 4 + 2]]); Lp[i] = l[0]; Ap[i] = l[1]; Bp[i] = l[2] }
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = y * W + x, gx = x + 1 < W ? Lp[i + 1] - Lp[i] : 0, gy = y + 1 < H ? Lp[i + W] - Lp[i] : 0, o = (y + 1) * W1 + x + 1
    const v = [Lp[i], Ap[i], Bp[i], Lp[i] * Lp[i], Ap[i] * Ap[i] + Bp[i] * Bp[i], Math.hypot(gx, gy)]
    for (let k = 0; k < 6; k++) I[k][o] = v[k] + I[k][o - 1] + I[k][o - W1] - I[k][o - W1 - 1]
  }
  const r = Math.max(3, Math.round(8 * W / 1024)), somma = (k: number, x0: number, y0: number, x1: number, y1: number) => I[k][y1 * W1 + x1] - I[k][y0 * W1 + x1] - I[k][y1 * W1 + x0] + I[k][y0 * W1 + x0]
  const n = uv.length / 2, F = new Float32Array(n * D)
  for (let i = 0; i < n; i++) {
    let u = uv[i * 2], v = uv[i * 2 + 1]; u -= Math.floor(u); v -= Math.floor(v); if (giu) v = 1 - v
    const px = Math.min(W - 1, (u * W) | 0), py = Math.min(H - 1, (v * H) | 0), x0 = Math.max(0, px - r), y0 = Math.max(0, py - r), x1 = Math.min(W, px + r + 1), y1 = Math.min(H, py + r + 1), c = (x1 - x0) * (y1 - y0)
    const mL = somma(0, x0, y0, x1, y1) / c, ma = somma(1, x0, y0, x1, y1) / c, mb = somma(2, x0, y0, x1, y1) / c, o = i * D
    F[o] = mL; F[o + 1] = ma; F[o + 2] = mb
    F[o + 3] = Math.sqrt(Math.max(0, somma(3, x0, y0, x1, y1) / c - mL * mL)); F[o + 4] = Math.sqrt(Math.max(0, somma(4, x0, y0, x1, y1) / c - ma * ma - mb * mb)); F[o + 5] = somma(5, x0, y0, x1, y1) / c
  }
  return F
}

/** Le firme per punto: media dei suoi angoli, poi stese sui vicini (8 giri: conta la zona, non il puntino). */
export function firmePunti (s: Superficie, perAngolo: Float32Array, giri = 8): Float32Array {
  let G = new Float32Array(s.nv * D); const n = new Uint32Array(s.nv)
  for (let i = 0; i < s.sald.length; i++) { const v = s.sald[i]; for (let k = 0; k < D; k++) G[v * D + k] += perAngolo[i * D + k]; n[v]++ }
  for (let v = 0; v < s.nv; v++) if (n[v] > 1) for (let k = 0; k < D; k++) G[v * D + k] /= n[v]
  let T = new Float32Array(G.length)
  for (let it = 0; it < giri; it++) {
    for (let v = 0; v < s.nv; v++) {
      const o = v * D; let a0 = G[o], a1 = G[o + 1], a2 = G[o + 2], a3 = G[o + 3], a4 = G[o + 4], a5 = G[o + 5]
      const j0 = s.deg[v], j1 = s.deg[v + 1]
      for (let j = j0; j < j1; j++) { const q = s.adj[j] * D; a0 += G[q]; a1 += G[q + 1]; a2 += G[q + 2]; a3 += G[q + 3]; a4 += G[q + 4]; a5 += G[q + 5] }
      const c = 1 / (1 + j1 - j0); T[o] = a0 * c; T[o + 1] = a1 * c; T[o + 2] = a2 * c; T[o + 3] = a3 * c; T[o + 4] = a4 * c; T[o + 5] = a5 * c
    }
    const x = G; G = T; T = x
  }
  return G
}

export interface Famiglie {
  k: number
  /** centro di ogni famiglia (firma vera, 6 numeri) */
  centri: number[][]
  /** normalizzazione usata (per dividere con gli esempi) */
  media: number[]; scala: number[]
  /** la famiglia di ogni punto (FATTA = già in una zona) */
  fam: Uint8Array
}

/** Numeri pseudo-casuali con seme fisso: le stesse famiglie a ogni calcolo. */
function caso (seme = 12345) { return () => (seme = (seme * 16807) % 2147483647) / 2147483647 }

function kmedie (campione: Float32Array, k: number, giri = 15): Float32Array {
  const n = campione.length / D, r = caso(), d2 = (i: number, C: Float32Array, c: number) => { let s = 0; for (let j = 0; j < D; j++) s += (campione[i * D + j] - C[c * D + j]) ** 2; return s }
  const C = new Float32Array(k * D), dist = new Float32Array(n).fill(Infinity)
  let i0 = Math.floor(r() * n); C.set(campione.subarray(i0 * D, i0 * D + D), 0)
  for (let c = 1; c < k; c++) {
    let tot = 0; for (let i = 0; i < n; i++) { dist[i] = Math.min(dist[i], d2(i, C, c - 1)); tot += dist[i] }
    let x = r() * tot; i0 = 0; for (; i0 < n - 1; i0++) { x -= dist[i0]; if (x <= 0) break }
    C.set(campione.subarray(i0 * D, i0 * D + D), c * D)
  }
  for (let it = 0; it < giri; it++) {
    const S = new Float64Array(k * (D + 1))
    for (let i = 0; i < n; i++) { const c = vicina(campione, i, C, k); for (let j = 0; j < D; j++) S[c * (D + 1) + j] += campione[i * D + j]; S[c * (D + 1) + D]++ }
    for (let c = 0; c < k; c++) if (S[c * (D + 1) + D]) for (let j = 0; j < D; j++) C[c * D + j] = S[c * (D + 1) + j] / S[c * (D + 1) + D]
  }
  return C
}
function vicina (X: Float32Array, i: number, C: Float32Array, k: number): number {
  let m = 0, bm = Infinity
  for (let c = 0; c < k; c++) { let s = 0; for (let j = 0; j < D; j++) s += (X[i * D + j] - C[c * D + j]) ** 2; if (s < bm) { bm = s; m = c } }
  return m
}

/** Le famiglie: ogni misura pesa per quanto varia sul modello e per il suo peso; poi 6 giri di maggioranza fra vicini. */
export function cercaFamiglie (s: Superficie, F: Float32Array, k: number): Famiglie {
  const passo = Math.max(1, Math.floor(s.nv / 40000)), m = Math.ceil(s.nv / passo), grezzo = new Float32Array(m * D)
  for (let i = 0, v = 0; v < s.nv; v += passo, i++) grezzo.set(F.subarray(v * D, v * D + D), i * D)
  const media = PESI.map((_, j) => { let a = 0; for (let i = 0; i < m; i++) a += grezzo[i * D + j]; return a / m })
  const dev = PESI.map((_, j) => { let a = 0; for (let i = 0; i < m; i++) a += (grezzo[i * D + j] - media[j]) ** 2; return Math.sqrt(a / m) || 1 })
  const scala = dev.map((d, j) => PESI[j] / d), norma = (X: Float32Array) => { for (let i = 0; i < X.length; i++) X[i] = (X[i] - media[i % D]) * scala[i % D]; return X }
  const C = kmedie(norma(grezzo), k), N = norma(F.slice())
  let A = new Uint8Array(s.nv); for (let v = 0; v < s.nv; v++) A[v] = vicina(N, v, C, k)
  const voti = new Uint16Array(k)
  for (let it = 0; it < 6; it++) {
    const B = A.slice()
    for (let v = 0; v < s.nv; v++) { voti.fill(0); voti[A[v]] += 1; for (let j = s.deg[v]; j < s.deg[v + 1]; j++) voti[A[s.adj[j]]]++; let b = A[v]; for (let c = 0; c < k; c++) if (voti[c] > voti[b]) b = c; B[v] = b }
    A = B
  }
  const centri = Array.from({ length: k }, (_, c) => Array.from(C.subarray(c * D, c * D + D), (x, j) => x / scala[j] + media[j]))
  return { k, centri, media, scala, fam: A }
}

export function conteggi (f: Famiglie): number[] { const n = new Array(f.k).fill(0); for (const c of f.fam) if (c !== FATTA) n[c]++; return n }

/** Unisce le famiglie indicate nella prima; i numeri delle famiglie si ricompattano. */
export function unisci (f: Famiglie, quali: number[]): number[] {
  const tieni = Math.min(...quali), mappa: number[] = []; let n = 0
  for (let c = 0; c < f.k; c++) if (!quali.includes(c) || c === tieni) mappa[c] = n++
  for (const c of quali) mappa[c] = mappa[tieni]
  for (let v = 0; v < f.fam.length; v++) if (f.fam[v] !== FATTA) f.fam[v] = mappa[f.fam[v]]
  const tenute = [...Array(f.k).keys()].filter((c) => !quali.includes(c) || c === tieni)
  f.centri = tenute.map((c) => f.centri[c]); f.k = n
  return tenute
}

/** Divide una famiglia con due esempi (punti): ogni punto va con l'esempio più simile; la nuova famiglia è l'ultima. */
export function dividi (f: Famiglie, F: Float32Array, c: number, e0: number, e1: number): number {
  const z = (v: number) => Array.from(F.subarray(v * D, v * D + D), (x, j) => (x - f.media[j]) * f.scala[j]), a = z(e0), b = z(e1)
  const d2 = (p: number[], q: number[]) => p.reduce((s, x, j) => s + (x - q[j]) ** 2, 0), nuova = f.k; let n = 0
  for (let v = 0; v < f.fam.length; v++) if (f.fam[v] === c) { const q = z(v); if (d2(q, b) < d2(q, a)) { f.fam[v] = nuova; n++ } }
  f.centri.push(Array.from(F.subarray(e1 * D, e1 * D + D))); f.k++
  return n
}

/** La famiglia di ogni triangolo (maggioranza dei 3 angoli; se tutti diversi, il primo). */
export function famiglieFacce (s: Superficie, fam: Uint8Array): Uint8Array {
  const f = new Uint8Array(s.nt)
  for (let t = 0; t < s.nt; t++) { const a = fam[s.sald[t * 3]], b = fam[s.sald[t * 3 + 1]], c = fam[s.sald[t * 3 + 2]]; f[t] = a === b || a === c ? a : b === c ? b : a }
  return f
}

/** Ritorno dai triangoli ai punti (riapertura): ogni punto prende la famiglia di un suo triangolo, preferendo quelle aperte. */
export function famigliePunti (s: Superficie, facce: Uint8Array): Uint8Array {
  const fam = new Uint8Array(s.nv).fill(FATTA)
  for (let t = 0; t < s.nt; t++) if (facce[t] !== FATTA) for (let k = 0; k < 3; k++) fam[s.sald[t * 3 + k]] = facce[t]
  return fam
}

export function descrivi (c: number[]): string {
  const [, , , sdL, sdC, gr] = c, liv = gr > 6 || sdL > 9 ? 'decorato' : gr > 3 || sdL > 5 ? 'venato' : 'liscio'
  return liv + (sdC > 8 ? ', a più colori' : '')
}

/** Un materiale proposto dal colore medio (regole del cantiere; Nico lo cambia). */
export function indovinaMateriale ([L, a, b]: Lab | number[]): string {
  const c = Math.hypot(a, b)
  if (L > 40 && a > 6 && a < 28 && b > 6 && b < 32 && c < 36) return 'pelle'
  if (b > 22 && a < 18 && L > 35) return 'metallo'
  if (c < 8 && L > 55) return 'metallo'
  if (L < 22) return 'cuoio'
  return 'tessuto'
}
