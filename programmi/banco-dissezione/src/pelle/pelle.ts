// LA PELLE ANATOMICA (cantiere: Nico 19/12 19:53-21:24, 23:05, 20/12 01:44). La bambola fa da scheletro; sopra va una pelle
// continua (corpo MakeHuman CC0, femmina giovane media) con cursori morfologici (27 di base, meno/più) e ricette che ne
// muovono tanti insieme. La pelle segue lo scheletro del modello pezzo per pezzo (ancora sul punto, allungata lungo l'osso,
// girata come l'osso, regola delle coppie); i vertici mescolano i pezzi coi pesi di MakeHuman. Poi si adatta al modello:
// grossezza e spostamento per pezzo come la bambola, oppure i cursori che la fanno toccare il modello dove è pelle o aderente;
// e non deve MAI uscire dal disegno (Nico 20/12 01:44): uno spostamento lungo la normale la tiene dentro di 3 mm.
// Funzioni pure: file della pelle, scheletro e triangoli del modello in, posizioni e valori fuori.
import * as THREE from 'three'
import { affina, misuraPezzo, type Taratura } from '../bambola/grossezza.ts'
import { posaDaScheletro, type Xyz } from '../bambola/rif.ts'
import { ossoScala, type Grossezza } from '../bambola/spezzato.ts'
import type { NuvolaBambola } from '../strati/strati.ts'

export interface FilePelle {
  fonte: string; unita: string; n: number; v: string; i: string; gruppi: string[]; pesi_g: string; pesi_w: string
  punti: Record<string, Xyz>; morf: Record<string, { i: string; d: string }>; cursori: string[]; ricette: Record<string, Record<string, number>>
}
export interface Pelle {
  fonte: string; n: number; v0: Float32Array; idx: Uint32Array; gruppi: string[]
  /** per vertice i tre pezzi che lo muovono e i loro pesi */
  pg: Uint8Array; pw: Float32Array
  punti: Record<string, Xyz>; morf: Record<string, { i: Uint32Array; d: Float32Array }>
  cursori: string[]; ricette: Record<string, Record<string, number>>
  /** il pezzo che conta di più per ogni vertice */
  dom: Uint8Array
}
/** Quello che si sceglie e si salva della pelle di un modello. */
export interface StatoPelle {
  cur: Record<string, number>; ric: Record<string, number>; adatta: Record<string, Grossezza>
  /** spostamento lungo la normale di ogni vertice per tenerla nel disegno (metri), o null */
  corr: Float32Array | null
}

/** I cursori di lunghezza: le lunghezze le dà lo scheletro, l'adattamento non li muove. */
export const CURSORI_FERMI = ['altezza', 'maschile', 'eta', 'coscia_lunga', 'gamba_lunga', 'braccio_lungo', 'avambraccio_lungo', 'collo_lungo']
const TETTO = 1.5
const ANCORA: Record<string, string> = { bacino: 'mA', vita: 'mA', petto: 'mS', testa: 'mS', braccio: 'spalla', avambraccio: 'gomito', mano: 'polso', coscia: 'anca', stinco: 'ginocchio', piede: 'caviglia' }
const V3 = (a: ArrayLike<number>) => new THREE.Vector3(a[0], a[1], a[2])
const mezzi = (P: Record<string, Xyz>): Record<string, Xyz> => {
  const m = (a: Xyz, b: Xyz): Xyz => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2]
  return { ...P, ...(P.anca_S && P.anca_D ? { mA: m(P.anca_S, P.anca_D) } : {}), ...(P.spalla_S && P.spalla_D ? { mS: m(P.spalla_S, P.spalla_D) } : {}) }
}
const buffer = (s: string) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer }

