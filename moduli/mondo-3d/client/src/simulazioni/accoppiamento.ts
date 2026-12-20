// ACCOPPIAMENTO DEL MANICHINO AL MODELLO (passo 6 della strada): la logica della schermata «0 · Punti» del Banco di
// Dissezione (demo approvata da Nico il 19/12/2026) portata dentro NG come simulazione. Qui sta tutto quello che deciderà
// il back: lettura del file del modello, scheletro, punto dal clic (metà spessore o superficie), cursori, centro del
// volume nella sezione, fette a radiografia, salvataggio ufficiale e bozza, Annulla e Ripeti, fasi del filo rosso.
// SIMULAZIONE: va nel back del cantiere creature (geometria in Node; lo scheletro dalle foto con MediaPipe come
// programma esterno dal centralino) quando Nico approva la pagina.

import { simula } from './catalogo.ts'
import type {
  Fase, Fetta, GeometriaModello, IdFase, InfoModello, ModelloAperto, NotaPunto, Precisione, PuntoScheletro, Sagoma,
  Scheletro, StatoAccoppiamento, Terna,
} from '../../../forme/accoppiamento.ts'

// ---------- vettori (il back avrà gli stessi) ----------
type V = Terna
const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const add = (a: V, b: V): V => [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
const mul = (a: V, k: number): V => [a[0] * k, a[1] * k, a[2] * k]
const dot = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const cross = (a: V, b: V): V => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const len = (a: V) => Math.hypot(a[0], a[1], a[2])
const norm = (a: V): V => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l] }
const tondo = (a: V): V => [+a[0].toFixed(4), +a[1].toFixed(4), +a[2].toFixed(4)]

// ---------- nomi e ossa dello scheletro (19 punti, Nico 19/12) ----------
const LATI = [['_S', 'sx'], ['_D', 'dx']] as const
export const PUNTI_CORPO = ['cima', 'testa', 'naso', ...LATI.flatMap(([l]) => ['spalla', 'gomito', 'polso', 'anca', 'ginocchio', 'caviglia', 'collopiede', 'punta'].map((b) => b + l))]
const NOMI: Record<string, string> = { cima: 'sommità testa', testa: 'centro testa', naso: 'naso' }
const NOMI_BASE: Record<string, string> = { spalla: 'spalla', gomito: 'gomito', polso: 'polso', anca: 'anca', ginocchio: 'ginocchio', caviglia: 'caviglia', collopiede: 'collo piede', punta: 'punta' }
for (const [l, t] of LATI) for (const [b, n] of Object.entries(NOMI_BASE)) NOMI[b + l] = `${n} ${t}`
const OSSA: [string, string][] = [
  ['spalla_S', 'gomito_S'], ['gomito_S', 'polso_S'], ['spalla_D', 'gomito_D'], ['gomito_D', 'polso_D'], ['spalla_S', 'spalla_D'],
  ['anca_S', 'anca_D'], ['spalla_S', 'anca_S'], ['spalla_D', 'anca_D'],
  ['anca_S', 'ginocchio_S'], ['ginocchio_S', 'caviglia_S'], ['caviglia_S', 'collopiede_S'], ['collopiede_S', 'punta_S'],
  ['anca_D', 'ginocchio_D'], ['ginocchio_D', 'caviglia_D'], ['caviglia_D', 'collopiede_D'], ['collopiede_D', 'punta_D'],
  ['testa', 'cima'], ['testa', 'naso'],
]
/** l'osso che dà la direzione di un punto (per sezione, fette e cursori lungo l'osso) */
const OSSO_DEL_PUNTO: Record<string, [string, string]> = {
  spalla: ['spalla', 'gomito'], gomito: ['spalla', 'polso'], polso: ['gomito', 'polso'], anca: ['anca', 'ginocchio'],
  ginocchio: ['anca', 'caviglia'], caviglia: ['ginocchio', 'caviglia'], collopiede: ['caviglia', 'punta'], punta: ['caviglia', 'punta'],
}
const SUPERFICIE = (k: string) => k === 'naso' || k === 'cima' || k.startsWith('punta') || k.startsWith('apice_')

// ---------- mani (fase 3, Nico 19/12 17:17-23:28) ----------
// Per ogni mano: palmo, e per ogni dito nocca, 2° giunto, 3° giunto e punta (21 punti). Messi nocca e punta, il dito si
// piega da solo nel modo più naturale dentro i limiti (3° giunto = 2/3 del 2°); se Nico sposta un giunto, quello comanda.
const DITA = ['pollice', 'indice', 'medio', 'anulare', 'mignolo'] as const
type Dito = typeof DITA[number]
const GIUNTI_DITO = ['nocca_', 'giunto2_', 'giunto3_', 'apice_'] as const
export const PUNTI_MANO = LATI.flatMap(([l]) => ['palmo' + l, ...DITA.flatMap((d) => GIUNTI_DITO.map((g) => g + d + l))])
const PUNTI_TUTTI = [...PUNTI_CORPO, ...PUNTI_MANO]
const eMano = (k: string) => /^(palmo|nocca_|giunto2_|giunto3_|apice_)/.test(k)
for (const [l, t] of LATI) {
  NOMI['palmo' + l] = `palmo ${t}`
  for (const d of DITA) { NOMI['nocca_' + d + l] = `nocca ${d} ${t}`; NOMI['giunto2_' + d + l] = `${d} 2° giunto ${t}`; NOMI['giunto3_' + d + l] = `${d} 3° giunto ${t}`; NOMI['apice_' + d + l] = `punta ${d} ${t}` }
}
const OSSA_MANO: [string, string][] = LATI.flatMap(([l]) => [['polso' + l, 'palmo' + l] as [string, string], ...DITA.flatMap((d) => [
  ['palmo' + l, 'nocca_' + d + l], ['nocca_' + d + l, 'giunto2_' + d + l], ['giunto2_' + d + l, 'giunto3_' + d + l], ['giunto3_' + d + l, 'apice_' + d + l]] as [string, string][])])
Object.assign(OSSO_DEL_PUNTO, {
  palmo: ['polso', 'palmo'],
  ...Object.fromEntries(DITA.flatMap((d) => [['nocca_' + d, ['palmo', 'nocca_' + d]], ['giunto2_' + d, ['nocca_' + d, 'giunto3_' + d]], ['giunto3_' + d, ['giunto2_' + d, 'apice_' + d]], ['apice_' + d, ['giunto3_' + d, 'apice_' + d]]])),
})
// Limiti di movimento delle dita in gradi, + = verso il palmo (valori clinici di riferimento AAOS, come nel Banco).
const LIM_DITA = { dito: { g1: [-20, 90], lato: [-20, 20], g2: [-5, 100], g3: [-5, 80] }, pollice: { g1: [-15, 50], lato: [-15, 60], g2: [-10, 55], g3: [-10, 80] } } as const
const rad = (g: number) => g * Math.PI / 180
// La MANO TIPO: proporzioni anatomiche medie (nostre, non prese da un modello), in lunghezze di mano H (polso → punta del
// medio, ≈ 0,74 dell'avambraccio). Assi: a = lungo la mano, w = verso il pollice, n = verso il palmo.
// La bambola RIF-0001 la sostituirà nella fase 4 (si legge da fuori: la sua licenza non è ancora chiara).
const MANO_TIPO: { palmo: V; dita: Record<Dito, { nocca: V; verso: V; lungo: number; parti: V; piega: V }> } = {
  palmo: [0.25, 0.02, 0],
  dita: {
    pollice: { nocca: [0.17, 0.24, 0.05], verso: [0.62, 0.62, 0.48], lungo: 0.36, parti: [0.40, 0.33, 0.27], piega: [0, 0, 0] },
    indice: { nocca: [0.50, 0.17, 0], verso: [1, 0.08, 0], lungo: 0.40, parti: [0.46, 0.30, 0.24], piega: [10, 15, 10] },
    medio: { nocca: [0.52, 0.05, 0], verso: [1, 0.01, 0], lungo: 0.46, parti: [0.46, 0.30, 0.24], piega: [10, 15, 10] },
    anulare: { nocca: [0.50, -0.06, 0], verso: [1, -0.06, 0], lungo: 0.43, parti: [0.46, 0.30, 0.24], piega: [10, 15, 10] },
    mignolo: { nocca: [0.46, -0.16, 0], verso: [1, -0.14, 0], lungo: 0.34, parti: [0.46, 0.30, 0.24], piega: [10, 15, 10] },
  },
}
/** i punti della mano tipo negli assi della mano (a, w, n), in lunghezze di mano */
function manoTipoLocale(): Record<string, V> {
  const P: Record<string, V> = { palmo: MANO_TIPO.palmo }
  for (const d of DITA) {
    const T = MANO_TIPO.dita[d], v = norm(T.verso), n0 = sub([0, 0, 1], mul(v, v[2])), n = len(n0) < 1e-3 ? [0, 0, 1] as V : norm(n0)
    let q = T.nocca, ang = 0
    P['nocca_' + d] = q
    GIUNTI_DITO.slice(1).forEach((g, i) => {
      ang += rad(T.piega[i]); q = add(q, mul(add(mul(v, Math.cos(ang)), mul(n, Math.sin(ang))), T.lungo * T.parti[i])); P[g + d] = q
    })
  }
  return P
}

