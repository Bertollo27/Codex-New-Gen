// Prove di WASD (pagina/wasd.ts): direzioni rispetto alla camera, velocità che segue la distanza, Maiusc, Q/E.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { passoWasd, REGOLE_WASD } from '../src/pagina/wasd.ts'

const vicino = (a: { x: number; y: number; z: number }, b: [number, number, number]) => [a.x, a.y, a.z].every((v, i) => Math.abs(v - b[i]) < 1e-9)

test('wasd: avanti verso dove guarda (in piano), lati, su e giù, velocità dalla distanza, Maiusc', () => {
  const cam = { x: 0, y: 2, z: 4 }, guarda = { x: 0, y: 1, z: 0 }   // guarda verso -Z, un po' in basso
  const d = Math.hypot(1, 4), v = REGOLE_WASD.velocita
  assert.ok(vicino(passoWasd(new Set(['KeyW']), cam, guarda, 1), [0, 0, -d * v]), 'avanti = verso il modello, senza scendere')
  assert.ok(vicino(passoWasd(new Set(['KeyS']), cam, guarda, 1), [0, 0, d * v]))
  assert.ok(vicino(passoWasd(new Set(['KeyD']), cam, guarda, 1), [d * v, 0, 0]), 'destra = +X guardando verso -Z')
  assert.ok(vicino(passoWasd(new Set(['KeyE']), cam, guarda, 1), [0, d * v, 0]))
  assert.ok(vicino(passoWasd(new Set(['KeyW']), cam, guarda, 1, REGOLE_WASD, true), [0, 0, -d * v * REGOLE_WASD.veloce]))
  assert.ok(vicino(passoWasd(new Set(['KeyW', 'KeyS']), cam, guarda, 1), [0, 0, 0]), 'opposti si annullano')
  const lontano = passoWasd(new Set(['KeyW']), { x: 0, y: 1, z: 40 }, guarda, 1)
  assert.ok(Math.abs(lontano.z + 40 * v) < 1e-9, 'più lontano = più veloce')
  const diag = passoWasd(new Set(['KeyW', 'KeyD']), cam, guarda, 1)
  assert.ok(Math.abs(Math.hypot(diag.x, diag.y, diag.z) - d * v) < 1e-9, 'in diagonale non si va più veloci')
})
