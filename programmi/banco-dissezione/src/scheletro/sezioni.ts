// SEZIONI DEL MODELLO attorno a un punto dello scheletro (cantiere: Nico 19/12 15:13-15:22, «fette come in una TAC»).
// Funzioni pure su un elenco di triangoli (9 numeri per triangolo, coordinate del file): triangoli vicini, taglio con
// un piano, anelli chiusi nel piano, centro del volume. Le usano le fette della pagina e «⊙ Al centro del volume».
import type { Xyz } from './forme.ts'

type V = [number, number, number]
const sotto = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const punto = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const norma = (a: V): V => { const l = Math.hypot(a[0], a[1], a[2]); return [a[0] / l, a[1] / l, a[2] / l] }
const croce = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

/** I triangoli il cui ingombro tocca il cubo di lato 2r attorno al centro (per non tagliare tutto il modello a ogni
 * gesto). Si guarda l'ingombro e non i vertici: un triangolo lungo può passare vicino al punto coi vertici lontani. */
export function triangoliVicini (tri: Float32Array, c: Xyz, r: number): Float32Array {
  const fuori: number[] = []
  for (let f = 0; f < tri.length; f += 9) {
    let dentro = true
    for (let a = 0; a < 3 && dentro; a++) {
      const x0 = tri[f + a], x1 = tri[f + 3 + a], x2 = tri[f + 6 + a]
      if (Math.max(x0, x1, x2) < c[a] - r || Math.min(x0, x1, x2) > c[a] + r) dentro = false
    }
    if (dentro) for (let j = 0; j < 9; j++) fuori.push(tri[f + j])
  }
  return Float32Array.from(fuori)
}

/** Una base del piano: u, v perpendicolari alla normale n. */
export function basePiano (n: Xyz): { u: V; v: V } {
  const N = norma(n), a: V = Math.abs(N[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0]
  const u = norma(sotto(a, [N[0] * punto(N, a), N[1] * punto(N, a), N[2] * punto(N, a)]))
  return { u, v: croce(N, u) }
}

/** Il taglio dei triangoli col piano per c di normale n: segmenti 2D nelle coordinate (u, v) del piano, attorno a c. */
export function taglia (tri: Float32Array, c: Xyz, n: Xyz, u: V, v: V): number[] {
  const N = norma(n), d0 = punto(N, c), seg: number[] = []
  for (let f = 0; f < tri.length; f += 9) {
    const P: V[] = [[tri[f], tri[f + 1], tri[f + 2]], [tri[f + 3], tri[f + 4], tri[f + 5]], [tri[f + 6], tri[f + 7], tri[f + 8]]]
    const s = P.map((p) => punto(N, p) - d0), q: number[] = []
    for (let k = 0; k < 3; k++) {
      const k2 = (k + 1) % 3
      if ((s[k] > 0) !== (s[k2] > 0)) {
        const t = s[k] / (s[k] - s[k2]), x: V = [P[k][0] + (P[k2][0] - P[k][0]) * t - c[0], P[k][1] + (P[k2][1] - P[k][1]) * t - c[1], P[k][2] + (P[k2][2] - P[k][2]) * t - c[2]]
        q.push(punto(x, u), punto(x, v))
      }
    }
    if (q.length === 4) seg.push(...q)
  }
  return seg
}

export interface Anello { punti: [number, number][]; chiuso: boolean; area: number; centro: [number, number]; contiene: boolean; distanza: number }

/** Unisce i segmenti in anelli (estremi entro 1 mm); per ognuno area, baricentro e se contiene l'origine (il punto). */
export function anelli (seg: number[]): Anello[] {
  const M = seg.length / 4, A = (s: number): [number, number] => [seg[s * 4], seg[s * 4 + 1]], B = (s: number): [number, number] => [seg[s * 4 + 2], seg[s * 4 + 3]]
  const cella = 0.001, chiave = (p: [number, number], dx = 0, dy = 0) => `${Math.round(p[0] / cella) + dx},${Math.round(p[1] / cella) + dy}`, griglia = new Map<string, [number, number][]>()
  const metti = (p: [number, number], s: number, e: number) => { const k = chiave(p); let l = griglia.get(k); if (!l) griglia.set(k, (l = [])); l.push([s, e]) }
  for (let s = 0; s < M; s++) { metti(A(s), s, 0); metti(B(s), s, 1) }
  const usato = new Uint8Array(M)
  const vicino = (p: [number, number]) => {
    let meglio: [number, number] | null = null, bd = 1e-6
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (const [s, e] of griglia.get(chiave(p, dx, dy)) ?? []) {
      if (usato[s]) continue
      const q = e ? B(s) : A(s), d = (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2
      if (d < bd) { bd = d; meglio = [s, e] }
    }
    return meglio
  }
  const fuori: Anello[] = []
  for (let s0 = 0; s0 < M; s0++) {
    if (usato[s0]) continue
    usato[s0] = 1
    const pts: [number, number][] = [A(s0), B(s0)]
    for (const testa of [false, true]) for (;;) {
      const p = testa ? pts[0] : pts[pts.length - 1], nx = vicino(p)
      if (!nx) break
      usato[nx[0]] = 1
      const q = nx[1] ? A(nx[0]) : B(nx[0])
      if (testa) pts.unshift(q); else pts.push(q)
    }
    if (pts.length < 4) continue
    const a0 = pts[0], z = pts[pts.length - 1], chiuso = (a0[0] - z[0]) ** 2 + (a0[1] - z[1]) ** 2 < 4e-6
    let ar = 0, cx = 0, cy = 0, L = 0, mx = 0, my = 0
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1], cr = x0 * y1 - x1 * y0, l = Math.hypot(x1 - x0, y1 - y0)
      ar += cr; cx += (x0 + x1) * cr; cy += (y0 + y1) * cr; L += l; mx += (x0 + x1) / 2 * l; my += (y0 + y1) / 2 * l
    }
    let centro: [number, number]
    if (chiuso && Math.abs(ar) > 1e-6) { ar /= 2; centro = [cx / (6 * ar), cy / (6 * ar)] } else centro = [mx / L, my / L]
    let contiene = false
    if (chiuso) for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const [xi, yi] = pts[i], [xj, yj] = pts[j]
      if ((yi > 0) !== (yj > 0) && 0 < (xj - xi) * (0 - yi) / (yj - yi) + xi) contiene = !contiene
    }
    fuori.push({ punti: pts, chiuso, area: Math.abs(ar), centro, contiene, distanza: Math.sqrt(Math.min(...pts.map((p) => p[0] * p[0] + p[1] * p[1]))) })
  }
  return fuori
}

