// Prove dello storico generico dei file (storico.ts): versioni solo quando cambia qualcosa, annulla, limite, niente da annullare.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { annullaFile, quanteDaRipetere, quanteVersioni, ripetiFile, scriviConStorico } from '../src/storico.ts'
import { ErroreComune } from '../src/errori.ts'

test('scriviConStorico tiene la versione di prima solo se cambia; annullaFile la rimette; BC-0013 quando non resta niente', () => {
  const d = mkdtempSync(join(tmpdir(), 'storico-')), f = join(d, 'catalogo.json'), s = join(d, 'storico', 'catalogo')
  assert.deepEqual(scriviConStorico(f, { a: 1 }, s), { cambiato: true }); assert.equal(quanteVersioni(s), 0)
  assert.deepEqual(scriviConStorico(f, { a: 1 }, s), { cambiato: false }); assert.equal(quanteVersioni(s), 0)
  scriviConStorico(f, { a: 2 }, s); scriviConStorico(f, { a: 3 }, s); assert.equal(quanteVersioni(s), 2)
  assert.deepEqual(annullaFile(f, s), { a: 2 }); assert.deepEqual(JSON.parse(readFileSync(f, 'utf8')), { a: 2 }); assert.equal(quanteVersioni(s), 1)
  assert.deepEqual(annullaFile(f, s), { a: 1 }); assert.equal(quanteVersioni(s), 0)
  assert.throws(() => annullaFile(f, s, 'Catalogo'), (e) => e instanceof ErroreComune && e.codice === 'BC-0013')
})

test('lo storico tiene solo le ultime `quante` versioni', () => {
  const d = mkdtempSync(join(tmpdir(), 'storico-')), f = join(d, 'p.json'), s = join(d, 's')
  for (let i = 0; i < 8; i++) scriviConStorico(f, { i }, s, 3)
  assert.equal(quanteVersioni(s), 3); assert.deepEqual(annullaFile(f, s), { i: 6 })
})

test('ripetiFile rimette ciò che l\'annulla ha tolto, avanti e indietro; un salvataggio nuovo svuota i ripeti (Nico 21/12)', () => {
  const d = mkdtempSync(join(tmpdir(), 'storico-')), f = join(d, 'c.json'), s = join(d, 's')
  const leggi = () => JSON.parse(readFileSync(f, 'utf8'))
  for (let i = 1; i <= 3; i++) scriviConStorico(f, { i }, s)
  assert.throws(() => ripetiFile(f, s, 'Catalogo'), (e) => e instanceof ErroreComune && e.codice === 'BC-0013' && /ripetere/.test(e.message))
  annullaFile(f, s); annullaFile(f, s); assert.deepEqual(leggi(), { i: 1 }); assert.equal(quanteDaRipetere(s), 2); assert.equal(quanteVersioni(s), 0)
  assert.deepEqual(ripetiFile(f, s), { i: 2 }); assert.deepEqual(leggi(), { i: 2 }); assert.equal(quanteDaRipetere(s), 1); assert.equal(quanteVersioni(s), 1)
  assert.deepEqual(ripetiFile(f, s), { i: 3 }); assert.equal(quanteDaRipetere(s), 0); assert.equal(quanteVersioni(s), 2)
  // ancora indietro e avanti: si torna sempre allo stesso punto
  annullaFile(f, s); assert.deepEqual(leggi(), { i: 2 }); ripetiFile(f, s); assert.deepEqual(leggi(), { i: 3 })
  // un salvataggio identico non svuota; uno nuovo sì
  annullaFile(f, s); scriviConStorico(f, { i: 2 }, s); assert.equal(quanteDaRipetere(s), 1)
  scriviConStorico(f, { i: 9 }, s); assert.equal(quanteDaRipetere(s), 0)
  assert.throws(() => ripetiFile(f, s), (e) => e instanceof ErroreComune && e.codice === 'BC-0013')
})
