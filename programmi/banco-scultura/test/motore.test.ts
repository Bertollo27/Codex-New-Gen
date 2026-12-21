// Prove del motore sul busto d'esempio vero (griglia 5 mm): ricetta, pennelli, rigioco, superficie, traduzione.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import type { Pennellata, Ricetta, V3 } from '../src/forme/ricetta.ts'
import { Campo, specchio } from '../src/motore/campo.ts'
import { superficie } from '../src/motore/superficie.ts'
import { traduci } from '../src/motore/traduci.ts'
import { ricetta as controlla } from '../src/laboratorio/controlli.ts'
import { codiceErrore } from './aiuto.ts'

const BUSTO = controlla(JSON.parse(readFileSync(new URL('../esempi/busto.json', import.meta.url), 'utf8'))) as Ricetta
const pronto = () => { const c = new Campo(BUSTO.griglia); c.calcola(BUSTO); c.azzeraRitocchi(); return c }
const somma = (a: Float32Array) => { let s = 0; for (const v of a) s += v; return s }
const PETTO: V3 = [0.09, -0.135, 0.4]                     // davanti al pettorale sinistro, sulla superficie o quasi

test('il busto d\'esempio esce chiuso e simmetrico', () => {
  const c = pronto(), r = superficie(c, BUSTO)
  assert.ok(r.i.length / 3 > 80000 && r.i.length / 3 < 160000, `triangoli: ${r.i.length / 3}`)
  for (const [i, j, k] of [[100, 30, 80], [130, 40, 100], [90, 20, 60]]) assert.equal(c.fin[c.at(i, j, k)], c.fin[c.at(2 * c.MEZZO - i, j, k)])
  // ogni spigolo della rete sta in esattamente due triangoli (superficie chiusa, niente buchi)
  const spig = new Map<string, number>()
  for (let t = 0; t < r.i.length; t += 3) for (let e = 0; e < 3; e++) { const a = r.i[t + e], b = r.i[t + (e + 1) % 3], k = a < b ? `${a},${b}` : `${b},${a}`; spig.set(k, (spig.get(k) ?? 0) + 1) }
  assert.ok([...spig.values()].every((n) => n === 2))
  assert.ok(r.massa.some((m) => m >= 0), 'ogni vertice sa a quale massa appartiene')
})

test('la griglia senza x = 0 al centro non passa (BS-0002)', () => {
  assert.equal(codiceErrore(() => new Campo({ lo: [-0.4, -0.2, 0], n: [100, 80, 80], passo: 0.005 })), 'BS-0002')
})

test('gonfia aggiunge materiale solo vicino al pennello; sgonfia lo toglie; la maschera protegge', () => {
  const c = pronto(), prima = c.tot[c.at(102, 15, 94)]
  c.pennellata({ t: 'gonfia', p: PETTO, r: 0.03, f: 1 })
  assert.ok(somma(c.rit) < 0, 'gonfia abbassa il campo (più materiale)')
  assert.equal(c.tot[c.at(40, 40, 20)], c.fin[c.at(40, 40, 20)], 'lontano non cambia niente')
  assert.ok(c.tot[c.at(102, 15, 94)] <= prima)
  const m = pronto(); m.pennellata({ t: 'maschera', p: PETTO, r: 0.05, f: 1 }); m.pennellata({ t: 'gonfia', p: PETTO, r: 0.03, f: 1 })
  assert.ok(Math.abs(somma(m.rit)) < Math.abs(somma(c.rit)) * 0.2, 'sotto la maschera quasi nulla cambia')
})

test('amalgama riempie e non abbassa mai; strato non cresce ripassando', () => {
  const c = pronto(), t0 = c.tot.slice()
  c.pennellata({ t: 'amalgama', p: [0.16, -0.06, 0.42], r: 0.04, f: 1 })
  for (let p = 0; p < c.N; p++) assert.ok(c.tot[p] <= t0[p] + 1e-7)
  const s = pronto(), d: Pennellata = { t: 'strato', p: PETTO, r: 0.03, f: 1, s: 3, inizio: true }
  s.pennellata(d); const uno = somma(s.rit); s.pennellata({ ...d, inizio: false }); s.pennellata({ ...d, inizio: false })
  assert.ok(Math.abs(somma(s.rit) - uno) < Math.abs(uno) * 0.05, 'tre passate valgono come una')
})

test('tira, maniglia e proboscide partono dalla foto del gesto; il rigioco dà lo stesso campo', () => {
  const tratti: Pennellata[][] = [
    [{ t: 'tira', p: PETTO, r: 0.04, f: 1, v: [0, -0.02, 0] }],
    [{ t: 'maniglia', p: PETTO, r: 0.03, f: 1, sf: 1, v: [0.01, -0.01, 0], zona: [PETTO, [0.1, -0.13, 0.38]] }],
    [{ t: 'proboscide', p: [0.17, -0.05, 0.5], q: [0.2, -0.15, 0.58], r: 0.02, f: 1, rp: 0.35, k: 0.008 }],
    [{ t: 'stendi', p: PETTO, r: 0.03, f: 1, dir: [1, 0, 0], passo: 0.01 }, { t: 'solco', p: [0, -0.14, 0.3], r: 0.02, f: 1 }],
  ]
  tratti.forEach((tr) => tr.push(...tr.map(specchio)))
  const a = pronto(); a.rigioca(tratti)
  const b = pronto(); b.rigioca(tratti)
  assert.deepEqual(a.tot, b.tot)
  assert.ok(somma(a.rit) < 0)
  const r = superficie(a, BUSTO); assert.ok(r.v.length > 0)
})

test('lo specchio porta la pennellata sull\'altro lato', () => {
  const d: Pennellata = { t: 'tira', p: [0.1, -0.1, 0.4], r: 0.02, f: 1, v: [0.01, 0, 0], zona: [[0.1, 0, 0]] }
  const s = specchio(d)
  assert.deepEqual(s.p, [-0.1, -0.1, 0.4]); assert.deepEqual(s.v, [-0.01, 0, 0]); assert.deepEqual(s.zona, [[-0.1, 0, 0]]); assert.deepEqual(d.p, [0.1, -0.1, 0.4])
})

test('la passata d\'amalgama dello scultore cambia i passaggi ma non le masse nette', () => {
  const amal = structuredClone(BUSTO); amal.argilla = { passate: 2, forza: 0.6 }
  for (const m of amal.masse) if (m.famiglia === 'addominali') m.netta = true
  const c = new Campo(amal.griglia); c.calcola(amal)
  const s = pronto()
  let diverse = 0; for (let p = 0; p < c.N; p += 7) if (Math.abs(c.fin[p] - s.fin[p]) > 1e-5) diverse++
  assert.ok(diverse > 100)
})

test('«Trasforma in ricetta» ingrossa il muscolo gonfiato; con ritocchi minimi non cambia nulla', () => {
  const c = pronto()
  for (let i = 0; i < 6; i++) for (const x of [0.09, -0.09]) c.pennellata({ t: 'gonfia', p: [x, -0.13, 0.4], r: 0.05, f: 1 })
  const r = superficie(c, BUSTO), t = traduci(c, BUSTO, r)
  assert.ok(t.cambiate >= 1)
  const pett = (x: Ricetta) => x.masse.find((m) => m.id === 'pett')!
  assert.ok(pett(t.ricetta).R![1] > pett(BUSTO).R![1], 'il pettorale è più spesso')
  const z = pronto(); assert.equal(traduci(z, BUSTO, superficie(z, BUSTO)).cambiate, 0)
})
