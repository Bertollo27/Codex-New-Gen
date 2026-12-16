// ERRORI CON CODICE FISSO (conversione a VibeRight, 16/12/2026, passaporto): una sola classe Errore in tutto il
// programma (condiviso/errori.ts), ogni codice usato è nell'elenco, e gli errori ancora senza codice non aumentano.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { CODICI_ERRORE, Errore, codiceDi } from '../condiviso/errori.ts'

const file = execFileSync('git', ['ls-files', '*.ts', '*.tsx'], { encoding: 'utf8' }).split('\n').filter(f => f && !f.startsWith('test/'))
const testo = (f: string) => readFileSync(f, 'utf8')

// Le simulazioni si aggiornano in una PR a parte (mai core e simulazioni insieme): fino ad allora possono tenere la loro.
const DA_UNIRE = new Set(['client/src/simulazioni/catalogo.ts'])
// Errori ancora senza codice proprio fuori dalle simulazioni: il numero può solo scendere (si abbassa a mano in rifinitura).
const SOGLIA_SENZA_CODICE = 104

test('una sola classe Errore, in condiviso/errori.ts', () => {
  const dove = file.filter(f => /class Errore\b/.test(testo(f)))
  assert.deepEqual(dove.filter(f => f !== 'condiviso/errori.ts' && !DA_UNIRE.has(f)), [])
})

test('ogni codice usato è nell\'elenco', () => {
  for (const f of file) for (const m of testo(f).matchAll(/['"](NG-\d{4})['"]/g)) assert.ok(m[1] in CODICI_ERRORE, `${f}: ${m[1]} non è in CODICI_ERRORE`)
})

test('i codici sono nella forma NG-0000 e hanno una spiegazione', () => {
  for (const [c, s] of Object.entries(CODICI_ERRORE)) { assert.match(c, /^NG-\d{4}$/); assert.ok(s.length > 10) }
})

test('gli errori senza codice non aumentano', () => {
  let n = 0
  for (const f of file.filter(f => !f.startsWith('client/src/simulazioni/'))) for (const m of testo(f).matchAll(/new Errore\(([^;]*)/g)) if (!/'NG-\d{4}'\s*\)/.test(m[1])) n++
  assert.ok(n <= SOGLIA_SENZA_CODICE, `${n} errori senza codice: erano al massimo ${SOGLIA_SENZA_CODICE}. Dai un codice ai nuovi.`)
})

test('codiceDi: Errore, JSON rotto e il resto', () => {
  assert.equal(codiceDi(new Errore('x', 'NG-0001')), 'NG-0001')
  assert.equal(codiceDi(new Errore('x')), 'NG-0000')
  assert.equal(codiceDi(new SyntaxError('x')), 'NG-0002')
  assert.equal(codiceDi(new Error('x')), 'NG-0003')
})