// La sagoma frontale della bambola RIF-0001 ad A (ricavata nel Banco da sagoma.py): ◆ punti e ● pezzi.
const SAGOMA: Sagoma = {
  w: 592, h: 900,
  punti: { cima: [296, 24.9], testa: [296, 52], naso: [296, 76.9], spalla_S: [369.4, 211.7], gomito_S: [429.2, 277.4], polso_S: [519.3, 359.6], anca_S: [334.9, 393.6], ginocchio_S: [331.8, 603.8], caviglia_S: [323.5, 813.1], collopiede_S: [339, 842], punta_S: [325, 870], spalla_D: [222.6, 211.7], gomito_D: [162.8, 277.4], polso_D: [72.7, 359.6], anca_D: [257.1, 393.6], ginocchio_D: [260.2, 603.8], caviglia_D: [268.5, 813.1], collopiede_D: [253, 842], punta_D: [267, 870] },
  pezzi: { bacino: [296, 376.4], vita: [296, 295.7], petto: [296, 174.6], testa: [296, 92.8], coscia_S: [333.9, 524.9], coscia_D: [258.1, 524.9], ginocchio_S: [331.8, 603.8], ginocchio_D: [260.2, 603.8], stinco_S: [327.7, 721.5], stinco_D: [264.3, 721.5], piede_S: [324.4, 838.4], piede_D: [267.6, 838.4], spalla_S: [361.7, 194.4], spalla_D: [230.3, 194.4], braccio_S: [388.9, 233.5], braccio_D: [203.1, 233.5], gomito_S: [429.2, 277.4], gomito_D: [162.8, 277.4], avambraccio_S: [479.6, 323.8], avambraccio_D: [112.4, 323.8], polso_S: [519.3, 359.6], polso_D: [72.7, 359.6], mano_S: [558.8, 403.3], mano_D: [33.2, 403.3] },
  linee: OSSA,
  mani: [],
}

// ---------- stato (nel back: un file per modello in dati/mondo-3d/accoppiamenti/<modello>/) ----------
interface Stato { info: InfoModello | null; geo: GeometriaModello | null; sk: Scheletro | null; note: NotaPunto[]; fase: IdFase; indietro: string[]; avanti: string[]; ultima: string[]; ultimaAvanti: string[]; taglio: StatoAccoppiamento['taglio']; firmaMani: string | null }
let S: Stato = nuovo()
function nuovo(): Stato { return { info: null, geo: null, sk: null, note: [], fase: 'modello', indietro: [], avanti: [], ultima: [], ultimaAvanti: [], taglio: null, firmaMani: null } }
/** per le prove: si riparte da capo */
export function ricomincia() { S = nuovo(); cache = null }

const ARCHIVIO = 'ng.accoppiamento.'
const memoria = (): Storage | null => { try { return typeof localStorage === 'undefined' ? null : localStorage } catch { return null } }
const chiave = (tipo: string) => ARCHIVIO + tipo + '.' + (S.info?.nome ?? '').toLowerCase().replace(/\.[a-z0-9]+$/, '').replace(/[^a-z0-9]+/g, '_')

/** prima di ogni cambio: la foto per l'Annulla (tetto 50, come il kit) */
function segna(cosa: string) {
  S.indietro.push(JSON.stringify({ sk: S.sk, note: S.note })); S.ultima.push(cosa)
  if (S.indietro.length > 50) { S.indietro.shift(); S.ultima.shift() }
  S.avanti = []; S.ultimaAvanti = []
}
function bozza() { const m = memoria(); if (m && S.sk && S.info) try { m.setItem(chiave('bozza'), JSON.stringify({ ...S.sk, stato: S.sk.stato === 'ufficiale' ? 'bozza' : S.sk.stato, salvato: new Date().toISOString() })) } catch { /* niente spazio */ } }

// ---------- lettura del modello (glb o gltf con i dati dentro) ----------
const B64 = (s: string) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer }
interface Gltf { nodes?: { mesh?: number; children?: number[]; matrix?: number[]; translation?: V; rotation?: [number, number, number, number]; scale?: V }[]; meshes?: { primitives: { attributes: Record<string, number>; indices?: number; mode?: number }[] }[]; accessors: { bufferView?: number; byteOffset?: number; componentType: number; count: number; type: string; normalized?: boolean }[]; bufferViews: { buffer: number; byteOffset?: number; byteLength: number; byteStride?: number }[]; buffers: { uri?: string; byteLength: number }[]; scenes?: { nodes: number[] }[]; scene?: number; extensionsRequired?: string[] }

function matriceNodo(n: NonNullable<Gltf['nodes']>[number]): number[] {
  if (n.matrix) return n.matrix
  const [x, y, z, w] = n.rotation ?? [0, 0, 0, 1], [sx, sy, sz] = n.scale ?? [1, 1, 1], [tx, ty, tz] = n.translation ?? [0, 0, 0]
  return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0, 2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0, 2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, tx, ty, tz, 1]
}
const per = (a: number[], b: number[]) => { const r = new Array(16).fill(0); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) r[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k]; return r }

export function leggiGltf(dati: ArrayBuffer): GeometriaModello {
  let j: Gltf, bin: ArrayBuffer | null = null
  const u8 = new Uint8Array(dati), dv = new DataView(dati)
  if (dati.byteLength > 12 && dv.getUint32(0, true) === 0x46546c67) { // «glTF»
    let o = 12
    j = null as unknown as Gltf
    while (o + 8 <= dati.byteLength) {
      const lun = dv.getUint32(o, true), tipo = dv.getUint32(o + 4, true)
      if (tipo === 0x4e4f534a) j = JSON.parse(new TextDecoder().decode(u8.subarray(o + 8, o + 8 + lun)))
      else if (tipo === 0x004e4942) bin = dati.slice(o + 8, o + 8 + lun)
      o += 8 + lun
    }
    if (!j) throw new Error('Il file .glb non ha la parte JSON')
  } else j = JSON.parse(new TextDecoder().decode(u8))
  const blocco = j.extensionsRequired?.find((e) => /draco|meshopt|quantization/i.test(e))
  if (blocco) throw new Error(`Il modello è compresso (${blocco}): per ora va aperto non compresso`)
  const buf = j.buffers.map((b, i) => {
    if (!b.uri) { if (i === 0 && bin) return bin; throw new Error('Manca la parte binaria del modello') }
    const m = /^data:[^;]*;base64,(.*)$/.exec(b.uri)
    if (!m) throw new Error(`Il modello usa un file a parte (${b.uri}): aprilo come .glb`)
    return B64(m[1])
  })
  const leggi = (ai: number): Float32Array | Uint32Array => {
    const a = j.accessors[ai], bv = j.bufferViews[a.bufferView ?? -1], n = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type] ?? 1
    if (!bv) return a.componentType === 5126 ? new Float32Array(a.count * n) : new Uint32Array(a.count * n)
    const b = buf[bv.buffer], off = (bv.byteOffset ?? 0) + (a.byteOffset ?? 0), d = new DataView(b)
    const dim = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }[a.componentType] ?? 4, passo = bv.byteStride ?? dim * n
    const out = a.componentType === 5126 ? new Float32Array(a.count * n) : new Uint32Array(a.count * n)
    if (a.componentType === 5126 || !['VEC3', 'VEC4'].includes(a.type) || a.type === 'SCALAR') {
      for (let i = 0; i < a.count; i++) for (let c = 0; c < n; c++) {
        const p = off + i * passo + c * dim
        out[i * n + c] = a.componentType === 5126 ? d.getFloat32(p, true) : a.componentType === 5125 ? d.getUint32(p, true) : a.componentType === 5123 ? d.getUint16(p, true) : d.getUint8(p)
      }
      return out
    }
    throw new Error('Il modello ha vertici compressi: per ora va aperto non compresso')
  }
  const pos: number[] = [], idx: number[] = []
  const visita = (ni: number, padre: number[]) => {
    const n = j.nodes![ni], M = per(padre, matriceNodo(n))
    if (n.mesh != null) for (const p of j.meshes![n.mesh].primitives) {
      if ((p.mode ?? 4) !== 4 || p.attributes.POSITION == null) continue
      const P = leggi(p.attributes.POSITION) as Float32Array, base = pos.length / 3
      for (let i = 0; i < P.length; i += 3) { const x = P[i], y = P[i + 1], z = P[i + 2]; pos.push(M[0] * x + M[4] * y + M[8] * z + M[12], M[1] * x + M[5] * y + M[9] * z + M[13], M[2] * x + M[6] * y + M[10] * z + M[14]) }
      if (p.indices != null) for (const v of leggi(p.indices)) idx.push(base + v)
      else for (let i = 0; i < P.length / 3; i++) idx.push(base + i)
    }
    for (const c of n.children ?? []) visita(c, M)
  }
  const I = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
  const radici = j.scenes?.[j.scene ?? 0]?.nodes ?? (j.nodes ?? []).map((_, i) => i)
  for (const r of radici) visita(r, I)
  if (!idx.length) throw new Error('Il modello non ha superfici da leggere')
  return { pos: new Float32Array(pos), idx: new Uint32Array(idx) }
}

