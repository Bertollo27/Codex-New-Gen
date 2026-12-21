// LA TARATURA DELLA GROSSEZZA (cantiere: Nico 19/12 19:36-19:55, 23:04). La bambola è proporzionata ma non grossa quanto
// il modello. Per ogni pezzo si tagliano 3 fette di traverso all'osso dentro il pezzo della bambola e, in 12 diametri, si
// confronta il modello con la bambola. Il vestito può solo aggiungere spessore e il corpo deve stare DENTRO il modello in
// tutte le direzioni: fattore = 5° percentile dei rapporti (petto: solo da fianco a fianco, il seno allunga il davanti).
// Il pezzo si sposta verso il centro del modello (direzioni strette). Poi: pezzi senza misure dai vicini, sfere e mani
// dal più stretto dei vicini, piede non più grosso dello stinco, vita non più grossa di bacino e petto; tre giri di
// affinamento (dove la bambola esce dal modello il pezzo si sposta dentro o si sfina); simmetria fra i lati (Nico 23:04:
// vale il lato più in proporzione col resto). Funzioni pure: triangoli del modello in, grossezza per gruppo fuori.
import * as THREE from 'three'
import type { Rif, Xyz } from './rif.ts'
import { catenaTarata, ossoScala, type Grossezza, type Spezzato } from './spezzato.ts'
import type { NuvolaBambola } from '../strati/strati.ts'

export const GROSSI = ['bacino', 'vita', 'petto', 'testa', 'braccio_S', 'braccio_D', 'avambraccio_S', 'avambraccio_D', 'coscia_S', 'coscia_D', 'stinco_S', 'stinco_D', 'piede_S', 'piede_D']
export interface Taratura extends Grossezza { misure?: number; certo?: number; stimato?: boolean; daiVicini?: boolean; affinato?: number }

const V3 = (a: ArrayLike<number>) => new THREE.Vector3(a[0], a[1], a[2])

/** I triangoli (9 numeri l'uno) dei gruppi della bambola nello spezzato. */
export function triangoliBambola (r: Rif, s: Spezzato, gruppi: string[]): Float32Array {
  const out: number[] = [], w = new THREE.Vector3()
  for (const g of gruppi) {
    const x = s.gruppi[g]; if (!x) continue
    const m = new THREE.Matrix4().compose(V3(x.pos), new THREE.Quaternion().fromArray(x.q), new THREE.Vector3(1, 1, 1)).multiply(new THREE.Matrix4().setFromMatrix3(new THREE.Matrix3().fromArray(x.S).transpose())).multiply(new THREE.Matrix4().makeTranslation(-r.gruppi[g].perno[0], -r.gruppi[g].perno[1], -r.gruppi[g].perno[2]))
    for (const p of r.pezzi) if (p.gruppo === g) for (let i = 0; i < p.idx.length; i++) { const k = p.idx[i] * 3; w.set(p.pos[k], p.pos[k + 1], p.pos[k + 2]).applyMatrix4(m); out.push(w.x, w.y, w.z) }
  }
  return Float32Array.from(out)
}

/** Segmenti della fetta (piano per c di normale n) nelle coordinate (u, v) del piano, solo vicino a c. */
function segFetta (T: Float32Array, c: THREE.Vector3, n: THREE.Vector3, u: THREE.Vector3, v: THREE.Vector3, R: number): number[][] {
  const d0 = n.dot(c), seg: number[][] = [], R2 = R * R
  for (let i = 0; i < T.length; i += 9) {
    const dx = T[i] - c.x, dy = T[i + 1] - c.y, dz = T[i + 2] - c.z; if (dx * dx + dy * dy + dz * dz > R2 * 2.5) continue
    const s = [0, 3, 6].map((o) => n.x * T[i + o] + n.y * T[i + o + 1] + n.z * T[i + o + 2] - d0), pts: number[] = []
    if ((s[0] > 0) === (s[1] > 0) && (s[1] > 0) === (s[2] > 0)) continue
    for (let k = 0; k < 3; k++) {
      const k2 = (k + 1) % 3; if ((s[k] > 0) === (s[k2] > 0)) continue
      const t = s[k] / (s[k] - s[k2]), a = i + k * 3, b = i + k2 * 3, x = T[a] + (T[b] - T[a]) * t - c.x, y = T[a + 1] + (T[b + 1] - T[a + 1]) * t - c.y, z = T[a + 2] + (T[b + 2] - T[a + 2]) * t - c.z
      pts.push(x * u.x + y * u.y + z * u.z, x * v.x + y * v.y + z * v.z)
    }
    if (pts.length === 4) seg.push(pts)
  }
  return seg
}
/** Distanza dall'origine lungo (cx, cy) fino al primo segmento (o null oltre max). */
function raggio2D (seg: number[][], cx: number, cy: number, max: number): number | null {
  let best = Infinity
  for (const [ax, ay, bx, by] of seg) {
    const ex = bx - ax, ey = by - ay, den = cx * ey - cy * ex; if (Math.abs(den) < 1e-12) continue
    const t = (ax * ey - ay * ex) / den, s = (ax * cy - ay * cx) / den
    if (t > 1e-4 && s >= 0 && s <= 1 && t < best) best = t
  }
  return best <= max ? best : null
}

