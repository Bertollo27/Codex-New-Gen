// I pennelli sui modelli importati (src/motore/maglia.ts): vertici saldati, pennellate locali, annulla.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Maglia } from '../src/motore/maglia.ts'

/** Una sfera a facce separate (vertici doppi come le cuciture delle UV), raggio 0,2 m. */
function sfera (n = 24) {
  const pos: number[] = [], P = (i: number, j: number) => { const t = Math.PI * i / n, f = 2 * Math.PI * j / n; return [0.2 * Math.sin(t) * Math.cos(f), 0.2 * Math.cos(t), 0.2 * Math.sin(t) * Math.sin(f)] }
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const a = P(i, j), b = P(i + 1, j), c = P(i + 1, j + 1), d = P(i, j + 1)
    pos.push(...a, ...c, ...b, ...a, ...d, ...c)   // in senso antiorario visto da fuori
  }
  return new Float32Array(pos)
}
const raggio = (m: Maglia, c: number) => Math.hypot(m.pos[3 * c], m.pos[3 * c + 1], m.pos[3 * c + 2])

test('saldatura: i vertici doppi diventano uno, la maglia non si strappa', () => {
  const p = sfera(), m = new Maglia(p, null)
  assert.ok(m.n < p.length / 3 / 4, `saldati ${m.n} su ${p.length / 3}`)
  m.inizia(); m.pennella({ t: 'gonfia', p: [0.2, 0, 0], r: 0.06, f: 1 }, 0.005); m.finisci()
  const out = p.slice(0); m.scrivi(out, null, Array.from({ length: m.n }, (_, i) => i))
  for (let v = 0; v < p.length / 3; v++) { const c = m.canon[v]; assert.equal(out[3 * v], m.pos[3 * c]) }
})

test('gonfia e sgonfia spostano lungo la normale, solo dentro il raggio', () => {
  const m = new Maglia(sfera(), null), prima = m.pos.slice(0)
  m.inizia(); const cc = m.pennella({ t: 'gonfia', p: [0.2, 0, 0], r: 0.05, f: 1 }, 0.005); m.finisci()
  assert.ok(cc.length > 0)
  for (const c of cc) assert.ok(raggio(m, c) >= Math.hypot(prima[3 * c], prima[3 * c + 1], prima[3 * c + 2]) - 1e-7)
  for (let c = 0; c < m.n; c++) if (Math.hypot(prima[3 * c] - 0.2, prima[3 * c + 1], prima[3 * c + 2]) > 0.05) assert.equal(m.pos[3 * c], prima[3 * c])
  m.inizia(); m.pennella({ t: 'sgonfia', p: [-0.2, 0, 0], r: 0.05, f: 1 }, 0.005); m.finisci()
  const c0 = [...Array(m.n).keys()].reduce((b, c) => (m.pos[3 * c] < m.pos[3 * b] ? c : b), 0)
  assert.ok(raggio(m, c0) < 0.2)
})

test('tira segue la maniglia (rifatta da capo a ogni movimento) e si annulla', () => {
  const m = new Maglia(sfera(), null), prima = m.pos.slice(0)
  m.inizia()
  m.pennella({ t: 'tira', p: [0, 0.2, 0], r: 0.05, f: 1, v: [0, 0.01, 0] }, 0.005)
  m.ripristina(); m.pennella({ t: 'tira', p: [0, 0.2, 0], r: 0.05, f: 1, v: [0, 0.03, 0] }, 0.005)
  const t = m.finisci()!
  const cima = [...Array(m.n).keys()].reduce((b, c) => (m.pos[3 * c + 1] > m.pos[3 * b + 1] ? c : b), 0)
  assert.ok(Math.abs(m.pos[3 * cima + 1] - 0.23) < 1e-4, `cima a ${m.pos[3 * cima + 1]}`)
  m.annulla(t)
  assert.deepEqual([...m.pos], [...prima])
})

test('la maschera protegge', () => {
  const m = new Maglia(sfera(), null)
  m.inizia(); m.pennella({ t: 'maschera', p: [0.2, 0, 0], r: 0.08, f: 1, modo: 'metti' }, 0.005); m.finisci()
  const prima = m.pos.slice(0)
  m.inizia(); m.pennella({ t: 'gonfia', p: [0.2, 0, 0], r: 0.02, f: 1 }, 0.005); const t = m.finisci()
  assert.equal(t, null)
  assert.deepEqual([...m.pos], [...prima])
})

test('triangoli al contrario: «fuori» lo dicono le normali del file', () => {
  const p = sfera(), q = p.slice(0)
  for (let t = 0; t < q.length; t += 9) for (let a = 0; a < 3; a++) { const x = q[t + 3 + a]; q[t + 3 + a] = q[t + 6 + a]; q[t + 6 + a] = x }
  const nf = new Float32Array(q.length); for (let v = 0; v < q.length / 3; v++) { const l = Math.hypot(q[3 * v], q[3 * v + 1], q[3 * v + 2]); for (let a = 0; a < 3; a++) nf[3 * v + a] = q[3 * v + a] / l }
  const m = new Maglia(q, null, nf)
  m.inizia(); const cc = m.pennella({ t: 'gonfia', p: [0.2, 0, 0], r: 0.05, f: 1 }, 0.005); m.finisci()
  assert.ok(cc.every((c) => raggio(m, c) >= 0.2 * Math.cos(Math.PI / 24) - 1e-6))
  assert.ok(Math.max(...cc.map((c) => raggio(m, c))) > 0.2)
})

test('liscia ammorbidisce un rilievo; la proboscide resta all\'argilla', () => {
  const m = new Maglia(sfera(), null)
  m.inizia(); m.pennella({ t: 'gonfia', p: [0.2, 0, 0], r: 0.03, f: 1, pr: 'netto' }, 0.02); m.finisci()
  const alto = Math.max(...[...Array(m.n).keys()].map((c) => raggio(m, c)))
  m.inizia(); for (let i = 0; i < 5; i++) m.pennella({ t: 'liscia', p: [0.2, 0, 0], r: 0.05, f: 1 }, 0.005); m.finisci()
  assert.ok(Math.max(...[...Array(m.n).keys()].map((c) => raggio(m, c))) < alto)
  assert.deepEqual(m.pennella({ t: 'proboscide', p: [0.2, 0, 0], q: [0.3, 0, 0], r: 0.02, f: 1 }, 0.005), [])
})
