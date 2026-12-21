// Prove della bozza: il lavoro non salvato va sul disco, riprende, diventa versione o si mette da parte.
import assert from 'node:assert/strict'
import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { test } from 'node:test'
import type { Scultura, Versione } from '../src/forme/ricetta.ts'
import type { Bozza } from '../src/laboratorio/archivio.ts'
import { esegui } from '../src/laboratorio/azioni.ts'
import { busto, codiceErrore, nuovo } from './aiuto.ts'

test('la bozza si salva, si rilegge, e sparisce quando diventa versione (ne resta la copia)', () => {
  const ctx = nuovo(), s = esegui(ctx, 'scultura.nuova', { ricetta: busto() }) as Scultura
  assert.equal(esegui(ctx, 'scultura.bozza', { codice: s.codice }), null)
  const r = busto(), prima = busto(); r.nome = 'busto ritoccato'
  const tratto = [{ t: 'gonfia', p: [0.1, 0, 1.2], r: 0.03, f: 0.5 }]
  esegui(ctx, 'scultura.salvaBozza', { codice: s.codice, base: 1, ricetta: r, tratti: [tratto], storico: [{ ricetta: prima, nTratti: 0 }] })
  const b = esegui(ctx, 'scultura.bozza', { codice: s.codice }) as Bozza
  assert.equal(b.base, 1); assert.equal(b.ricetta.nome, 'busto ritoccato'); assert.equal(b.tratti.length, 1); assert.equal(b.storico.length, 1)
  esegui(ctx, 'scultura.salvaVersione', { codice: s.codice, da: 'nico', nota: 'ok', ricetta: r, tratti: [tratto] }) as Versione
  assert.equal(esegui(ctx, 'scultura.bozza', { codice: s.codice }), null)
  assert.ok(existsSync(join(ctx.dati, 'sculture', s.codice, 'bozza.salvata.json')))
})

test('la bozza scartata resta come copia; storico tenuto alle ultime 20; versione di partenza controllata', () => {
  const ctx = nuovo(), s = esegui(ctx, 'scultura.nuova', { ricetta: busto() }) as Scultura
  const storico = Array.from({ length: 30 }, (_, i) => ({ ricetta: busto(), nTratti: i }))
  esegui(ctx, 'scultura.salvaBozza', { codice: s.codice, base: 1, ricetta: busto(), tratti: [], storico })
  assert.deepEqual((esegui(ctx, 'scultura.bozza', { codice: s.codice }) as Bozza).storico.map((p) => p.nTratti), Array.from({ length: 20 }, (_, i) => i + 10))
  assert.equal(esegui(ctx, 'scultura.scartaBozza', { codice: s.codice }), true)
  assert.equal(esegui(ctx, 'scultura.bozza', { codice: s.codice }), null)
  assert.ok(existsSync(join(ctx.dati, 'sculture', s.codice, 'bozza.scartata.json')))
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.salvaBozza', { codice: s.codice, base: 5, ricetta: busto(), tratti: [], storico: [] })), 'BS-0004')
})