/** I vertici della bambola nello spezzato con normali e gruppo, e il più vicino a un punto (griglia di 2,5 cm). */
export function grigliaBambola (r: Rif, s: Spezzato): NuvolaBambola {
  const V: number[] = [], N: number[] = [], G: string[] = [], w = new THREE.Vector3(), nn = new THREE.Vector3()
  for (const [g, x] of Object.entries(s.gruppi)) {
    const m = new THREE.Matrix4().compose(V3(x.pos), new THREE.Quaternion().fromArray(x.q), new THREE.Vector3(1, 1, 1)).multiply(new THREE.Matrix4().setFromMatrix3(new THREE.Matrix3().fromArray(x.S).transpose())).multiply(new THREE.Matrix4().makeTranslation(-r.gruppi[g].perno[0], -r.gruppi[g].perno[1], -r.gruppi[g].perno[2]))
    const mn = new THREE.Matrix3().getNormalMatrix(m)
    for (const p of r.pezzi) {
      if (p.gruppo !== g) continue
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(p.pos, 3)); geo.setIndex(new THREE.BufferAttribute(p.idx, 1)); geo.computeVertexNormals()
      const na = geo.getAttribute('normal')
      for (let i = 0; i < p.pos.length / 3; i++) { w.set(p.pos[i * 3], p.pos[i * 3 + 1], p.pos[i * 3 + 2]).applyMatrix4(m); nn.fromBufferAttribute(na, i).applyMatrix3(mn).normalize(); V.push(w.x, w.y, w.z); N.push(nn.x, nn.y, nn.z); G.push(g) }
    }
  }
  const lato = 0.025, mappa = new Map<string, number[]>(), ch = (x: number, y: number, z: number) => `${Math.floor(x / lato)},${Math.floor(y / lato)},${Math.floor(z / lato)}`
  for (let q = 0; q < G.length; q++) { const k = ch(V[q * 3], V[q * 3 + 1], V[q * 3 + 2]); let l = mappa.get(k); if (!l) mappa.set(k, (l = [])); l.push(q) }
  const vicino = (x: number, y: number, z: number) => {
    const cx = Math.floor(x / lato), cy = Math.floor(y / lato), cz = Math.floor(z / lato); let best = -1, bd = 0.06 * 0.06
    for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) for (let c = -2; c <= 2; c++) for (const q of mappa.get(`${cx + a},${cy + b},${cz + c}`) ?? []) { const d = (V[q * 3] - x) ** 2 + (V[q * 3 + 1] - y) ** 2 + (V[q * 3 + 2] - z) ** 2; if (d < bd) { bd = d; best = q } }
    return best
  }
  return { V, N, G, vicino }
}

/** Le misure di un pezzo: tre fette di traverso all'osso A→B dentro il pezzo del corpo (triangoli TB0; TB = quelli da
 *  confrontare, il busto a blocco), 12 diametri modello/corpo; fattore = 5° percentile, spostamento verso il centro del
 *  modello. La usano la bambola e la pelle. */
