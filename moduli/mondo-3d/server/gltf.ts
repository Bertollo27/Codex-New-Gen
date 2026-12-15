// IL PONTE VERSO LA COTTURA: il progetto grezzo come file glTF 2.0 (lo standard aperto dei modelli 3D).
// Ogni forma è un nodo con la sua forma base in scala vera e porta le sue proprietà negli «extras» del nodo:
// Blender le importa come proprietà personalizzate dell'oggetto, così la cottura (grado 2) legge da lì codice, tipo,
// materiale, ordine, condizione, ceto, uso, animazione, suono e dettaglio. Il colore del grezzo è solo un aiuto per guardarlo.
// Assi: il progetto è in metri con z verso l'alto; glTF vuole y verso l'alto, quindi tutte le forme stanno sotto un
// nodo radice girato di -90° attorno a x (Blender all'importazione lo rimette dritto).

import { Errore } from './catalogo.ts'
import type { Contesto } from './catalogo.ts'
import { grezzo } from './progetti.ts'
import { PROPRIETA, valore } from './vocabolario.ts'
import type { Forma, Primitiva, Terna } from '../condiviso.ts'

interface Geometria { pos: number[]; nor: number[]; idx: number[] }
const N = 24 // spicchi di cilindri, coni e sfere

function blocco(): Geometria {
  const g: Geometria = { pos: [], nor: [], idx: [] }
  const facce: [Terna, Terna, Terna][] = [ // normale, asse u, asse v
    [[1, 0, 0], [0, 1, 0], [0, 0, 1]], [[-1, 0, 0], [0, -1, 0], [0, 0, 1]], [[0, 1, 0], [-1, 0, 0], [0, 0, 1]],
    [[0, -1, 0], [1, 0, 0], [0, 0, 1]], [[0, 0, 1], [1, 0, 0], [0, 1, 0]], [[0, 0, -1], [1, 0, 0], [0, -1, 0]],
  ]
  for (const [n, u, v] of facce) {
    const b = g.pos.length / 3
    for (const [a, c] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      g.pos.push(...[0, 1, 2].map((i) => n[i] * 0.5 + u[i] * a * 0.5 + v[i] * c * 0.5)); g.nor.push(...n)
    }
    g.idx.push(b, b + 1, b + 2, b, b + 2, b + 3)
  }
  return g
}

function piano(): Geometria {
  return { pos: [-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0], nor: [0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], idx: [0, 1, 2, 0, 2, 3] }
}

/** Un fondo (o un tappo) a disco: centro + giro. */
function disco(g: Geometria, z: number, su: boolean) {
  const c = g.pos.length / 3
  g.pos.push(0, 0, z); g.nor.push(0, 0, su ? 1 : -1)
  for (let i = 0; i <= N; i++) { const a = (i / N) * Math.PI * 2; g.pos.push(Math.cos(a) * 0.5, Math.sin(a) * 0.5, z); g.nor.push(0, 0, su ? 1 : -1) }
  for (let i = 0; i < N; i++) g.idx.push(...(su ? [c, c + 1 + i, c + 2 + i] : [c, c + 2 + i, c + 1 + i]))
}

function cilindro(): Geometria {
  const g: Geometria = { pos: [], nor: [], idx: [] }
  for (let i = 0; i <= N; i++) {
    const a = (i / N) * Math.PI * 2, x = Math.cos(a), y = Math.sin(a)
    g.pos.push(x * 0.5, y * 0.5, -0.5, x * 0.5, y * 0.5, 0.5); g.nor.push(x, y, 0, x, y, 0)
  }
  for (let i = 0; i < N; i++) { const a = i * 2; g.idx.push(a, a + 2, a + 3, a, a + 3, a + 1) }
  disco(g, 0.5, true); disco(g, -0.5, false)
  return g
}

function cono(): Geometria {
  const g: Geometria = { pos: [], nor: [], idx: [] }
  const l = Math.hypot(1, 0.5) // fianco: raggio 0,5 alto 1
  for (let i = 0; i <= N; i++) {
    const a = (i / N) * Math.PI * 2, x = Math.cos(a), y = Math.sin(a), n = [x / l, y / l, 0.5 / l]
    g.pos.push(x * 0.5, y * 0.5, -0.5, 0, 0, 0.5); g.nor.push(...n, ...n)
  }
  for (let i = 0; i < N; i++) { const a = i * 2; g.idx.push(a, a + 2, a + 1) }
  disco(g, -0.5, false)
  return g
}

