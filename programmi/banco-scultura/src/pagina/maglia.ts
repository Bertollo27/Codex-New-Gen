// I PENNELLI SUI MODELLI IMPORTATI (Nico 21/12: «i tool non modificano ma fanno ruotare il modello»). Un modello del
// tavolo si scolpisce direttamente, vertice per vertice, senza farne prima argilla: tutti i suoi pezzi insieme (destro,
// sinistro, fondo…), con lo specchio sul suo centro. Ogni gesto si annulla; il ritocco si salva da solo nel banco
// (il file originale non si tocca mai) e si può tornare all'originale.
import * as THREE from 'three'
import { acceleratedRaycast, computeBoundsTree, disposeBoundsTree } from 'three-mesh-bvh'
import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js'
import type { Pennellata, Tratto, V3 } from '../forme/ricetta.ts'
import { Maglia, SOLO_ARGILLA } from '../motore/maglia.ts'
import { azione } from './chiamate.ts'
import { avvisa } from './stato.ts'

// raggi veloci su modelli da centinaia di migliaia di triangoli: un albero di scatole per geometria (three-mesh-bvh)
THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree
THREE.BufferGeometry.prototype.disposeBoundsTree = disposeBoundsTree
THREE.Mesh.prototype.raycast = acceleratedRaycast

/** Prepara l'albero dei raggi per ogni maglia di un modello appena caricato. */
export function preparaRaggi (g: THREE.Object3D) {
  g.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && !(m as THREE.SkinnedMesh).isSkinnedMesh && m.geometry.attributes.position) m.geometry.computeBoundsTree() })
}

const PASSO = 0.005                       // di quanto si muove la superficie in una pennellata a forza 1 (m, come l'argilla)
interface Pezzo { mesh: THREE.Mesh; maglia: Maglia; sporchi: Set<number> }
interface Lavoro { codice: string; gruppo: THREE.Group; pezzi: Pezzo[]; cx: number }
type Gesto = { codice: string; voci: [Pezzo, Map<number, [number, number, number]>][]; id?: number; dopo?: Gesto }
let contaGesti = 0
let quandoGesto: (id: number, codice: string, tocca: string[]) => void = () => {}
/** Chi scrive il gesto nella cronologia (pagina.ts). */
export function collegaGesti (f: typeof quandoGesto) { quandoGesto = f }
const lavori = new Map<string, Lavoro>()
const annullabili: Gesto[] = []
const rifacibili: Gesto[] = []          // i gesti annullati, per «↷ Ripeti» (Nico 21/12); un gesto nuovo li svuota
/** La situazione attuale dei vertici che un gesto ha toccato (per tornare avanti o indietro). */
const adesso = (g: Gesto): Gesto => ({ codice: g.codice, voci: g.voci.map(([z, t]) => [z, new Map([...t.keys()].map((c) => [c, [z.maglia.pos[3 * c], z.maglia.pos[3 * c + 1], z.maglia.pos[3 * c + 2]] as [number, number, number]]))]) })
let inCorso: Lavoro | null = null

/** Il codice del modello del tavolo a cui appartiene un oggetto colpito (il suo gruppo si chiama col codice). */
export function modelloDi (o: THREE.Object3D | null): THREE.Group | null {
  for (; o; o = o.parent) if (o.parent?.name === 'tavolo' && /^MOD-\d{4}$/.test(o.name)) return o as THREE.Group
  return null
}