/** Legge e controlla il file della pelle. */
export function leggiPelle (x: unknown): Pelle {
  const D = x as FilePelle, no = (t: string) => new Error(`File della pelle: ${t}`)
  if (!D || typeof D !== 'object' || !Number.isInteger(D.n) || D.n < 4 || typeof D.v !== 'string' || typeof D.i !== 'string') throw no('forma sconosciuta')
  if (!Array.isArray(D.gruppi) || !D.gruppi.length || D.gruppi.length > 64 || !D.punti?.anca_S || !D.punti?.spalla_S) throw no('pezzi o punti mancanti')
  const v0 = new Float32Array(buffer(D.v)), idx = new Uint32Array(buffer(D.i)), pg = new Uint8Array(buffer(D.pesi_g)), pw = new Float32Array(buffer(D.pesi_w))
  if (v0.length !== D.n * 3 || pg.length !== D.n * 3 || pw.length !== D.n * 3 || idx.length % 3) throw no('lunghezze sbagliate')
  for (const j of idx) if (j >= D.n) throw no('triangolo fuori dai vertici')
  for (const g of pg) if (g >= D.gruppi.length) throw no('peso su un pezzo sconosciuto')
  const morf: Pelle['morf'] = {}
  for (const [k, m] of Object.entries(D.morf ?? {})) { const i = new Uint32Array(buffer(m.i)), d = new Float32Array(buffer(m.d)); if (d.length !== i.length * 3) throw no(`forma «${k}» sbagliata`); morf[k] = { i, d } }
  const dom = new Uint8Array(D.n); for (let v = 0; v < D.n; v++) dom[v] = pg[v * 3]
  return { fonte: String(D.fonte ?? ''), n: D.n, v0, idx, gruppi: D.gruppi, pg, pw, punti: mezzi(D.punti), morf, cursori: D.cursori ?? ['muscolo', 'grasso', 'seno'], ricette: D.ricette ?? {}, dom }
}

export const statoVuoto = (): StatoPelle => ({ cur: {}, ric: {}, adatta: {}, corr: null })

/** Valore finale di ogni cursore di base = cursore + Σ peso × ricetta, con tetto ±1,5 (Nico 19/12 20:29). */
export function valoriPelle (p: Pelle, st: StatoPelle): Record<string, number> {
  const out: Record<string, number> = {}
  for (const k of p.cursori) {
    let v = st.cur[k] ?? 0
    for (const [r, pesi] of Object.entries(p.ricette)) if (pesi[k]) v += pesi[k] * (st.ric[r] ?? 0)
    out[k] = Math.max(-TETTO, Math.min(TETTO, v))
  }
  return out
}

/** Il corpo a riposo coi cursori. */
export function formaRiposo (p: Pelle, st: StatoPelle): Float32Array {
  const V = new Float32Array(p.v0)
  for (const [nome, w] of Object.entries(valoriPelle(p, st))) {
    if (!w) continue
    const M = p.morf[nome + (w < 0 ? '_meno' : '_piu')], a = Math.abs(w); if (!M) continue
    for (let k = 0; k < M.i.length; k++) { const j = M.i[k] * 3; V[j] += a * M.d[k * 3]; V[j + 1] += a * M.d[k * 3 + 1]; V[j + 2] += a * M.d[k * 3 + 2] }
  }
  return V
}