function sfera(): Geometria {
  const g: Geometria = { pos: [], nor: [], idx: [] }, M = N / 2
  for (let j = 0; j <= M; j++) for (let i = 0; i <= N; i++) {
    const t = (j / M) * Math.PI, a = (i / N) * Math.PI * 2
    const n = [Math.sin(t) * Math.cos(a), Math.sin(t) * Math.sin(a), Math.cos(t)]
    g.pos.push(...n.map((x) => x * 0.5)); g.nor.push(...n)
  }
  for (let j = 0; j < M; j++) for (let i = 0; i < N; i++) {
    const a = j * (N + 1) + i, b = a + N + 1
    g.idx.push(a, b, a + 1, a + 1, b, b + 1)
  }
  return g
}

/** Il muro curvo: tratto di anello di raggio esterno 0,5 e interno ri attorno al centro, da 0 ad «angolo» gradi. */
function curvo(angolo: number, ri: number): Geometria {
  const g: Geometria = { pos: [], nor: [], idx: [] }, S = Math.max(2, Math.ceil(angolo / 7.5)), A = (angolo * Math.PI) / 180
  const quad = (a: number[], b: number[], c: number[], d: number[], n: number[] | ((p: number[]) => number[])) => {
    const k = g.pos.length / 3
    for (const p of [a, b, c, d]) { g.pos.push(...p); g.nor.push(...(typeof n === 'function' ? n(p) : n)) }
    g.idx.push(k, k + 1, k + 2, k, k + 2, k + 3)
  }
  const p = (r: number, i: number, z: number) => [Math.cos((A * i) / S) * r, Math.sin((A * i) / S) * r, z]
  const radiale = (v: number[]) => { const l = Math.hypot(v[0], v[1]); return [v[0] / l, v[1] / l, 0] }
  for (let i = 0; i < S; i++) {
    quad(p(0.5, i, -0.5), p(0.5, i + 1, -0.5), p(0.5, i + 1, 0.5), p(0.5, i, 0.5), radiale)                         // fuori
    quad(p(ri, i + 1, -0.5), p(ri, i, -0.5), p(ri, i, 0.5), p(ri, i + 1, 0.5), (v) => radiale(v).map((x) => -x))   // dentro
    quad(p(ri, i, 0.5), p(0.5, i, 0.5), p(0.5, i + 1, 0.5), p(ri, i + 1, 0.5), [0, 0, 1])                           // cima
    quad(p(ri, i + 1, -0.5), p(0.5, i + 1, -0.5), p(0.5, i, -0.5), p(ri, i, -0.5), [0, 0, -1])                      // fondo
  }
  if (angolo < 360) { // le due teste
    quad(p(ri, 0, -0.5), p(0.5, 0, -0.5), p(0.5, 0, 0.5), p(ri, 0, 0.5), [0, -1, 0])
    quad(p(0.5, S, -0.5), p(ri, S, -0.5), p(ri, S, 0.5), p(0.5, S, 0.5), [-Math.sin(A), Math.cos(A), 0])
  }
  return g
}

const GEOMETRIE: Record<Exclude<Primitiva, 'curvo'>, () => Geometria> = { blocco, cilindro, piano, sfera, cono }
/** La forma base di una forma: per il muro curvo dipende da angolo e spessore (la maglia si condivide fra uguali). */
const base = (f: Forma) => f.primitiva === 'curvo' && f.curva ? `curvo ${f.curva.angolo} ${(0.5 - f.curva.spessore / f.dim[0]).toFixed(4)}` : f.primitiva
const geometria = (k: string) => { const [pr, a, ri] = k.split(' '); return pr === 'curvo' ? curvo(Number(a), Number(ri)) : GEOMETRIE[pr as Exclude<Primitiva, 'curvo'>]() }

/** Gradi nell'ordine di Blender (x, poi y, poi z) → quaternione [x, y, z, w]. */
export function quaternione(r: Terna): [number, number, number, number] {
  const [x, y, z] = r.map((g) => (g * Math.PI) / 360)
  const [cx, sx, cy, sy, cz, sz] = [Math.cos(x), Math.sin(x), Math.cos(y), Math.sin(y), Math.cos(z), Math.sin(z)]
  // q = qz · qy · qx
  return [sx * cy * cz - cx * sy * sz, cx * sy * cz + sx * cy * sz, cx * cy * sz - sx * sy * cz, cx * cy * cz + sx * sy * sz]
}

const rgb = (c: string) => [1, 3, 5].map((i) => { const s = parseInt(c.slice(i, i + 2), 16) / 255; return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4 }) // da sRGB a lineare

