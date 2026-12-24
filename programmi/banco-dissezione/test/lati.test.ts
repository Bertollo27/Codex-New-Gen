// Prove di destra e sinistra della scansione (Nico 24/12): la zona «_sx» deve stare dal lato dei punti «_S» dello
// scheletro, cioè alla sinistra del modello, non di chi guarda. Una scansione invertita si scambia una volta sola.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { byteInTesto, impacchetta } from '../src/colore/bitset.ts'
import { controllaLati, scambiaLati, decidiLati, latiDelModello, giraZone, controllaZone, LATI_GIRATI } from '../src/colore/lati.ts'
import { spacchetta } from '../src/colore/bitset.ts'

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

test('davanti e lati dai piedi: viso coperto preso dalla schiena → davanti corretto; _S dal lato sbagliato → girati', async () => {
  const { orientaDaiPiedi } = await import('../src/scheletro/triangola.ts')
  const P = (x: number, y: number, z: number) => ({ xyz: [x, y, z] as [number, number, number] })
  // modello che guarda verso +Z: sinistra = +X, punte dei piedi avanti (+Z)
  const giusto = { spalla_S: P(0.2, 1.4, 0), spalla_D: P(-0.2, 1.4, 0), caviglia_S: P(0.1, 0.1, 0), caviglia_D: P(-0.1, 0.1, 0), punta_S: P(0.11, 0, 0.15), punta_D: P(-0.11, 0, 0.15) }
  const a = orientaDaiPiedi(giusto, 180)
  assert.equal(a.base, 0, 'il davanti è dove puntano i piedi'); assert.equal(a.scambiati, false); assert.equal(a.punti.spalla_S.xyz[0], 0.2)
  const b = orientaDaiPiedi(giusto, 0); assert.equal(b.base, 0); assert.equal(b.scambiati, false)
  // stessi punti coi nomi dal lato di chi guarda
  const sbagliato = { spalla_S: P(-0.2, 1.4, 0), spalla_D: P(0.2, 1.4, 0), caviglia_S: P(-0.1, 0.1, 0), caviglia_D: P(0.1, 0.1, 0), punta_S: P(-0.11, 0, 0.15), punta_D: P(0.11, 0, 0.15) }
  const c = orientaDaiPiedi(sbagliato, 0)
  assert.equal(c.scambiati, true); assert.equal(c.punti.spalla_S.xyz[0], 0.2); assert.equal(c.punti.punta_D.xyz[0], -0.11)
  // senza piedi non cambia niente
  const d = orientaDaiPiedi({ spalla_S: P(-0.2, 1.4, 0), spalla_D: P(0.2, 1.4, 0) }, 180)
  assert.equal(d.base, 180); assert.equal(d.scambiati, false)
})

test('senza scheletro decide chi ha fatto la scansione: studio e riconoscitore fino alla 0.7.0 = invertiti, 0.7.1 = giusti', () => {
  const { p, tri } = modello(-0.4)
  assert.equal(decidiLati({ ...p, programma: { codice: 'studio-pezzi', versione: 'zone 0.1' } }, tri, null).esito, 'invertiti')
  assert.equal(decidiLati({ ...p, programma: { codice: 'PRG-0009', versione: '0.7.0' } }, tri, null).esito, 'invertiti')
  assert.equal(decidiLati({ ...p, programma: { codice: 'PRG-0009', versione: '0.7.1' } }, tri, null).esito, 'giusti')
  assert.equal(latiDelModello({ programma: { codice: 'PRG-0009', versione: '0.10.0' } }), true)
  // una volta girata è segnata e non si gira più
  const g = scambiaLati({ ...p, programma: { codice: 'studio-pezzi', versione: 'zone 0.1' } })
  assert.equal(decidiLati(g, tri, null).esito, 'giusti')
})

test('zone già salvate nel fascicolo: girate una volta sola, nome e confermate compresi', () => {
  const { tri } = modello(-0.4), n = 5
  const f = (i: number) => impacchetta(Uint8Array.from({ length: n }, (_, t) => t === i ? 1 : 0))
  const z = (id: string, corpo: string, i: number) => ({ id, nome: `guanto · ${corpo.replace('_', ' ')}`, materiale: 'metallo' as const, nascosta: false, spenta: false, passi: [{ azione: 'scansione', tipo: 'guanto' }], n: 1, facce: f(i), corpo })
  const z0 = { formato: 'zone-colore/1' as const, triangoli: n, zone: [z('a', 'busto', 0), z('b', 'braccio_sx', 1), z('c', 'braccio_dx', 2), z('d', 'mano_sx', 3), z('e', 'mano_dx', 4)], confermate: ['braccio_sx'] }
  assert.equal(controllaZone(z0, tri, scheletro, spacchetta), 'invertiti')
  const g = giraZone(z0)
  assert.equal(g.girate, 4)
  assert.equal(g.zone.zone[1].corpo, 'braccio_dx'); assert.equal(g.zone.zone[1].nome, 'guanto · braccio dx')
  assert.deepEqual(g.zone.confermate, ['braccio_dx']); assert.ok(g.zone.applicate?.includes(LATI_GIRATI))
  assert.equal(controllaZone(g.zone, tri, scheletro, spacchetta), 'giusti')
  assert.equal(giraZone(g.zone).giaFatto, true)
  // un pezzo fatto a mano non si tocca
  const mano = { ...z0, zone: [...z0.zone, { ...z('f', 'mano_sx', 3), passi: [{ azione: 'pennello' }] }] }
  assert.equal(giraZone(mano).zone.zone[5].corpo, 'mano_sx')
})