/** La trasformazione di ogni pezzo dalla pelle a riposo al modello (scheletro M), con la grossezza tarata se c'è. */
export function trasformiPelle (p: Pelle, M0: Record<string, Xyz>, adatta: Record<string, Grossezza>): Record<string, THREE.Matrix4> {
  const R = p.punti, M = mezzi(M0), q = posaDaScheletro({ gruppi: Object.fromEntries(p.gruppi.map((g) => [g, 1])) }, R, M0)
  const lung = (P: Record<string, Xyz>, a: string, b: string) => P[a] && P[b] ? V3(P[b]).distanceTo(V3(P[a])) : 0
  const rap = (a: string, b: string) => { const r = lung(R, a, b), m = lung(M, a, b); return r > 1e-6 && m > 1e-6 ? m / r : 0 }
  const kk = [rap('spalla_S', 'spalla_D'), rap('anca_S', 'anca_D'), rap('mA', 'mS')].filter(Boolean), kT = kk.length ? kk.reduce((a, b) => a + b) / kk.length : 1
  // regola delle coppie (Nico 19/12 23:05): dei pezzi doppi vale il lato più in proporzione col resto
  const tutti: Record<string, number> = {}; for (const g of p.gruppi) { const os = ossoScala(g), a = os ? rap(os[0], os[1]) : 0; if (a) tutti[g] = a }
  const vals = Object.values(tutti).sort((a, b) => a - b), ref = vals.length ? vals[Math.floor(vals.length / 2)] : kT, scelto: Record<string, number> = {}
  for (const g of Object.keys(tutti)) if (g.endsWith('_S') && tutti[g.slice(0, -2) + '_D']) { const d = g.slice(0, -2) + '_D', a = tutti[g], b = tutti[d], v = Math.abs(Math.log(a / ref)) <= Math.abs(Math.log(b / ref)) ? a : b; scelto[g] = scelto[d] = v }
  const T: Record<string, THREE.Matrix4> = {}
  for (const g of p.gruppi) {
    const b = g.replace(/_[SD]$/, ''), l = g.slice(-2), os = ossoScala(g), ad = adatta[g]
    const lungo = scelto[g] || (os ? rap(os[0], os[1]) : 0) || kT, kG = kT * (ad?.f ?? 1)
    let Sa: THREE.Matrix3
    if (!os || !R[os[0]] || !R[os[1]] || b === 'mano') Sa = new THREE.Matrix3().set(kG, 0, 0, 0, kG, 0, 0, 0, kG)
    else { const u = V3(R[os[1]]).sub(V3(R[os[0]])).normalize(), d = lungo - kG; Sa = new THREE.Matrix3().set(kG + d * u.x * u.x, d * u.x * u.y, d * u.x * u.z, d * u.y * u.x, kG + d * u.y * u.y, d * u.y * u.z, d * u.z * u.x, d * u.z * u.y, kG + d * u.z * u.z) }
    const qg = (b === 'mano' ? q['avambraccio' + l] : q[g]) ?? new THREE.Quaternion(), an = ANCORA[b] ?? 'mA', ka = an.startsWith('m') ? an : an + l
    const m4 = new THREE.Matrix4().makeRotationFromQuaternion(qg).multiply(new THREE.Matrix4().setFromMatrix3(Sa))
    const o = V3(M[ka] ?? M.mA).sub(V3(R[ka] ?? R.mA).applyMatrix4(m4)); if (ad?.sposta) o.add(V3(ad.sposta))
    m4.setPosition(o); T[g] = m4
  }
  return T
}

/** Normali dei vertici di una maglia indicizzata. */
export function normali (pos: Float32Array, idx: Uint32Array): Float32Array {
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals()
  return g.getAttribute('normal').array as Float32Array
}

/** La pelle in posa sul modello: posizioni e normali (con lo spostamento che la tiene nel disegno, se c'è). */
export function posaPelle (p: Pelle, M: Record<string, Xyz>, st: StatoPelle): { pos: Float32Array; nor: Float32Array } {
  const Vr = formaRiposo(p, st), T = trasformiPelle(p, M, st.adatta), E = p.gruppi.map((g) => T[g].elements), out = new Float32Array(p.n * 3)
  for (let v = 0; v < p.n; v++) {
    const x = Vr[v * 3], y = Vr[v * 3 + 1], z = Vr[v * 3 + 2]; let X = 0, Y = 0, Z = 0
    for (let k = 0; k < 3; k++) { const w = p.pw[v * 3 + k]; if (!w) continue; const e = E[p.pg[v * 3 + k]]; X += w * (e[0] * x + e[4] * y + e[8] * z + e[12]); Y += w * (e[1] * x + e[5] * y + e[9] * z + e[13]); Z += w * (e[2] * x + e[6] * y + e[10] * z + e[14]) }
    out[v * 3] = X; out[v * 3 + 1] = Y; out[v * 3 + 2] = Z
  }
  let nor = normali(out, p.idx)
  const c = st.corr
  if (c && c.length === p.n) { for (let v = 0; v < p.n; v++) { const f = c[v]; if (!f) continue; out[v * 3] -= f * nor[v * 3]; out[v * 3 + 1] -= f * nor[v * 3 + 1]; out[v * 3 + 2] -= f * nor[v * 3 + 2] } nor = normali(out, p.idx) }
  return { pos: out, nor }
}