function misure(nome: string, g: GeometriaModello): InfoModello {
  const min: V = [Infinity, Infinity, Infinity], max: V = [-Infinity, -Infinity, -Infinity]
  for (let i = 0; i < g.pos.length; i += 3) for (let c = 0; c < 3; c++) { min[c] = Math.min(min[c], g.pos[i + c]); max[c] = Math.max(max[c], g.pos[i + c]) }
  let dim = sub(max, min), daCentimetri = false
  // regola del Banco: più di 20 m = il file era in centimetri
  if (Math.max(...dim) > 20) { daCentimetri = true; for (let i = 0; i < g.pos.length; i++) g.pos[i] /= 100; for (let c = 0; c < 3; c++) { min[c] /= 100; max[c] /= 100 } dim = sub(max, min) }
  return { nome, triangoli: g.idx.length / 3, vertici: g.pos.length / 3, dimensioni: tondo(dim), statura: +dim[1].toFixed(3), daCentimetri, min: tondo(min), max: tondo(max) }
}

// ---------- raggio e triangoli vicini ----------
function colpi(o: V, d: V): number[] {
  const g = S.geo!, P = g.pos, I = g.idx, t: number[] = []
  for (let f = 0; f < I.length; f += 3) {
    const a = I[f] * 3, b = I[f + 1] * 3, c = I[f + 2] * 3
    const e1x = P[b] - P[a], e1y = P[b + 1] - P[a + 1], e1z = P[b + 2] - P[a + 2], e2x = P[c] - P[a], e2y = P[c + 1] - P[a + 1], e2z = P[c + 2] - P[a + 2]
    const px = d[1] * e2z - d[2] * e2y, py = d[2] * e2x - d[0] * e2z, pz = d[0] * e2y - d[1] * e2x, det = e1x * px + e1y * py + e1z * pz
    if (Math.abs(det) < 1e-12) continue
    const inv = 1 / det, tx = o[0] - P[a], ty = o[1] - P[a + 1], tz = o[2] - P[a + 2], u = (tx * px + ty * py + tz * pz) * inv
    if (u < 0 || u > 1) continue
    const qx = ty * e1z - tz * e1y, qy = tz * e1x - tx * e1z, qz = tx * e1y - ty * e1x, v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv
    if (v < 0 || u + v > 1) continue
    const s = (e2x * qx + e2y * qy + e2z * qz) * inv
    if (s > 0) t.push(s)
  }
  return t.sort((x, y) => x - y)
}
let cache: { c: V; R: number; tri: Float32Array } | null = null
function triVicini(c: V, R: number): Float32Array {
  if (cache && len(sub(cache.c, c)) < cache.R - R) return cache.tri
  const g = S.geo!, P = g.pos, I = g.idx, RR = R * 1.6, R2 = RR * RR, out: number[] = []
  for (let f = 0; f < I.length; f += 3) {
    // il riquadro del triangolo tocca la sfera (anche i triangoli grandi che passano vicino)
    const a = I[f] * 3, b = I[f + 1] * 3, e = I[f + 2] * 3
    let d2 = 0
    for (let k = 0; k < 3; k++) {
      const lo = Math.min(P[a + k], P[b + k], P[e + k]), hi = Math.max(P[a + k], P[b + k], P[e + k]), q = c[k] < lo ? lo - c[k] : c[k] > hi ? c[k] - hi : 0
      d2 += q * q
    }
    if (d2 > R2) continue
    for (let k = 0; k < 3; k++) { const v = I[f + k] * 3; out.push(P[v], P[v + 1], P[v + 2]) }
  }
  cache = { c, R: RR, tri: new Float32Array(out) }
  return cache.tri
}

