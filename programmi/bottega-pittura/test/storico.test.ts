// Prove dello storico della Bottega (Nico 21/12): copia a ogni modifica, ultime 20, «Annulla» anche dopo una chiusura.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync } from 'node:fs'
import { join } from 'node:path'
import { esegui } from '../src/catalogo/azioni.ts'
import { aggiungi, leggiCatalogo, rimetti, stile, togli } from '../src/catalogo/catalogo.ts'
import { nomiProfili, salvaProfilo } from '../src/catalogo/profili.ts'
import { annulla, annullabili, ripeti, ripetibili } from '../src/catalogo/storico.ts'
import { codiceErrore, nuovo, stileFinto } from './aiuto.ts'

test('anche la prima aggiunta si annulla: il catalogo torna vuoto', () => {
  const ctx = nuovo(); aggiungi(ctx, stileFinto())
  assert.equal(annullabili(ctx), 1)
  assert.deepEqual(annulla(ctx), { chiave: 'catalogo' })
  assert.deepEqual(leggiCatalogo(ctx).stili, {})
  assert.equal(codiceErrore(() => annulla(ctx)), 'BC-0013')
})

test('annulla torna indietro in ordine, qualunque file sia stato toccato', () => {
  const ctx = nuovo(); aggiungi(ctx, stileFinto())
  const s = stile(ctx, 'STL-0002')
  salvaProfilo(ctx, s, 'Mio', { profilo: 'Spento' })
  togli(ctx, 'STL-0002')
  assert.equal(annullabili(ctx), 3)
  assert.equal(annulla(ctx).chiave, 'catalogo'); assert.equal(leggiCatalogo(ctx).stili['STL-0002'].stato, 'in_uso')
  assert.equal(annulla(ctx).chiave, 'profili/STL-0002'); assert.ok(!nomiProfili(ctx, s).includes('Mio'))
  assert.equal(annullabili(ctx), 1)
})

test('lo storico vive sul disco: un programma riaperto annulla lo stesso', () => {
  const ctx = nuovo(); aggiungi(ctx, stileFinto()); togli(ctx, 'STL-0002')
  const riaperto = { dati: ctx.dati }
  assert.equal(annullabili(riaperto), 2)
  annulla(riaperto); assert.equal(leggiCatalogo(riaperto).stili['STL-0002'].stato, 'in_uso')
})

test('si tengono solo le ultime 20 versioni; una scrittura uguale non conta', () => {
  const ctx = nuovo(); aggiungi(ctx, stileFinto())
  for (let i = 0; i < 15; i++) { togli(ctx, 'STL-0002'); rimetti(ctx, 'STL-0002') }
  assert.equal(readdirSync(join(ctx.dati, 'storico', 'catalogo')).length, 20)
  assert.equal(annullabili(ctx), 20)
})

test('dopo aver annullato un\'aggiunta lo stile si riaggiunge (la cartella in archivio si riusa)', () => {
  const ctx = nuovo(), p = stileFinto(); aggiungi(ctx, p); annulla(ctx)
  assert.equal(aggiungi(ctx, p).giaDentro, false)
  assert.equal(leggiCatalogo(ctx).stili['STL-0002'].stato, 'in_uso')
  assert.equal(codiceErrore(() => aggiungi(nuovo2(ctx), stileFinto((s) => { s.nome = 'Altro' }))), 'BP-0005')
})
const nuovo2 = (ctx: { dati: string }) => { annulla(ctx); return ctx }

test('le azioni della pagina: bottega.annullabili e bottega.annulla', () => {
  const ctx = nuovo(); aggiungi(ctx, stileFinto())
  assert.equal(esegui(ctx, 'bottega.annullabili'), 1)
  assert.deepEqual(esegui(ctx, 'bottega.annulla'), { chiave: 'catalogo' })
  assert.equal(codiceErrore(() => esegui(ctx, 'bottega.annulla')), 'BC-0013')
})

test('↷ ripeti rimette ciò che è stato annullato, in ordine, anche fra file diversi', () => {
  const ctx = nuovo(); aggiungi(ctx, stileFinto())
  const s = stile(ctx, 'STL-0002')
  salvaProfilo(ctx, s, 'Mio', { profilo: 'Spento' }); togli(ctx, 'STL-0002')
  annulla(ctx); annulla(ctx)
  assert.equal(ripetibili(ctx), 2)
  assert.equal(ripeti(ctx).chiave, 'profili/STL-0002'); assert.ok(nomiProfili(ctx, s).includes('Mio'))
  assert.equal(ripeti(ctx).chiave, 'catalogo'); assert.equal(leggiCatalogo(ctx).stili['STL-0002'].stato, 'tolto')
  assert.equal(codiceErrore(() => ripeti(ctx)), 'BC-0013')
  assert.equal(annullabili(ctx), 3)
})

test('una modifica nuova dopo un annulla svuota i ripeti di tutti i file; vale anche da riaperto', () => {
  const ctx = nuovo(); aggiungi(ctx, stileFinto())
  const s = stile(ctx, 'STL-0002')
  salvaProfilo(ctx, s, 'Mio', { profilo: 'Spento' }); togli(ctx, 'STL-0002')
  annulla(ctx); annulla(ctx)
  assert.equal(ripetibili({ dati: ctx.dati }), 2)
  togli(ctx, 'STL-0002')   // una modifica vera (lo stile era di nuovo in uso)
  assert.equal(ripetibili(ctx), 0)
  assert.equal(codiceErrore(() => ripeti(ctx)), 'BC-0013')
})
