// LO SPEZZATO (cantiere: Nico 19/12 16:17-19:36, 23:05). La bambola di paragone portata DENTRO il modello: la stessa
// posa a catena della bambola accanto, ma ogni pezzo si allunga lungo il suo osso fino al punto dello scheletro del
// modello e di traverso prende la scala media del corpo (spalle, anche, busto) per la sua grossezza (tarata dopo, pezzo
// per pezzo). Il perno di ogni pezzo cade sul punto d'ancora del modello (anche, spalle, gomito…), se no a catena dal
// padre. Regola delle coppie (Nico 19/12 23:05): dei due lati si tiene l'allungamento più vicino alla mediana di tutti i
// pezzi, e vale per entrambi (un punto fuori posto non fa un braccio più lungo dell'altro). Funzioni pure.
import * as THREE from 'three'
import { ordineCatena, PADRE, posaDaScheletro, type Rif, type Xyz } from './rif.ts'

/** Grossezza tarata di un pezzo: fattore di traverso e spostamento verso il centro del modello (metri). */
export interface Grossezza { f: number; sposta?: Xyz | null }
/** Un pezzo dello spezzato: perno nel mondo, rotazione (x, y, z, w) e matrice di scala 3×3 (per righe) attorno al perno. */
export interface PezzoSpezzato { pos: Xyz; q: [number, number, number, number]; S: number[] }
export interface Spezzato { gruppi: Record<string, PezzoSpezzato>; traverso: number; info: Record<string, { lungo: number; traverso: number }> }

/** Il punto del modello su cui cade il perno del gruppo (mA, mS = metà delle anche e delle spalle). */
const ANCORA: Record<string, string> = { bacino: 'mA', petto: 'mS', testa: 'mS', braccio: 'spalla', avambraccio: 'gomito', coscia: 'anca', stinco: 'ginocchio', piede: 'caviglia' }
/** L'osso che dà l'allungamento del gruppo. */
export function ossoScala (g: string): [string, string] | null {
  const l = g.slice(-2), b = g.replace(/_[SD]$/, '')
  const o: Record<string, [string, string]> = { bacino: ['mA', 'mS'], vita: ['mA', 'mS'], petto: ['mA', 'mS'], testa: ['mS', 'cima'], spalla: ['spalla' + l, 'gomito' + l], braccio: ['spalla' + l, 'gomito' + l], avambraccio: ['gomito' + l, 'polso' + l], polso: ['gomito' + l, 'polso' + l], mano: ['gomito' + l, 'polso' + l], coscia: ['anca' + l, 'ginocchio' + l], stinco: ['ginocchio' + l, 'caviglia' + l], piede: ['caviglia' + l, 'punta' + l] }
  return o[b] ?? null
}
/** Le sfere (snodi) non si allungano: scala uguale in tutte le direzioni. */
const SFERE = new Set(['gomito', 'ginocchio', 'polso', 'spalla'])

const V3 = (a: Xyz) => new THREE.Vector3().fromArray(a)
const conMezzi = (P: Record<string, Xyz>): Record<string, Xyz> => {
  const m = (a: Xyz, b: Xyz): Xyz => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2]
  return { ...P, mA: m(P.anca_S, P.anca_D), mS: m(P.spalla_S, P.spalla_D) }
}
const quattro = (x: number) => +x.toFixed(4)

