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
const SUPERFICIE = (k: string) => k === 'naso' || k === 'cima' || k.startsWith('punta')

// La sagoma frontale della bambola RIF-0001 ad A (ricavata nel Banco da sagoma.py): ◆ punti e ● pezzi.
const SAGOMA: Sagoma = {
  w: 592, h: 900,
  punti: { cima: [296, 24.9], testa: [296, 52], naso: [296, 76.9], spalla_S: [369.4, 211.7], gomito_S: [429.2, 277.4], polso_S: [519.3, 359.6], anca_S: [334.9, 393.6], ginocchio_S: [331.8, 603.8], caviglia_S: [323.5, 813.1], collopiede_S: [339, 842], punta_S: [325, 870], spalla_D: [222.6, 211.7], gomito_D: [162.8, 277.4], polso_D: [72.7, 359.6], anca_D: [257.1, 393.6], ginocchio_D: [260.2, 603.8], caviglia_D: [268.5, 813.1], collopiede_D: [253, 842], punta_D: [267, 870] },
  pezzi: { bacino: [296, 376.4], vita: [296, 295.7], petto: [296, 174.6], testa: [296, 92.8], coscia_S: [333.9, 524.9], coscia_D: [258.1, 524.9], ginocchio_S: [331.8, 603.8], ginocchio_D: [260.2, 603.8], stinco_S: [327.7, 721.5], stinco_D: [264.3, 721.5], piede_S: [324.4, 838.4], piede_D: [267.6, 838.4], spalla_S: [361.7, 194.4], spalla_D: [230.3, 194.4], braccio_S: [388.9, 233.5], braccio_D: [203.1, 233.5], gomito_S: [429.2, 277.4], gomito_D: [162.8, 277.4], avambraccio_S: [479.6, 323.8], avambraccio_D: [112.4, 323.8], polso_S: [519.3, 359.6], polso_D: [72.7, 359.6], mano_S: [558.8, 403.3], mano_D: [33.2, 403.3] },
  linee: OSSA,
}

// ---------- stato (nel back: un file per modello in dati/mondo-3d/accoppiamenti/<modello>/) ----------
interface Stato { info: InfoModello | null; geo: GeometriaModello | null; sk: Scheletro | null; note: NotaPunto[]; fase: IdFase; indietro: string[]; avanti: string[]; ultima: string[]; ultimaAvanti: string[] }
let S: Stato = nuovo()
function nuovo(): Stato { return { info: null, geo: null, sk: null, note: [], fase: 'modello', indietro: [], avanti: [], ultima: [], ultimaAvanti: [] } }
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
  let L: V = sub([1, 0, 0], mul(b, b[0])); if (len(L) < 1e-3) L = [0, 0, 1]; L = norm(L)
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
  if (k.startsWith('punta')) { const cv = xyz('caviglia' + k.slice(-2)); dir = cv ? sub(c, cv) : F; dir = [dir[0], 0, dir[2]]; if (len(dir) < 1e-3) dir = F; dir = norm(dir) }
  const R = k === 'naso' ? 0.05 : 0.07, tri = triVicini(c, 0.12)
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
  const { tr } = basiPiani(k), c = centroAnelli(contorni(taglia(triVicini(p, 0.18), p, tr.n, tr.u, tr.v)))
  return c && tondo(add(p, add(mul(tr.u, c[0]), mul(tr.v, c[1]))))
}

function deveEsserci(): Scheletro { if (!S.sk) throw new Error('Manca lo scheletro: aprilo nella fase 2'); return S.sk }
function puntoDa(k: string): PuntoScheletro {
  const sk = deveEsserci(), x = sk.punti[k]
  if (!x) throw new Error(`${NOMI[k] ?? k}: punto non ancora trovato. Sceglilo sulla sagoma e clicca sul modello per metterlo`)
  return x
}
function aggiornaMancano() { if (S.sk) S.sk.mancano = PUNTI_CORPO.filter((k) => !S.sk!.punti[k]) }
function vuoto(): Scheletro { return { modello: S.info?.nome ?? '', metodo: 'a mano', stato: 'nuovo', salvato: null, punti: {}, ossa: OSSA, nomi: NOMI, mancano: [...PUNTI_CORPO] } }

