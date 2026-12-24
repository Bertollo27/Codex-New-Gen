// Prove dello spezzato dei pezzi (Nico 24/12 14:47): caselle attorno alla sagoma che non si sovrappongono mai (anche
// con decine di pezzi), pezzo acceso al suo posto, gruppo in una casella sola, puntamento sul pezzo staccato e sulla
// sagoma; e il pezzo che riceve la rifinitura.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import * as THREE from 'three'
import { acceleratedRaycast, computeBoundsTree } from 'three-mesh-bvh'
import { Esploso, disponi, type Ingombro } from '../src/pagina/esploso.ts'
import { doveAggiungere } from '../src/colore/gruppi.ts'

THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree
THREE.Mesh.prototype.raycast = acceleratedRaycast
;(globalThis as { requestAnimationFrame?: unknown }).requestAnimationFrame = (cb: () => void) => { cb(); return 0 }
;(globalThis as { cancelAnimationFrame?: unknown }).cancelAnimationFrame = () => {}

type Xyz = [number, number, number]
const MODELLO = { min: [-0.3, 0, -0.15] as Xyz, max: [0.3, 1.8, 0.15] as Xyz }
const sposta = (u: Ingombro, s: Xyz) => ({ min: u.min.map((v, i) => v + s[i]), max: u.max.map((v, i) => v + s[i]) })
const tocca = (a: { min: number[]; max: number[] }, b: { min: number[]; max: number[] }) => a.min[0] < b.max[0] - 1e-9 && b.min[0] < a.max[0] - 1e-9 && a.min[1] < b.max[1] - 1e-9 && b.min[1] < a.max[1] - 1e-9

/** Pezzi a caso dentro la sagoma: piccoli, medi e qualcuno lungo (un mantello). */
function pezziACaso (n: number, seme: number): Ingombro[] {
  let x = seme; const r = () => { x = (x * 16807) % 2147483647; return x / 2147483647 }
  return Array.from({ length: n }, (_, i) => {
    const w = i % 11 === 0 ? 0.5 : 0.03 + r() * 0.2, h = i % 11 === 0 ? 1.4 : 0.03 + r() * 0.35
    const cx = -0.3 + w / 2 + r() * Math.max(0, 0.6 - w), cy = h / 2 + r() * Math.max(0, 1.8 - h)
    return { chiave: `p${i}`, min: [cx - w / 2, cy - h / 2, -0.1], max: [cx + w / 2, cy + h / 2, 0.1 + r() * 0.05] }
  })
}

test('disponi: nessuna casella tocca un\'altra né la sagoma, con 5, 30 e 90 pezzi', () => {
  for (const [n, seme] of [[5, 7], [30, 11], [90, 13]]) {
    const u = pezziACaso(n, seme), s = disponi(MODELLO, u)
    assert.equal(s.size, n)
    const messi = u.map((p) => sposta(p, s.get(p.chiave)!))
    for (let i = 0; i < messi.length; i++) {
      assert.ok(!tocca(messi[i], MODELLO), `${n} pezzi: p${i} tocca la sagoma`)
      for (let j = i + 1; j < messi.length; j++) assert.ok(!tocca(messi[i], messi[j]), `${n} pezzi: p${i} tocca p${j}`)
    }
    // tutti alla profondità del centro del modello
    for (const m of messi) assert.ok(Math.abs((m.min[2] + m.max[2]) / 2) < 1e-9)
  }
})

test('disponi: ogni pezzo va dal suo lato e resta alla sua altezza quando c\'è posto', () => {
  const s = disponi(MODELLO, [{ chiave: 'mano', min: [0.2, 0.8, 0], max: [0.28, 0.9, 0.05] }, { chiave: 'piede', min: [-0.2, 0, 0], max: [-0.1, 0.1, 0.1] }])
  assert.ok(0.2 + s.get('mano')![0] > 0.3, 'la mano (x positiva) va a destra della sagoma')
  assert.ok(-0.1 + s.get('piede')![0] < -0.3, 'il piede (x negativa) va a sinistra')
  assert.equal(s.get('mano')![1], 0, 'stessa altezza'); assert.equal(s.get('piede')![1], 0)
})

