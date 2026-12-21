// LE RICETTE A SOLIDI (Nico 21/12: manifold-3d è uno strumento fisso del banco, «ogni volta che è necessario e
// vantaggioso»). Per i solidi netti (armi, armature, oggetti, arredi) e per unire e tagliare pezzi: solidi esatti, con
// spigoli, fori e scanalature veri, invece della griglia a 5 mm che li fa a gradini. La scultura morbida resta al campo.
//
// Una ricetta è un JSON (formato «solidi/1») che si può scrivere a mano, dalla pagina o da Claude con la porta:
//   { formato: 'solidi/1', nome, pezzi: [ { nome, forma: Nodo } ] }        misure in metri, y in alto
//   Nodo = primitiva | operazione, con sposta / ruota (gradi) / scala facoltativi:
//     { cubo: [x, y, z] }   { cilindro: { h, r, r2?, lati? } }   { sfera: { r, lati? } }
//     { estrusione: { profilo: [[x, y]…], h, cima?: numero | [sx, sy], torsione?, passi? } }   (profilo nel piano xy, si alza in z)
//     { tornio: { profilo: [[r, y]…], gradi?, lati? } }
//     { unisci: [Nodo…] }   { togli: [Nodo…] } (il primo meno gli altri)   { interseca: [Nodo…] }   { scafo: [Nodo…] }
// Ogni pezzo diventa una maglia col suo nome nel .glb (attributo _PEZZO e extras.pezzi, come concordato con la Bottega).
import Module from 'manifold-3d'
import { ErroreComune } from './errori.ts'

type V3 = [number, number, number]
export interface Nodo {
  cubo?: V3
  cilindro?: { h: number; r: number; r2?: number; lati?: number }
  sfera?: { r: number; lati?: number }
  estrusione?: { profilo: [number, number][]; h: number; cima?: number | [number, number]; torsione?: number; passi?: number }
  tornio?: { profilo: [number, number][]; gradi?: number; lati?: number }
  unisci?: Nodo[]; togli?: Nodo[]; interseca?: Nodo[]; scafo?: Nodo[]
  sposta?: V3; ruota?: V3; scala?: number | V3
}
export interface RicettaSolidi { formato: 'solidi/1'; nome: string; pezzi: { nome: string; forma: Nodo }[] }
export interface PezzoSolido { nome: string; v: Float32Array; i: Uint32Array; triangoli: number; volume: number; fori: number }

const no = (perche: string) => new ErroreComune(`Ricetta a solidi non valida: ${perche}`, 'BS-0018')
const MAX_NODI = 2000, MAX_LATI = 256, MISURA = 100   // al massimo 100 m: oltre è un errore di unità
const num = (x: unknown, dove: string, min = -MISURA, max = MISURA) => { if (typeof x !== 'number' || !Number.isFinite(x) || x < min || x > max) throw no(dove); return x }
const v3 = (x: unknown, dove: string): V3 => { if (!Array.isArray(x) || x.length !== 3) throw no(dove); return x.map((n) => num(n, dove)) as V3 }
const lati = (x: unknown, dove: string) => x == null ? undefined : Math.round(num(x, dove, 3, MAX_LATI))
const profilo = (x: unknown, dove: string): [number, number][] => {
  if (!Array.isArray(x) || x.length < 3 || x.length > 2000) throw no(dove)
  return x.map((p) => { if (!Array.isArray(p) || p.length !== 2) throw no(dove); return [num(p[0], dove), num(p[1], dove)] as [number, number] })
}

