// Il pennello svelto (Nico 24/12: «è lento quando uso il tool») deve prendere esattamente gli stessi punti del pennello
// di prima, e dire quali ha cambiato; i triangoli di ogni punto devono essere tutti e soli quelli che lo toccano.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { salda } from '../src/colore/superficie.ts'
import { indiceSpaziale, pennella, pennellaVeloce, triangoliDiPunto } from '../src/colore/selezione.ts'

/** Una griglia ondulata di n×n quadratini (2 triangoli ciascuno), lato 1 m. */
function telo (n: number) {
  const t: number[] = [], p = (i: number, j: number) => [i / n, j / n, Math.sin(i * 0.7) * 0.05 + Math.cos(j * 0.3) * 0.04]
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) t.push(...p(i, j), ...p(i + 1, j), ...p(i + 1, j + 1), ...p(i, j), ...p(i + 1, j + 1), ...p(i, j + 1))
  return salda(new Float32Array(t))
}

test('pennello svelto: stessi punti del pennello di prima, con l\'elenco dei cambiati', () => {
  const s = telo(60), ind = indiceSpaziale(s, 0.03)
  for (const [c, r, val] of [[[0.5, 0.5, 0], 0.08, 1], [[0.02, 0.97, 0.03], 0.15, 1], [[0.4, 0.45, 0], 0.05, 0], [[2, 2, 2], 0.1, 1]] as const) {
    const a = new Uint8Array(s.nv).fill(val ? 0 : 1), b = a.slice(), cambiati: number[] = []
    const na = pennella(s, a, [...c] as [number, number, number], r, val), nb = pennellaVeloce(s, ind, b, [...c] as [number, number, number], r, val, cambiati)
    assert.equal(nb, na); assert.deepEqual(b, a); assert.equal(cambiati.length, nb)
  }
})

test('triangoli di ogni punto: tutti e soli quelli che lo toccano', () => {
  const s = telo(8), { inizio, tri } = triangoliDiPunto(s)
  for (let v = 0; v < s.nv; v++) {
    const attesi = []; for (let t = 0; t < s.nt; t++) if ([0, 1, 2].some((k) => s.sald[t * 3 + k] === v)) attesi.push(t)
    assert.deepEqual([...tri.subarray(inizio[v], inizio[v + 1])].sort((x, y) => x - y), attesi)
  }
})
