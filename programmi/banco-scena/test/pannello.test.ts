// Prove del pannello dei cursori letto dal motore.
import assert from 'node:assert/strict'
import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { cursore, etichetta, leggiPannello, PANNELLO_DI_PARTENZA } from '../src/laboratorio/pannello.ts'

test('pannello del motore: cursori validi, doppioni e rotti scartati, gruppi tenuti', () => {
  const d = mkdtempSync(join(tmpdir(), 'pan-'))
  writeFileSync(join(d, 'pannello.json'), JSON.stringify({ cursori: [
    { id: 'lusso', titolo: 'Lusso', min: 0, max: 1, passo: 0.1, predefinito: 0.5, etichette: [{ fino: 1, testo: 'lussuosa' }, { fino: 0.3, testo: 'povera' }] },
    { id: 'lusso', titolo: 'Doppio', min: 0, max: 1 },
    { id: 'usura', titolo: 'Usura', min: 0, max: 2, predefinito: 9, gruppo: 'altro' },
    { id: 'rotto', titolo: 'Rotto', min: 2, max: 1 },
  ] }))
  const p = leggiPannello(d)
  assert.equal(p.avviso, undefined)
  assert.deepEqual(p.cursori.map((c) => c.id), ['lusso', 'usura'])
  assert.equal(p.cursori[1]!.predefinito, 2); assert.equal(p.cursori[1]!.gruppo, 'altro'); assert.equal(p.cursori[1]!.passo, 0.1)
  assert.equal(etichetta(p.cursori[0]!, 0.2), 'povera'); assert.equal(etichetta(p.cursori[0]!, 0.9), 'lussuosa')
})
test('pannello mancante o rotto: resta il lusso, con avviso', () => {
  const d = mkdtempSync(join(tmpdir(), 'pan-'))
  assert.deepEqual(leggiPannello(d).cursori, PANNELLO_DI_PARTENZA.cursori)
  writeFileSync(join(d, 'pannello.json'), '{rotto'); assert.match(leggiPannello(d).avviso ?? '', /non si legge/)
  writeFileSync(join(d, 'pannello.json'), '{"cursori":[]}'); assert.match(leggiPannello(d).avviso ?? '', /non ha cursori/)
  assert.equal(cursore({ id: 'Lusso!', titolo: 'x', min: 0, max: 1 }), null)
})

test('scelte del pannello: menu validi, predefinito fra i valori, campi doppi scartati', () => {
  const d = mkdtempSync(join(tmpdir(), 'pannello-'))
  writeFileSync(join(d, 'pannello.json'), JSON.stringify({
    cursori: [{ id: 'lusso', titolo: 'Lusso', min: 0, max: 1 }],
    scelte: [
      { id: 'composizione', campo: 'sedute.composizione', titolo: 'Sedute', predefinito: 'automatica', valori: [{ id: 'automatica', testo: 'automatica' }, { id: 'panche', testo: 'panche' }] },
      { id: 'posti', campo: 'sedute.posti', titolo: 'Posti', predefinito: 'manca', valori: [{ id: 'auto', testo: 'auto' }, { id: 4 }, { id: 4 }] },
      { id: 'doppio', campo: 'sedute.posti', titolo: 'Doppio', valori: [{ id: 'a' }, { id: 'b' }] },
      { id: 'uno', campo: 'scelte.piano', titolo: 'Piano', valori: [{ id: 'tondo' }] },
    ],
  }))
  const p = leggiPannello(d)
  assert.deepEqual(p.scelte?.map((s) => [s.id, s.predefinito, s.valori.length]), [['composizione', 'automatica', 2], ['posti', 'auto', 2]])
  assert.equal(p.scelte?.[1]?.valori[1]?.testo, '4')
})