/** Tre quadratini lungo x (sinistra, centro, destra), un triangolo ciascuno, in una maglia sola. */
function vistaFinta () {
  const xs = [-1, 0, 1], pos: number[] = []
  for (const x of xs) pos.push(x - 0.1, -0.1, 0, x + 0.1, -0.1, 0, x, 0.1, 0)
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex([0, 1, 2, 3, 4, 5, 6, 7, 8]); g.computeBoundsTree()
  const me = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })), scena = new THREE.Scene(); scena.add(me)
  return { scena, maglie: [{ me, da: 0 }], triangoli: new Float32Array(pos), box: new THREE.Box3(new THREE.Vector3(-1.1, -1, -0.1), new THREE.Vector3(1.1, 1, 0.1)), colpoAltro: null as unknown, conGriglia: true, segnaSporco () {} }
}
const f = (...t: number[]) => Uint8Array.from([0, 1, 2], (i) => t.includes(i) ? 1 : 0)
const posizione = (e: Esploso, id: string) => (e as unknown as { pezzi: Map<string, { ora: THREE.Vector3 }> }).pezzi.get(id)!.ora.clone()
const raggio = (x: number, y: number) => new THREE.Raycaster(new THREE.Vector3(x, y, 5), new THREE.Vector3(0, 0, -1))

test('spezzato: staccati attorno, l\'acceso al suo posto, la sagoma intera; il colpo dà il triangolo e il punto vero', () => {
  const v = vistaFinta(), e = new Esploso(v as never)
  e.mostra([{ id: 'sx', f: f(0) }, { id: 'dx', f: f(2) }], new Map(), new Set())
  assert.ok(posizione(e, 'sx').x < 0, 'il pezzo a sinistra va a sinistra'); assert.ok(posizione(e, 'dx').x > 0, 'quello a destra a destra')
  assert.equal(v.maglie[0].me.visible, false, 'il modello vero si nasconde: lo sostituisce la sagoma')
  e.mostra([{ id: 'sx', f: f(0) }, { id: 'dx', f: f(2) }], new Map(), new Set(['sx']))
  assert.equal(posizione(e, 'sx').length(), 0, 'acceso: torna al suo posto')
  ;(v.scena as THREE.Scene).updateMatrixWorld(true)
  const s = posizione(e, 'dx'), c = (v.colpoAltro as (r: THREE.Raycaster) => { tri: number; punto: number[] })(raggio(1 + s.x, s.y))
  assert.equal(c.tri, 2); assert.ok(Math.abs(c.punto[0] - 1) < 1e-6, 'punto riportato al posto vero')
  // sulla sagoma dove sta il pezzo destro (staccato): sotto c'è lui
  assert.deepEqual(e.sotto(raggio(1, 0)), { pezzo: 'dx', unita: 'dx' })
  assert.equal(e.sotto(raggio(0, 0)), null, 'il triangolo senza pezzo non è niente')
  e.spegni(); assert.equal(v.maglie[0].me.visible, true); assert.equal(v.colpoAltro, null)
})

test('un gruppo sta in una casella sola; un pezzo spento del gruppo aperto resta nella casella del gruppo', () => {
  const v = vistaFinta(), e = new Esploso(v as never), pezzi = [{ id: 'a', f: f(0) }, { id: 'b', f: f(1) }]
  e.mostra(pezzi, new Map([['a', 'g'], ['b', 'g']]), new Set())
  assert.ok(posizione(e, 'a').distanceTo(posizione(e, 'b')) < 1e-9, 'stesso spostamento per i pezzi del gruppo')
  const prima = posizione(e, 'b')
  e.mostra(pezzi, new Map([['a', 'g'], ['b', 'g']]), new Set(['a']))
  assert.equal(posizione(e, 'a').length(), 0); assert.ok(posizione(e, 'b').distanceTo(prima) < 1e-9, 'b resta dov\'era')
  assert.deepEqual(e.sotto(raggio(0, 0)), { pezzo: 'b', unita: 'g' })
})

test('rifinitura: la scelta va nel pezzo acceso che tocca di più, null se non ne tocca nessuno', () => {
  // 4 triangoli in fila: 0-1-2-3, punti saldati condivisi fra vicini
  const sald = Uint32Array.from([0, 1, 2, 1, 2, 3, 2, 3, 4, 3, 4, 5, 6, 7, 8])
  const a = { id: 'a', f: Uint8Array.from([1, 0, 0, 0, 0]) }, b = { id: 'b', f: Uint8Array.from([0, 0, 0, 1, 0]) }
  assert.equal(doveAggiungere(sald, 9, [a, b], Uint8Array.from([0, 1, 0, 0, 0])), 'a', 'il triangolo 1 tocca a con due punti, b con uno')
  assert.equal(doveAggiungere(sald, 9, [a, b], Uint8Array.from([0, 0, 1, 0, 0])), 'b')
  assert.equal(doveAggiungere(sald, 9, [a, b], Uint8Array.from([0, 0, 0, 0, 1])), null, 'staccato da tutti')
  assert.equal(doveAggiungere(sald, 9, [], Uint8Array.from([1, 0, 0, 0, 0])), null)
})
