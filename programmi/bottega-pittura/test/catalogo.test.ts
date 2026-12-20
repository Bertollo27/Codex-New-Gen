// Prove del catalogo (Nico 20/12: «un luogo dove dopo aver validato gli stili li posso aggiungere o togliere»).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { esegui } from '../src/catalogo/azioni.ts'
import { aggiungi, elenco, fileEsempio, inArrivo, rimetti, stile, togli, usaVersione } from '../src/catalogo/catalogo.ts'
import { cartella, codiceErrore, nuovo, stileFinto } from './aiuto.ts'

test('uno stile validato entra: copia in stili/STL-0002/v1, originale lasciato dov\'è, riga in uso', () => {
  const ctx = nuovo(), p = stileFinto()
  const r = aggiungi(ctx, p)
  assert.deepEqual(r.riga, { codice: 'STL-0002', nome: 'Fine line old style + pennarello', stato: 'in_uso', versione: 1, versioni: [1], quando: '2026-12-20T22:00:00' })
  assert.ok(existsSync(join(p, 'stile.json')))
  assert.equal(readFileSync(join(ctx.dati, 'stili', 'STL-0002', 'v1', 'ricetta', 'stile_texture.py'), 'utf8'), 'print("congelato")')
  assert.equal(elenco(ctx)[0].profili.join('|'), 'Valori di base|Spento|Valori di Nico 20/12')
  assert.match(readFileSync(join(ctx.dati, 'registro.jsonl'), 'utf8'), /stile\.aggiungi.*questa è la ricetta giusta/)
})

test('lo stesso pacchetto due volte non fa nulla; stessa versione con contenuto diverso è un errore', () => {
  const ctx = nuovo(), p = stileFinto()
  aggiungi(ctx, p)
  assert.equal(aggiungi(ctx, p).giaDentro, true)
  writeFileSync(join(p, 'ricetta', 'stile_texture.py'), 'print("cambiato di nascosto")')
  assert.equal(codiceErrore(() => aggiungi(ctx, p)), 'BP-0005')
})

test('togli e rimetti: niente si cancella, l\'archivio resta', () => {
  const ctx = nuovo()
  aggiungi(ctx, stileFinto())
  assert.equal(togli(ctx, 'STL-0002').stato, 'tolto')
  assert.ok(existsSync(join(ctx.dati, 'stili', 'STL-0002', 'v1', 'stile.json')))
  assert.equal(elenco(ctx)[0].riga.stato, 'tolto')
  assert.equal(rimetti(ctx, 'STL-0002').stato, 'in_uso')
  assert.equal(codiceErrore(() => togli(ctx, 'STL-0099')), 'BP-0007')
})

test('una versione nuova prende il posto della vecchia, che resta e si può riusare; una più vecchia non entra', () => {
  const ctx = nuovo()
  aggiungi(ctx, stileFinto())
  const r = aggiungi(ctx, stileFinto((s) => { s.versione = 2; s.nome = 'Fine line v2' }))
  assert.deepEqual([r.riga.versione, r.riga.versioni], [2, [1, 2]])
  assert.equal(stile(ctx, 'STL-0002').nome, 'Fine line v2')
  assert.equal(usaVersione(ctx, 'STL-0002', 1).versione, 1)
  assert.equal(stile(ctx, 'STL-0002').nome, 'Fine line old style + pennarello')
  assert.equal(codiceErrore(() => usaVersione(ctx, 'STL-0002', 7)), 'BP-0007')
  const ctx2 = nuovo()
  aggiungi(ctx2, stileFinto((s) => { s.versione = 3 }))
  assert.equal(codiceErrore(() => aggiungi(ctx2, stileFinto((s) => { s.versione = 2 }))), 'BP-0006')
})

test('senza la decisione di Nico lo stile non entra', () => {
  const ctx = nuovo()
  assert.equal(codiceErrore(() => aggiungi(ctx, stileFinto((s) => { delete s.decisione }))), 'BP-0003')
  assert.equal(codiceErrore(() => aggiungi(ctx, stileFinto((s) => { s.decisione = { chi: 'Nico', quando: '', frase: 'sì' } }))), 'BP-0003')
  assert.equal(existsSync(join(ctx.dati, 'catalogo.json')), false)
})

