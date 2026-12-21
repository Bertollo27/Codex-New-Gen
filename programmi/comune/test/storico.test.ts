// Prove dello storico generico dei file (storico.ts): versioni solo quando cambia qualcosa, annulla, limite, niente da annullare.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { annullaFile, quanteVersioni, scriviConStorico } from '../src/storico.ts'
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
