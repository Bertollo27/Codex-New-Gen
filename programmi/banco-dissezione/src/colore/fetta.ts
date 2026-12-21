// ✂ PRENDI DALLA FETTA (funzione pura, cantiere: Nico 21/12 00:59-01:02). Nella fetta uno strato staccato (mantello,
// fodera, cosciale) è un anello a sé: il clic sulla sua linea prende l'anello e lo segue di fetta in fetta (ogni 2 mm,
// sopra e sotto), finché l'anello c'è e non si fonde con un altro (la sua lunghezza salta più di 1,6 volte e di 2 cm).
// Si prendono anche i triangoli fra una fetta e l'altra, e alla fine quelli con due lati presi (tre giri).
// Il risultato è un byte per triangolo, da mettere nella scelta azzurra della fase Colore.
import type { Superficie } from './superficie.ts'

export type V3 = [number, number, number]
export interface Piano { o: V3; n: V3; u: V3; v: V3 }
export interface Opzioni { passo?: number; salto?: number; massimo?: number }
export interface Tratto { verso: 1 | -1; cm: number; fine: string }
export interface Presa { facce: Uint8Array; n: number; su: Tratto; giu: Tratto }

/** Un taglio: segmenti 2D (4 numeri), il triangolo di ognuno, gli anelli (segmenti uniti dal lato tagliato in comune). */
interface Taglio { seg: number[]; fs: number[]; comp: number[][] }

const dot = (a: V3, x: number, y: number, z: number) => a[0] * x + a[1] * y + a[2] * z