/** Controlla tutta la ricetta prima di costruire: forme, misure, quanti nodi. */
export function controlla (x: unknown): RicettaSolidi {
  const r = x as RicettaSolidi
  if (!r || typeof r !== 'object' || r.formato !== 'solidi/1') throw no('formato (serve «solidi/1»)')
  if (typeof r.nome !== 'string' || !r.nome.trim() || r.nome.length > 120) throw no('nome')
  if (!Array.isArray(r.pezzi) || !r.pezzi.length || r.pezzi.length > 200) throw no('pezzi')
  let nodi = 0
  const nodo = (n: unknown, dove: string): Nodo => {
    if (++nodi > MAX_NODI) throw no(`più di ${MAX_NODI} forme`)
    if (!n || typeof n !== 'object' || Array.isArray(n)) throw no(dove)
    const d = n as Record<string, unknown>, o: Nodo = {}
    const tipi = ['cubo', 'cilindro', 'sfera', 'estrusione', 'tornio', 'unisci', 'togli', 'interseca', 'scafo'].filter((k) => k in d)
    if (tipi.length !== 1) throw no(`${dove}: serve una forma sola (cubo, cilindro, sfera, estrusione, tornio, unisci, togli, interseca, scafo)`)
    const t = tipi[0], q = d[t] as Record<string, unknown>
    if (t === 'cubo') o.cubo = v3(q, `${dove}.cubo`).map((v) => num(v, `${dove}.cubo`, 1e-5)) as V3
    else if (t === 'cilindro') o.cilindro = { h: num(q?.h, `${dove}.h`, 1e-5), r: num(q?.r, `${dove}.r`, 0), r2: q?.r2 == null ? undefined : num(q.r2, `${dove}.r2`, 0), lati: lati(q?.lati, `${dove}.lati`) }
    else if (t === 'sfera') o.sfera = { r: num(q?.r, `${dove}.r`, 1e-5), lati: lati(q?.lati, `${dove}.lati`) }
    else if (t === 'estrusione') {
      const c = q?.cima
      o.estrusione = { profilo: profilo(q?.profilo, `${dove}.profilo`), h: num(q?.h, `${dove}.h`, 1e-5), torsione: q?.torsione == null ? undefined : num(q.torsione, `${dove}.torsione`, -3600, 3600), passi: q?.passi == null ? undefined : Math.round(num(q.passi, `${dove}.passi`, 0, 500)) }
      if (c != null) o.estrusione.cima = Array.isArray(c) ? [num(c[0], `${dove}.cima`, 0), num(c[1], `${dove}.cima`, 0)] : num(c, `${dove}.cima`, 0)
    } else if (t === 'tornio') o.tornio = { profilo: profilo(q?.profilo, `${dove}.profilo`), gradi: q?.gradi == null ? undefined : num(q.gradi, `${dove}.gradi`, 1, 360), lati: lati(q?.lati, `${dove}.lati`) }
    else {
      if (!Array.isArray(q) || !q.length || q.length > 500) throw no(`${dove}.${t}`)
      ;(o as Record<string, Nodo[]>)[t] = q.map((m, i) => nodo(m, `${dove}.${t}[${i}]`))
    }
    if (d.sposta != null) o.sposta = v3(d.sposta, `${dove}.sposta`)
    if (d.ruota != null) o.ruota = v3(d.ruota, `${dove}.ruota`).map((v) => num(v, `${dove}.ruota`, -3600, 3600)) as V3
    if (d.scala != null) o.scala = typeof d.scala === 'number' ? num(d.scala, `${dove}.scala`, 1e-4) : v3(d.scala, `${dove}.scala`)
    return o
  }
  const pezzi = r.pezzi.map((p, i) => {
    if (!p || typeof p.nome !== 'string' || !p.nome.trim() || p.nome.length > 80) throw no(`pezzi[${i}].nome`)
    return { nome: p.nome.trim(), forma: nodo(p.forma, p.nome) }
  })
  return { formato: 'solidi/1', nome: r.nome.trim(), pezzi }
}

type W = Awaited<ReturnType<typeof Module>>
let wasm: W | null = null
async function motore (): Promise<W> {
  if (!wasm) { wasm = await Module(); (wasm as unknown as { setup?: () => void }).setup?.() }
  return wasm
}

