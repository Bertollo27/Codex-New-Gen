import assert from 'node:assert/strict'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { test } from 'node:test'
import { AZIONI, SPAZI_PAGINA, esegui } from '../src/laboratorio/azioni.ts'
import { ErroreComune } from '../src/laboratorio/errori.ts'
import * as P from '../src/laboratorio/porta.ts'
import * as SET from '../src/laboratorio/set.ts'
import * as T from '../src/laboratorio/tavolo.ts'
import { contesto, glbMinimo } from './aiuto.ts'

test('ogni azione sta in uno spazio che la pagina può chiamare', () => {
  for (const n of Object.keys(AZIONI)) assert.match(n, SPAZI_PAGINA)
  assert.throws(() => esegui(contesto(), 'tavolo.boh', {}), (e: ErroreComune) => e.codice === 'BC-0009')
})

test('porta: comandi in ordine di nome, esito scritto, comando fra i fatti; file rotto = esito con MV-0006', () => {
  const ctx = contesto(); P.preparaPorta(ctx)
  const c = P.cartelle(ctx)
  writeFileSync(join(c.entrata, '002-b.json'), '{ rotto')
  writeFileSync(join(c.entrata, '001-a.json'), JSON.stringify({ comando: 'tavolo.nuovo', dati: { nome: 'Set' } }))
  assert.deepEqual(P.inAttesa(ctx), ['001-a', '002-b'])
  const a = P.leggiComando(ctx, '001-a'); P.chiudi(ctx, a.nome, { ok: true, valore: esegui(ctx, a.comando, a.dati) })
  assert.throws(() => P.leggiComando(ctx, '002-b'), (e: ErroreComune) => e.codice === 'MV-0006')
  assert.ok(existsSync(join(c.fatti, '001-a.json')))
  assert.equal(JSON.parse(readFileSync(join(c.uscita, '001-a.esito.json'), 'utf8')).valore.nome, 'Set')
})

test('set.apri: tavolo col cartellino e gli elementi; se un file manca non nasce nulla', () => {
  const ctx = contesto(), a = glbMinimo(join(ctx.dati, '..', 'a.glb')), b = glbMinimo(join(ctx.dati, '..', 'b.glb'))
  const t = SET.apri(ctx, { nome: 'Pugno', guarda: 'Il pollice', domanda: 'Chiude sopra le dita?', velocita: 0.5, elementi: [a, { file: b, nome: 'Donna', clip: 'pugno', nota: 'mano destra' }] })
  assert.equal(t.nome, 'Pugno'); assert.equal(t.velocita, 0.5); assert.equal(t.elementi[1].clip, 'pugno'); assert.equal(t.cartellino?.domanda, 'Chiude sopra le dita?')
  assert.throws(() => SET.apri(ctx, { nome: 'X', elementi: [a, join(ctx.dati, 'manca.glb')] }), (e: ErroreComune) => e.codice === 'MV-0003')
  assert.equal(T.tavoli(ctx).length, 1)
  assert.throws(() => SET.apri(ctx, { elementi: [] }), (e: ErroreComune) => e.codice === 'MV-0006')
})