export function prendiDallaFetta (s: Superficie, P: Piano, clic: [number, number], tol: number, opz: Opzioni = {}): Presa | null {
  const passo = opz.passo ?? 0.002, salto = opz.salto ?? 1.6, massimo = opz.massimo ?? 1.2
  const X = s.punti, nt = s.nt, d0 = dot(P.n, ...P.o), Hp = new Float32Array(s.nv)
  for (let v = 0; v < s.nv; v++) Hp[v] = dot(P.n, X[v * 3], X[v * 3 + 1], X[v * 3 + 2]) - d0
  const H0 = new Float32Array(nt), H1 = new Float32Array(nt)
  for (let t = 0; t < nt; t++) { const a = Hp[s.sald[t * 3]], b = Hp[s.sald[t * 3 + 1]], c = Hp[s.sald[t * 3 + 2]]; H0[t] = Math.min(a, b, c); H1[t] = Math.max(a, b, c) }

  const taglia = (h: number, facce: ArrayLike<number>): Taglio => {
    const seg: number[] = [], fs: number[] = [], lati = new Map<number, number>(), par: number[] = []
    const trova = (x: number) => { while (par[x] !== x) { par[x] = par[par[x]]; x = par[x] } return x }
    for (let q = 0; q < facce.length; q++) {
      const f = facce[q]; if (H0[f] > h || H1[f] < h) continue
      const pts: number[] = [], ch: number[] = []
      for (let j = 0; j < 3; j++) {
        const a = s.sald[f * 3 + j], b = s.sald[f * 3 + (j + 1) % 3], sa = Hp[a] - h, sb = Hp[b] - h
        if ((sa > 0) === (sb > 0)) continue
        const w = sa / (sa - sb), x = X[a * 3] + (X[b * 3] - X[a * 3]) * w - P.o[0], y = X[a * 3 + 1] + (X[b * 3 + 1] - X[a * 3 + 1]) * w - P.o[1], z = X[a * 3 + 2] + (X[b * 3 + 2] - X[a * 3 + 2]) * w - P.o[2]
        pts.push(dot(P.u, x, y, z), dot(P.v, x, y, z)); ch.push(a < b ? a * s.nv + b : b * s.nv + a)
      }
      if (pts.length !== 4) continue
      const i = fs.length; fs.push(f); seg.push(...pts); par.push(i)
      for (const c of ch) { const o = lati.get(c); if (o === undefined) lati.set(c, i); else { const a = trova(o), b = trova(i); if (a !== b) par[a] = b } }
    }
    const comp = new Map<number, number[]>()
    for (let i = 0; i < fs.length; i++) { const r = trova(i); let c = comp.get(r); if (!c) comp.set(r, c = []); c.push(i) }
    return { seg, fs, comp: [...comp.values()] }
  }
  const lung = (T: Taglio, idx: number[]) => { let L = 0; for (const i of idx) L += Math.hypot(T.seg[i * 4 + 2] - T.seg[i * 4], T.seg[i * 4 + 3] - T.seg[i * 4 + 1]); return L }

  // 1) l'anello cliccato nella fetta del punto
  const zero: number[] = []; for (let t = 0; t < nt; t++) if (H0[t] <= 0 && H1[t] >= 0) zero.push(t)
  const T0 = taglia(0, zero); let best = -1, bd = tol * tol
  for (let i = 0; i < T0.fs.length; i++) {
    const ax = T0.seg[i * 4], ay = T0.seg[i * 4 + 1], ex = T0.seg[i * 4 + 2] - ax, ey = T0.seg[i * 4 + 3] - ay, L2 = ex * ex + ey * ey || 1e-12
    const k = Math.max(0, Math.min(1, ((clic[0] - ax) * ex + (clic[1] - ay) * ey) / L2)), dx = ax + ex * k - clic[0], dy = ay + ey * k - clic[1]
    if (dx * dx + dy * dy < bd) { bd = dx * dx + dy * dy; best = i }
  }
  if (best < 0) return null
  const preso = new Uint8Array(nt), anello0 = T0.comp.find((c) => c.includes(best))!
  for (const i of anello0) preso[T0.fs[i]] = 1

  // 2) di fetta in fetta, sopra e sotto: i triangoli entrano quando la fetta li raggiunge (ordinati a secchi, un passo per
  // secchio). L'anello continua dove si arriva camminando sul modello dentro la striscia fra le due fette, partendo dai
  // triangoli dell'anello di prima: così uno strato accostato ma staccato (fodera e mantello, un tubo dentro l'altro) resta
  // fuori anche quando è a pochi millimetri, e le superfici quasi di piatto (le calotte) si seguono lo stesso. Il cantiere
  // guardava solo la distanza nel piano (fino a 12 mm) e alla fine di uno strato saltava su quello accostato.
  const NB = viciniTriangoli(s), K = Math.ceil(massimo / passo), tratti: Tratto[] = []
  const banda = new Int32Array(nt).fill(-1), visto = new Int32Array(nt).fill(-1)
  for (const verso of [1, -1] as const) {
    const lo = verso > 0 ? H0 : H1, cnt = new Uint32Array(K + 2), passo0 = verso > 0 ? 0 : K
    const secchio = (t: number) => { const x = verso > 0 ? lo[t] : -lo[t]; return x <= 0 || x >= massimo ? -1 : Math.ceil(x / passo) }
    for (let t = 0; t < nt; t++) { const b = secchio(t); if (b >= 0) cnt[b + 1]++ }
    for (let b = 1; b < cnt.length; b++) cnt[b] += cnt[b - 1]
    const ord = new Uint32Array(cnt[K + 1]), pos = cnt.slice(); for (let t = 0; t < nt; t++) { const b = secchio(t); if (b >= 0) ord[pos[b]++] = t }
    // «fine del pezzo» = non c'è più niente da tagliare; «l'anello finisce» = c'è altro, ma non lo continua
    let attivi = zero.slice(), anello = anello0.map((i) => T0.fs[i]), Lp = lung(T0, anello0), passi = 0, fine = 'fine del pezzo'
    for (let k = 1; k <= K; k++) {
      const h = verso * k * passo, st = passo0 + k   // un segno diverso per ogni passo e ogni verso
      for (let q = cnt[k]; q < cnt[k + 1]; q++) attivi.push(ord[q])
      for (const f of attivi) banda[f] = st   // la striscia: chi tocca la fetta di prima o questa, o sta in mezzo
      const coda = anello.filter((f) => banda[f] === st); for (const f of coda) visto[f] = st
      while (coda.length) { const f = coda.pop()!; for (let j = 0; j < 3; j++) { const g = NB[f * 3 + j]; if (g >= 0 && banda[g] === st && visto[g] !== st) { visto[g] = st; coda.push(g) } } }
      const mezzo = attivi.filter((f) => visto[f] === st && (verso > 0 ? H1[f] < h : H0[f] > h))
      attivi = attivi.filter((f) => (verso > 0 ? H1[f] >= h : H0[f] <= h)); if (!attivi.length) break
      const T = taglia(h, attivi)
      // continua l'anello con più segmenti raggiunti camminando
      let presi: number[] | null = null, top = 0
      for (const c of T.comp) { let n = 0; for (const i of c) if (visto[T.fs[i]] === st) n++; if (n > top) { top = n; presi = c } }
      if (!presi) { fine = 'l\'anello finisce'; break }
      const L = lung(T, presi); if (L > Lp * salto && L - Lp > 0.02) { fine = 'si fonde con un altro strato'; break }
      for (const f of mezzo) preso[f] = 1
      anello = presi.map((i) => T.fs[i]); for (const f of anello) preso[f] = 1
      Lp = L; passi++
    }
    tratti.push({ verso, cm: +(passi * passo * 100).toFixed(1), fine })
  }

  // 3) i buchi rimasti: triangoli con almeno due vicini (per lato) presi, tre giri
  for (let g = 0; g < 3; g++) {
    const agg: number[] = []
    for (let t = 0; t < nt; t++) { if (preso[t]) continue; let c = 0; for (let j = 0; j < 3; j++) { const x = NB[t * 3 + j]; if (x >= 0 && preso[x]) c++ } if (c >= 2) agg.push(t) }
    for (const t of agg) preso[t] = 1
  }
  let n = 0; for (let t = 0; t < nt; t++) n += preso[t]
  return { facce: preso, n, su: tratti[0], giu: tratti[1] }
}

const NB_CACHE = new WeakMap<Superficie, Int32Array>()

/** Per ogni lato di ogni triangolo, il triangolo dall'altra parte (-1 = bordo), dai punti saldati. Una volta per modello. */
export function viciniTriangoli (s: Superficie): Int32Array {
  const c = NB_CACHE.get(s); if (c) return c
  const nt = s.nt, inizio = new Uint32Array(s.nv + 1)
  for (let i = 0; i < nt * 3; i++) inizio[s.sald[i] + 1]++
  for (let v = 0; v < s.nv; v++) inizio[v + 1] += inizio[v]
  const lista = new Uint32Array(nt * 3), pos = inizio.slice(0, s.nv)
  for (let i = 0; i < nt * 3; i++) lista[pos[s.sald[i]]++] = (i / 3) | 0
  const NB = new Int32Array(nt * 3).fill(-1)
  for (let t = 0; t < nt; t++) for (let j = 0; j < 3; j++) {
    const a = s.sald[t * 3 + j], b = s.sald[t * 3 + (j + 1) % 3]
    for (let q = inizio[a]; q < inizio[a + 1]; q++) {
      const u = lista[q]; if (u === t) continue
      if (s.sald[u * 3] === b || s.sald[u * 3 + 1] === b || s.sald[u * 3 + 2] === b) { NB[t * 3 + j] = u; break }
    }
  }
  NB_CACHE.set(s, NB); return NB
}