test('pacchetti rotti: file mancanti o fuori cartella, formato, codice, limiti, profili sbagliati', () => {
  const ctx = nuovo()
  assert.equal(codiceErrore(() => aggiungi(ctx, stileFinto((s) => { s.esempi = ['esempi/manca.jpg'] }))), 'BP-0004')
  assert.equal(codiceErrore(() => aggiungi(ctx, stileFinto((s) => { (s.ricetta as { file: string[] }).file = ['../../segreto.py'] }))), 'BP-0004')
  assert.equal(codiceErrore(() => aggiungi(ctx, stileFinto((s) => { s.formato = 'altro/1' }))), 'BP-0002')
  assert.equal(codiceErrore(() => aggiungi(ctx, stileFinto((s) => { s.codice = 'fineline' }))), 'BP-0002')
  assert.equal(codiceErrore(() => aggiungi(ctx, stileFinto((s) => { (s.blocchi as { voci: { base: number }[] }[])[0].voci[0].base = 5 }))), 'BP-0002')
  assert.equal(codiceErrore(() => aggiungi(ctx, stileFinto((s) => { s.profili = { Spento: {} } }))), 'BP-0002')
  assert.equal(codiceErrore(() => aggiungi(ctx, stileFinto((s) => { s.profili = { X: { colore: { colore: 3 } } } }))), 'BP-0009')
  assert.equal(codiceErrore(() => aggiungi(ctx, cartella('vuota-'))), 'BP-0002')
  assert.equal(codiceErrore(() => aggiungi(ctx, join(ctx.dati, 'non-esiste'))), 'BC-0001')
  const rotto = cartella('rotto-'); writeFileSync(join(rotto, 'stile.json'), '{non json')
  assert.equal(codiceErrore(() => aggiungi(ctx, rotto)), 'BP-0002')
})

test('in arrivo: nuovo, già in bottega, versione nuova, non valido; non sposta nulla', () => {
  const ctx = nuovo(), d = join(ctx.dati, 'in-arrivo')
  mkdirSync(d, { recursive: true })
  const a = stileFinto(undefined, join(d, 'a-fine-line')); mkdirSync(join(d, 'b-rotto'))
  assert.deepEqual(inArrivo(ctx).map((x) => x.stato), ['nuovo', 'non valido'])
  aggiungi(ctx, a)
  stileFinto((s) => { s.versione = 2 }, join(d, 'c-v2'))
  assert.deepEqual(inArrivo(ctx).map((x) => x.stato), ['già in bottega', 'non valido', 'versione nuova'])
  assert.match(inArrivo(ctx)[1].motivo ?? '', /stile\.json.*BP-0002/)
  assert.ok(existsSync(join(a, 'stile.json')))
  assert.deepEqual(inArrivo(nuovo()), [])
})

test('il file d\'esempio si trova per codice e numero', () => {
  const ctx = nuovo()
  aggiungi(ctx, stileFinto())
  assert.equal(readFileSync(fileEsempio(ctx, 'STL-0002', 0), 'utf8'), 'jpg')
  assert.equal(codiceErrore(() => fileEsempio(ctx, 'STL-0002', 4)), 'BC-0001')
})

test('le azioni controllano i dati prima del disco', () => {
  const ctx = nuovo()
  assert.equal(codiceErrore(() => esegui(ctx, 'bottega.boh')), 'BC-0009')
  assert.equal(codiceErrore(() => esegui(ctx, 'bottega.togli', { codice: '../x' })), 'BC-0001')
  assert.equal(codiceErrore(() => esegui(ctx, 'bottega.aggiungi', 'stringa')), 'BC-0001')
  assert.equal(codiceErrore(() => esegui(ctx, 'bottega.versione', { codice: 'STL-0002', versione: 1.5 })), 'BC-0001')
  esegui(ctx, 'bottega.aggiungi', { cartella: stileFinto() })
  assert.equal((esegui(ctx, 'bottega.elenco') as unknown[]).length, 1)
})

test('un catalogo rotto sul disco dà il suo errore', () => {
  const ctx = nuovo()
  mkdirSync(ctx.dati, { recursive: true }); writeFileSync(join(ctx.dati, 'catalogo.json'), '{rotto')
  assert.equal(codiceErrore(() => elenco(ctx)), 'BP-0012')
})