// ---------- scheletro ----------
const xyz = (k: string) => S.sk?.punti[k]?.xyz
function assePunto(k: string): V {
  const l = k.slice(-2), b = k.replace(/_[SD]$/, ''), o = OSSO_DEL_PUNTO[b], A = o && xyz(o[0] + l), B = o && xyz(o[1] + l)
  if (A && B) return norm(sub(B, A))
  const s = xyz('spalla_S'), d = xyz('spalla_D'), p = xyz(k)
  if (s && d && p) return norm(sub(p, mul(add(s, d), 0.5)))
  return [0, 1, 0]
}
function basiPiani(k: string) {
  let b = assePunto(k); if (b[1] < 0) b = mul(b, -1)
  const T = eMano(k) ? telaioMano(k.slice(-2)) : null, X: V = T ? T.w : [1, 0, 0] // nella mano: di traverso = verso il pollice
  let L: V = sub(X, mul(b, dot(X, b))); if (len(L) < 1e-3) L = [0, 0, 1]; L = norm(L)
  const F = norm(cross(L, b)) // davanti del personaggio
  return {
    tr: { n: b, u: L, v: F, nome: 'Trasversale', su: 'davanti ↑' },
    sa: { n: L, u: F, v: b, nome: 'Sagittale', su: 'davanti →' },
    fr: { n: F, u: L, v: b, nome: 'Frontale', su: 'sx personaggio →' },
  }
}
/** i segmenti di taglio dei triangoli col piano (n, per o), nel piano (u, v) con l'origine in o */
function taglia(tri: Float32Array, o: V, n: V, u: V, v: V) {
  const d0 = dot(n, o), seg: number[] = []
  for (let i = 0; i < tri.length; i += 9) {
    const s = [0, 3, 6].map((j) => n[0] * tri[i + j] + n[1] * tri[i + j + 1] + n[2] * tri[i + j + 2] - d0)
    if ((s[0] > 0) === (s[1] > 0) && (s[1] > 0) === (s[2] > 0)) continue
    const pts: number[] = []
    for (let k = 0; k < 3; k++) {
      const k2 = (k + 1) % 3
      if ((s[k] > 0) === (s[k2] > 0)) continue
      const w = s[k] / (s[k] - s[k2]), a = i + k * 3, b = i + k2 * 3
      const x: V = [tri[a] + (tri[b] - tri[a]) * w - o[0], tri[a + 1] + (tri[b + 1] - tri[a + 1]) * w - o[1], tri[a + 2] + (tri[b + 2] - tri[a + 2]) * w - o[2]]
      pts.push(dot(x, u), dot(x, v))
    }
    if (pts.length !== 4) continue
    const N = cross([tri[i + 3] - tri[i], tri[i + 4] - tri[i + 1], tri[i + 5] - tri[i + 2]], [tri[i + 6] - tri[i], tri[i + 7] - tri[i + 1], tri[i + 8] - tri[i + 2]])
    seg.push(pts[0], pts[1], pts[2], pts[3], dot(N, u))
  }
  return seg
}
/** unisce i segmenti in contorni (anelli chiusi o tratti aperti) */
function contorni(seg: number[]) {
  const M = seg.length / 5, cella = 0.001, k = (x: number, y: number, dx = 0, dy = 0) => `${Math.round(x / cella) + dx},${Math.round(y / cella) + dy}`
  const A = (s: number): [number, number] => [seg[s * 5], seg[s * 5 + 1]], B = (s: number): [number, number] => [seg[s * 5 + 2], seg[s * 5 + 3]]
  const griglia = new Map<string, [number, number][]>()
  const metti = (p: [number, number], s: number, e: number) => { const c = k(p[0], p[1]); if (!griglia.has(c)) griglia.set(c, []); griglia.get(c)!.push([s, e]) }
  for (let s = 0; s < M; s++) { metti(A(s), s, 0); metti(B(s), s, 1) }
  const usato = new Uint8Array(M)
  const vicino = (p: [number, number]) => {
    let best: [number, number] | null = null, bd = 4e-7
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (const [s, e] of griglia.get(k(p[0], p[1], dx, dy)) ?? []) {
      if (usato[s]) continue
      const q = e ? B(s) : A(s), d = (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2
      if (d < bd) { bd = d; best = [s, e] }
    }
    return best
  }
  const out: { pts: [number, number][]; chiuso: boolean }[] = []
  for (let s0 = 0; s0 < M; s0++) {
    if (usato[s0]) continue
    usato[s0] = 1
    const pts = [A(s0), B(s0)]
    for (let fine = 0; fine < 2; fine++) for (;;) {
      const p = fine ? pts[0] : pts[pts.length - 1], nx = vicino(p)
      if (!nx) break
      usato[nx[0]] = 1
      const q = nx[1] ? A(nx[0]) : B(nx[0])
      if (fine) pts.unshift(q); else pts.push(q)
    }
    const a = pts[0], z = pts[pts.length - 1]
    out.push({ pts, chiuso: (a[0] - z[0]) ** 2 + (a[1] - z[1]) ** 2 < 4e-6 })
  }
  return out
}
/** il centro del volume nella sezione: il contorno chiuso più piccolo che contiene il punto (se no il più vicino) */
function centroAnelli(lin: ReturnType<typeof contorni>): [number, number] | null {
  const anelli = lin.filter((l) => l.pts.length >= 4).map(({ pts, chiuso }) => {
    let ar = 0, cx = 0, cy = 0, L = 0, mx = 0, my = 0
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1], cr = x0 * y1 - x1 * y0, l = Math.hypot(x1 - x0, y1 - y0)
      ar += cr; cx += (x0 + x1) * cr; cy += (y0 + y1) * cr; L += l; mx += (x0 + x1) / 2 * l; my += (y0 + y1) / 2 * l
    }
    if (chiuso && Math.abs(ar) > 1e-6) { ar /= 2; cx /= 6 * ar; cy /= 6 * ar } else { cx = mx / (L || 1); cy = my / (L || 1) }
    let dentro = false
    if (chiuso) for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j]; if ((yi > 0) !== (yj > 0) && 0 < (xj - xi) * (0 - yi) / (yj - yi) + xi) dentro = !dentro }
    return { cx, cy, area: Math.abs(ar), dentro, dmin: Math.min(...pts.map((p) => p[0] * p[0] + p[1] * p[1])) }
  })
  if (!anelli.length) return null
  const den = anelli.filter((a) => a.dentro).sort((a, b) => a.area - b.area), sc = den[0] ?? anelli.sort((a, b) => a.dmin - b.dmin)[0]
  return Math.hypot(sc.cx, sc.cy) > 0.15 ? null : [sc.cx, sc.cy]
}
/** il punto di superficie (naso, sommità, punte): il più avanti nella direzione cercata, vicino all'asse */
function puntoDiSuperficie(k: string, c: V): V | null {
  const s = xyz('spalla_S'), d = xyz('spalla_D')
  if (!s || !d) return null
  const collo = mul(add(s, d), 0.5), su = norm(sub(xyz('cima') ?? c, collo)), L = norm(sub(s, d)), F = norm(cross(L, su))
  let dir = k === 'naso' ? F : su
  if (k.startsWith('apice_')) {
    const base = xyz('giunto3_' + k.slice(6)) ?? xyz('nocca_' + k.slice(6))
    if (!base) return null
    dir = norm(sub(c, base))
  }
  if (k.startsWith('punta')) { const cv = xyz('caviglia' + k.slice(-2)); dir = cv ? sub(c, cv) : F; dir = [dir[0], 0, dir[2]]; if (len(dir) < 1e-3) dir = F; dir = norm(dir) }
  const R = k === 'naso' ? 0.05 : k.startsWith('apice_') ? 0.02 : 0.07, tri = triVicini(c, k.startsWith('apice_') ? 0.04 : 0.12)
  let best: V | null = null, bv = -Infinity
  for (let i = 0; i < tri.length; i += 3) {
    const q: V = [tri[i] - c[0], tri[i + 1] - c[1], tri[i + 2] - c[2]], d2 = dot(q, q)
    if (d2 > R * R) continue
    const a = dot(q, dir), val = a - 1.5 * Math.sqrt(Math.max(0, d2 - a * a))
    if (val > bv) { bv = val; best = [tri[i], tri[i + 1], tri[i + 2]] }
  }
  return best && tondo(best)
}
function centroProposto(k: string): V | null {
  const p = xyz(k)
  if (!p || !S.geo) return null
  if (SUPERFICIE(k)) return puntoDiSuperficie(k, p)
  if (eMano(k)) return centroSpessore(k, p)
  const { tr } = basiPiani(k), c = centroAnelli(contorni(taglia(triVicini(p, 0.18), p, tr.n, tr.u, tr.v)))
  return c && tondo(add(p, add(mul(tr.u, c[0]), mul(tr.v, c[1]))))
}

/** gli assi della mano sul modello: dal palmo e dalle nocche se ci sono, se no dall'avambraccio (palmo verso il corpo, pollice avanti) */
function telaioMano(l: string): { o: V; a: V; w: V; n: V; H: number } | null {
  const P = xyz('polso' + l), G = xyz('gomito' + l)
  if (!P || !G) return null
  const lato = l === '_S' ? 1 : -1, sS = xyz('spalla_S'), sD = xyz('spalla_D')
  const Lx: V = sS && sD ? norm(sub(sS, sD)) : [1, 0, 0], F = norm(cross(Lx, [0, 1, 0]))
  let a = norm(sub(P, G)), H = len(sub(P, G)) * 0.74, w = sub(F, mul(a, dot(F, a)))
  if (len(w) < 1e-3) w = cross(a, Lx)
  w = norm(w)
  const pa = xyz('palmo' + l), ni = xyz('nocca_indice' + l), nm = xyz('nocca_mignolo' + l), nd = xyz('nocca_medio' + l)
  if (pa && ni && nm && nd && len(sub(nd, pa)) > 1e-3) {
    a = norm(sub(nd, pa)); const w0 = sub(ni, nm); w = norm(sub(w0, mul(a, dot(w0, a)))); H = len(sub(nd, P)) / 0.52
  }
  // mano sinistra e destra sono speculari: il palmo sta da una parte diversa di a × w
  return { o: P, a, w, n: mul(norm(cross(a, w)), lato), H }
}
/** autovettori di una matrice 3×3 simmetrica (Jacobi): colonne ordinate dal più grande al più piccolo */
function autovettori(C: number[][]): V[] {
  const A = C.map((r) => [...r]), Q = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
  for (let giro = 0; giro < 30; giro++) for (const [p, q] of [[0, 1], [0, 2], [1, 2]]) {
    if (Math.abs(A[p][q]) < 1e-14) continue
    const th = (A[q][q] - A[p][p]) / (2 * A[p][q]), t = Math.sign(th || 1) / (Math.abs(th) + Math.sqrt(th * th + 1)), c = 1 / Math.sqrt(t * t + 1), sn = t * c
    for (let k = 0; k < 3; k++) { const akp = A[k][p], akq = A[k][q]; A[k][p] = c * akp - sn * akq; A[k][q] = sn * akp + c * akq }
    for (let k = 0; k < 3; k++) { const apk = A[p][k], aqk = A[q][k]; A[p][k] = c * apk - sn * aqk; A[q][k] = sn * apk + c * aqk }
    for (let k = 0; k < 3; k++) { const qkp = Q[k][p], qkq = Q[k][q]; Q[k][p] = c * qkp - sn * qkq; Q[k][q] = sn * qkp + c * qkq }
  }
  return [0, 1, 2].sort((i, j) => A[j][j] - A[i][i]).map((i) => [Q[0][i], Q[1][i], Q[2][i]] as V)
}
/** la mano del modello oltre il polso (Harley piega il polso): direzione dal baricentro, palmo dallo spessore più sottile */
function manoDalModello(l: string, T: NonNullable<ReturnType<typeof telaioMano>>): { T: typeof T; nuvola: V[] } {
  const niente = { T, nuvola: [] }
  if (!S.geo) return niente
  const P = S.geo.pos, R = T.H * 0.9, pts: V[] = []
  for (let i = 0; i < P.length; i += 3) {
    const d: V = [P[i] - T.o[0], P[i + 1] - T.o[1], P[i + 2] - T.o[2]]
    if (d[0] * d[0] + d[1] * d[1] + d[2] * d[2] < R * R && dot(d, T.a) > -0.03 * T.H) pts.push(d)
  }
  if (pts.length < 30) return niente
  const m = mul(pts.reduce((s, p) => add(s, p), [0, 0, 0] as V), 1 / pts.length)
  if (len(m) < 0.1 * T.H) return niente
  const C = [0, 1, 2].map((i) => [0, 1, 2].map((j) => pts.reduce((s, p) => s + (p[i] - m[i]) * (p[j] - m[j]), 0) / pts.length))
  const a = norm(m), ev = autovettori(C), lato = l === '_S' ? 1 : -1
  let n = sub(ev[2], mul(a, dot(ev[2], a)))
  if (len(n) < 1e-3) return niente
  n = norm(n)
  if (dot(n, T.n) < 0) n = mul(n, -1)
  return { T: { ...T, a, n, w: mul(norm(cross(n, a)), lato) }, nuvola: pts.map((p) => add(p, T.o)) }
}
const nelModello = (T: NonNullable<ReturnType<typeof telaioMano>>, p: V): V => tondo(add(T.o, mul(add(add(mul(T.a, p[0]), mul(T.w, p[1])), mul(T.n, p[2])), T.H)))