export function misuraPezzo (TM: Float32Array, TB0: Float32Array, TB: Float32Array, A: THREE.Vector3, B: THREE.Vector3, o: { max: number; allunga: number; soloLati?: boolean; fette?: number[] }): Taratura {
  const max = o.max, n = B.clone().sub(A).normalize()
  const u = new THREE.Vector3(1, 0, 0).sub(n.clone().multiplyScalar(n.x)); if (u.lengthSq() < 1e-6) u.set(0, 0, 1).sub(n.clone().multiplyScalar(n.z)); u.normalize()
  const v = new THREE.Vector3().crossVectors(n, u)
  const L = A.distanceTo(B); let t0 = Infinity, t1 = -Infinity
  for (let i = 0; i < TB0.length; i += 3) { const t = (TB0[i] - A.x) * n.x + (TB0[i + 1] - A.y) * n.y + (TB0[i + 2] - A.z) * n.z; if (t < t0) t0 = t; if (t > t1) t1 = t }
  t0 = Math.max(t0, 0); t1 = Math.min(t1, L * o.allunga); if (!(t1 > t0)) return { f: 1, misure: 0, certo: 0, stimato: true, sposta: null }
  const rap: number[] = [], scarti: THREE.Vector3[] = []
  for (const fr of o.fette ?? [0.3, 0.5, 0.7]) {
      const c = A.clone().addScaledVector(n, t0 + (t1 - t0) * fr), sm = segFetta(TM, c, n, u, v, max), sbr = segFetta(TB, c, n, u, v, max); if (!sbr.length) continue
      // la bambola dal centro della sua fetta, il modello dal punto dello scheletro
      let cu = 0, cv = 0, lt = 0; for (const [ax, ay, bx, by] of sbr) { const w = Math.hypot(bx - ax, by - ay); cu += (ax + bx) / 2 * w; cv += (ay + by) / 2 * w; lt += w }
      cu /= lt || 1; cv /= lt || 1
      const sb = sbr.map(([ax, ay, bx, by]) => [ax - cu, ay - cv, bx - cu, by - cv]), dir: { r: number; cx: number; cy: number; s: number; lat: boolean }[] = []
      for (let k = 0; k < 12; k++) {
        const a = k / 24 * Math.PI * 2, cx = Math.cos(a), cy = Math.sin(a), m1 = raggio2D(sm, cx, cy, max), m2 = raggio2D(sm, -cx, -cy, max), b1 = raggio2D(sb, cx, cy, max), b2 = raggio2D(sb, -cx, -cy, max)
        if (m1 && m2 && b1 && b2 && b1 + b2 > 0.008) dir.push({ r: (m1 + m2) / (b1 + b2), cx, cy, s: (m1 - m2) / 2 - (b1 - b2) / 2, lat: Math.abs(cx) >= 0.8 })
      }
      if (dir.length >= 4) {
        // il centro del modello nella fetta: dalle sole direzioni strette (corpo o aderente), minimi quadrati
        const rmin = Math.min(...dir.map((x) => x.r)), tieni = dir.filter((x) => x.r <= rmin * 1.3); let a11 = 0, a12 = 0, a22 = 0, y1 = 0, y2 = 0
        for (const x of tieni) { a11 += x.cx * x.cx; a12 += x.cx * x.cy; a22 += x.cy * x.cy; y1 += x.cx * x.s; y2 += x.cy * x.s }
        const det = a11 * a22 - a12 * a12; let ox: number, oy: number
        if (Math.abs(det) > 1e-6) { ox = (a22 * y1 - a12 * y2) / det; oy = (a11 * y2 - a12 * y1) / det } else { const q = a11 + a22 || 1; ox = y1 / q; oy = y2 / q }
        scarti.push(u.clone().multiplyScalar(ox - cu).addScaledVector(v, oy - cv))
        // miglioria sul cantiere: si rimisura il modello dal suo centro, così un pezzo spostato non sembra più stretto
        const smc = sm.map(([ax, ay, bx, by]) => [ax - ox, ay - oy, bx - ox, by - oy])
        for (const x of dir) {
          const m1 = raggio2D(smc, x.cx, x.cy, max), m2 = raggio2D(smc, -x.cx, -x.cy, max), b1 = raggio2D(sb, x.cx, x.cy, max), b2 = raggio2D(sb, -x.cx, -x.cy, max)
          if (m1 && m2 && b1 && b2) x.r = (m1 + m2) / (b1 + b2)
        }
      }
      for (const x of dir) if (!o.soloLati || x.lat) rap.push(x.r)
    }
  if (rap.length < 6) return { f: 1, misure: rap.length, certo: 0, stimato: true, sposta: null }
  rap.sort((x, y) => x - y)
  const f = Math.max(0.5, Math.min(1.6, rap[Math.floor(rap.length * 0.05)])), certo = rap.filter((x) => x <= f * 1.15).length / rap.length
  let sp: Xyz | null = null
  if (scarti.length) { const m = scarti.reduce((a, x) => a.add(x), new THREE.Vector3()).multiplyScalar(1 / scarti.length); if (m.length() > 0.06) m.setLength(0.06); sp = m.toArray().map((x) => +x.toFixed(4)) as Xyz }
  return { f: +f.toFixed(3), misure: rap.length, certo: +certo.toFixed(2), stimato: false, sposta: sp }
}

