// LA BAMBOLA DI RIFERIMENTO (funzioni pure; cantiere: RIF-0001 donna, RIF-0002 v2 uomo, Nico 19-20/12). Un file RIF
// (rif-*.json: pezzi P01-P66 con vertici e triangoli in base64, giunti G01-G65; metri, Z in su, faccia verso -Y) diventa
// una bambola nelle coordinate del Banco (glTF: Y in su, faccia verso +Z), coi gruppi rigidi (testa, petto, vita, bacino,
// e per lato spalla, braccio, gomito, avambraccio, polso, mano, coscia, ginocchio, stinco, piede), il loro perno (giunto
// col genitore), volume e baricentro, e i punti di riferimento a riposo (gli stessi dello scheletro del modello).
import * as THREE from 'three'

/** Il file RIF come lo scrive lo script dei riferimenti (thread «modelli base»). */
export interface FileRif {
  codice: string; versione: number; nome: string; licenza?: string; fonte?: string; unita?: string; assi?: string; altezza_m: number
  pezzi: { codice: string; nome: string; v: string; t: string }[]
  giunti: { codice: string; padre: string; figlio: string; centro: [number, number, number] }[]
}

export type Xyz = [number, number, number]
export interface PezzoRif { codice: string; nome: string; gruppo: string; pos: Float32Array; idx: Uint16Array | Uint32Array; vol: number; c: Xyz }
export interface GruppoRif { vol: number; c: Xyz; perno: Xyz }
export interface Rif {
  codice: string; versione: number; nome: string; altezza: number; pezzi: PezzoRif[]; gruppi: Record<string, GruppoRif>
  /** il centro del giunto col genitore, per nome del pezzo figlio (per le dita: indice_2_S → giunto fra 1ª e 2ª falange) */
  giuntoDi: Record<string, Xyz>
}

/** Bambola: Z su, faccia -Y → Banco (glTF): Y su, faccia +Z. */
export const daRif = (x: number, y: number, z: number): Xyz => [x, z, -y]

/** Il giunto che fa da perno a ogni gruppo (quello col genitore), codici dei giunti di RIF-0001 (uguali in RIF-0002). */
export const GIUNTO_GRUPPO: Record<string, string> = { vita: 'G01', petto: 'G04', testa: 'G07', spalla_S: 'G08', spalla_D: 'G09', braccio_S: 'G16', braccio_D: 'G17', gomito_S: 'G18', gomito_D: 'G19', avambraccio_S: 'G20', avambraccio_D: 'G21', polso_S: 'G22', polso_D: 'G23', mano_S: 'G24', mano_D: 'G25', coscia_S: 'G02', coscia_D: 'G03', ginocchio_S: 'G05', ginocchio_D: 'G06', stinco_S: 'G10', stinco_D: 'G11', piede_S: 'G14', piede_D: 'G15' }

/** Il gruppo rigido di un pezzo dal suo nome (le dita e il palmo vanno con la mano). */
export function gruppoDi (nome: string): string {
  if (['testa', 'petto', 'vita', 'bacino'].includes(nome)) return nome
  const l = nome.slice(-1)
  for (const [p, g] of [['sfera_clavicola', 'spalla'], ['spalla', 'spalla'], ['braccio', 'braccio'], ['gomito', 'gomito'], ['avambraccio', 'avambraccio'], ['sfera_polso', 'polso'], ['coscia', 'coscia'], ['ginocchio', 'ginocchio'], ['stinco', 'stinco'], ['piede', 'piede']]) if (nome.startsWith(p)) return `${g}_${l}`
  return `mano_${l}`
}

/** La catena dei gruppi: il figlio segue il genitore. */
export const PADRE: Record<string, string> = { vita: 'bacino', petto: 'vita', testa: 'petto' }
for (const l of ['S', 'D']) for (const [a, b] of [['petto', 'spalla'], ['spalla', 'braccio'], ['braccio', 'gomito'], ['gomito', 'avambraccio'], ['avambraccio', 'polso'], ['polso', 'mano'], ['bacino', 'coscia'], ['coscia', 'ginocchio'], ['ginocchio', 'stinco'], ['stinco', 'piede']]) {
  PADRE[`${b}_${l}`] = a === 'petto' || a === 'bacino' ? a : `${a}_${l}`
}
const profondita = (g: string): number => PADRE[g] ? 1 + profondita(PADRE[g]) : 0
export const ordineCatena = (nomi: string[]) => [...nomi].sort((a, b) => profondita(a) - profondita(b))