/** La pelle in posa come nuvola (punti, normali, pezzo; il più vicino entro due celle di 2,5 cm), per strati e affinamento. */
export function nuvolaPelle (p: Pelle, pos: Float32Array, nor: Float32Array): NuvolaBambola {
  const cel = 0.025, grid = new Map<number, number[]>(), chiave = (a: number, b: number, c: number) => ((a + 2048) * 4096 + (b + 2048)) * 4096 + (c + 2048), G: string[] = []
  for (let v = 0; v < p.n; v++) { G.push(p.gruppi[p.dom[v]]); const k = chiave(Math.floor(pos[v * 3] / cel), Math.floor(pos[v * 3 + 1] / cel), Math.floor(pos[v * 3 + 2] / cel)); let c = grid.get(k); if (!c) grid.set(k, (c = [])); c.push(v) }
  const vicino = (x: number, y: number, z: number) => {
    const cx = Math.floor(x / cel), cy = Math.floor(y / cel), cz = Math.floor(z / cel); let best = -1, bd = Infinity
    for (const r of [1, 2]) {
      for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) for (let k = -r; k <= r; k++) {
        if (r === 2 && Math.max(Math.abs(i), Math.abs(j), Math.abs(k)) < 2) continue
        const c = grid.get(chiave(cx + i, cy + j, cz + k)); if (!c) continue
        for (const q of c) { const dx = x - pos[q * 3], dy = y - pos[q * 3 + 1], dz = z - pos[q * 3 + 2], d = dx * dx + dy * dy + dz * dz; if (d < bd) { bd = d; best = q } }
      }
      if (best >= 0) break
    }
    return best
  }
  return { V: pos, N: nor, G, vicino }
}

/** I triangoli (9 numeri l'uno) dei pezzi gg della pelle in posa. */
function triPelle (p: Pelle, pos: Float32Array, gg: string[]): Float32Array {
  const set = new Set(gg), out: number[] = []
  for (let t = 0; t < p.idx.length; t += 3) { if (!set.has(p.gruppi[p.dom[p.idx[t]]])) continue; for (let k = 0; k < 3; k++) { const j = p.idx[t + k] * 3; out.push(pos[j], pos[j + 1], pos[j + 2]) } }
  return Float32Array.from(out)
}

/** ⚖ Adatta: grossezza e spostamento per pezzo dentro il modello (triangoli TM), come la bambola, poi tre giri d'affinamento. */
export function adattaPelle (p: Pelle, M0: Record<string, Xyz>, st0: StatoPelle, TM: Float32Array): Record<string, Taratura> {
  const P = mezzi(M0), st: StatoPelle = { ...st0, adatta: {}, corr: null }, out: Record<string, Taratura> = {}
  const statura = Math.max(0.5, V3(P.cima ?? P.mS).distanceTo(V3(P.caviglia_S ?? P.mA)))
  let { pos, nor } = posaPelle(p, M0, st)
  const asse = (g: string): [string, string] | null => ['bacino', 'vita', 'petto'].includes(g) ? ['mA', 'mS'] : g === 'testa' ? ['mS', 'cima'] : ossoScala(g)
  for (const g of p.gruppi) {
    if (g.startsWith('mano')) continue
    const os = asse(g); if (!os || !P[os[0]] || !P[os[1]]) continue
    const busto = ['bacino', 'vita', 'petto'].includes(g), TB0 = triPelle(p, pos, [g]), TB = busto ? triPelle(p, pos, ['bacino', 'vita', 'petto']) : TB0
    const t = misuraPezzo(TM, TB0, TB, V3(P[os[0]]), V3(P[os[1]]), { max: statura * (busto ? 0.25 : 0.12), allunga: 1.05, soloLati: g === 'petto', fette: [0.25, 0.5, 0.75] })
    if (!t.stimato) out[g] = t
  }
  // mani come l'avambraccio; vita non più grossa della media di bacino e petto
  for (const l of ['_S', '_D']) if (out['avambraccio' + l]) out['mano' + l] = { f: out['avambraccio' + l].f, sposta: out['avambraccio' + l].sposta }
  if (out.vita && out.bacino && out.petto) out.vita.f = +Math.min(out.vita.f, (out.bacino.f + out.petto.f) / 2).toFixed(3)
  for (let giro = 0; giro < 3; giro++) {
    ({ pos, nor } = posaPelle(p, M0, { ...st, adatta: out }))
    for (const g of p.gruppi) out[g] ??= { f: 1, sposta: null }
    if (!affina(out, nuvolaPelle(p, pos, nor), TM)) break
  }
  return out
}