/** Un giro d'affinamento: dove il corpo (nuvola) esce dal modello (un vertice del modello ogni cinque è dentro di lui),
 *  il pezzo va dentro o si sfina. Torna quanti pezzi ha mosso. */
export function affina (out: Record<string, Taratura>, b: NuvolaBambola, TM: Float32Array): number {
  const { V, N, G, vicino } = b, acc: Record<string, number[]> = {}, cen: Record<string, number[]> = {}
  for (let q = 0; q < G.length; q++) { const c = cen[G[q]] ??= [0, 0, 0, 0]; c[0] += V[q * 3]; c[1] += V[q * 3 + 1]; c[2] += V[q * 3 + 2]; c[3]++ }
  for (let i = 0; i < TM.length; i += 15) {
    const x = TM[i], y = TM[i + 1], z = TM[i + 2], q = vicino(x, y, z); if (q < 0) continue
    const dx = x - V[q * 3], dy = y - V[q * 3 + 1], dz = z - V[q * 3 + 2]
    if (dx * N[q * 3] + dy * N[q * 3 + 1] + dz * N[q * 3 + 2] > -0.003) continue
    const a = acc[G[q]] ??= [0, 0, 0, 0, 0]; a[0] += dx; a[1] += dy; a[2] += dz; a[3] += Math.hypot(dx, dy, dz); a[4]++
  }
  let mossi = 0
  for (const [g, a] of Object.entries(acc)) {
    if (a[4] < 8 || !out[g]) continue
    const m = new THREE.Vector3(a[0], a[1], a[2]).multiplyScalar(1 / a[4]), ml = a[3] / a[4], c = cen[g]
    let rr = 0, k = 0; for (let q = 0; q < G.length; q += 3) if (G[q] === g) { rr += Math.hypot(V[q * 3] - c[0] / c[3], V[q * 3 + 1] - c[1] / c[3], V[q * 3 + 2] - c[2] / c[3]); k++ }
    rr = k ? rr / k : 0.05
    const sp = V3(out[g].sposta ?? [0, 0, 0]).addScaledVector(m, 0.8); if (sp.length() > 0.08) sp.setLength(0.08)
    out[g].sposta = sp.toArray().map((v) => +v.toFixed(4)) as Xyz
    const resto = Math.max(0, ml - m.length()); out[g].f = +Math.max(0.5, out[g].f * Math.max(0.85, 1 - 0.8 * resto / Math.max(0.02, rr))).toFixed(3)
    out[g].affinato = (out[g].affinato ?? 0) + 1; mossi++
  }
  return mossi
}