/** i giunti delle dita non toccati da Nico seguono la piega più naturale dentro i limiti */
function ditaNaturali(l: string) {
  const sk = S.sk, T = telaioMano(l)
  if (!sk || !T) return
  const libero = (k: string) => { const x = sk.punti[k]; return !!x && x.stimato && !x.ritoccato }
  for (const d of DITA) {
    const K = GIUNTI_DITO.map((g) => g + d + l), N0 = xyz(K[0]), AP = xyz(K[3])
    if (!N0 || !AP || (!libero(K[1]) && !libero(K[2]))) continue
    const tipo = MANO_TIPO.dita[d], v = sub(AP, N0)
    let L = tipo.parti.map((p) => p * tipo.lungo * T.H)
    const Ls = L[0] + L[1] + L[2]
    if (len(v) > 0.98 * Ls) L = L.map((x) => x * len(v) / (0.98 * Ls))
    const metti = (k: string, q: V) => { if (libero(k)) sk.punti[k].xyz = tondo(q) }
    if (d === 'pollice') { // POLLICE LIBERO (Nico 19/12 23:28): niente limiti né piano di piega, ogni falange punta al prossimo punto noto
      const t = [0, tipo.parti[0], tipo.parti[0] + tipo.parti[1], 1], noti = [0, 1, 2, 3].filter((i) => i === 0 || i === 3 || !libero(K[i]))
      for (const i of [1, 2]) {
        if (!libero(K[i])) continue
        const a = Math.max(...noti.filter((j) => j < i)), b = Math.min(...noti.filter((j) => j > i)), A = xyz(K[a])!, B = xyz(K[b])!
        metti(K[i], add(A, mul(sub(B, A), (t[i] - t[a]) / (t[b] - t[a]))))
      }
      continue
    }
    // il piano di piega contiene nocca e punta e il verso del palmo; gli angoli si contano dall'asse della mano
    let h = cross(norm(v), T.n)
    if (len(h) < 1e-4) h = T.w
    h = norm(h)
    const e1 = norm(sub(T.a, mul(h, dot(T.a, h)))), e2 = cross(h, e1), e2p = dot(e2, T.n) >= 0 ? e2 : mul(e2, -1)
    const dir = (f: number) => add(mul(e1, Math.cos(f)), mul(e2p, Math.sin(f)))
    const lim = LIM_DITA.dito
    // due falangi tra due punti fermi: la piega va verso il palmo, il giunto sporge sul dorso
    const dueFalangi = (A: V, B: V, L1: number, L2: number): V => {
      const w = sub(B, A), x = dot(w, e1), y = dot(w, e2p), D = Math.min(L1 + L2 - 1e-5, Math.max(Math.abs(L1 - L2) + 1e-5, Math.hypot(x, y)))
      const de = Math.acos(Math.max(-1, Math.min(1, (D * D - L1 * L1 - L2 * L2) / (2 * L1 * L2))))
      return add(A, mul(dir(Math.atan2(y, x) - Math.atan2(L2 * Math.sin(de), L1 + L2 * Math.cos(de))), L1))
    }
    if (!libero(K[1])) metti(K[2], dueFalangi(xyz(K[1])!, AP, L[1], L[2]))
    else if (!libero(K[2])) metti(K[1], dueFalangi(N0, xyz(K[2])!, L[0], L[1]))
    else { // nocca e punta: la piega più naturale (3° giunto = 2/3 del 2°, nocca ≈ metà del 2°)
      const tx = dot(v, e1), ty = dot(v, e2p), Lt = L[0] + L[1] + L[2]
      let best: [number, number, number] | null = null
      for (let a = lim.g1[0]; a <= lim.g1[1]; a += 2) for (let b = Math.max(0, lim.g2[0]); b <= lim.g2[1]; b += 2) {
        const A = rad(a), B = A + rad(b), C = B + rad(b) * 2 / 3
        const x = L[0] * Math.cos(A) + L[1] * Math.cos(B) + L[2] * Math.cos(C), y = L[0] * Math.sin(A) + L[1] * Math.sin(B) + L[2] * Math.sin(C)
        const e = (x - tx) ** 2 + (y - ty) ** 2 + 0.02 * Lt * Lt * (rad(a) - rad(b) / 2) ** 2
        if (!best || e < best[0]) best = [e, A, B]
      }
      const g2 = add(N0, mul(dir(best![1]), L[0]))
      metti(K[1], g2); metti(K[2], add(g2, mul(dir(best![2]), L[1])))
    }
  }
}
/** gli angoli di un dito (gradi): 1° giunto, 2°, 3° e di lato; servono a controllare i limiti */
export function angoliDito(l: string, d: Dito): number[] | null {
  const T = telaioMano(l), P = GIUNTI_DITO.map((g) => xyz(g + d + l))
  if (!T || P.some((p) => !p)) return null
  const fi = [0, 1, 2].map((i) => { const f = sub(P[i + 1]!, P[i]!); return Math.atan2(dot(f, T.n), dot(f, T.a)) * 180 / Math.PI })
  return [fi[0], fi[1] - fi[0], fi[2] - fi[1]].map((x) => Math.round(x))
}
/** dopo ogni spostamento di un punto della mano: i giunti stimati si rimettono in piega naturale */
function dopo(k: string) { if (eMano(k)) ditaNaturali(k.slice(-2)) }
/** la firma dei punti delle mani: dice se le mani sono state salvate così come sono */
const firmaMani = () => JSON.stringify(PUNTI_MANO.map((k) => S.sk?.punti[k]?.xyz ?? null))
/** il centro nello spessore dorso-palmo (Nico 19/12 17:46): nella sezione le dita si fondono, nello spessore mai */
function centroSpessore(k: string, c: V): V | null {
  const T = telaioMano(k.slice(-2))
  if (!T) return null
  const n = T.n, tri = triVicini(c, 0.06), ts: number[] = []
  for (let i = 0; i < tri.length; i += 9) {
    const A: V = [tri[i], tri[i + 1], tri[i + 2]], e1: V = [tri[i + 3] - A[0], tri[i + 4] - A[1], tri[i + 5] - A[2]], e2: V = [tri[i + 6] - A[0], tri[i + 7] - A[1], tri[i + 8] - A[2]]
    const h = cross(n, e2), a = dot(e1, h)
    if (Math.abs(a) < 1e-12) continue
    const f = 1 / a, s = sub(c, A), u = f * dot(s, h)
    if (u < 0 || u > 1) continue
    const q = cross(s, e1), v = f * dot(n, q)
    if (v < 0 || u + v > 1) continue
    const t = f * dot(e2, q)
    if (Math.abs(t) < 0.05) ts.push(t)
  }
  if (ts.length < 2) return null
  ts.sort((x, y) => x - y)
  let lo: number | null = null, hi: number | null = null
  for (const x of ts) { if (x <= 0) lo = x; else if (hi === null) hi = x }
  if (lo === null || hi === null) { const i = ts.map(Math.abs).indexOf(Math.min(...ts.map(Math.abs))); lo = ts[i]; hi = ts[i + 1] ?? ts[i - 1] } // punto fuori: la coppia più vicina
  return tondo(add(c, mul(n, (lo + hi) / 2)))
}
/** la sagoma delle due mani per sceglierne i punti: vista dal palmo, dita in su, pollice verso l'esterno */
function sagomaMani(): Sagoma['mani'] {
  const P = manoTipoLocale(), sc = 300
  return LATI.map(([l, t]) => {
    const segno = l === '_S' ? 1 : -1, punti: Record<string, [number, number]> = { ['polso' + l]: [100, 330] }
    for (const [k, p] of Object.entries(P)) punti[k + l] = [+(100 + segno * p[1] * sc).toFixed(1), +(330 - p[0] * sc).toFixed(1)]
    return { lato: l, nome: `Mano ${t}`, w: 200, h: 345, punti, linee: OSSA_MANO.filter(([a]) => a.endsWith(l)) }
  })
}

