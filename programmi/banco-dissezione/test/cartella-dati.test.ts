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

test('impostazione col BOM letta lo stesso; rotta: riprova e poi Documenti dicendo perché; il diario di avvio scrive da dove', async () => {
  const { cartellaDatiSpiegata, scriviAvvio } = await import('../src/programma/cartella-dati.ts')
  const { readFileSync } = await import('node:fs')
  const u = mkdtempSync(join(tmpdir(), 'banco-ut-')), doc = join(tmpdir(), 'doc'), altrove = join(tmpdir(), 'altrove')
  writeFileSync(join(u, 'impostazioni.json'), '\uFEFF' + JSON.stringify({ dati: altrove }))
  const d = cartellaDatiSpiegata(undefined, u, doc)
  assert.equal(d.dati, altrove); assert.equal(d.origine, join(u, 'impostazioni.json'))
  writeFileSync(join(u, 'impostazioni.json'), '{rotto')
  const t0 = Date.now(), r = cartellaDatiSpiegata(undefined, u, doc, 300)
  assert.ok(Date.now() - t0 >= 250, 'riprova prima di arrendersi')
  assert.equal(r.dati, join(doc, 'Banco di Dissezione')); assert.match(r.origine, /non usabile/)
  scriviAvvio(u, '9.9.9', d)
  assert.match(readFileSync(join(u, 'avvio.log'), 'utf8'), new RegExp(`v9\\.9\\.9 userData=.* cwd=.* dati=.*altrove da .*impostazioni\\.json`))
})