/** La grossezza di ogni gruppo della bambola r dentro il modello (triangoli TM) con lo scheletro M; giri = giri di affinamento. */
export function taraGrossezza (r: Rif, R: Record<string, Xyz>, M0: Record<string, Xyz>, TM: Float32Array, giri = 3): Record<string, Taratura> {
  const P: Record<string, Xyz> = { ...M0 }
  const mid = (a: Xyz, b: Xyz): Xyz => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2]
  P.mA = mid(P.anca_S, P.anca_D); P.mS = mid(P.spalla_S, P.spalla_D)
  let s = catenaTarata(r, R, M0)
  const out: Record<string, Taratura> = {}, statura = Math.max(0.5, V3(P.cima ?? P.mS).distanceTo(V3(P.caviglia_S ?? P.mA)))
  const fette: Record<string, [string, string, number]> = { bacino: ['mA', 'mS', 1], vita: ['mA', 'mS', 1], petto: ['mA', 'mS', 1], testa: ['mS', 'cima', 1] }
  for (const g of GROSSI) {
    const os = fette[g] ?? [...(ossoScala(g) ?? ['', '']), 1.05] as [string, string, number]; if (!P[os[0]] || !P[os[1]]) continue
    const busto = ['bacino', 'vita', 'petto'].includes(g)
    // il busto come un blocco (Nico 19/12 19:49): la vita snodata da sola è un raccordo stretto
    const TB0 = triangoliBambola(r, s, [g]), TB = busto ? triangoliBambola(r, s, ['bacino', 'vita', 'petto']) : TB0
    out[g] = misuraPezzo(TM, TB0, TB, V3(P[os[0]]), V3(P[os[1]]), { max: statura * (busto ? 0.25 : 0.12), allunga: os[2], soloLati: g === 'petto' })
  }
  // pezzi senza misure: dai vicini, o dal corpo intero
  const certi = GROSSI.filter((g) => out[g] && !out[g].stimato).map((g) => out[g].f).sort((a, b) => a - b), globale = certi.length ? certi[certi.length >> 1] : null
  const media = (...gg: string[]) => { const x = gg.map((k) => out[k]).filter((y) => y && !y.stimato); return x.length ? x.reduce((a, y) => a + y.f, 0) / x.length : null }
  const altro = (l: string) => (l === '_S' ? '_D' : '_S')
  for (const g of GROSSI) {
    if (!out[g]?.stimato) continue
    const l = g.slice(-2), b = g.replace(/_[SD]$/, '')
    const alt: Record<string, string[]> = { braccio: ['avambraccio' + l, 'braccio' + altro(l)], avambraccio: ['braccio' + l, 'avambraccio' + altro(l)], coscia: ['stinco' + l, 'coscia' + altro(l)], stinco: ['coscia' + l, 'stinco' + altro(l)], piede: ['stinco' + l], testa: ['petto'], bacino: ['vita'], vita: ['bacino', 'petto'], petto: ['vita'] }
    out[g].f = +(media(...(alt[b] ?? [])) ?? globale ?? out[g].f).toFixed(3)
  }
  for (const l of ['_S', '_D']) {
    const sf: Record<string, string[]> = { spalla: ['braccio' + l, 'petto'], gomito: ['braccio' + l, 'avambraccio' + l], polso: ['avambraccio' + l], mano: ['avambraccio' + l], ginocchio: ['coscia' + l, 'stinco' + l] }
    for (const [b, gg] of Object.entries(sf)) {
      const x = gg.map((k) => out[k]?.f).filter((y): y is number => !!y), sv = gg.map((k) => out[k]?.sposta).filter((y): y is Xyz => !!y)
      if (x.length) out[b + l] = { f: +Math.min(...x).toFixed(3), daiVicini: true, sposta: sv.length ? sv.reduce((a, y) => a.add(V3(y)), new THREE.Vector3()).multiplyScalar(1 / sv.length).toArray().map((v) => +v.toFixed(4)) as Xyz : null }
    }
    const pd = out['piede' + l], st = out['stinco' + l]
    if (pd && st) { pd.f = +Math.min(pd.stimato ? st.f : pd.f, st.f).toFixed(3); if (pd.stimato) pd.sposta = null }
  }
  // i tetti di vicinato, che valgono anche dopo l'affinamento (miglioria sul cantiere: lì una sfera restava grossa
  // quando braccio e avambraccio si sfinavano, e usciva dal modello)
  const tetti = () => {
    for (const l of ['_S', '_D']) {
      const sf: Record<string, string[]> = { spalla: ['braccio' + l, 'petto'], gomito: ['braccio' + l, 'avambraccio' + l], polso: ['avambraccio' + l], mano: ['avambraccio' + l], ginocchio: ['coscia' + l, 'stinco' + l], piede: ['stinco' + l] }
      for (const [b, gg] of Object.entries(sf)) { const x = gg.map((k) => out[k]?.f).filter((y): y is number => !!y); if (out[b + l] && x.length) out[b + l].f = +Math.min(out[b + l].f, ...x).toFixed(3) }
    }
    if (out.vita && out.bacino && out.petto) out.vita.f = +Math.min(out.vita.f, (out.bacino.f + out.petto.f) / 2).toFixed(3)
  }
  tetti()
  // affinamento: dove la bambola esce dal modello (un vertice del modello ogni cinque è dentro di lei), il pezzo va dentro o si sfina
  for (let giro = 0; giro < giri; giro++) {
    s = catenaTarata(r, R, M0, out)
    if (!affina(out, grigliaBambola(r, s), TM)) break
  }
  // simmetria: i pezzi doppi prendono la grossezza del lato più vicino alla mediana; lo spostamento resta di ciascuno
  const fv = Object.values(out).map((x) => x.f).sort((a, b) => a - b), fref = fv[Math.floor(fv.length / 2)] || 1
  for (const g of Object.keys(out)) {
    const d = out[g.slice(0, -2) + '_D']
    if (g.endsWith('_S') && d) { const f = Math.abs(Math.log(out[g].f / fref)) <= Math.abs(Math.log(d.f / fref)) ? out[g].f : d.f; out[g].f = d.f = f }
  }
  tetti()   // dopo la simmetria i due lati hanno gli stessi vicini: restano uguali
  for (const x of Object.values(out)) if (x.sposta) x.sposta = x.sposta.map((v) => Math.max(-0.1, Math.min(0.1, v))) as Xyz
  return out
}