function deveEsserci(): Scheletro { if (!S.sk) throw new Error('Manca lo scheletro: aprilo nella fase 2'); return S.sk }
function puntoDa(k: string): PuntoScheletro {
  const sk = deveEsserci(), x = sk.punti[k]
  if (!x) throw new Error(`${NOMI[k] ?? k}: punto non ancora trovato. Sceglilo sulla sagoma e clicca sul modello per metterlo`)
  return x
}
function aggiornaMancano() { if (S.sk) S.sk.mancano = PUNTI_CORPO.filter((k) => !S.sk!.punti[k]) }
function vuoto(): Scheletro { return { modello: S.info?.nome ?? '', metodo: 'a mano', stato: 'nuovo', salvato: null, punti: {}, ossa: [...OSSA, ...OSSA_MANO], nomi: NOMI, mancano: [...PUNTI_CORPO] } }

/** legge uno scheletro da un JSON (dalle foto o salvato): accetta {punti: {k: {xyz,…}}} */
export function leggiScheletro(testo: string): Scheletro {
  const j = JSON.parse(testo) as { metodo?: string; stato?: string; aggiornato?: string; punti?: Record<string, Partial<PuntoScheletro> & { xyz: V }> }
  if (!j.punti || typeof j.punti !== 'object') throw new Error('Il file non ha i punti di uno scheletro')
  const sk = vuoto()
  sk.metodo = j.metodo ?? 'dal file'
  sk.stato = j.stato === 'ufficiale' ? 'ufficiale' : j.stato === 'bozza' ? 'bozza' : 'nuovo'
  sk.salvato = j.aggiornato ?? null
  for (const [k, x] of Object.entries(j.punti)) {
    if (!PUNTI_TUTTI.includes(k) || !Array.isArray(x.xyz)) continue
    sk.punti[k] = { xyz: tondo(x.xyz), orig: tondo(x.orig ?? x.xyz), viste: x.viste ?? [], scarto_cm: x.scarto_cm ?? 0, ritoccato: !!x.ritoccato, stimato: !!x.stimato, superficie: SUPERFICIE(k) }
  }
  sk.mancano = PUNTI_CORPO.filter((k) => !sk.punti[k])
  return sk
}

// ---------- fasi (filo rosso) ----------
function fasi(): Fase[] {
  const sk = S.sk, n = sk ? Object.keys(sk.punti).length : 0
  const f: Omit<Fase, 'numero' | 'stato'>[] = [
    { id: 'modello', nome: 'Modello', cosa: S.info ? `${S.info.nome}: alto ${S.info.statura.toFixed(2).replace('.', ',')} m` : 'Apri il modello da accoppiare (.glb)', passi: [{ testo: 'Modello aperto', fatto: !!S.info }, { testo: 'Misure in metri', fatto: !!S.info }] },
    { id: 'scheletro', nome: 'Scheletro', cosa: !sk ? 'Apri lo scheletro (dalle foto o salvato)' : sk.mancano.length ? `Mancano ${sk.mancano.length} punti: sceglili sulla sagoma e clicca sul modello` : sk.stato === 'ufficiale' ? 'Scheletro ufficiale salvato' : 'Controlla i punti e salva lo scheletro ufficiale', passi: [{ testo: 'Scheletro aperto', fatto: !!sk }, { testo: `19 punti (${n})`, fatto: n >= PUNTI_CORPO.length }, { testo: 'Salvato ufficiale', fatto: sk?.stato === 'ufficiale' }] },
    { id: 'mani', nome: 'Mani', cosa: maniCosa(), passi: [
      ...LATI.map(([l, t]) => { const k = PUNTI_MANO.filter((x) => x.endsWith(l)), m = k.filter((x) => sk?.punti[x]).length; return { testo: `Mano ${t} (${m}/${k.length})`, fatto: m === k.length } }),
      { testo: 'Salvate nello scheletro ufficiale', fatto: !!sk && sk.stato === 'ufficiale' && PUNTI_MANO.every((k) => sk.punti[k]) && S.firmaMani === firmaMani() },
    ] },
    { id: 'bambola', nome: 'Bambola', cosa: 'Bambola comparativa e spezzato a catena tarata', passi: [] },
    { id: 'pelle', nome: 'Pelle', cosa: 'Ricette, 27 cursori, Adatta coi cursori', passi: [] },
    { id: 'strati', nome: 'Strati', cosa: 'Dentro, pelle, aderente, imbottito, largo', passi: [] },
  ]
  return f.map((x, i) => {
    const pronta = x.passi.length > 0, fatta = pronta && x.passi.every((p) => p.fatto)
    const prima = i === 0 || f[i - 1].passi.every((p) => p.fatto) && f[i - 1].passi.length > 0
    const stato: Fase['stato'] = !pronta ? 'chiusa' : fatta ? 'fatta' : (prima || x.id === S.fase) ? 'in corso' : 'chiusa'
    return { ...x, numero: i + 1, stato, perche: !pronta ? 'arriva nel prossimo passo del lavoro' : stato === 'chiusa' ? `prima la fase ${i}` : undefined }
  })
}
function maniCosa() {
  const sk = S.sk, m = PUNTI_MANO.filter((k) => sk?.punti[k]).length
  if (!m) return 'Premi «✋ Mano»: i punti si stimano dall’avambraccio, poi li sistemi nella vista ritagliata'
  if (m < PUNTI_MANO.length) return 'Apri anche l’altra mano con «✋ Mano»'
  return 'Metti nocche e punte al loro posto: i giunti si piegano da soli; poi salva'
}
function stato(): StatoAccoppiamento {
  return {
    modello: S.info, scheletro: S.sk, fasi: fasi(), faseAttiva: S.fase, note: S.note,
    storia: { annulla: S.ultima.at(-1) ?? null, ripeti: S.ultimaAvanti.at(-1) ?? null },
    taglio: S.fase === 'mani' ? S.taglio : null,
  }
}

// ---------- azioni ----------
const A = 'creature'
simula({ nome: 'mondo3d.accoppia.stato', area: A, descrizione: 'Lo stato dell\u2019accoppiamento: modello, scheletro, fasi, note, Annulla', esegui: () => stato() })
simula({ nome: 'mondo3d.accoppia.sagoma', area: A, descrizione: 'La sagoma della bambola per scegliere punti (◆) e pezzi (●)', esegui: (): Sagoma => ({ ...SAGOMA, mani: sagomaMani() }) })