/** Le proprietà come le legge la cottura: per i valori codice e nome, per i numeri il numero. */
function extras(ctx: Contesto, f: Forma) {
  const proprieta: Record<string, unknown> = {}
  for (const p of PROPRIETA) {
    const v = f.proprieta[p.chiave]
    if (v === undefined) continue
    proprieta[p.chiave] = typeof v === 'number' ? v : { codice: v, nome: valore(ctx, v)?.nome ?? '?' }
  }
  return { codice: f.codice, nome: f.nome, primitiva: f.primitiva, dim: f.dim, ...(f.curva ? { curva: f.curva } : {}), proprieta }
}

export function gltf(ctx: Contesto, codice: unknown, colore: (f: Forma) => string) {
  const p = grezzo(ctx, codice)
  if (!p.forme.length) throw new Errore('Il progetto è vuoto')
  const dati: number[][] = [] // pezzi del buffer, già allineati a 4 byte
  const bufferViews: object[] = [], accessors: object[] = []
  let scarto = 0
  const vista = (byte: Uint8Array, target: number) => {
    const lungo = byte.length, pad = (4 - (lungo % 4)) % 4
    dati.push([...byte, ...new Array(pad).fill(0)])
    bufferViews.push({ buffer: 0, byteOffset: scarto, byteLength: lungo, target })
    scarto += lungo + pad
    return bufferViews.length - 1
  }
  const usate = [...new Set(p.forme.map(base))]
  const acc = new Map<string, { pos: number; nor: number; idx: number }>()
  for (const pr of usate) {
    const g = geometria(pr), n = g.pos.length / 3
    const min = [0, 1, 2].map((i) => Math.min(...g.pos.filter((_, k) => k % 3 === i))), max = [0, 1, 2].map((i) => Math.max(...g.pos.filter((_, k) => k % 3 === i)))
    accessors.push({ bufferView: vista(new Uint8Array(new Float32Array(g.pos).buffer), 34962), componentType: 5126, count: n, type: 'VEC3', min, max })
    accessors.push({ bufferView: vista(new Uint8Array(new Float32Array(g.nor).buffer), 34962), componentType: 5126, count: n, type: 'VEC3' })
    accessors.push({ bufferView: vista(new Uint8Array(new Uint16Array(g.idx).buffer), 34963), componentType: 5123, count: g.idx.length, type: 'SCALAR' })
    acc.set(pr, { pos: accessors.length - 3, nor: accessors.length - 2, idx: accessors.length - 1 })
  }
  // un materiale per colore, una mesh per coppia forma base + colore
  const materiali = new Map<string, number>(), mesh = new Map<string, number>()
  const materials: object[] = [], meshes: object[] = []
  const meshDi = (f: Forma) => {
    const c = colore(f), b = base(f), k = `${b} ${c}`
    if (!materiali.has(c)) { materials.push({ name: `grezzo ${c}`, pbrMetallicRoughness: { baseColorFactor: [...rgb(c), 1], metallicFactor: 0, roughnessFactor: 0.9 }, doubleSided: true }); materiali.set(c, materials.length - 1) }
    if (!mesh.has(k)) { const a = acc.get(b)!; meshes.push({ name: k, primitives: [{ attributes: { POSITION: a.pos, NORMAL: a.nor }, indices: a.idx, material: materiali.get(c) }] }); mesh.set(k, meshes.length - 1) }
    return mesh.get(k)!
  }
  const nodes: object[] = [{ name: p.nome, rotation: [-Math.SQRT1_2, 0, 0, Math.SQRT1_2], children: p.forme.map((_, i) => i + 1) }]
  for (const f of p.forme) nodes.push({ name: `${f.codice} ${f.nome}`, mesh: meshDi(f), translation: f.pos, rotation: quaternione(f.rot),
    scale: f.primitiva === 'piano' ? [f.dim[0], f.dim[1], 1] : f.dim, extras: extras(ctx, f) })
  const tutto = Uint8Array.from(dati.flat())
  return {
    asset: { version: '2.0', generator: 'Codex New Gen · Mondo 3D' },
    extras: { progetto: p.codice, nome: p.nome, livello: p.livello, versione: p.versione, unita: 'metri', assi: 'x est, y nord, z alto' },
    scene: 0, scenes: [{ name: p.nome, nodes: [0] }], nodes, meshes, materials, accessors, bufferViews,
    buffers: [{ byteLength: tutto.length, uri: `data:application/octet-stream;base64,${Buffer.from(tutto).toString('base64')}` }],
  }
}
