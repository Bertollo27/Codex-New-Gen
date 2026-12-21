// Prove di «✂ Prendi dalla fetta» (specifica 008): due tubi uno dentro l'altro (si prende solo quello cliccato, tutto),
// un tubo che si allarga di colpo (si ferma dove l'anello salta), clic lontano dalle linee, vicini dei triangoli.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { prendiDallaFetta, viciniTriangoli, type Piano } from '../src/colore/fetta.ts'
import { salda } from '../src/colore/superficie.ts'

/** Un tubo lungo z: raggio per quota (funzione), 32 lati, anelli ogni 5 mm da z0 a z1. */
function tubo (t: number[], r: (z: number) => number, z0: number, z1: number) {
  const N = 32, quote: number[] = []; for (let z = z0; z <= z1 + 1e-9; z += 0.005) quote.push(+z.toFixed(4))
  const P = (i: number, k: number) => { const a = (k % N) / N * Math.PI * 2, z = quote[i]; return [Math.cos(a) * r(z), Math.sin(a) * r(z), z] }
  for (let i = 0; i + 1 < quote.length; i++) for (let k = 0; k < N; k++) for (const [a, b] of [[i, k], [i + 1, k], [i + 1, k + 1], [i, k], [i + 1, k + 1], [i, k + 1]]) t.push(...P(a, b))
  return t
}
const PIANO: Piano = { o: [0, 0, 0.05], n: [0, 0, 1], u: [1, 0, 0], v: [0, 1, 0] }

test('due tubi uno nell\'altro: il clic sulla linea esterna prende tutto il tubo esterno e niente dell\'interno', () => {
  const t: number[] = []; tubo(t, () => 0.03, 0, 0.1); const n1 = t.length / 9; tubo(t, () => 0.02, 0.02, 0.08)
  const s = salda(Float32Array.from(t)), p = prendiDallaFetta(s, PIANO, [0.03, 0], 0.003)!
  assert.ok(p); assert.equal(p.n, n1)
  for (let i = n1; i < s.nt; i++) assert.equal(p.facce[i], 0)
  assert.equal(p.su.fine, 'fine del pezzo'); assert.ok(p.su.cm >= 4.5 && p.giu.cm >= 4.5, `${p.su.cm} ${p.giu.cm}`)
  const q = prendiDallaFetta(s, PIANO, [0, 0.02], 0.003)!; assert.equal(q.n, s.nt - n1); assert.equal(q.su.fine, 'l\'anello finisce')
})

test('l\'anello che si allarga di colpo: ci si ferma lì', () => {
  const t = tubo([], (z) => (z <= 0.07 ? 0.02 : 0.06), 0, 0.12), s = salda(Float32Array.from(t))
  const p = prendiDallaFetta(s, PIANO, [0.02, 0], 0.003)!
  assert.notEqual(p.su.fine, 'fine del pezzo'); assert.equal(p.giu.fine, 'fine del pezzo')
  let sopra = 0; for (let i = 0; i < s.nt; i++) if (p.facce[i] && t[i * 9 + 2] > 0.075) sopra++
  assert.equal(sopra, 0)
})

test('le calotte (superficie quasi di piatto alla fetta) si seguono: la sfera si prende tutta', () => {
  const N = 40, t: number[] = [], P = (i: number, j: number) => { const a = i / N * Math.PI, b = j / N * 2 * Math.PI; return [Math.sin(a) * Math.cos(b) * 0.1, Math.sin(a) * Math.sin(b) * 0.1, Math.cos(a) * 0.1 + 0.05] }
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) for (const [a, b] of [[i, j], [i + 1, j], [i + 1, j + 1], [i, j], [i + 1, j + 1], [i, j + 1]]) t.push(...P(a, b))
  const s = salda(Float32Array.from(t)), p = prendiDallaFetta(s, PIANO, [0.1, 0], 0.003)!
  assert.equal(p.n, s.nt); assert.equal(p.su.fine, 'fine del pezzo'); assert.equal(p.giu.fine, 'fine del pezzo')
})

test('clic lontano dalle linee: niente; vicini dei triangoli sul tubo chiuso', () => {
  const t = tubo([], () => 0.03, 0, 0.1), s = salda(Float32Array.from(t))
  assert.equal(prendiDallaFetta(s, PIANO, [0, 0], 0.003), null)
  const NB = viciniTriangoli(s); let bordo = 0; for (const x of NB) bordo += x < 0 ? 1 : 0
  assert.equal(bordo, 64)   // i due orli del tubo, 32 lati ciascuno
})
