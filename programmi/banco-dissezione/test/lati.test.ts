// Prove di destra e sinistra della scansione (Nico 24/12): la zona «_sx» deve stare dal lato dei punti «_S» dello
// scheletro, cioè alla sinistra del modello, non di chi guarda. Una scansione invertita si scambia una volta sola.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { byteInTesto } from '../src/colore/bitset.ts'
import { controllaLati, scambiaLati } from '../src/colore/lati.ts'

/** Un modello che guarda verso +Z: la sua sinistra è +X. Un triangolo per zona, centrato in x. */
function modello (xSx: number) {
  const zone = ['busto', 'braccio_sx', 'braccio_dx', 'mano_sx', 'mano_dx']
  const centri = [0, xSx, -xSx, xSx * 1.4, -xSx * 1.4], tri = new Float32Array(zone.length * 9)
  centri.forEach((x, i) => tri.set([x - 0.01, 0, 0, x + 0.01, 0, 0, x, 0.02, 0], i * 9))
  return { p: { zone, facce: zone.length, zona: byteInTesto(new Uint8Array([0, 1, 2, 3, 4])) }, tri }
}
const scheletro = { spalla_S: { xyz: [0.2, 1.4, 0] as [number, number, number] }, spalla_D: { xyz: [-0.2, 1.4, 0] as [number, number, number] } }

test('zona sx dal lato dei punti _S (sinistra del modello): giusti', () => {
  const { p, tri } = modello(0.4)
  assert.equal(controllaLati(p, tri, scheletro).esito, 'giusti')
})

test('zona sx dal lato di chi guarda: invertiti; scambiati diventano giusti e non si girano due volte', () => {
  const { p, tri } = modello(-0.4)
  const r = controllaLati(p, tri, scheletro)
  assert.equal(r.esito, 'invertiti'); assert.ok(r.scarti.braccio < 0)
  const q = scambiaLati(p)
  assert.deepEqual(q.zone, ['busto', 'braccio_dx', 'braccio_sx', 'mano_dx', 'mano_sx'])
  assert.equal(controllaLati(q, tri, scheletro).esito, 'giusti')
})

test('senza scheletro non si decide; coppie in disaccordo = dubbio', () => {
  const { p, tri } = modello(0.4)
  assert.equal(controllaLati(p, tri, null).esito, 'senza scheletro')
  const t2 = new Float32Array(tri); t2.set([-0.57, 0, 0, -0.55, 0, 0, -0.56, 0.02, 0], 3 * 9); t2.set([0.55, 0, 0, 0.57, 0, 0, 0.56, 0.02, 0], 4 * 9)
  assert.equal(controllaLati(p, t2, scheletro).esito, 'dubbio')
})

test('un modello girato verso −Z: decide lo scheletro, non il segno della x', () => {
  const { p, tri } = modello(-0.4) // sx a −X…
  const girato = { spalla_S: { xyz: [-0.2, 1.4, 0] as [number, number, number] }, spalla_D: { xyz: [0.2, 1.4, 0] as [number, number, number] } } // …e lì c'è la spalla sinistra
  assert.equal(controllaLati(p, tri, girato).esito, 'giusti')
})
