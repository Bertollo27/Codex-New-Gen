// Il pannello di navigazione a sigillo: l'albero delle schermate viene dal server e decide quali schermate esistono.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { apriDatabase } from '../server/db/database.ts'
import { esegui, type Contesto } from '../server/azioni/catalogo.ts'
import { idSchermate } from '../server/azioni/navigazione.ts'
import '../server/azioni/plasma.ts'
import type { Disposizione, VoceNavigazione } from '../condiviso/tipi.ts'

const nuovo = (): Contesto => ({ db: apriDatabase(':memory:'), dati: ':memory:' })

test('il primo giro è Storia, Officina, Tavolo', () => {
  const albero = esegui(nuovo(), 'navigazione.albero', null) as VoceNavigazione[]
  assert.deepEqual(albero.map((v) => v.nome), ['Storia', 'Officina', 'Tavolo'])
})

test('gli id delle schermate sono unici a ogni giro', () => {
  const id = idSchermate()
  assert.equal(new Set(id).size, id.length)
  assert.ok(id.every((x) => /^[a-z][a-z0-9-]*$/.test(x)))
})

test('Storia è una schermata vera, vuota per ora', () => {
  const c = nuovo()
  assert.equal((esegui(c, 'plasma.leggi', { schermata: 'storia' }) as Disposizione).tasselli.length, 0)
  assert.throws(() => esegui(c, 'plasma.leggi', { schermata: 'cantina' }), /Schermata/)
})
