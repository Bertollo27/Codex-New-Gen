// Prove dei modelli nuovi: blocco di partenza, ricette non simmetriche, argilla da un modello importato, fusione.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import type { Ricetta, Scultura, Versione } from '../src/forme/ricetta.ts'
import { esegui } from '../src/laboratorio/azioni.ts'
import { ricettaNuova } from '../src/laboratorio/modelli.ts'
import { Campo } from '../src/motore/campo.ts'
import { grigliaPer } from '../src/motore/griglia.ts'
import { superficie } from '../src/motore/superficie.ts'
import { aInt16, daTriangoli } from '../src/motore/volume.ts'
import { codiceErrore, nuovo } from './aiuto.ts'

/** I 12 triangoli di una scatola, rivolti verso fuori. */
function scatola (lo: number[], hi: number[]): number[] {
  const v = (i: number) => [i & 1 ? hi[0] : lo[0], i & 2 ? hi[1] : lo[1], i & 4 ? hi[2] : lo[2]]
  const facce = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]
  return facce.flatMap(([a, b, c, d]) => [...v(a), ...v(b), ...v(c), ...v(a), ...v(c), ...v(d)])
}
const valore = (f: Float32Array, g: ReturnType<typeof grigliaPer>, p: number[]) => {
  const i = Math.round((p[0] - g.lo[0]) / g.passo), j = Math.round((p[1] - g.lo[1]) / g.passo), k = Math.round((p[2] - g.lo[2]) / g.passo)
  return f[i + g.n[0] * (j + g.n[1] * k)]
}

test('la griglia per una scatola ha x = 0 al centro e non supera 380 nodi per lato', () => {
  const g = grigliaPer([-0.3, -0.2, 0], [0.4, 0.2, 2.6])
  assert.equal(g.n[0] % 2, 1); assert.ok(Math.abs(g.lo[0] + ((g.n[0] - 1) / 2) * g.passo) < 1e-9)
  assert.ok(g.n.every((n) => n <= 380)); assert.ok(g.passo > 0.005)
})

test('da modello ad argilla: dentro negativo, fuori positivo, anche con pezzi che si compenetrano', () => {
  const tri = new Float32Array([...scatola([-0.1, -0.05, 0], [0.1, 0.05, 0.3]), ...scatola([0.05, -0.04, 0.1], [0.2, 0.04, 0.2])])
  const g = grigliaPer([-0.1, -0.05, 0], [0.2, 0.05, 0.3]), f = daTriangoli(tri, g)
  assert.ok(valore(f, g, [0, 0, 0.15]) < -0.03)                // dentro il primo
  assert.ok(valore(f, g, [0.08, 0, 0.15]) < 0)                 // dove si compenetrano: le facce interne non lo bucano
  assert.ok(valore(f, g, [0.17, 0, 0.15]) < 0)                 // dentro il secondo
  assert.ok(valore(f, g, [0.17, 0, 0.05]) > 0)                 // fuori, sotto il braccio
  assert.ok(Math.abs(valore(f, g, [0, 0.05, 0.15])) < 0.004)   // sulla faccia
  const c = new Campo(g), r: Ricetta = { formato: 'scultura-ricetta/1', nome: 'x', simmetrica: false, griglia: g, volume: { file: 'volume.bin' }, base: [], masse: [] }
  c.volume = f; c.calcola(r); c.azzeraRitocchi()
  const rete = superficie(c, r); assert.ok(rete.i.length > 300)
  const xs = Array.from({ length: rete.v.length / 3 }, (_, i) => rete.v[3 * i]); assert.ok(Math.max(...xs) > 0.18 && Math.min(...xs) > -0.11) // niente specchio
})

test('una ricetta non simmetrica tiene la massa da una parte sola', () => {
  const r = ricettaNuova('Prova', 0.4, false, 'sfera'); r.masse[0].C = [0.06, 0, 0.2]; r.masse[0].R = [0.03, 0.03, 0.03]
  const c = new Campo(r.griglia); c.calcola(r); c.azzeraRitocchi()
  assert.ok(c.campione(c.tot, 0.06, 0, 0.2) < 0); assert.ok(c.campione(c.tot, -0.06, 0, 0.2) > 0)
  r.simmetrica = true; c.calcola(r)
  assert.ok(c.campione(c.fin, -0.06, 0, 0.2) < 0)
})

test('modello nuovo, argilla da modello e fusione passano dalle azioni (BS-0016 per i volumi sbagliati)', () => {
  const ctx = nuovo()
  const a = esegui(ctx, 'scultura.nuovoModello', { nome: 'Corpo', altezza: 1.8, simmetrica: true }) as Scultura
  const b = esegui(ctx, 'scultura.nuovoModello', { nome: 'Spallaccio', altezza: 0.3, simmetrica: false, forma: 'sfera' }) as Scultura
  const v = esegui(ctx, 'scultura.fondi', { codice: a.codice, altra: b.codice }) as Versione
  assert.equal(v.n, 2); assert.deepEqual(v.ricetta.masse.map((m) => m.id), ['blocco', 'blocco-2']); assert.equal(v.ricetta.simmetrica, false)
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.fondi', { codice: a.codice, altra: a.codice })), 'BS-0004')
  const lo = [-0.1, -0.05, 0], hi = [0.1, 0.05, 0.3], g = grigliaPer(lo as never, hi as never)
  const vol = aInt16(daTriangoli(new Float32Array(scatola(lo, hi)), g))
  const s = esegui(ctx, 'scultura.daModello', { nome: 'Scatola', lo, hi, volume: new Uint8Array(vol.buffer), da: 'prova.glb' }) as Scultura
  const letto = esegui(ctx, 'scultura.volume', { codice: s.codice, file: 'volume.bin' }) as Uint8Array
  assert.equal(letto.length, vol.length * 2)
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.daModello', { nome: 'Rotto', lo, hi, volume: new Uint8Array(10) })), 'BS-0016')
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.fondi', { codice: a.codice, altra: s.codice })), 'BS-0016')
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.volume', { codice: s.codice, file: '../x.bin' })), 'BS-0016')
})

test('il tavolo ricorda i pezzi separati, senza quello su cui si lavora', () => {
  const ctx = nuovo()
  esegui(ctx, 'tavolo.scultura', { tavolo: 'TAV-0001', codice: 'SCU-0001' })
  const t = esegui(ctx, 'tavolo.pezzi', { tavolo: 'TAV-0001', pezzi: ['SCU-0002', 'SCU-0001', 'SCU-0002'] }) as { pezzi: string[] }
  assert.deepEqual(t.pezzi, ['SCU-0002'])
  assert.equal(codiceErrore(() => esegui(ctx, 'tavolo.pezzi', { tavolo: 'TAV-0001', pezzi: ['x'] })), 'BS-0011')
})