/** Costruisce i pezzi con manifold: solidi esatti, chiusi, coi loro fori. */
export async function costruisci (x: unknown): Promise<{ ricetta: RicettaSolidi; pezzi: PezzoSolido[]; ms: number }> {
  const r = controlla(x), t0 = performance.now()
  const w = await motore(), { Manifold, CrossSection } = w
  type M = InstanceType<typeof Manifold>
  const da: M[] = []                                   // tutto ciò che si crea, da liberare alla fine (memoria WASM)
  const tieni = (m: M) => { da.push(m); return m }
  const fai = (n: Nodo): M => {
    let m: M
    if (n.cubo) m = tieni(Manifold.cube(n.cubo, true))
    else if (n.cilindro) m = tieni(Manifold.cylinder(n.cilindro.h, n.cilindro.r, n.cilindro.r2 ?? n.cilindro.r, n.cilindro.lati ?? 48, true).rotate([-90, 0, 0]))   // asse in y, come l'altezza
    else if (n.sfera) m = tieni(Manifold.sphere(n.sfera.r, n.sfera.lati ?? 48))
    else if (n.estrusione) {
      const e = n.estrusione, p = antiorario(e.profilo)
      m = tieni(Manifold.extrude(tieniCS(new CrossSection([p])), e.h, e.passi ?? 0, e.torsione ?? 0, e.cima ?? 1))
    } else if (n.tornio) m = tieni(Manifold.revolve(tieniCS(new CrossSection([antiorario(n.tornio.profilo)])), n.tornio.lati ?? 64, n.tornio.gradi ?? 360).rotate([-90, 0, 0]))   // il profilo (r, y) gira attorno all'asse y
    else if (n.unisci) m = tieni(Manifold.union(n.unisci.map(fai)))
    else if (n.togli) { const [a, ...b] = n.togli.map(fai); m = b.length ? tieni(a.subtract(tieni(Manifold.union(b)))) : a }
    else if (n.interseca) m = tieni(Manifold.intersection(n.interseca.map(fai)))
    else m = tieni(Manifold.hull(n.scafo!.map(fai)))
    if (n.scala != null) m = tieni(m.scale(n.scala))
    if (n.ruota) m = tieni(m.rotate(n.ruota))
    if (n.sposta) m = tieni(m.translate(n.sposta))
    return m
  }
  const sezioni: { delete: () => void }[] = []
  const tieniCS = <T extends { delete: () => void }>(c: T) => { sezioni.push(c); return c }
  try {
    const pezzi = r.pezzi.map((p) => {
      const m = fai(p.forma), stato = m.status()
      if (stato !== 'NoError') throw new ErroreComune(`Il pezzo «${p.nome}» non si costruisce (${stato})`, 'BS-0018')
      const g = m.getMesh(), np = g.numProp, nv = g.vertProperties.length / np, v = new Float32Array(nv * 3)
      for (let k = 0; k < nv; k++) { v[k * 3] = g.vertProperties[k * np]; v[k * 3 + 1] = g.vertProperties[k * np + 1]; v[k * 3 + 2] = g.vertProperties[k * np + 2] }
      return { nome: p.nome, v, i: new Uint32Array(g.triVerts), triangoli: m.numTri(), volume: m.volume(), fori: m.genus() }
    })
    if (pezzi.every((p) => !p.triangoli)) throw new ErroreComune('La ricetta a solidi non ha prodotto niente (forme vuote o profili sbagliati)', 'BS-0018')
    return { ricetta: r, pezzi, ms: performance.now() - t0 }
  } finally { for (const m of da) m.delete(); for (const c of sezioni) c.delete() }
}

/** manifold vuole i profili in senso antiorario (in senso orario darebbero un solido vuoto): si girano da soli. */
function antiorario (p: [number, number][]): [number, number][] {
  let a = 0
  for (let k = 0; k < p.length; k++) { const [x1, y1] = p[k], [x2, y2] = p[(k + 1) % p.length]; a += x1 * y2 - x2 * y1 }
  return a < 0 ? [...p].reverse() : p
}

