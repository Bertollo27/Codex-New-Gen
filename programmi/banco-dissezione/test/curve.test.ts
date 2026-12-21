// Prove delle curve di livello (specifiche/018-curve.md): distanza per angolo dal punto saldato, rampa dalle soglie degli
// strati, passo nei limiti, programma grafico coi nodi della rampa.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { distanzaAngoli, FRAMMENTO_CURVE, NODI_RAMPA, passoValido, rampa } from '../src/strati/curve.ts'
import { COLORE_STRATO, STRATI } from '../src/strati/strati.ts'

test('ogni angolo prende la distanza del suo punto saldato', () => {
  const d = distanzaAngoli(Uint32Array.from([0, 1, 2, 2, 1, 3]), Float32Array.from([0.01, -0.02, 0.05, 0.1]))
  assert.deepEqual([...d].map((x) => +x.toFixed(3)), [0.01, -0.02, 0.05, 0.05, -0.02, 0.1])
})

test('la rampa ha il colore di ogni strato dentro la sua fascia', () => {
  const vicino = (a: number[], b: number[]) => a.every((x, i) => Math.abs(x - b[i]) < 1e-6)
  for (let i = 1; i < STRATI.length - 1; i++) {
    const lo = STRATI[i - 1].max, hi = STRATI[i].max as number
    assert.ok(vicino(rampa((lo + hi) / 2), COLORE_STRATO[STRATI[i].id]), STRATI[i].id)
  }
  assert.ok(vicino(rampa(-0.5), COLORE_STRATO.dentro)); assert.ok(vicino(rampa(5), COLORE_STRATO.largo))
  // fra due nodi il colore scorre senza salti
  const a = rampa(0.02), b = rampa(0.0201); assert.ok(a.every((x, k) => Math.abs(x - b[k]) < 0.01))
})

test('il passo resta fra 1 e 10 mm, e il programma grafico porta tutti i nodi', () => {
  assert.equal(passoValido(5), 5); assert.equal(passoValido(0), 3); assert.equal(passoValido(40), 3); assert.equal(passoValido(NaN), 3)
  for (const n of NODI_RAMPA) assert.ok(FRAMMENTO_CURVE.includes(n.c.map((x) => x.toFixed(4)).join(',')))
})