/**
 * Il centro del volume nella sezione: il baricentro dell'anello più piccolo che contiene il punto (un braccio dentro la
 * manica: il braccio), se no del più vicino; null se non c'è niente entro 15 cm.
 */
export function centroDelVolume (tri: Float32Array, c: Xyz, n: Xyz): Xyz | null {
  const { u, v } = basePiano(n), A = anelli(taglia(triangoliVicini(tri, c, 0.18), c, n, u, v))
  if (!A.length) return null
  const dentro = A.filter((a) => a.contiene).sort((a, b) => a.area - b.area)
  const sc = dentro[0] ?? A.sort((a, b) => a.distanza - b.distanza)[0]
  if (Math.hypot(...sc.centro) > 0.15) return null
  const [x, y] = sc.centro
  return [+(c[0] + u[0] * x + v[0] * y).toFixed(4), +(c[1] + u[1] * x + v[1] * y).toFixed(4), +(c[2] + u[2] * x + v[2] * y).toFixed(4)]
}

/** L'asse dell'osso su cui sta il punto (per la fetta di traverso): dal genitore al punto, o dal collo; in su se manca. */
export const OSSO_DEL_PUNTO: Record<string, [string, string]> = {
  gomito: ['spalla', 'gomito'], polso: ['gomito', 'polso'], ginocchio: ['anca', 'ginocchio'], caviglia: ['ginocchio', 'caviglia'], punta: ['caviglia', 'punta'],
  spalla: ['spalla', 'gomito'], anca: ['anca', 'ginocchio'], palmo: ['polso', 'palmo'],
}
// le dita: ogni punto sull'osso che lo porta (cantiere: Nico 19/12 17:46)
for (const d of ['pollice', 'indice', 'medio', 'anulare', 'mignolo']) Object.assign(OSSO_DEL_PUNTO, { [`nocca_${d}`]: ['palmo', `nocca_${d}`], [`giunto2_${d}`]: [`nocca_${d}`, `giunto3_${d}`], [`giunto3_${d}`]: [`giunto2_${d}`, `apice_${d}`], [`apice_${d}`]: [`giunto3_${d}`, `apice_${d}`] })