/** Per ogni vertice della pelle: distanza con segno della superficie del modello più interna che lo guarda (∞ se nessuna). */
function distanzePelle (p: Pelle, pos: Float32Array, nor: Float32Array, TM: Float32Array, NT: Float32Array, passo: number): Float32Array {
  const b = nuvolaPelle(p, pos, nor), s = new Float32Array(p.n).fill(Infinity)
  for (let c = 0; c < TM.length / 3; c += passo) {
    const x = TM[c * 3], y = TM[c * 3 + 1], z = TM[c * 3 + 2], q = b.vicino(x, y, z); if (q < 0) continue
    const f = Math.floor(c / 3), nx = NT[f * 3], ny = NT[f * 3 + 1], nz = NT[f * 3 + 2]
    if (nx * nor[q * 3] + ny * nor[q * 3 + 1] + nz * nor[q * 3 + 2] < 0.5) continue   // solo superfici dalla stessa parte (non l'altra gamba, non il rovescio)
    const d = (x - pos[q * 3]) * nor[q * 3] + (y - pos[q * 3 + 1]) * nor[q * 3 + 1] + (z - pos[q * 3 + 2]) * nor[q * 3 + 2]
    if (d < -0.03) continue; if (d < s[q]) s[q] = d
  }
  return s
}
/** Le normali dei triangoli del modello. */
export function normaliTriangoli (TM: Float32Array): Float32Array {
  const n = TM.length / 9, N = new Float32Array(n * 3)
  for (let f = 0; f < n; f++) {
    const i = f * 9, ux = TM[i + 3] - TM[i], uy = TM[i + 4] - TM[i + 1], uz = TM[i + 5] - TM[i + 2], vx = TM[i + 6] - TM[i], vy = TM[i + 7] - TM[i + 1], vz = TM[i + 8] - TM[i + 2]
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, l = Math.hypot(nx, ny, nz) || 1
    N[f * 3] = nx / l; N[f * 3 + 1] = ny / l; N[f * 3 + 2] = nz / l
  }
  return N
}

/**
 * ⚖ Adatta coi cursori (Nico 19/12 21:18): invece di ingrandire i pezzi si cercano i valori dei cursori di base per cui la
 * pelle tocca il modello dove è pelle o aderente (< 2 cm) e sta dentro dove esce; dove il vestito è largo resta libera. Prima
 * ogni pezzo va al centro del suo volume (solo spostamento), poi minimi quadrati sui cursori (regolarizzazione 0,25), 6 giri.
 */
