// Prove del punto di contatto col motore: ricetta, righe di risposta, cartelle, stanza riusata.
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { cartellaGenerazione, dentro, leggiRiga, portaStanza, ricetta, semeNuovo } from '../src/laboratorio/motore.ts'

test('ricetta: valida, arrotondata, cursori puliti', () => {
  assert.deepEqual(ricetta({ id: 'angolo', seme: 12, lusso: 0.33333, cursori: { usura: 2, 'rotto!': 1, eta: 'x' } }), { id: 'angolo', seme: 12, lusso: 0.333, cursori: { usura: 2 } })
  assert.deepEqual(ricetta({ id: 'angolo', seme: 1, lusso: 0 }), { id: 'angolo', seme: 1, lusso: 0 })
})
test('ricetta: errori col codice SC-0002', () => {
  for (const r of [{ id: '../x', seme: 1, lusso: 0 }, { id: 'angolo', seme: 0, lusso: 0 }, { id: 'angolo', seme: 1.5, lusso: 0 }, { id: 'angolo', seme: 1, lusso: 1.2 }, null]) {
    assert.throws(() => ricetta(r), (e: Error & { codice?: string }) => e.codice === 'SC-0002')
  }
})
test('seme nuovo: sempre diverso da quello di adesso', () => {
  let k = 0; const caso = () => [0, 0, 0.5][k++]!
  assert.equal(semeNuovo(1, caso), 500000)
})
test('righe del motore: solo gli eventi, il resto si scarta', () => {
  const g = join(tmpdir(), 'a.glb')
  assert.deepEqual(leggiRiga(JSON.stringify({ evento: 'pezzo', glb: g, nome: 'sedia', n: 3 })), { evento: 'pezzo', glb: g, nome: 'sedia', n: 3 })
  assert.deepEqual(leggiRiga('{"evento":"fine","json":"/x/scena.json"}\r'), { evento: 'fine', json: '/x/scena.json' })
  assert.equal(leggiRiga('Blender 5.3.1'), null)
  assert.equal(leggiRiga('{"evento":"pezzo","glb":"relativo.glb"}'), null)   // percorso non assoluto
  assert.equal(leggiRiga('{"evento": rotto'), null)
})
test('cartelle: una per seme, dentro una per lusso; dentro la cartella dei dati', () => {
  const c = cartellaGenerazione('/d', { id: 'angolo', seme: 7, lusso: 0.05 })
  assert.equal(c, join('/d', 'scene', 'angolo', 'seme-7', 'lusso-0050'))
  assert.ok(dentro('/d', c)); assert.ok(!dentro('/d', '/d/../e/x.glb')); assert.ok(!dentro('/d', '/dati/x.glb'))
})
test('stanza riusata: si porta da un lusso già fatto dello stesso seme, non da uno a metà', () => {
  const d = mkdtempSync(join(tmpdir(), 'st-'))
  const a = cartellaGenerazione(d, { id: 'angolo', seme: 7, lusso: 0.5 }), b = cartellaGenerazione(d, { id: 'angolo', seme: 7, lusso: 1 })
  mkdirSync(join(a, 'pezzi'), { recursive: true }); writeFileSync(join(a, 'pezzi', '01-stanza.glb'), 'x'); writeFileSync(join(a, 'pezzi', '02-tavolo.glb'), 'x')
  assert.equal(portaStanza(b), false, 'a metà (senza fatto.json) non si porta')
  writeFileSync(join(a, 'fatto.json'), '{}')
  assert.equal(portaStanza(b), true)
  assert.ok(existsSync(join(b, 'pezzi', '01-stanza.glb'))); assert.ok(!existsSync(join(b, 'pezzi', '02-tavolo.glb')))
  assert.equal(portaStanza(b), false, 'già portata')
})