/** Il punto dello scheletro → il gruppo della bambola che lo porta. */
export const PUNTO_GRUPPO: Record<string, string> = { cima: 'testa', testa: 'testa', naso: 'testa' }
for (const l of ['S', 'D']) Object.assign(PUNTO_GRUPPO, { [`spalla_${l}`]: `braccio_${l}`, [`gomito_${l}`]: `gomito_${l}`, [`polso_${l}`]: `polso_${l}`, [`anca_${l}`]: `coscia_${l}`, [`ginocchio_${l}`]: `ginocchio_${l}`, [`caviglia_${l}`]: `piede_${l}`, [`collopiede_${l}`]: `piede_${l}`, [`punta_${l}`]: `piede_${l}` })

const b64 = (s: string) => { const r = atob(s), u = new Uint8Array(r.length); for (let i = 0; i < r.length; i++) u[i] = r.charCodeAt(i); return u.buffer }

function volumeEBaricentro (pos: Float32Array, idx: ArrayLike<number>): { vol: number; c: Xyz } {
  let V = 0; const c = [0, 0, 0]
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i] * 3, b = idx[i + 1] * 3, d = idx[i + 2] * 3
    const v = (pos[a] * (pos[b + 1] * pos[d + 2] - pos[b + 2] * pos[d + 1]) - pos[a + 1] * (pos[b] * pos[d + 2] - pos[b + 2] * pos[d]) + pos[a + 2] * (pos[b] * pos[d + 1] - pos[b + 1] * pos[d])) / 6
    V += v; for (let k = 0; k < 3; k++) c[k] += v * (pos[a + k] + pos[b + k] + pos[d + k]) / 4
  }
  return { vol: Math.abs(V), c: (Math.abs(V) > 1e-12 ? c.map((x) => x / V) : [0, 0, 0]) as Xyz }
}

/** Legge e controlla un file RIF (lancia Error col perché, in italiano). */
export function leggiRif (x: unknown): Rif {
  const d = x as FileRif, no = (t: string) => new Error(`Bambola di riferimento: ${t}`)
  if (!d || typeof d !== 'object' || typeof d.codice !== 'string' || !/^RIF-\d{4}$/.test(d.codice)) throw no('manca il codice RIF-0000')
  if (!Array.isArray(d.pezzi) || d.pezzi.length < 20 || d.pezzi.length > 500 || !Array.isArray(d.giunti)) throw no('pezzi o giunti mancanti')
  if (!(d.altezza_m > 0.3 && d.altezza_m < 5)) throw no('altezza fuori misura')
  const G = new Map(d.giunti.map((g) => [g.codice, g]))
  const pezzi: PezzoRif[] = [], gruppi: Record<string, GruppoRif> = {}, somma: Record<string, { vol: number; c: number[] }> = {}
  for (const p of d.pezzi) {
    if (typeof p?.nome !== 'string' || typeof p.v !== 'string' || typeof p.t !== 'string') throw no(`pezzo ${p?.codice ?? '?'} incompleto`)
    let v0: Float32Array, idx: Uint16Array
    try { v0 = new Float32Array(b64(p.v)); idx = new Uint16Array(b64(p.t)) } catch { throw no(`pezzo ${p.nome}: dati illeggibili`) }
    if (v0.length % 3 || idx.length % 3 || idx.some((i) => i * 3 >= v0.length)) throw no(`pezzo ${p.nome}: triangoli fuori dai vertici`)
    const pos = new Float32Array(v0.length); for (let i = 0; i < v0.length; i += 3) pos.set(daRif(v0[i], v0[i + 1], v0[i + 2]), i)
    const g = gruppoDi(p.nome), m = volumeEBaricentro(pos, idx)
    pezzi.push({ codice: p.codice, nome: p.nome, gruppo: g, pos, idx, ...m })
    const s = somma[g] ??= { vol: 0, c: [0, 0, 0] }; s.vol += m.vol; for (let k = 0; k < 3; k++) s.c[k] += m.c[k] * m.vol
  }
  for (const [g, s] of Object.entries(somma)) {
    const c = s.c.map((q) => q / (s.vol || 1)) as Xyz, gi = GIUNTO_GRUPPO[g] && G.get(GIUNTO_GRUPPO[g])
    if (GIUNTO_GRUPPO[g] && !gi) throw no(`manca il giunto ${GIUNTO_GRUPPO[g]} del gruppo ${g}`)
    gruppi[g] = { vol: s.vol, c, perno: gi ? daRif(...gi.centro) : c.slice() as Xyz }
  }
  for (const g of ['testa', 'petto', 'vita', 'bacino', 'mano_S', 'mano_D', 'piede_S', 'piede_D', 'coscia_S', 'coscia_D', 'braccio_S', 'braccio_D']) if (!gruppi[g]) throw no(`manca il gruppo ${g}`)
  const nomeDi = new Map(d.pezzi.map((p) => [p.codice, p.nome])), giuntoDi: Record<string, Xyz> = {}
  for (const g of d.giunti) { const n = nomeDi.get(g.figlio); if (n && Array.isArray(g.centro) && g.centro.length === 3) giuntoDi[n] = daRif(...g.centro) }
  return { codice: d.codice, versione: Number(d.versione) || 1, nome: String(d.nome ?? d.codice), altezza: d.altezza_m, pezzi, gruppi, giuntoDi }
}

