// Prove dei profili a matrioska: profilo dello stile, profilo del blocco, ritocco voce per voce, profili salvati.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { esegui } from '../src/catalogo/azioni.ts'
import { aggiungi, stile } from '../src/catalogo/catalogo.ts'
import { nomiProfili, risolvi, salvaProfilo } from '../src/catalogo/profili.ts'
import { codiceErrore, nuovo, stileFinto } from './aiuto.ts'

const pronto = () => { const ctx = nuovo(); aggiungi(ctx, stileFinto()); return { ctx, s: stile(ctx, 'STL-0002') } }

test('senza scelta vale il profilo iniziale del pacchetto (i valori di Nico), il resto al valore di base', () => {
  const { ctx, s } = pronto()
  assert.deepEqual(risolvi(ctx, s).valori, { colore: { colore: 1, locale: 0.25 }, ombre: { ombre: 0.7, nero: 0.2 } })
})

test('il profilo dello stile cambia tutto sotto; «Spento» usa il valore spento o il minimo', () => {
  const { ctx, s } = pronto()
  assert.deepEqual(risolvi(ctx, s, { profilo: 'Valori di base' }).valori, { colore: { colore: 1, locale: 0.5 }, ombre: { ombre: 1, nero: 0.3 } })
  assert.deepEqual(risolvi(ctx, s, { profilo: 'Spento' }).valori, { colore: { colore: 0, locale: 0 }, ombre: { ombre: 0, nero: 1 } })
})

test('un blocco può avere il suo profilo; un ritocco vale solo per quella voce e si segna', () => {
  const { ctx, s } = pronto()
  const r = risolvi(ctx, s, { profilo: 'Valori di Nico 20/12', blocchi: { ombre: 'Spento' }, voci: { colore: { colore: 0.8, locale: 0.25 } } })
  assert.deepEqual(r.valori, { colore: { colore: 0.8, locale: 0.25 }, ombre: { ombre: 0, nero: 1 } })
  assert.deepEqual(r.profili, { colore: 'Valori di Nico 20/12', ombre: 'Spento' })
  assert.deepEqual(r.ritoccate, ['colore.colore'])
})

test('profili, blocchi, voci e valori sconosciuti o fuori limite: errori col loro codice', () => {
  const { ctx, s } = pronto()
  assert.equal(codiceErrore(() => risolvi(ctx, s, { profilo: 'Boh' })), 'BP-0008')
  assert.equal(codiceErrore(() => risolvi(ctx, s, { blocchi: { luce: 'Spento' } })), 'BP-0009')
  assert.equal(codiceErrore(() => risolvi(ctx, s, { voci: { colore: { croma: 1 } } })), 'BP-0009')
  assert.equal(codiceErrore(() => risolvi(ctx, s, { voci: { ombre: { nero: 1.2 } } })), 'BP-0009')
})

test('un profilo salvato con un nome è pieno, compare nel menu e si riusa anche per un solo blocco', () => {
  const { ctx, s } = pronto()
  salvaProfilo(ctx, s, 'Bryvora scura', { voci: { ombre: { nero: 0.5 } } })
  assert.deepEqual(nomiProfili(ctx, s), ['Valori di base', 'Spento', 'Valori di Nico 20/12', 'Bryvora scura'])
  assert.deepEqual(risolvi(ctx, s, { profilo: 'Bryvora scura' }).valori.ombre, { ombre: 0.7, nero: 0.5 })
  assert.deepEqual(risolvi(ctx, s, { profilo: 'Spento', blocchi: { ombre: 'Bryvora scura' } }).valori, { colore: { colore: 0, locale: 0 }, ombre: { ombre: 0.7, nero: 0.5 } })
  assert.equal(codiceErrore(() => salvaProfilo(ctx, s, 'Bryvora scura', {})), 'BP-0010')
  assert.equal(salvaProfilo(ctx, s, 'Bryvora scura', { profilo: 'Spento' }, true).valori.colore.colore, 0)
  assert.equal(codiceErrore(() => salvaProfilo(ctx, s, 'Spento', {})), 'BP-0010')
  assert.equal(codiceErrore(() => salvaProfilo(ctx, s, 'Valori di Nico 20/12', {})), 'BP-0010')
  assert.equal(codiceErrore(() => salvaProfilo(ctx, s, '   ', {})), 'BP-0010')
})

test('cancellare un profilo salvato lascia i valori nel registro', () => {
  const { ctx } = pronto()
  esegui(ctx, 'bottega.salvaProfilo', { codice: 'STL-0002', nome: 'Prova', scelta: { profilo: 'Spento' } })
  esegui(ctx, 'bottega.cancellaProfilo', { codice: 'STL-0002', nome: 'Prova' })
  assert.match(readFileSync(join(ctx.dati, 'registro.jsonl'), 'utf8'), /profilo\.cancella.*"nome":"Prova".*"valori"/)
  assert.equal(codiceErrore(() => esegui(ctx, 'bottega.cancellaProfilo', { codice: 'STL-0002', nome: 'Prova' })), 'BP-0008')
  assert.equal(codiceErrore(() => esegui(ctx, 'bottega.risolvi', { codice: 'STL-0002', scelta: { blocchi: { ombre: 3 } } })), 'BC-0001')
})