simula({
  nome: 'mondo3d.accoppia.modello.apri', area: A, descrizione: 'Apre un modello (.glb o .gltf con i dati dentro): solo forma, in metri',
  esegui: ({ nome, dati }): ModelloAperto => {
    if (!(dati instanceof ArrayBuffer)) throw new Error('Manca il file del modello')
    const geo = leggiGltf(dati), info = misure(String(nome ?? 'modello'), geo)
    S = { ...nuovo(), info, geo, fase: 'scheletro' }
    cache = null
    // all'apertura vince lo scheletro salvato più recente (ufficiale o bozza) di questo modello
    const m = memoria(), salvati = ['ufficiale', 'bozza'].map((t) => m?.getItem(chiave(t))).filter(Boolean).map((t) => leggiScheletro(t!))
    S.sk = salvati.sort((a, b) => (b.salvato ?? '').localeCompare(a.salvato ?? ''))[0] ?? null
    if (S.sk) S.sk.modello = info.nome
    const note = m?.getItem(chiave('note'))
    if (note) S.note = JSON.parse(note) as NotaPunto[]
    return { info, geometria: geo }
  },
})
simula({ nome: 'mondo3d.accoppia.fase', area: A, descrizione: 'Passa a una fase del filo rosso (si torna indietro in ogni momento)', esegui: ({ fase }) => {
  const f = fasi().find((x) => x.id === fase)
  if (!f) throw new Error('Fase sconosciuta')
  if (f.stato === 'chiusa') throw new Error(`${f.nome}: ${f.perche}`)
  S.fase = f.id
  return stato()
} })

simula({ nome: 'mondo3d.accoppia.scheletro.leggi', area: A, descrizione: 'Apre uno scheletro da un file (dalle foto con MediaPipe o salvato)', esegui: ({ testo }) => {
  if (!S.info) throw new Error('Apri prima il modello')
  segna('apri scheletro')
  S.sk = leggiScheletro(String(testo ?? ''))
  S.sk.modello = S.info.nome
  bozza()
  return stato()
} })
simula({ nome: 'mondo3d.accoppia.scheletro.dalleFoto', area: A, descrizione: 'Scheletro dalle foto del modello (7 angoli, MediaPipe Pose, incrocio delle viste)', esegui: () => {
  throw new Error('Lo scheletro dalle foto arriva col processo vero (MediaPipe dal centralino). Per ora apri il file dello scheletro con «Apri scheletro…»')
} })
simula({ nome: 'mondo3d.accoppia.scheletro.nuovo', area: A, descrizione: 'Comincia uno scheletro vuoto: i punti si mettono a mano', esegui: () => {
  if (!S.info) throw new Error('Apri prima il modello')
  segna('scheletro vuoto'); S.sk = vuoto(); return stato()
} })
simula({ nome: 'mondo3d.accoppia.scheletro.salva', area: A, descrizione: 'Salva lo scheletro ufficiale di questo modello', esegui: () => {
  const sk = deveEsserci()
  if (sk.mancano.length) throw new Error(`Mancano ancora ${sk.mancano.length} punti: ${sk.mancano.map((k) => NOMI[k]).join(', ')}`)
  segna('salva ufficiale')
  sk.stato = 'ufficiale'; sk.salvato = new Date().toISOString(); S.firmaMani = firmaMani()
  try { memoria()?.setItem(chiave('ufficiale'), JSON.stringify({ ...sk, aggiornato: sk.salvato })) } catch { /* niente spazio */ }
  return stato()
} })
simula({ nome: 'mondo3d.accoppia.scheletro.esporta', area: A, descrizione: 'Lo scheletro come file JSON (per il Banco e per l\u2019IA)', esegui: () => {
  const sk = deveEsserci()
  return { nome: `${(S.info?.nome ?? 'modello').replace(/\.[a-z0-9]+$/i, '')}.scheletro.json`, testo: JSON.stringify({ modello: sk.modello, metodo: sk.metodo, stato: sk.stato, aggiornato: sk.salvato, punti: sk.punti }, null, 1) }
} })

/** dove il raggio dal clic entra ed esce dal modello: il punto va a metà (superficie per naso, sommità e punte) */
simula({ nome: 'mondo3d.accoppia.punto.dalRaggio', area: A, descrizione: 'Mette il punto scelto dove clicchi sul modello (a metà spessore, o in superficie)', esegui: ({ punto, origine, verso }) => {
  const k = String(punto), sk = deveEsserci()
  if (!PUNTI_TUTTI.includes(k)) throw new Error('Punto sconosciuto')
  const o = origine as V, d = norm(verso as V), t = colpi(o, d)
  if (!t.length) throw new Error('Il clic non tocca il modello')
  const a = add(o, mul(d, t[0])), uscita = t.find((s) => s > t[0] + 0.003), b = uscita != null ? add(o, mul(d, uscita)) : null
  const sup = SUPERFICIE(k), dentro = !sup && b && len(sub(b, a)) <= 0.35
  const q = tondo(dentro ? mul(add(a, b!), 0.5) : a)
  segna(`clic su ${NOMI[k]}`)
  const x = sk.punti[k]
  if (x) { x.xyz = q; x.ritoccato = true } else sk.punti[k] = { xyz: q, orig: q, viste: [], scarto_cm: 0, ritoccato: true, stimato: false, superficie: sup }
  dopo(k); aggiornaMancano(); bozza()
  return stato()
} })
/** cursori Sinistra/Su/Avanti ±20 cm dal punto delle foto */
simula({ nome: 'mondo3d.accoppia.punto.cursori', area: A, descrizione: 'Sposta il punto coi cursori Sinistra/Su/Avanti, ±20 cm dal punto delle foto', esegui: ({ punto, cm, gesto }) => {
  const k = String(punto), x = puntoDa(k), c = (cm as number[]).map((v) => Math.max(-20, Math.min(20, Math.round(v * 10) / 10)))
  if (gesto !== 'continua') segna(`cursori di ${NOMI[k]}`)
  x.xyz = tondo(add(x.orig, mul(c as V, 0.01))); x.ritoccato = true
  dopo(k); bozza(); return stato()
} })
simula({ nome: 'mondo3d.accoppia.punto.sposta', area: A, descrizione: 'Mette il punto in una posizione (maniglia o trascinamento nella fetta)', esegui: ({ punto, xyz: q, gesto }) => {
  const k = String(punto), x = puntoDa(k)
  if (gesto !== 'continua') segna(`sposta ${NOMI[k]}`)
  x.xyz = tondo(q as V); x.ritoccato = true
  dopo(k); bozza(); return stato()
} })
/** spostamento lungo gli assi della radiografia: Lungo l'osso, Di lato, Avanti (in cm) */
simula({ nome: 'mondo3d.accoppia.punto.assi', area: A, descrizione: 'Sposta il punto lungo l\u2019osso, di lato o avanti (cm)', esegui: ({ punto, asse, cm, gesto }) => {
  const k = String(punto), x = puntoDa(k), B = basiPiani(k), dir = asse === 'v' ? B.sa.v : asse === 'u' ? B.tr.u : B.tr.v
  if (gesto !== 'continua') segna(`precisione di ${NOMI[k]}`)
  x.xyz = tondo(add(x.xyz, mul(dir, Number(cm) / 100))); x.ritoccato = true
  dopo(k); bozza(); return stato()
} })
simula({ nome: 'mondo3d.accoppia.punto.centro', area: A, descrizione: '⊙ Porta il punto al centro del volume (o alla punta per naso, sommità e piedi)', esegui: ({ punto }) => {
  const k = String(punto), x = puntoDa(k), c = centroProposto(k)
  if (!c) throw new Error('Qui la sezione non trova un contorno chiuso attorno al punto')
  segna(`⊙ ${NOMI[k]}`); x.xyz = c; x.ritoccato = true
  dopo(k); bozza(); return stato()
} })
simula({ nome: 'mondo3d.accoppia.punto.azzera', area: A, descrizione: 'Torna al punto delle foto', esegui: ({ punto }) => {
  const k = String(punto), x = puntoDa(k)
  segna(`azzera ${NOMI[k]}`); x.xyz = [...x.orig]; x.ritoccato = false
  dopo(k); bozza(); return stato()
} })