/** legge uno scheletro da un JSON (dalle foto o salvato): accetta {punti: {k: {xyz,…}}} */
export function leggiScheletro(testo: string): Scheletro {
  const j = JSON.parse(testo) as { metodo?: string; stato?: string; aggiornato?: string; punti?: Record<string, Partial<PuntoScheletro> & { xyz: V }> }
  if (!j.punti || typeof j.punti !== 'object') throw new Error('Il file non ha i punti di uno scheletro')
  const sk = vuoto()
  sk.metodo = j.metodo ?? 'dal file'
  sk.stato = j.stato === 'ufficiale' ? 'ufficiale' : j.stato === 'bozza' ? 'bozza' : 'nuovo'
  sk.salvato = j.aggiornato ?? null
  for (const [k, x] of Object.entries(j.punti)) {
    if (!PUNTI_CORPO.includes(k) || !Array.isArray(x.xyz)) continue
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
    { id: 'mani', nome: 'Mani', cosa: 'Palmo, nocche, giunti e punte delle dita', passi: [] },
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
function stato(): StatoAccoppiamento {
  return {
    modello: S.info, scheletro: S.sk, fasi: fasi(), faseAttiva: S.fase, note: S.note,
    storia: { annulla: S.ultima.at(-1) ?? null, ripeti: S.ultimaAvanti.at(-1) ?? null },
  }
}

// ---------- azioni ----------
const A = 'creature'
simula({ nome: 'mondo3d.accoppia.stato', area: A, descrizione: 'Lo stato dell\u2019accoppiamento: modello, scheletro, fasi, note, Annulla', esegui: () => stato() })
simula({ nome: 'mondo3d.accoppia.sagoma', area: A, descrizione: 'La sagoma della bambola per scegliere punti (◆) e pezzi (●)', esegui: () => SAGOMA })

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
  sk.stato = 'ufficiale'; sk.salvato = new Date().toISOString()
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
  if (!PUNTI_CORPO.includes(k)) throw new Error('Punto sconosciuto')
  const o = origine as V, d = norm(verso as V), t = colpi(o, d)
  if (!t.length) throw new Error('Il clic non tocca il modello')
  const a = add(o, mul(d, t[0])), uscita = t.find((s) => s > t[0] + 0.003), b = uscita != null ? add(o, mul(d, uscita)) : null
  const sup = SUPERFICIE(k), dentro = !sup && b && len(sub(b, a)) <= 0.35
  const q = tondo(dentro ? mul(add(a, b!), 0.5) : a)
  segna(`clic su ${NOMI[k]}`)
  const x = sk.punti[k]
  if (x) { x.xyz = q; x.ritoccato = true } else sk.punti[k] = { xyz: q, orig: q, viste: [], scarto_cm: 0, ritoccato: true, stimato: false, superficie: sup }
  aggiornaMancano(); bozza()
  return stato()
} })
/** cursori Sinistra/Su/Avanti ±20 cm dal punto delle foto */
simula({ nome: 'mondo3d.accoppia.punto.cursori', area: A, descrizione: 'Sposta il punto coi cursori Sinistra/Su/Avanti, ±20 cm dal punto delle foto', esegui: ({ punto, cm, gesto }) => {
  const k = String(punto), x = puntoDa(k), c = (cm as number[]).map((v) => Math.max(-20, Math.min(20, Math.round(v * 10) / 10)))
  if (gesto !== 'continua') segna(`cursori di ${NOMI[k]}`)
  x.xyz = tondo(add(x.orig, mul(c as V, 0.01))); x.ritoccato = true
  bozza(); return stato()
} })
simula({ nome: 'mondo3d.accoppia.punto.sposta', area: A, descrizione: 'Mette il punto in una posizione (maniglia o trascinamento nella fetta)', esegui: ({ punto, xyz: q, gesto }) => {
  const k = String(punto), x = puntoDa(k)
  if (gesto !== 'continua') segna(`sposta ${NOMI[k]}`)
  x.xyz = tondo(q as V); x.ritoccato = true
  bozza(); return stato()
} })
/** spostamento lungo gli assi della radiografia: Lungo l'osso, Di lato, Avanti (in cm) */
simula({ nome: 'mondo3d.accoppia.punto.assi', area: A, descrizione: 'Sposta il punto lungo l\u2019osso, di lato o avanti (cm)', esegui: ({ punto, asse, cm, gesto }) => {
  const k = String(punto), x = puntoDa(k), B = basiPiani(k), dir = asse === 'v' ? B.sa.v : asse === 'u' ? B.tr.u : B.tr.v
  if (gesto !== 'continua') segna(`precisione di ${NOMI[k]}`)
  x.xyz = tondo(add(x.xyz, mul(dir, Number(cm) / 100))); x.ritoccato = true
  bozza(); return stato()
} })
simula({ nome: 'mondo3d.accoppia.punto.centro', area: A, descrizione: '⊙ Porta il punto al centro del volume (o alla punta per naso, sommità e piedi)', esegui: ({ punto }) => {
  const k = String(punto), x = puntoDa(k), c = centroProposto(k)
  if (!c) throw new Error('Qui la sezione non trova un contorno chiuso attorno al punto')
  segna(`⊙ ${NOMI[k]}`); x.xyz = c; x.ritoccato = true
  bozza(); return stato()
} })
simula({ nome: 'mondo3d.accoppia.punto.azzera', area: A, descrizione: 'Torna al punto delle foto', esegui: ({ punto }) => {
  const k = String(punto), x = puntoDa(k)
  segna(`azzera ${NOMI[k]}`); x.xyz = [...x.orig]; x.ritoccato = false
  bozza(); return stato()
} })

/** il pannello di precisione: 3 fette del modello attraverso il punto, in radiografia */
simula({ nome: 'mondo3d.accoppia.precisione', area: A, descrizione: 'Le 3 fette (Trasversale, Sagittale, Frontale) attraverso il punto scelto', esegui: ({ punto, zoom }): Precisione => {
  const k = String(punto), x = puntoDa(k), p = x.xyz, Z = [0.08, 0.12, 0.18], mezzo = Z[Math.max(0, Math.min(2, Number(zoom ?? 1)))]
  const tri = triVicini(p, mezzo * 1.5), B = basiPiani(k), prop = centroProposto(k)
  const fette: Fetta[] = (['tr', 'sa', 'fr'] as const).map((id) => {
    const P = B[id], seg = taglia(tri, p, P.n, P.u, P.v), lin = contorni(seg)
    const vicini = Object.entries(S.sk!.punti).filter(([k2]) => k2 !== k).map(([k2, y]) => ({ k2, d: sub(y.xyz, p) }))
      .filter(({ d }) => Math.abs(dot(d, P.n)) <= 0.03 && Math.abs(dot(d, P.u)) <= mezzo && Math.abs(dot(d, P.v)) <= mezzo)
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
    gestoCentro: k === 'naso' ? 'Alla punta del naso' : k === 'cima' ? 'Alla sommità' : k.startsWith('punta') ? 'Alla punta del piede' : 'Al centro del volume',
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