/** La normale del palmo (lato l) dai punti della mano: nocche di indice e mignolo, palmo e nocca del medio; o null. */
export function normalePalmo (punti: Record<string, { xyz: Xyz }>, l: string): Xyz | null {
  const P = (k: string) => punti[k + l]?.xyz
  const a = P('nocca_indice'), b = P('nocca_mignolo'), c = P('nocca_medio'), p = P('palmo')
  if (!a || !b || !c || !p) return null
  const n = croce(sotto(a, b), sotto(c, p)); return Math.hypot(...n) > 1e-9 ? norma(n) : null
}

/**
 * Il centro dello SPESSORE lungo la direzione n (per palmo e nocche: nella fetta le dita si fondono in una sagoma sola,
 * ma fra dorso e palmo non sono mai unite): a metà fra la superficie più vicina da una parte e quella dall'altra, entro 5 cm.
 */
export function centroSpessore (tri: Float32Array, c: Xyz, n: Xyz): Xyz | null {
  const N = norma(n), vic = triangoliVicini(tri, c, 0.05), ts: number[] = []
  for (let f = 0; f < vic.length; f += 9) {
    const A: V = [vic[f], vic[f + 1], vic[f + 2]], e1 = sotto([vic[f + 3], vic[f + 4], vic[f + 5]], A), e2 = sotto([vic[f + 6], vic[f + 7], vic[f + 8]], A)
    const h = croce(N, e2), a = punto(e1, h); if (Math.abs(a) < 1e-12) continue
    const s0 = sotto(c, A), u = punto(s0, h) / a; if (u < 0 || u > 1) continue
    const q = croce(s0, e1), v = punto(N, q) / a; if (v < 0 || u + v > 1) continue
    const t = punto(e2, q) / a; if (Math.abs(t) < 0.05) ts.push(t)
  }
  const sotto0 = ts.filter((t) => t <= 0), sopra0 = ts.filter((t) => t > 0)
  if (!sotto0.length || !sopra0.length) return null
  const m = (Math.max(...sotto0) + Math.min(...sopra0)) / 2
  return [+(c[0] + N[0] * m).toFixed(4), +(c[1] + N[1] * m).toFixed(4), +(c[2] + N[2] * m).toFixed(4)]
}
export function assePunto (punti: Record<string, { xyz: Xyz }>, k: string): Xyz {
  const lato = k.slice(-2), b = k.replace(/_[SD]$/, ''), o = OSSO_DEL_PUNTO[b], P = (n: string) => punti[n]?.xyz
  const a = o && P(o[0] + lato), z = o && P(o[1] + lato)
  if (a && z && (a[0] !== z[0] || a[1] !== z[1] || a[2] !== z[2])) return norma(sotto(z, a))
  const sS = P('spalla_S'), sD = P('spalla_D'), p = P(k)
  if (sS && sD && p) { const d = sotto(p, [(sS[0] + sD[0]) / 2, (sS[1] + sD[1]) / 2, (sS[2] + sD[2]) / 2]); if (Math.hypot(...d) > 1e-6) return norma(d) }
  return [0, 1, 0]
}

/** I tre piani delle fette attorno a un punto: di traverso all'osso, sagittale e frontale (lungo l'osso). */
export function pianiFette (asse: Xyz) {
  const b: V = asse[1] < 0 ? [-asse[0], -asse[1], -asse[2]] : [...asse]
  let L: V = sotto([1, 0, 0], [b[0] * b[0], b[1] * b[0], b[2] * b[0]])
  if (Math.hypot(...L) < 1e-3) L = [0, 0, 1]
  L = norma(L)
  const F = norma(croce(L, b))   // il davanti del personaggio
  return {
    trasversale: { n: b, u: L, v: F, su: 'davanti ↑' },
    sagittale: { n: L, u: F, v: b, su: 'davanti →' },
    frontale: { n: F, u: L, v: b, su: 'sx del personaggio →' },
  }
}
export type NomePiano = keyof ReturnType<typeof pianiFette>
