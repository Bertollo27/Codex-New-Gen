// GLI STRATI E I GUSCI DEL MODELLO (cantiere: Nico 19/12 19:36 mappa degli strati, 23:08 gusci; 20/12 01:38 fase
// «Strati»). Con la bambola tarata dentro il modello ogni punto sa quanto sta fuori dal corpo: distanza con segno dal
// vertice della bambola più vicino, lungo la sua normale → strato (dentro, pelle, aderente, imbottito, largo). Ogni
// triangolo va nello strato della maggioranza dei suoi punti (a parità il più interno); i triangoli dello stesso strato
// che si toccano fanno un guscio, col nome dallo strato e dalla zona del corpo; sotto i 600 triangoli sono «frammenti».
// Funzioni pure: superficie del modello e bambola nello spezzato in, strati e gusci fuori.
import * as THREE from 'three'
import type { Superficie } from '../colore/superficie.ts'
import type { Xyz } from '../bambola/rif.ts'

export const STRATI = [
  { id: 'dentro', nome: 'dentro il manichino', max: -0.01 },
  { id: 'pelle', nome: 'pelle', max: 0.015 },
  { id: 'aderente', nome: 'aderente', max: 0.04 },
  { id: 'imbottito', nome: 'imbottito o armatura', max: 0.1 },
  { id: 'largo', nome: 'largo o accessorio', max: Infinity }
] as const
export type IdStrato = typeof STRATI[number]['id']
export const COLORE_STRATO: Record<IdStrato, [number, number, number]> = { dentro: [0.85, 0.1, 0.1], pelle: [0.96, 0.75, 0.6], aderente: [0.98, 0.82, 0.2], imbottito: [0.2, 0.55, 0.95], largo: [0.6, 0.3, 0.8] }
/** La distanza di un punto senza bambola vicina (oltre 6 cm): largo. */
export const LONTANO = 0.1
/** Sotto questi triangoli un guscio va nei frammenti del suo strato. */
export const MINIMO_GUSCIO = 600
export const NESSUNA_ZONA = 255

const stratoDi = (d: number) => STRATI.findIndex((s) => d < s.max)

/** La bambola come nuvola di punti con normale e gruppo, e il più vicino a un punto (griglia di 2,5 cm, entro 6 cm). */
export interface NuvolaBambola { V: ArrayLike<number>; N: ArrayLike<number>; G: string[]; vicino: (x: number, y: number, z: number) => number }

export interface Strati {
  /** distanza con segno di ogni punto saldato dalla bambola (metri; LONTANO dove la bambola è lontana) */
  distanze: Float32Array
  /** gruppo della bambola più vicino a ogni punto (indice in gruppi, NESSUNA_ZONA se lontano) */
  zone: Uint8Array
  gruppi: string[]
  /** lo strato di ogni triangolo (indice in STRATI) */
  strati: Uint8Array
  /** percentuale dei triangoli per strato, e per gruppo della bambola */
  percentuali: Record<string, number>
  perPezzo: Record<string, Record<string, number>>
}

/** Misura gli strati di tutta la superficie dalla bambola. */
export function misuraStrati (s: Superficie, b: NuvolaBambola): Strati {
  const distanze = new Float32Array(s.nv).fill(LONTANO), zone = new Uint8Array(s.nv).fill(NESSUNA_ZONA), gruppi = [...new Set(b.G)].sort(), gi = new Map(gruppi.map((g, i) => [g, i]))
  const P = s.punti, { V, N } = b
  for (let v = 0; v < s.nv; v++) {
    const x = P[v * 3], y = P[v * 3 + 1], z = P[v * 3 + 2], q = b.vicino(x, y, z); if (q < 0) continue
    const dx = x - V[q * 3], dy = y - V[q * 3 + 1], dz = z - V[q * 3 + 2], sg = dx * N[q * 3] + dy * N[q * 3 + 1] + dz * N[q * 3 + 2]
    distanze[v] = Math.sign(sg || 1) * Math.sqrt(dx * dx + dy * dy + dz * dz); zone[v] = gi.get(b.G[q])!
  }
  const strati = new Uint8Array(s.nt), conta = new Array(STRATI.length).fill(0), per: Record<string, number[]> = {}
  for (let f = 0; f < s.nt; f++) {
    const a = stratoDi(distanze[s.sald[f * 3]]), bb = stratoDi(distanze[s.sald[f * 3 + 1]]), c = stratoDi(distanze[s.sald[f * 3 + 2]])
    const st = a === bb || a === c ? a : bb === c ? bb : Math.min(a, bb, c); strati[f] = st; conta[st]++
    const zz = zone[s.sald[f * 3]]; if (zz !== NESSUNA_ZONA) (per[gruppi[zz]] ??= new Array(STRATI.length).fill(0))[st]++
  }
  const pc = (n: number[]) => { const t = n.reduce((x, y) => x + y, 0) || 1; return Object.fromEntries(STRATI.map((x, i) => [x.id, +(100 * n[i] / t).toFixed(1)])) }
  return { distanze, zone, gruppi, strati, percentuali: pc(conta), perPezzo: Object.fromEntries(Object.entries(per).map(([g, n]) => [g, pc(n)])) }
}

export interface Guscio { nome: string; strato: IdStrato; zona: string | null; triangoli: number; frammenti?: boolean; acceso: boolean }
export interface Gusci { guscio: Uint16Array; gusci: Guscio[] }