export function adattaCursori (p: Pelle, M: Record<string, Xyz>, st0: StatoPelle, TM: Float32Array): { stato: StatoPelle; giri: number; usati: [string, number][] } {
  const liberi = p.cursori.filter((k) => !CURSORI_FERMI.includes(k)), cur: Record<string, number> = { ...st0.cur }
  for (const k of liberi) cur[k] = 0
  const st: StatoPelle = { cur, ric: {}, adatta: {}, corr: null }
  const ad = adattaPelle(p, M, st, TM); for (const [g, x] of Object.entries(ad)) st.adatta[g] = { f: 1, sposta: x.sposta ?? null }
  const NT = normaliTriangoli(TM); let giri = 0
  for (let giro = 0; giro < 6; giro++) {
    giri = giro + 1
    const { pos, nor } = posaPelle(p, M, st), s = distanzePelle(p, pos, nor, TM, NT, giro < 5 ? 4 : 2), T = trasformiPelle(p, M, st.adatta), E = p.gruppi.map((g) => T[g].elements)
    // bersaglio per vertice: quanto spostarsi lungo la normale, e quanto conta
    const tg = new Float32Array(p.n), pw = new Float32Array(p.n)
    for (let v = 0; v < p.n; v++) { const d = s[v]; if (!Number.isFinite(d)) continue; if (d < -0.002) { tg[v] = d - 0.002; pw[v] = 4 } else if (d < 0.02) { tg[v] = d - 0.002; pw[v] = 1 } else if (d < 0.05) { tg[v] = Math.min(d - 0.002, 0.02); pw[v] = 0.15 } }
    // colonne: spostamento lungo la normale di ogni forma (meno/più), girata come il pezzo
    const vars: { k: string; lato: string }[] = [], col: Map<number, number>[] = []
    for (const k of liberi) for (const lato of ['piu', 'meno']) {
      const F = p.morf[k + '_' + lato]; if (!F) continue; const c = new Map<number, number>()
      for (let n = 0; n < F.i.length; n++) {
        const v = F.i[n]; if (!pw[v]) continue; const dx = F.d[n * 3], dy = F.d[n * 3 + 1], dz = F.d[n * 3 + 2]; let X = 0, Y = 0, Z = 0
        for (let q = 0; q < 3; q++) { const ww = p.pw[v * 3 + q]; if (!ww) continue; const e = E[p.pg[v * 3 + q]]; X += ww * (e[0] * dx + e[4] * dy + e[8] * dz); Y += ww * (e[1] * dx + e[5] * dy + e[9] * dz); Z += ww * (e[2] * dx + e[6] * dy + e[10] * dz) }
        const a = X * nor[v * 3] + Y * nor[v * 3 + 1] + Z * nor[v * 3 + 2]; if (Math.abs(a) > 1e-6) c.set(v, a)
      }
      vars.push({ k, lato }); col.push(c)
    }
    const m = vars.length, H = Array.from({ length: m }, () => new Float64Array(m)), g = new Float64Array(m)
    for (let i = 0; i < m; i++) {
      for (const [v, a] of col[i]) g[i] += pw[v] * a * tg[v]
      for (let j = i; j < m; j++) { let h = 0; const [A, B] = col[i].size < col[j].size ? [col[i], col[j]] : [col[j], col[i]]; for (const [v, a] of A) { const b = B.get(v); if (b !== undefined) h += pw[v] * a * b } H[i][j] = H[j][i] = h }
    }
    const lam = (H.reduce((t, r, i) => t + r[i], 0) / m || 1) * 0.25
    // quanto aggiungere a ogni lato (meno/più), col valore finale dentro 0..1: Gauss-Seidel proiettato
    const x0 = vars.map(({ k, lato }) => Math.max(0, lato === 'piu' ? cur[k] : -cur[k])), x = Float64Array.from(x0)
    for (let it = 0; it < 200; it++) for (let i = 0; i < m; i++) { let r = g[i] - lam * x0[i]; for (let j = 0; j < m; j++) if (j !== i) r -= H[i][j] * (x[j] - x0[j]); x[i] = Math.max(0, Math.min(1, x0[i] + r / (H[i][i] + lam))) }
    let cambio = 0
    for (const k of liberi) {
      const pi = vars.findIndex((z) => z.k === k && z.lato === 'piu'), mi = vars.findIndex((z) => z.k === k && z.lato === 'meno')
      const nv = +Math.max(-TETTO, Math.min(TETTO, (pi >= 0 ? x[pi] : 0) - (mi >= 0 ? x[mi] : 0))).toFixed(3); cambio = Math.max(cambio, Math.abs(nv - cur[k])); cur[k] = nv
    }
    if (giro === 0) for (const k of liberi) cur[k] = +(cur[k] * 0.6).toFixed(3)   // primo passo prudente
    if (cambio < 0.02) break
  }
  const usati = Object.entries(cur).filter(([, v]) => Math.abs(v) >= 0.05).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))
  return { stato: st, giri, usati }
}