/** Le maglie del modello, pronte da scolpire (la prima volta si saldano i vertici: un attimo sui modelli grandi). */
export function lavoroDi (g: THREE.Group): Lavoro | string {
  const c = lavori.get(g.name); if (c && c.gruppo === g) return c
  const pezzi: Pezzo[] = []
  let pelle = false
  g.traverse((o) => {
    const m = o as THREE.Mesh; if (!m.isMesh) return
    if ((m as THREE.SkinnedMesh).isSkinnedMesh) { pelle = true; return }
    const geo = m.geometry
    if (geo.morphAttributes.position?.length) return
    let p = geo.attributes.position as THREE.BufferAttribute | THREE.InterleavedBufferAttribute
    if (!p) return
    if ((p as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute || !(p.array instanceof Float32Array) || p.normalized) {
      const a = new Float32Array(p.count * 3); for (let i = 0; i < p.count; i++) { a[3 * i] = p.getX(i); a[3 * i + 1] = p.getY(i); a[3 * i + 2] = p.getZ(i) }
      geo.setAttribute('position', new THREE.BufferAttribute(a, 3)); p = geo.attributes.position as THREE.BufferAttribute
    }
    const nf = geo.attributes.normal, normaliFile = nf ? Float32Array.from({ length: nf.count * 3 }, (_, k) => [nf.getX, nf.getY, nf.getZ][k % 3].call(nf, Math.floor(k / 3))) : undefined
    const nn = geo.attributes.normal as THREE.BufferAttribute | undefined
    if (!nn || !(nn.array instanceof Float32Array) || (nn as unknown as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute) { geo.deleteAttribute('normal'); geo.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(p.count * 3), 3)) }
    const maglia = new Maglia(p.array as Float32Array, geo.index ? geo.index.array : null, normaliFile)
    maglia.scrivi(p.array as Float32Array, geo.attributes.normal.array as Float32Array, tutti(maglia.n))
    geo.attributes.position.needsUpdate = true; geo.attributes.normal.needsUpdate = true
    pezzi.push({ mesh: m, maglia, sporchi: new Set() })
  })
  if (!pezzi.length) return pelle ? 'è un modello con le ossa (pelle animata): fanne argilla con «Scolpisci»' : 'non ha superfici da scolpire'
  g.updateMatrixWorld(true)
  const b = new THREE.Box3().setFromObject(g), l: Lavoro = { codice: g.name, gruppo: g, pezzi, cx: (b.min.x + b.max.x) / 2 - g.position.x }
  lavori.set(g.name, l); return l
}
function * tutti (n: number) { for (let i = 0; i < n; i++) yield i }

// ---------- una pennellata in coordinate di three (mondo) → nelle coordinate di ogni pezzo vicino
const inv = new THREE.Matrix4(), v3 = new THREE.Vector3(), sfera = new THREE.Sphere()
const aLocale = (p: V3) => v3.set(p[0], p[1], p[2]).applyMatrix4(inv).toArray() as V3
const dirLocale = (p: V3, norma: boolean) => { const v = v3.set(p[0], p[1], p[2]).transformDirection(inv); return (norma ? v : v.multiplyScalar(Math.hypot(...p))).toArray() as V3 }
function vettoreLocale (p: V3): V3 { const a = new THREE.Vector3(0, 0, 0).applyMatrix4(inv), b = new THREE.Vector3(...p).applyMatrix4(inv); return b.sub(a).toArray() as V3 }

function applicaA (l: Lavoro, d: Pennellata) {
  for (const z of l.pezzi) {
    const m = z.mesh; if (!visibile(m)) continue
    const geo = m.geometry; if (!geo.boundingSphere) geo.computeBoundingSphere()
    sfera.copy(geo.boundingSphere!).applyMatrix4(m.matrixWorld)
    const raggio = d.r * (d.sf ?? 1) + (d.v ? Math.hypot(...d.v) : 0)
    const centri = d.zona ?? [d.p]
    if (!centri.some((q) => sfera.distanceToPoint(v3.set(q[0], q[1], q[2])) <= raggio)) continue
    inv.copy(m.matrixWorld).invert()
    const s = m.matrixWorld.getMaxScaleOnAxis() || 1
    const dl: Pennellata = { ...d, p: aLocale(d.p), r: d.r / s }
    if (d.n) dl.n = dirLocale(d.n, true)
    if (d.dir) dl.dir = dirLocale(d.dir, true)
    if (d.passo) dl.passo = d.passo / s
    if (d.v) dl.v = vettoreLocale(d.v)
    if (d.zona) dl.zona = d.zona.map(aLocale)
    const cambiati = z.maglia.pennella(dl, PASSO / s)
    if (cambiati.length) for (const c of z.maglia.ultimeNormali) z.sporchi.add(c)
  }
}
function visibile (o: THREE.Object3D | null) { for (; o; o = o.parent) if (!o.visible) return false; return true }