const NOMI_ZONA: Record<string, string> = { testa: 'testa', petto: 'busto', vita: 'vita', bacino: 'bacino', braccio: 'braccio', avambraccio: 'avambraccio', mano: 'mano', coscia: 'coscia', stinco: 'gamba', piede: 'piede', spalla: 'spalla', gomito: 'gomito', polso: 'polso', ginocchio: 'ginocchio' }
export function nomeZona (g: string | null): string {
  if (!g) return 'staccato'
  if (g.startsWith('vicino:')) return 'vicino a ' + nomeZona(g.slice(7))
  const b = g.replace(/_[SD]$/, ''), l = g.endsWith('_S') ? ' sx' : g.endsWith('_D') ? ' dx' : ''
  return (NOMI_ZONA[b] ?? b) + l
}

/** La zona del corpo il cui osso passa più vicino al punto c (per i gusci lontani dalla bambola). */
export function ossoVicino (P0: Record<string, Xyz>, c: THREE.Vector3): string | null {
  const P: Record<string, Xyz> = { ...P0 }, m = (a: Xyz, b: Xyz): Xyz => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2]
  if (P.anca_S && P.anca_D) P.mA = m(P.anca_S, P.anca_D); if (P.spalla_S && P.spalla_D) P.mS = m(P.spalla_S, P.spalla_D)
  const O: [string, string, string][] = [['testa', 'mS', 'cima'], ['petto', 'mS', 'mA'], ['bacino', 'mA', 'mA']]
  for (const l of ['_S', '_D']) O.push(['braccio' + l, 'spalla' + l, 'gomito' + l], ['avambraccio' + l, 'gomito' + l, 'polso' + l], ['mano' + l, 'polso' + l, 'palmo' + l], ['coscia' + l, 'anca' + l, 'ginocchio' + l], ['stinco' + l, 'ginocchio' + l, 'caviglia' + l], ['piede' + l, 'caviglia' + l, 'punta' + l])
  let best: string | null = null, bd = Infinity; const seg = new THREE.Line3(), q = new THREE.Vector3()
  for (const [g, a, b] of O) { if (!P[a] || !P[b]) continue; seg.set(new THREE.Vector3(...P[a]), new THREE.Vector3(...P[b])); seg.closestPointToPoint(c, true, q); const d = q.distanceTo(c); if (d < bd) { bd = d; best = g } }
  return best
}

/** Divide ogni strato in gusci: triangoli dello stesso strato che condividono un punto saldato. */
export function calcolaGusci (s: Superficie, st: Strati, scheletro: Record<string, Xyz>): Gusci {
  const par = new Int32Array(s.nt).map((_, i) => i), trova = (x: number) => { while (par[x] !== x) { par[x] = par[par[x]]; x = par[x] } return x }
  const primo = new Map<number, number>()
  for (let f = 0; f < s.nt; f++) for (let k = 0; k < 3; k++) {
    const key = s.sald[f * 3 + k] * 8 + st.strati[f], o = primo.get(key)
    if (o === undefined) primo.set(key, f); else { const ra = trova(o), rb = trova(f); if (ra !== rb) par[ra] = rb }
  }
  const comp = new Map<number, number[]>(); for (let f = 0; f < s.nt; f++) { const r = trova(f); let c = comp.get(r); if (!c) comp.set(r, (c = [])); c.push(f) }
  const lista: { st: number; zona: string | null; tri: number[]; frammenti?: boolean }[] = [], frammenti = new Map<number, number[]>()
  for (const tri of comp.values()) {
    const sti = st.strati[tri[0]]
    if (tri.length < MINIMO_GUSCIO) { let fr = frammenti.get(sti); if (!fr) frammenti.set(sti, (fr = [])); for (const f of tri) fr.push(f); continue }
    const voti = new Map<number, number>(); for (let n = 0; n < tri.length; n += 7) { const z = st.zone[s.sald[tri[n] * 3]]; voti.set(z, (voti.get(z) ?? 0) + 1) }
    const zz = [...voti].sort((a, b) => b[1] - a[1])[0][0]
    let zona: string | null = zz === NESSUNA_ZONA ? null : st.gruppi[zz]
    if (!zona) {
      const c = new THREE.Vector3(); let k = 0
      for (let n = 0; n < tri.length; n += 11) { const v = s.sald[tri[n] * 3]; c.x += s.punti[v * 3]; c.y += s.punti[v * 3 + 1]; c.z += s.punti[v * 3 + 2]; k++ }
      const o = ossoVicino(scheletro, c.multiplyScalar(1 / k)); zona = o ? 'vicino:' + o : null
    }
    lista.push({ st: sti, zona, tri })
  }
  for (const [sti, tri] of frammenti) lista.push({ st: sti, zona: null, tri, frammenti: true })
  // dal più interno al più largo, dentro lo strato dal più grande
  lista.sort((a, b) => a.st - b.st || b.tri.length - a.tri.length)
  const guscio = new Uint16Array(s.nt), conta = new Map<string, number>(), gusci: Guscio[] = []
  lista.forEach((x, i) => {
    const nomeSt = STRATI[x.st].nome, base = x.frammenti ? `${nomeSt} · frammenti` : `${nomeSt} · ${nomeZona(x.zona)}`, n = (conta.get(base) ?? 0) + 1; conta.set(base, n)
    for (const f of x.tri) guscio[f] = i
    gusci.push({ nome: n > 1 ? `${base} ${n}` : base, strato: STRATI[x.st].id, zona: x.zona, triangoli: x.tri.length, ...(x.frammenti ? { frammenti: true } : {}), acceso: true })
  })
  return { guscio, gusci }
}