/** La griglia dei triangoli del modello (centri e normali per cella), per guardare lungo la normale della pelle. */
function grigliaModello (TM: Float32Array, cel: number) {
  const n = TM.length / 9, C = new Float32Array(n * 3), N = normaliTriangoli(TM), k = new Int32Array(n)
  let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity
  for (let f = 0; f < n; f++) {
    const i = f * 9, cx = (TM[i] + TM[i + 3] + TM[i + 6]) / 3, cy = (TM[i + 1] + TM[i + 4] + TM[i + 7]) / 3, cz = (TM[i + 2] + TM[i + 5] + TM[i + 8]) / 3
    C[f * 3] = cx; C[f * 3 + 1] = cy; C[f * 3 + 2] = cz
    x0 = Math.min(x0, cx); y0 = Math.min(y0, cy); z0 = Math.min(z0, cz); x1 = Math.max(x1, cx); y1 = Math.max(y1, cy); z1 = Math.max(z1, cz)
  }
  const nx = Math.ceil((x1 - x0) / cel) + 1, ny = Math.ceil((y1 - y0) / cel) + 1, nz = Math.ceil((z1 - z0) / cel) + 1, cella = (a: number, b: number, c: number) => (a * ny + b) * nz + c
  const conta = new Int32Array(nx * ny * nz + 1)
  for (let f = 0; f < n; f++) { k[f] = cella(Math.floor((C[f * 3] - x0) / cel), Math.floor((C[f * 3 + 1] - y0) / cel), Math.floor((C[f * 3 + 2] - z0) / cel)); conta[k[f] + 1]++ }
  for (let i = 1; i < conta.length; i++) conta[i] += conta[i - 1]
  const ord = new Int32Array(n), posz = conta.slice(0, -1); for (let f = 0; f < n; f++) ord[posz[k[f]]++] = f
  return { C, N, ord, conta, x0, y0, z0, nx, ny, nz, cel, cella }
}
/** Le superfici del modello sulla retta p + t·s (|t| ≤ lontano, entro «lato»): la più vicina dietro (entro 2 cm) e davanti. */
function lungoNormale (Gm: ReturnType<typeof grigliaModello>, px: number, py: number, pz: number, sx: number, sy: number, sz: number, lato: number, lontano: number, viste: Set<number>) {
  const { C, N, ord, conta, x0, y0, z0, nx, ny, nz, cel, cella } = Gm; viste.clear()
  let dietro = -Infinity, davanti = Infinity; const l2 = lato * lato, passo = cel * 0.5
  const D = [[0, 0, 0], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]]
  for (let s = -lontano; s <= lontano + 1e-9; s += passo) {
    const a0 = Math.floor((px + s * sx - x0) / cel), b0 = Math.floor((py + s * sy - y0) / cel), c0 = Math.floor((pz + s * sz - z0) / cel)
    for (const [da, db, dc] of D) {
      const a = a0 + da, b = b0 + db, c = c0 + dc; if (a < 0 || b < 0 || c < 0 || a >= nx || b >= ny || c >= nz) continue
      const q = cella(a, b, c); if (viste.has(q)) continue; viste.add(q)
      for (let j = conta[q]; j < conta[q + 1]; j++) {
        const f = ord[j], dx = C[f * 3] - px, dy = C[f * 3 + 1] - py, dz = C[f * 3 + 2] - pz, t = dx * sx + dy * sy + dz * sz
        if (t > lontano || t < -lontano) continue
        const ex = dx - t * sx, ey = dy - t * sy, ez = dz - t * sz; if (ex * ex + ey * ey + ez * ez > l2) continue
        if (Math.abs(N[f * 3] * sx + N[f * 3 + 1] * sy + N[f * 3 + 2] * sz) < 0.25) continue
        if (t <= 0) { if (t > dietro && t > -0.02) dietro = t } else if (t < davanti) davanti = t   // dietro solo entro 2 cm: oltre è l'altro lato dell'arto
      }
    }
  }
  return { dietro, davanti }
}

export interface Contieni { margine: number; smorza: number; gonfia: number }
export const CONTIENI: Contieni = { margine: 0.003, smorza: 0.03, gonfia: 0.03 }
export interface EsitoContieni { corr: Float32Array; primaFuori: number; dopoFuori: number; gonfiati: number; punti: number }

/**
 * Tieni la pelle nel disegno (Nico 20/12 01:44-01:45): per ogni punto della pelle si guarda il modello lungo la normale
 * (±4 cm, entro 8 mm di lato); se la pelle esce (o sta a meno del margine) si sgonfia fino al margine; se sotto un vestito
 * aderente resta un vuoto di meno di «gonfia» si gonfia fino al margine. Ogni spinta si allarga ai vicini con una campana di
 * raggio «smorza»; 4 giri lisciati, poi 2 di solo sgonfio. Mani escluse (dita troppo sottili). Torna lo spostamento lungo
 * la normale per vertice, che segue la posa.
 */