/** Lo spezzato della bambola r (punti a riposo R) dentro il modello (scheletro M), con la grossezza tarata se c'è. */
export function catenaTarata (r: Rif, R0: Record<string, Xyz>, M0: Record<string, Xyz>, grossezza: Record<string, Grossezza> = {}): Spezzato {
  for (const k of ['anca_S', 'anca_D', 'spalla_S', 'spalla_D']) if (!M0[k]) throw new Error(`Spezzato: manca ${k} nello scheletro`)
  const R = conMezzi(R0), M = conMezzi(M0), q = posaDaScheletro(r, R0, M0)
  const lung = (P: Record<string, Xyz>, a: string, b: string) => (P[a] && P[b] ? V3(P[b]).distanceTo(V3(P[a])) : 0)
  const rap = (a: string, b: string) => { const x = lung(R, a, b), y = lung(M, a, b); return x > 1e-6 && y > 1e-6 ? y / x : 0 }
  // scala di traverso: media di larghezza delle spalle, delle anche e del busto
  const kk = [rap('spalla_S', 'spalla_D'), rap('anca_S', 'anca_D'), rap('mA', 'mS')].filter(Boolean), kT = kk.length ? kk.reduce((a, b) => a + b) / kk.length : 1
  const tutti: Record<string, number> = {}
  for (const g of Object.keys(r.gruppi)) { const o = ossoScala(g), a = o ? rap(o[0], o[1]) : 0; if (a) tutti[g] = a }
  const vals = Object.values(tutti).sort((a, b) => a - b), ref = vals.length ? vals[Math.floor(vals.length / 2)] : kT, coppia: Record<string, number> = {}
  for (const g of Object.keys(tutti)) {
    const d = g.slice(0, -2) + '_D'
    if (g.endsWith('_S') && tutti[d]) { const a = tutti[g], b = tutti[d], v = Math.abs(Math.log(a / ref)) <= Math.abs(Math.log(b / ref)) ? a : b; coppia[g] = coppia[d] = v }
  }
  const T: Record<string, { pos: THREE.Vector3; q: THREE.Quaternion; S: THREE.Matrix3 }> = {}, out: Spezzato = { gruppi: {}, traverso: quattro(kT), info: {} }
  for (const g of ordineCatena(Object.keys(r.gruppi))) {
    const perno = V3(r.gruppi[g].perno), b = g.replace(/_[SD]$/, ''), l = g.slice(-2), o = ossoScala(g)
    const lungo = coppia[g] || (o ? rap(o[0], o[1]) : 0) || kT, kG = kT * (grossezza[g]?.f ?? 1)
    let S: THREE.Matrix3
    if (SFERE.has(b) || !o || !R[o[0]] || !R[o[1]]) S = new THREE.Matrix3().set(kG, 0, 0, 0, kG, 0, 0, 0, kG)
    else { const u = V3(R[o[1]]).sub(V3(R[o[0]])).normalize(), d = lungo - kG; S = new THREE.Matrix3().set(kG + d * u.x * u.x, d * u.x * u.y, d * u.x * u.z, d * u.y * u.x, kG + d * u.y * u.y, d * u.y * u.z, d * u.z * u.x, d * u.z * u.y, kG + d * u.z * u.z) }
    const qg = q[g] ?? new THREE.Quaternion(), anc = ANCORA[b], ka = anc && (anc.startsWith('m') ? anc : anc + l)
    let pos: THREE.Vector3
    if (ka && R[ka] && M[ka]) pos = V3(M[ka]).add(perno.clone().sub(V3(R[ka])).applyMatrix3(S).applyQuaternion(qg))
    else { const pa = PADRE[g]; pos = pa && T[pa] ? T[pa].pos.clone().add(perno.clone().sub(V3(r.gruppi[pa].perno)).applyMatrix3(T[pa].S).applyQuaternion(T[pa].q)) : perno.clone() }
    const sp = grossezza[g]?.sposta; if (sp) pos.add(V3(sp))
    T[g] = { pos, q: qg, S }
    out.gruppi[g] = { pos: pos.toArray().map(quattro) as Xyz, q: qg.toArray().map((x) => +x.toFixed(6)) as [number, number, number, number], S: S.clone().transpose().elements.map((x) => +x.toFixed(5)) }
    out.info[g] = { lungo: quattro(lungo), traverso: quattro(kG) }
  }
  return out
}

/** Dove va un punto della bambola a riposo (del gruppo g) nello spezzato. */
export function nelloSpezzato (r: Rif, s: Spezzato, g: string, p: Xyz): THREE.Vector3 {
  const x = s.gruppi[g], S = new THREE.Matrix3().fromArray(x.S).transpose()
  return V3(p).sub(V3(r.gruppi[g].perno)).applyMatrix3(S).applyQuaternion(new THREE.Quaternion().fromArray(x.q)).add(V3(x.pos))
}
