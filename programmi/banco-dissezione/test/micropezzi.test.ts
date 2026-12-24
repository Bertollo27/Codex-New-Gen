// Prove dei micropezzi (src/colore/micropezzi.ts, Nico 24/12): le isole sotto la soglia vanno al pezzo con più lato in
// comune, le grandi restano, i pezzi bloccati non si toccano, le isole staccate restano, la soglia segue l'altezza.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { salda } from '../src/colore/superficie.ts'
import { misure, unisciMicropezzi, viciniPerLato } from '../src/colore/micropezzi.ts'

/** una griglia n×n di quadrati (2 triangoli ciascuno) in piano, alta 1 */
function griglia (n: number, staccato = false) {
  const t: number[] = []
  const q = (i: number, j: number, dx = 0) => { const a = [i / n + dx, j / n, 0], b = [(i + 1) / n + dx, j / n, 0], c = [(i + 1) / n + dx, (j + 1) / n, 0], d = [i / n + dx, (j + 1) / n, 0]; t.push(...a, ...b, ...c, ...a, ...c, ...d) }
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) q(i, j)
  if (staccato) q(0, 0, 2)   // un quadratino lontano, che non tocca niente
  return new Float32Array(t)
}
const cella = (n: number, i: number, j: number) => [(j * n + i) * 2, (j * n + i) * 2 + 1]

test('micropezzi: la briciola va al pezzo che la circonda, il pezzo grande resta', () => {
  const n = 20, tri = griglia(n), s = salda(tri), { area, altezza } = misure(tri), v = viciniPerLato(s)
  const p = new Int32Array(s.nt).fill(0)
  for (const t of cella(n, 10, 10)) p[t] = 1                       // briciola di un quadratino in mezzo al pezzo 0
  for (let j = 0; j < n; j++) for (let i = 0; i < 6; i++) for (const t of cella(n, i, j)) p[t] = 2   // striscia grande
  const e = unisciMicropezzi(p, v, area, altezza, new Set(), { lato: 0.1 })
  assert.equal(e.pezzo[cella(n, 10, 10)[0]], 0, 'la briciola è passata al pezzo intorno')
  assert.equal(e.pezzo[cella(n, 2, 5)[0]], 2, 'la striscia grande resta sua')
  assert.equal(e.isoleUnite, 1); assert.equal(e.triangoliSpostati, 2)
  // soglia spenta: niente cambia
  assert.deepEqual([...unisciMicropezzi(p, v, area, altezza, new Set(), { lato: 0 }).pezzo], [...p])
})

test('micropezzi: va al vicino con più lato in comune, anche a catena', () => {
  const n = 20, tri = griglia(n), s = salda(tri), { area, altezza } = misure(tri), v = viciniPerLato(s)
  const p = new Int32Array(s.nt).fill(0)
  for (let j = 0; j < n; j++) for (let i = 10; i < n; i++) for (const t of cella(n, i, j)) p[t] = 3
  for (const t of cella(n, 10, 4)) p[t] = 1                       // briciola sul bordo dentro il 3: tocca 3 per 3 lati, 0 per 1
  const e = unisciMicropezzi(p, v, area, altezza, new Set(), { lato: 0.1 })
  assert.equal(e.pezzo[cella(n, 10, 4)[0]], 3)
})

test('micropezzi: i pezzi bloccati non perdono né prendono, le isole staccate restano', () => {
  const n = 20, tri = griglia(n, true), s = salda(tri), { area, altezza } = misure(tri), v = viciniPerLato(s)
  const p = new Int32Array(s.nt).fill(0)
  for (const t of cella(n, 10, 10)) p[t] = 1
  for (const t of cella(n, 3, 3)) p[t] = 4
  const ultimo = s.nt - 2; p[ultimo] = 5; p[ultimo + 1] = 5          // il quadratino staccato
  const e = unisciMicropezzi(p, v, area, altezza, new Set([1, 0]), { lato: 0.1 })
  assert.equal(e.pezzo[cella(n, 10, 10)[0]], 1, 'il pezzo bloccato 1 resta com\'è')
  assert.equal(e.pezzo[cella(n, 3, 3)[0]], 4, 'la briciola 4 tocca solo il bloccato 0: resta')
  assert.equal(e.pezzo[ultimo], 5, 'staccato: resta')
  assert.equal(e.isoleRimaste, 2)
})

test('micropezzi: la soglia segue l\'altezza del modello', () => {
  const n = 20, piccolo = griglia(n), grande = piccolo.map((x) => x * 100)
  for (const tri of [piccolo, grande]) {
    const s = salda(tri), { area, altezza } = misure(tri), v = viciniPerLato(s), p = new Int32Array(s.nt).fill(0)
    for (const t of cella(n, 10, 10)) p[t] = 1
    assert.equal(unisciMicropezzi(p, v, area, altezza, new Set(), { lato: 0.06 }).isoleUnite, 1)
    assert.equal(unisciMicropezzi(p, v, area, altezza, new Set(), { lato: 0.04 }).isoleUnite, 0, 'il quadratino ha lato 0,05')
  }
})
