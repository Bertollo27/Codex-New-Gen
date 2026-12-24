// Prove dell'esploso dei pezzi (Nico 24/12): i pezzi si staccano dal centro, l'acceso torna al suo posto, un gruppo
// si sposta tutto insieme, il puntamento dà il triangolo vero e il punto al posto vero.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import * as THREE from 'three'
import { acceleratedRaycast, computeBoundsTree } from 'three-mesh-bvh'
import { Esploso, spinta } from '../src/pagina/esploso.ts'

THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree
THREE.Mesh.prototype.raycast = acceleratedRaycast
;(globalThis as { requestAnimationFrame?: unknown }).requestAnimationFrame = (cb: () => void) => { cb(); return 0 }
;(globalThis as { cancelAnimationFrame?: unknown }).cancelAnimationFrame = () => {}

/** Tre quadratini lungo x (sinistra, centro, destra), un triangolo ciascuno, in una maglia sola. */
function vistaFinta () {
  const xs = [-1, 0, 1], pos: number[] = []
  for (const x of xs) pos.push(x - 0.1, -0.1, 0, x + 0.1, -0.1, 0, x, 0.1, 0)
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex([0, 1, 2, 3, 4, 5, 6, 7, 8])
  const me = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })), scena = new THREE.Scene(); scena.add(me)
  const v = { scena, maglie: [{ me, da: 0 }], triangoli: new Float32Array(pos), box: new THREE.Box3(new THREE.Vector3(-1.1, -1, -0.1), new THREE.Vector3(1.1, 1, 0.1)), colpoAltro: null as unknown, segnaSporco () {} }
  return v
}
const f = (...t: number[]) => Uint8Array.from([0, 1, 2], (i) => t.includes(i) ? 1 : 0)
const posizione = (e: Esploso, tri: number) => {
  const u = [...(e as unknown as { unita: Map<string, { parti: { tri: Uint32Array; me: THREE.Mesh }[] }> }).unita.values()]
  const p = u.flatMap((x) => x.parti).find((q) => [...q.tri].includes(tri))!
  return new THREE.Vector3().setFromMatrixPosition(p.me.matrix)
}

test('spinta: dal centro verso il baricentro, mai zero', () => {
  assert.deepEqual(spinta([0, 0, 0], [2, 0, 0], 0.5, 0.1), [1, 0, 0])
  assert.deepEqual(spinta([0, 0, 0], [0, 0, 0], 0.5, 0.2), [0, 0, 0.1])
})

test('esploso: staccati, l\'acceso al suo posto, il resto fermo; il colpo dà il triangolo e il punto vero', () => {
  const v = vistaFinta(), e = new Esploso(v as never)
  e.mostra([{ id: 'sx', f: f(0) }, { id: 'dx', f: f(2) }], new Map(), new Set())
  assert.ok(posizione(e, 0).x < -0.3, 'il pezzo a sinistra va a sinistra')
  assert.ok(posizione(e, 2).x > 0.3, 'quello a destra a destra')
  assert.equal(posizione(e, 1).length(), 0, 'il triangolo senza pezzo resta fermo')
  assert.equal(v.maglie[0].me.visible, false, 'il modello vero si nasconde')
  e.mostra([{ id: 'sx', f: f(0) }, { id: 'dx', f: f(2) }], new Map(), new Set(['sx']))
  assert.equal(posizione(e, 0).length(), 0, 'acceso: torna al suo posto')
  // colpo sul pezzo staccato a destra: triangolo 2, punto riportato al posto vero
  const s = posizione(e, 2), ray = new THREE.Raycaster(new THREE.Vector3(1 + s.x, s.y, 5), new THREE.Vector3(0, 0, -1))
  const c = (v.colpoAltro as (r: THREE.Raycaster) => { tri: number; punto: number[] })(ray)
  ;(v.scena as THREE.Scene).updateMatrixWorld(true)
  const c2 = (v.colpoAltro as (r: THREE.Raycaster) => { tri: number; punto: number[] })(ray)
  assert.equal((c2 ?? c).tri, 2); assert.ok(Math.abs((c2 ?? c).punto[0] - 1) < 1e-6)
  e.spegni(); assert.equal(v.maglie[0].me.visible, true); assert.equal(v.colpoAltro, null)
})

test('un gruppo si sposta tutto insieme', () => {
  const v = vistaFinta(), e = new Esploso(v as never)
  e.mostra([{ id: 'a', f: f(0) }, { id: 'b', f: f(1) }], new Map([['a', 'g'], ['b', 'g']]), new Set())
  assert.ok(posizione(e, 0).distanceTo(posizione(e, 1)) < 1e-9, 'stessa spinta per i pezzi del gruppo')
})
