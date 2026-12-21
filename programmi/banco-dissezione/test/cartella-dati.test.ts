// Prove della cartella dei dati: variabile, impostazione, Documenti; un'impostazione rotta non ferma il Banco.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { cartellaDati } from '../src/programma/cartella-dati.ts'

test('variabile, poi impostazione, poi Documenti', () => {
  const u = mkdtempSync(join(tmpdir(), 'banco-ut-')), doc = join(tmpdir(), 'doc'), altrove = join(tmpdir(), 'altrove')
  assert.equal(cartellaDati(undefined, u, doc), join(doc, 'Banco di Dissezione'))
  writeFileSync(join(u, 'impostazioni.json'), JSON.stringify({ dati: altrove }))
  assert.equal(cartellaDati(undefined, u, doc), altrove)
  assert.equal(cartellaDati('/prove', u, doc), '/prove')
  writeFileSync(join(u, 'impostazioni.json'), '{rotto'); assert.equal(cartellaDati(undefined, u, doc), join(doc, 'Banco di Dissezione'))
  writeFileSync(join(u, 'impostazioni.json'), JSON.stringify({ dati: 'relativa' })); assert.equal(cartellaDati(undefined, u, doc), join(doc, 'Banco di Dissezione'))
})
