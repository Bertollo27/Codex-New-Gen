// Prove della taratura della grossezza (specifiche/015-grossezza.md): un modello che è la bambola ingrossata deve dare
// il suo fattore; un pezzo spostato dà lo spostamento e non sembra più stretto; regole di vicinato e simmetria.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { GROSSI, taraGrossezza, triangoliBambola } from '../src/bambola/grossezza.ts'
import { leggiRif, puntiBambola, type Xyz } from '../src/bambola/rif.ts'
import { catenaTarata, type Grossezza } from '../src/bambola/spezzato.ts'
import { bambolaFinta } from './bambola-finta.ts'

// braccia staccate dal petto: nel modello finto le scatole non si compenetrano (un modello vero è una superficie sola)
const r = leggiRif(bambolaFinta('RIF-0009', 1, false, 0.3)), R = puntiBambola(r)
const modello = (G: Record<string, Grossezza>) => triangoliBambola(r, catenaTarata(r, R, R, G), Object.keys(r.gruppi))
const tutti = (f: number) => Object.fromEntries(Object.keys(r.gruppi).map((g) => [g, { f }]))
// testa e piede della bambola finta hanno l'osso di sbieco sugli spigoli delle scatole: si misurano ma non si confrontano
const DRITTI = GROSSI.filter((g) => !/^(testa|piede)/.test(g))

test('un modello grosso 1,3 volte la bambola dà 1,3 a ogni pezzo dritto', () => {
  const t0 = performance.now(), o = taraGrossezza(r, R, R, modello(tutti(1.3))), ms = performance.now() - t0
  for (const g of DRITTI) { assert.ok(Math.abs(o[g].f - 1.3) < 0.02, `${g}: ${o[g].f}`); assert.equal(o[g].stimato, false, g) }
  assert.ok(ms < 2000, `${ms} ms`)
})

test('un pezzo spostato dà il suo spostamento e la sua grossezza', () => {
  const G: Record<string, Grossezza> = tutti(1.2); G.coscia_S = { f: 1.2, sposta: [0.015, 0, 0.01] }; G.coscia_D = { f: 1.2, sposta: [-0.015, 0, 0.01] }
  const o = taraGrossezza(r, R, R, modello(G))
  for (const [g, sp] of [['coscia_S', [0.015, 0, 0.01]], ['coscia_D', [-0.015, 0, 0.01]]] as [string, Xyz][]) {
    assert.ok(Math.abs(o[g].f - 1.2) < 0.02, `${g}: ${o[g].f}`)
    assert.ok(o[g].sposta!.every((x, i) => Math.abs(x - sp[i]) < 0.003), `${g}: ${o[g].sposta}`)
  }
})

test('vicini, sfere, piede, vita e coppie seguono le regole del cantiere', () => {
  const G: Record<string, Grossezza> = tutti(1); G.braccio_S = { f: 1.25 }; G.braccio_D = { f: 1.1 }; G.avambraccio_S = G.avambraccio_D = { f: 1.15 }
  const o = taraGrossezza(r, R, R, modello(G), 0)
  // coppie: le due braccia uguali, prese dal lato più vicino alla mediana del corpo
  assert.equal(o.braccio_S.f, o.braccio_D.f); assert.ok(Math.abs(o.braccio_S.f - 1.1) < 0.02, `${o.braccio_S.f}`)
  // le sfere dal più stretto dei vicini
  assert.equal(o.gomito_S.daiVicini, true); assert.ok(o.gomito_S.f <= Math.min(o.braccio_S.f, o.avambraccio_S.f) + 1e-9)
  assert.ok(o.piede_S.f <= o.stinco_S.f + 1e-9); assert.ok(o.vita.f <= (o.bacino.f + o.petto.f) / 2 + 1e-9)
})

test('senza modello attorno nessun pezzo si misura e la bambola resta com\'è', () => {
  const o = taraGrossezza(r, R, R, new Float32Array(0))
  for (const g of GROSSI) { assert.equal(o[g].stimato, true, g); assert.equal(o[g].f, 1, g) }
})

test('dopo affinamento e simmetria nessuna sfera è più grossa dei suoi vicini', () => {
  const G: Record<string, Grossezza> = tutti(1.3); G.braccio_S = G.braccio_D = { f: 0.9 }
  const o = taraGrossezza(r, R, R, modello(G))
  for (const l of ['_S', '_D']) {
    assert.ok(o['gomito' + l].f <= Math.min(o['braccio' + l].f, o['avambraccio' + l].f) + 1e-9, `gomito${l}`)
    assert.ok(o['spalla' + l].f <= Math.min(o['braccio' + l].f, o.petto.f) + 1e-9, `spalla${l}`)
  }
  assert.equal(o.gomito_S.f, o.gomito_D.f)
})