export function contieniPelle (p: Pelle, M: Record<string, Xyz>, st: StatoPelle, TM: Float32Array, par: Contieni = CONTIENI): EsitoContieni {
  const n = p.n, { pos, nor: nor0 } = posaPelle(p, M, { ...st, corr: null }); let nor = nor0
  const Gm = grigliaModello(TM, 0.01), viste = new Set<number>()
  const mano = new Uint8Array(n); for (let v = 0; v < n; v++) mano[v] = p.gruppi[p.dom[v]].startsWith('mano') ? 1 : 0
  const R = par.smorza, cel = R, mp = new Map<string, number[]>(), ch = (x: number, y: number, z: number) => Math.floor(x / cel) + ',' + Math.floor(y / cel) + ',' + Math.floor(z / cel)
  const vicini = () => { mp.clear(); for (let v = 0; v < n; v++) { const k = ch(pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]); let a = mp.get(k); if (!a) mp.set(k, (a = [])); a.push(v) } }
  const adj = Array.from({ length: n }, () => new Set<number>())
  for (let i = 0; i < p.idx.length; i += 3) { const a = p.idx[i], b = p.idx[i + 1], c = p.idx[i + 2]; adj[a].add(b).add(c); adj[b].add(a).add(c); adj[c].add(a).add(b) }
  const corr = new Float32Array(n); let gap = new Float32Array(n), primaFuori = 0, gonfiati = 0
  const misura = (soloSgonfia: boolean) => {
    const t = new Float32Array(n); let fuori = 0; gap = new Float32Array(n).fill(1)
    for (let v = 0; v < n; v++) {
      if (mano[v]) continue; const sx = nor[v * 3], sy = nor[v * 3 + 1], sz = nor[v * 3 + 2]; if (!(sx || sy || sz)) continue
      const { dietro, davanti } = lungoNormale(Gm, pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2], sx, sy, sz, 0.008, 0.04, viste), Mg = par.margine
      if (davanti < Infinity) gap[v] = davanti
      if (dietro > -Infinity) { t[v] = -dietro + Mg; fuori++ }                                   // fuori dal disegno: dentro fino al margine
      else if (davanti < Mg * 0.5) t[v] = Mg - davanti                                            // troppo attaccata
      else if (!soloSgonfia && davanti < par.gonfia && davanti > Mg * 1.5) t[v] = -(davanti - Mg)  // vuoto sotto un vestito aderente
    }
    return { t, fuori }
  }
  const campana = (t: Float32Array) => {
    vicini(); const fin = new Float32Array(n), fout = new Float32Array(n), r2 = R * R
    for (let i = 0; i < n; i++) {
      const ti = t[i]; if (!ti) continue; const xi = pos[i * 3], yi = pos[i * 3 + 1], zi = pos[i * 3 + 2], a = Math.floor(xi / cel), b = Math.floor(yi / cel), c = Math.floor(zi / cel)
      for (let da = -1; da <= 1; da++) for (let db = -1; db <= 1; db++) for (let dc = -1; dc <= 1; dc++) {
        const L = mp.get((a + da) + ',' + (b + db) + ',' + (c + dc)); if (!L) continue
        for (const j of L) {
          if (mano[j]) continue; const dx = pos[j * 3] - xi, dy = pos[j * 3 + 1] - yi, dz = pos[j * 3 + 2] - zi, d2 = dx * dx + dy * dy + dz * dz; if (d2 > r2) continue
          if (nor[i * 3] * nor[j * 3] + nor[i * 3 + 1] * nor[j * 3 + 1] + nor[i * 3 + 2] * nor[j * 3 + 2] < 0.5) continue
          const g = Math.exp(-3 * d2 / r2)
          if (ti > 0) { if (ti * g > fin[j]) fin[j] = ti * g } else { const w = Math.min(-ti * g, Math.max(0, gap[j] - par.margine)); if (w > fout[j]) fout[j] = w }
        }
      }
    }
    const F = new Float32Array(n); for (let j = 0; j < n; j++) F[j] = fin[j] > 0 ? fin[j] : -fout[j]; return F
  }
  const applica = (F: Float32Array) => { for (let v = 0; v < n; v++) { const f = F[v]; if (!f) continue; corr[v] += f; pos[v * 3] -= f * nor[v * 3]; pos[v * 3 + 1] -= f * nor[v * 3 + 1]; pos[v * 3 + 2] -= f * nor[v * 3 + 2] } nor = normali(pos, p.idx) }
  for (let giro = 0; giro < 6; giro++) {
    const solo = giro >= 4, m = misura(solo)
    let gon = 0; for (let v = 0; v < n; v++) if (m.t[v] < 0) gon++
    if (giro === 0) { primaFuori = m.fuori; gonfiati = gon }
    if (!m.fuori && (solo || !gon)) break
    const F = campana(m.t)
    if (!solo) for (let s = 0; s < 2; s++) { const G = new Float32Array(F); for (let v = 0; v < n; v++) { if (!adj[v].size) continue; let a = 0; for (const u of adj[v]) a += F[u]; G[v] = 0.5 * F[v] + 0.5 * a / adj[v].size } F.set(G) }
    applica(F)
  }
  const dopo = misura(true)
  return { corr, primaFuori, dopoFuori: dopo.fuori, gonfiati, punti: n - mano.reduce((a, b) => a + b, 0) }
}