/** I pezzi in un .glb: una maglia per pezzo col suo nome, attributo _PEZZO e extras.pezzi (accordo con la Bottega). */
export function glb (nome: string, pezzi: PezzoSolido[]): Uint8Array {
  const parti: Buffer[] = [], viste: object[] = [], accessori: object[] = [], maglie: object[] = [], nodi: object[] = []
  let off = 0
  const aggiungi = (b: Buffer, target: number) => {
    const pad = (4 - (b.length % 4)) % 4
    viste.push({ buffer: 0, byteOffset: off, byteLength: b.length, target }); parti.push(b, Buffer.alloc(pad)); off += b.length + pad
    return viste.length - 1
  }
  pezzi.forEach((p, k) => {
    const nv = p.v.length / 3, lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity]
    for (let q = 0; q < nv; q++) for (let a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], p.v[q * 3 + a]); hi[a] = Math.max(hi[a], p.v[q * 3 + a]) }
    const vp = aggiungi(Buffer.from(p.v.buffer, p.v.byteOffset, p.v.byteLength), 34962)
    accessori.push({ bufferView: vp, componentType: 5126, count: nv, type: 'VEC3', min: lo, max: hi })
    const pz = new Uint16Array(nv).fill(k + 1)
    const vz = aggiungi(Buffer.from(pz.buffer), 34962)
    accessori.push({ bufferView: vz, componentType: 5123, count: nv, type: 'SCALAR' })
    const vi = aggiungi(Buffer.from(p.i.buffer, p.i.byteOffset, p.i.byteLength), 34963)
    accessori.push({ bufferView: vi, componentType: 5125, count: p.i.length, type: 'SCALAR' })
    maglie.push({ name: p.nome, primitives: [{ attributes: { POSITION: accessori.length - 3, _PEZZO: accessori.length - 2 }, indices: accessori.length - 1, material: 0 }] })
    nodi.push({ name: p.nome, mesh: k, extras: { pezzo: k + 1 } })
  })
  const bin = Buffer.concat(parti)
  const json = {
    asset: { version: '2.0', generator: 'Banco di scultura · ricette a solidi (manifold-3d)', extras: { pezzi: Object.fromEntries(pezzi.map((p, k) => [k + 1, p.nome])), solidi: nome } },
    scene: 0, scenes: [{ name: nome, nodes: nodi.map((_, k) => k) }], nodes: nodi, meshes: maglie,
    materials: [{ name: 'creta', pbrMetallicRoughness: { baseColorFactor: [0.79, 0.71, 0.6, 1], metallicFactor: 0, roughnessFactor: 0.8 } }],
    accessors: accessori, bufferViews: viste, buffers: [{ byteLength: bin.length }],
  }
  let j = Buffer.from(JSON.stringify(json)); const jp = (4 - (j.length % 4)) % 4; j = Buffer.concat([j, Buffer.alloc(jp, 0x20)])
  const testa = Buffer.alloc(12), cj = Buffer.alloc(8), cb = Buffer.alloc(8)
  testa.writeUInt32LE(0x46546c67, 0); testa.writeUInt32LE(2, 4); testa.writeUInt32LE(12 + 8 + j.length + 8 + bin.length, 8)
  cj.writeUInt32LE(j.length, 0); cj.writeUInt32LE(0x4e4f534a, 4); cb.writeUInt32LE(bin.length, 0); cb.writeUInt32LE(0x004e4942, 4)
  return new Uint8Array(Buffer.concat([testa, cj, j, cb, bin]))
}

// ---------- dalla ricetta alla libreria: la cartella del modello (nostro, «originali») con il .glb e la ricetta accanto
import { TIPI_LIBRERIA, type Misure } from '../forme/solidi.ts'
export { TIPI_LIBRERIA, type Misure }
export const nomeCartella = (n: string) => n.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60) || 'solido'
export const misure = (pezzi: PezzoSolido[], ms: number): Misure => ({
  pezzi: pezzi.map((p) => ({ nome: p.nome, triangoli: p.triangoli, volume_cm3: Math.round(p.volume * 1e8) / 100, fori: p.fori })), ms: Math.round(ms),
})