/** ✋ Mano: stima i punti che mancano dalla mano tipo portata sull'avambraccio, e ritaglia la vista sulla mano */
simula({ nome: 'mondo3d.accoppia.mano.apri', area: A, descrizione: '✋ Mano sx o dx: i punti che mancano stimati dall’avambraccio, e la vista ritagliata sulla mano', esegui: ({ lato }) => {
  const l = lato === '_D' ? '_D' : '_S', sk = deveEsserci(), T = telaioMano(l)
  const f = fasi().find((x) => x.id === 'mani')!
  if (f.stato === 'chiusa') throw new Error(`Mani: ${f.perche}`)
  if (!T) throw new Error(`Per la mano ${l === '_S' ? 'sx' : 'dx'} servono polso e gomito nello scheletro`)
  const manca = PUNTI_MANO.filter((k) => k.endsWith(l) && !sk.punti[k])
  if (manca.length) {
    segna(`mano ${l === '_S' ? 'sx' : 'dx'} stimata`)
    const P = manoTipoLocale(), dalModello = sk.punti['palmo' + l] ? { T, nuvola: [] as V[] } : manoDalModello(l, T), nuvola = dalModello.nuvola
    const metti = (TM: typeof T) => {
      const Q: Record<string, V> = {}
      for (const k of manca) {
        let q = nelModello(TM, P[k.slice(0, -2)])
        // le punte delle dita vanno sul modello: se la mano è chiusa le dita si piegano da sole fin lì
        if (k.startsWith('apice_') && nuvola.length) q = tondo(nuvola.reduce((b, v) => len(sub(v, q)) < len(sub(b, q)) ? v : b))
        Q[k] = q
      }
      return Q
    }
    let TM = dalModello.T, Q = metti(TM)
    // una mano chiusa ha le punte dalla parte del palmo: se stanno dall'altra, il palmo guardava dall'altra parte
    const verso = DITA.slice(1).reduce((s, d) => { const n0 = Q['nocca_' + d + l], ap = Q['apice_' + d + l]; return n0 && ap ? s + dot(sub(ap, n0), TM.n) : s }, 0)
    if (nuvola.length && verso < -0.01) { TM = { ...TM, n: mul(TM.n, -1), w: mul(TM.w, -1) }; Q = metti(TM) }
    for (const k of manca) sk.punti[k] = { xyz: Q[k], orig: Q[k], viste: [], scarto_cm: 0, ritoccato: false, stimato: true, superficie: SUPERFICIE(k) }
    ditaNaturali(l); bozza()
  }
  const H = [...PUNTI_MANO.filter((k) => k.endsWith(l)), 'polso' + l].map((k) => sk.punti[k].xyz)
  const lo = [0, 1, 2].map((c) => Math.min(...H.map((h) => h[c]))), hi = [0, 1, 2].map((c) => Math.max(...H.map((h) => h[c])))
  S.taglio = { lato: l, centro: tondo(mul(add(lo as V, hi as V), 0.5)), mezzo: +Math.max(0.06, Math.max(...hi.map((h, c) => h - lo[c])) / 2 + 0.03).toFixed(3) }
  S.fase = 'mani'
  return stato()
} })
simula({ nome: 'mondo3d.accoppia.mano.togliTaglio', area: A, descrizione: 'Toglie il ritaglio: si rivede tutto il modello', esegui: () => { S.taglio = null; return stato() } })

/** il pannello di precisione: 3 fette del modello attraverso il punto, in radiografia */
simula({ nome: 'mondo3d.accoppia.precisione', area: A, descrizione: 'Le 3 fette (Trasversale, Sagittale, Frontale) attraverso il punto scelto', esegui: ({ punto, zoom }): Precisione => {
  const k = String(punto), x = puntoDa(k), p = x.xyz, Z = eMano(k) ? [0.03, 0.05, 0.08] : [0.08, 0.12, 0.18], mezzo = Z[Math.max(0, Math.min(2, Number(zoom ?? 1)))]
  const tri = triVicini(p, mezzo * 1.5), B = basiPiani(k), prop = centroProposto(k)
  const fette: Fetta[] = (['tr', 'sa', 'fr'] as const).map((id) => {
    const P = B[id], seg = taglia(tri, p, P.n, P.u, P.v), lin = contorni(seg)
    const vicini = Object.entries(S.sk!.punti).filter(([k2]) => k2 !== k).map(([k2, y]) => ({ k2, d: sub(y.xyz, p) }))
      .filter(({ d }) => Math.abs(dot(d, P.n)) <= (eMano(k) ? 0.01 : 0.03) && Math.abs(dot(d, P.u)) <= mezzo && Math.abs(dot(d, P.v)) <= mezzo)
      .map(({ k2, d }) => ({ nome: NOMI[k2] ?? k2, u: +dot(d, P.u).toFixed(4), v: +dot(d, P.v).toFixed(4) }))
    const c = prop ? sub(prop, p) : null
    return {
      piano: id, nome: P.nome, su: P.su, vicini,
      contorni: lin.map((l) => ({ pts: l.pts.flat().map((v) => +v.toFixed(4)), chiuso: l.chiuso })),
      centro: c ? [+dot(c, P.u).toFixed(4), +dot(c, P.v).toFixed(4)] : null,
    }
  })
  const d = sub(x.xyz, x.orig)
  return {
    punto: k, nome: NOMI[k] ?? k, mezzo, zoom: Z, fette,
    scostamento: [+(d[0] * 100).toFixed(1), +(d[1] * 100).toFixed(1), +(d[2] * 100).toFixed(1)],
    asse: tondo(B.tr.n),
    dalCentro: prop ? +(len(sub(prop, p)) * 100).toFixed(1) : null,
    gestoCentro: k === 'naso' ? 'Alla punta del naso' : k === 'cima' ? 'Alla sommità' : k.startsWith('punta') ? 'Alla punta del piede' : k.startsWith('apice_') ? 'Alla punta del dito' : eMano(k) ? 'Al centro dello spessore' : 'Al centro del volume',
  }
} })

simula({ nome: 'mondo3d.accoppia.colpo', area: A, descrizione: 'Il punto della superficie del modello toccato da un raggio (per le note)', esegui: ({ origine, verso }) => {
  if (!S.geo) throw new Error('Apri prima il modello')
  const o = origine as V, d = norm(verso as V), t = colpi(o, d)
  return t.length ? tondo(add(o, mul(d, t[0]))) : null
} })
simula({ nome: 'mondo3d.accoppia.nota.salva', area: A, descrizione: '📌 Nota attaccata a un punto del modello (Verifica)', esegui: ({ testo, xyz: q, vista }) => {
  if (!S.info) throw new Error('Apri prima il modello')
  const t = String(testo ?? '').trim()
  if (!t) throw new Error('La nota è vuota')
  const p = tondo(q as V), vicino = S.sk ? Object.entries(S.sk.punti).sort((a, b) => len(sub(a[1].xyz, p)) - len(sub(b[1].xyz, p)))[0]?.[0] ?? null : null
  segna('nota')
  S.note.push({ codice: `nt-${String(S.note.length + 1).padStart(4, '0')}`, testo: t, xyz: p, vista: (['fronte', 'lato', 'alto'].includes(String(vista)) ? vista : 'fronte') as NotaPunto['vista'], puntoVicino: vicino, quando: new Date().toISOString() })
  try { memoria()?.setItem(chiave('note'), JSON.stringify(S.note)) } catch { /* niente spazio */ }
  return stato()
} })
simula({ nome: 'mondo3d.accoppia.nota.togli', area: A, descrizione: 'Toglie una nota', esegui: ({ codice }) => {
  segna('togli nota'); S.note = S.note.filter((n) => n.codice !== codice)
  try { memoria()?.setItem(chiave('note'), JSON.stringify(S.note)) } catch { /* niente spazio */ }
  return stato()
} })

simula({ nome: 'mondo3d.accoppia.annulla', area: A, descrizione: 'Annulla l\u2019ultimo cambio dello scheletro o delle note', esegui: () => {
  const f = S.indietro.pop()
  if (!f) return stato()
  S.avanti.push(JSON.stringify({ sk: S.sk, note: S.note })); S.ultimaAvanti.push(S.ultima.pop() ?? '')
  const x = JSON.parse(f) as { sk: Scheletro | null; note: NotaPunto[] }
  S.sk = x.sk; S.note = x.note; bozza()
  return stato()
} })
simula({ nome: 'mondo3d.accoppia.ripeti', area: A, descrizione: 'Rifà quello che hai annullato', esegui: () => {
  const f = S.avanti.pop()
  if (!f) return stato()
  S.indietro.push(JSON.stringify({ sk: S.sk, note: S.note })); S.ultima.push(S.ultimaAvanti.pop() ?? '')
  const x = JSON.parse(f) as { sk: Scheletro | null; note: NotaPunto[] }
  S.sk = x.sk; S.note = x.note; bozza()
  return stato()
} })