const vertici = (r: Rif, g: string): Xyz[] => r.pezzi.filter((p) => p.gruppo === g).flatMap((p) => { const o: Xyz[] = []; for (let i = 0; i < p.pos.length; i += 3) o.push([p.pos[i], p.pos[i + 1], p.pos[i + 2]]); return o })
const quattro = (v: Xyz): Xyz => v.map((x) => +x.toFixed(4)) as Xyz

/** I punti dello scheletro sulla bambola a riposo (come il cantiere, Nico 19/12 15:04-18:06). */
export function puntiBambola (r: Rif): Record<string, Xyz> {
  const G = r.gruppi, P: Record<string, Xyz> = {}, testa = vertici(r, 'testa')
  const ymax = Math.max(...testa.map((v) => v[1])), ymin = Math.min(...testa.map((v) => v[1]))
  P.cima = testa.reduce((a, v) => (v[1] > a[1] ? v : a))
  P.testa = G.testa.c
  // il viso della bambola è liscio: il naso è alla quota della punta di un naso vero (40% da mento a sommità), sulla linea di mezzo
  const yN = ymin + (ymax - ymin) * 0.4, fascia = testa.filter((v) => Math.abs(v[0]) < 0.012 && Math.abs(v[1] - yN) < (ymax - ymin) * 0.04)
  P.naso = (fascia.length ? fascia : testa).reduce((a, v) => (v[2] > a[2] ? v : a))
  for (const l of ['S', 'D']) {
    P[`spalla_${l}`] = G[`braccio_${l}`].perno; P[`gomito_${l}`] = G[`gomito_${l}`].c; P[`polso_${l}`] = G[`polso_${l}`].c
    P[`anca_${l}`] = G[`coscia_${l}`].perno; P[`ginocchio_${l}`] = G[`ginocchio_${l}`].c; P[`caviglia_${l}`] = G[`piede_${l}`].perno
    P[`collopiede_${l}`] = G[`piede_${l}`].c
    const pd = vertici(r, `piede_${l}`), y0 = Math.min(...pd.map((v) => v[1]))
    P[`punta_${l}`] = pd.filter((v) => v[1] < y0 + 0.03).reduce((a, v) => (v[2] > a[2] ? v : a))
  }
  return Object.fromEntries(Object.entries(P).map(([k, v]) => [k, quattro(v)]))
}

const V3 = (a: Xyz) => new THREE.Vector3().fromArray(a)
const allinea = (q: THREE.Quaternion, dRif: THREE.Vector3, dMod: THREE.Vector3) => { const a = dRif.clone().applyQuaternion(q).normalize(), b = dMod.clone().normalize(); return a.lengthSq() && b.lengthSq() ? new THREE.Quaternion().setFromUnitVectors(a, b).multiply(q) : q.clone() }
export function telaio (lat: THREE.Vector3, su: THREE.Vector3) { const x = lat.clone().normalize(), z = new THREE.Vector3().crossVectors(x, su).normalize(), y = new THREE.Vector3().crossVectors(z, x); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)) }