/** Lo specchio sul centro del modello (asse x di three): la stessa pennellata dall'altra parte. */
function specchiaSu (l: Lavoro, d: Pennellata): Pennellata {
  const cx = l.gruppo.position.x + l.cx, mx = (p: V3): V3 => [2 * cx - p[0], p[1], p[2]], fx = (p: V3): V3 => [-p[0], p[1], p[2]]
  const s: Pennellata = { ...d, p: mx(d.p) }
  if (d.n) s.n = fx(d.n); if (d.dir) s.dir = fx(d.dir); if (d.v) s.v = fx(d.v); if (d.zona) s.zona = d.zona.map(mx)
  return s
}
const vicinoAlCentro = (l: Lavoro, d: Pennellata) => Math.abs(d.p[0] - (l.gruppo.position.x + l.cx)) < 0.01 && !(d.zona?.some((q) => Math.abs(q[0] - (l.gruppo.position.x + l.cx)) > 0.01))

function scriviSporchi (l: Lavoro) {
  for (const z of l.pezzi) {
    if (!z.sporchi.size) continue
    const geo = z.mesh.geometry
    z.maglia.scrivi(geo.attributes.position.array as Float32Array, geo.attributes.normal.array as Float32Array, z.sporchi)
    geo.attributes.position.needsUpdate = true; geo.attributes.normal.needsUpdate = true; z.sporchi.clear()
  }
}

/** Comincia un gesto su un modello. */
export function iniziaGesto (l: Lavoro) { inCorso = l; for (const z of l.pezzi) z.maglia.inizia() }
/** Pennellate che si aggiungono (pennelli a passata). simm: anche dall'altra parte. */
export function pennellaModello (dd: Pennellata[], simm: boolean) {
  const l = inCorso; if (!l) return
  for (const d of dd) { if (SOLO_ARGILLA.has(d.t)) continue; applicaA(l, d); if (simm && !vicinoAlCentro(l, d)) applicaA(l, specchiaSu(l, d)) }
  scriviSporchi(l)
}
/** Il gesto intero, rifatto da capo (Tira, estrusore, Stira mentre trascini). */
export function anteprimaModello (tr: Tratto, simm: boolean) {
  const l = inCorso; if (!l) return
  for (const z of l.pezzi) for (const c of z.maglia.ripristina()) z.sporchi.add(c)
  pennellaModello(tr, simm)
}
/** Il gesto finisce: diventa annullabile e il ritocco si salva da solo poco dopo. */
export function fineGesto () {
  const l = inCorso; inCorso = null; if (!l) return
  const voci: Gesto['voci'] = []
  for (const z of l.pezzi) { const t = z.maglia.finisci(); if (t) voci.push([z, t]) }
  for (const z of l.pezzi) if (voci.some(([p]) => p === z)) z.mesh.geometry.boundsTree?.refit()
  if (!voci.length) return
  const g: Gesto = { codice: l.codice, voci, id: ++contaGesti }; g.dopo = adesso(g)
  annullabili.push(g); if (annullabili.length > 40) annullabili.shift()
  rifacibili.length = 0
  daSalvare(l)
  // le celle di 5 cm toccate dal gesto: la cronologia avvisa se un gesto vecchio e uno dopo lavorano sugli stessi punti
  const celle = new Set<string>()
  for (const [z, t] of voci) for (const c of t.keys()) celle.add(`${l.codice}:${Math.floor(z.maglia.pos[3 * c] / 0.05)},${Math.floor(z.maglia.pos[3 * c + 1] / 0.05)},${Math.floor(z.maglia.pos[3 * c + 2] / 0.05)}`)
  quandoGesto(g.id!, l.codice, [...celle])
}
export const gestoInCorso = () => !!inCorso

/** Annulla l'ultimo gesto su un modello importato (true se c'era). */
export function annullaModello (): boolean {
  const g = annullabili.pop(); if (!g) return false
  rifacibili.push({ ...adesso(g), id: g.id, dopo: g.dopo }); metti(g); return true
}
/** Rifà l'ultimo gesto annullato su un modello importato (true se c'era). */
export function ripetiModello (): boolean {
  const g = rifacibili.pop(); if (!g) return false
  annullabili.push({ ...adesso(g), id: g.id, dopo: g.dopo }); metti(g); return true
}
/**
 * Toglie un gesto vecchio tenendo quelli dopo: a ogni punto toccato si toglie lo spostamento di quel gesto (dopo − prima).
 * Se i gesti dopo toccano gli stessi punti il risultato è un'approssimazione: senza `forza` dà quanti sono (e non tocca
 * niente), così la pagina avvisa. true = tolto.
 */
export function togliGesto (id: number, forza: boolean): number | true {
  const i = annullabili.findIndex((g) => g.id === id); if (i < 0) return true
  const g = annullabili[i], dopo = annullabili.slice(i + 1).filter((x) => x.codice === g.codice)
  const tocca = (x: Gesto) => x.voci.some(([z, t]) => g.voci.some(([z2, t2]) => z === z2 && [...t.keys()].some((c) => t2.has(c))))
  const n = dopo.filter(tocca).length
  if (n && !forza) return n
  const nuovo: Gesto = { codice: g.codice, voci: g.voci.map(([z, prima], k) => {
    const fine = g.dopo!.voci[k][1], m = new Map<number, [number, number, number]>()
    for (const [c, p] of prima) { const f = fine.get(c)!, o = 3 * c; m.set(c, [z.maglia.pos[o] - (f[0] - p[0]), z.maglia.pos[o + 1] - (f[1] - p[1]), z.maglia.pos[o + 2] - (f[2] - p[2])]) }
    return [z, m]
  }) }
  annullabili.splice(i, 1); rifacibili.length = 0; metti(nuovo); return true
}
function metti (g: Gesto) {
  for (const [z, t] of g.voci) {
    for (const c of z.maglia.annulla(t)) z.sporchi.add(c)
    for (const c of z.maglia.ultimeNormali) z.sporchi.add(c)
    z.mesh.geometry.boundsTree?.refit()
  }
  const l = lavori.get(g.codice); if (l) { scriviSporchi(l); daSalvare(l) }
}
/** C'è un gesto sui modelli da annullare? (Ctrl+Z annulla prima quelli, se sono gli ultimi fatti.) */
export const ultimoFuModello = () => annullabili.length > 0 && ultimoTipo === 'modello'
let ultimoTipo: 'modello' | 'scultura' = 'scultura'
export const segnaUltimo = (t: typeof ultimoTipo) => { ultimoTipo = t }

// ---------- salvataggio del ritocco: il gruppo intero in un .glb nel banco (l'originale non si tocca)
const attese = new Map<string, number>()
let tavoloCorrente = 'TAV-0001'
let quandoSalvato: (codice: string, stato: 'da salvare' | 'salvato') => void = () => {}
export function collegaSalvataggio (tavolo: string, f: typeof quandoSalvato) { tavoloCorrente = tavolo; quandoSalvato = f }
export const nonSalvati = () => [...attese.keys()]
function daSalvare (l: Lavoro) {
  segnaUltimo('modello'); quandoSalvato(l.codice, 'da salvare')
  clearTimeout(attese.get(l.codice)); attese.set(l.codice, window.setTimeout(() => void salva(l.codice), 700))   // a ogni modifica, come gli altri banchi (Nico 21/12)
}
/** Salva subito il ritocco di un modello. */
export async function salva (codice: string) {
  const l = lavori.get(codice); if (!l) return
  if (inCorso === l) { attese.set(codice, window.setTimeout(() => void salva(codice), 2000)); return }
  clearTimeout(attese.get(codice))
  try {
    const glb = await new GLTFExporter().parseAsync(l.gruppo.children, { binary: true }) as ArrayBuffer
    const m = await azione('tavolo.ritocco', { tavolo: tavoloCorrente, codice, byte: new Uint8Array(glb) })
    if (m) { attese.delete(codice); quandoSalvato(codice, 'salvato') }
  } catch (e) { avvisa(`Il ritocco di ${codice} non si salva: ${(e as Error).message}`, true) }
}
/** Il modello è stato ricaricato o tolto: le sue maglie preparate non valgono più. */
export function dimentica (codice: string) { lavori.delete(codice); for (const pila of [annullabili, rifacibili]) for (let i = pila.length - 1; i >= 0; i--) if (pila[i].codice === codice) pila.splice(i, 1) }