/**
 * La rotazione di ogni gruppo per portare le ossa della bambola su quelle dello scheletro del modello: bacino e petto dai
 * loro telai (anche e spalle), ogni arto lungo il suo osso, a catena. Senza scheletro (M null) tutto a riposo.
 */
export function posaDaScheletro (r: { gruppi: Record<string, unknown> }, R: Record<string, Xyz>, M: Record<string, Xyz> | null): Record<string, THREE.Quaternion> {
  const q: Record<string, THREE.Quaternion> = {}
  if (!M) { for (const g of Object.keys(r.gruppi)) q[g] = new THREE.Quaternion(); return q }
  const mid = (a: Xyz, b: Xyz) => V3(a).add(V3(b)).multiplyScalar(0.5), d = (P: Record<string, Xyz>, a: string, b: string) => V3(P[b]).sub(V3(P[a])), ok = (...k: string[]) => k.every((x) => M[x])
  const tel = (P: Record<string, Xyz>) => ({ bac: telaio(d(P, 'anca_D', 'anca_S'), mid(P.anca_S, P.anca_D).sub(mid(P.spalla_S, P.spalla_D)).negate()), pet: telaio(d(P, 'spalla_D', 'spalla_S'), mid(P.spalla_S, P.spalla_D).sub(mid(P.anca_S, P.anca_D))) })
  const tR = tel(R), tM = ok('anca_S', 'anca_D', 'spalla_S', 'spalla_D') ? tel(M) : tR
  q.bacino = tM.bac.clone().multiply(tR.bac.clone().invert()); q.petto = tM.pet.clone().multiply(tR.pet.clone().invert()); q.vita = q.bacino.clone().slerp(q.petto, 0.5)
  const collo = (P: Record<string, Xyz>) => mid(P.spalla_S, P.spalla_D)
  q.testa = M.cima && ok('spalla_S', 'spalla_D') ? allinea(q.petto, V3(R.cima).sub(collo(R)), V3(M.cima).sub(collo(M))) : q.petto.clone()
  for (const l of ['_S', '_D']) {
    const osso = (padre: THREE.Quaternion, a: string, b: string) => ok(a + l, b + l) ? allinea(padre, d(R, a + l, b + l), d(M, a + l, b + l)) : padre.clone()
    q['spalla' + l] = q.petto.clone()
    q['braccio' + l] = q['gomito' + l] = osso(q.petto, 'spalla', 'gomito')
    q['avambraccio' + l] = q['polso' + l] = q['mano' + l] = osso(q['braccio' + l], 'gomito', 'polso')
    q['coscia' + l] = q['ginocchio' + l] = osso(q.bacino, 'anca', 'ginocchio')
    q['stinco' + l] = osso(q['coscia' + l], 'ginocchio', 'caviglia')
    q['piede' + l] = osso(q['stinco' + l], 'caviglia', 'punta')
  }
  return q
}

/** A catena: il perno del figlio resta dove lo porta il padre. Per ogni gruppo rotazione e posizione del perno. */
export function trasformi (r: Rif, q: Record<string, THREE.Quaternion>): Record<string, { q: THREE.Quaternion; pos: THREE.Vector3 }> {
  const T: Record<string, { q: THREE.Quaternion; pos: THREE.Vector3 }> = {}
  for (const g of ordineCatena(Object.keys(r.gruppi))) {
    const perno = V3(r.gruppi[g].perno), pa = PADRE[g]
    const pos = pa && T[pa] ? perno.clone().sub(V3(r.gruppi[pa].perno)).applyQuaternion(T[pa].q).add(T[pa].pos) : perno
    T[g] = { q: q[g] ?? new THREE.Quaternion(), pos }
  }
  return T
}

/** Un punto della bambola a riposo (del gruppo g) portato dalla posa. */
export const aMondo = (r: Rif, T: ReturnType<typeof trasformi>, g: string, p: Xyz) => V3(p).sub(V3(r.gruppi[g].perno)).applyQuaternion(T[g].q).add(T[g].pos)
