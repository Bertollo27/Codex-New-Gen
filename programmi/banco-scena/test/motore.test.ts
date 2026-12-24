// Prove del punto di contatto col motore: ricetta, righe di risposta, cartelle.
import assert from 'node:assert/strict'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { cartellaGenerazione, dentro, leggiRiga, perMotore, ricetta, semeNuovo } from '../src/laboratorio/motore.ts'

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
  assert.deepEqual(leggiRiga('{"evento":"fine","glb":null}'), { evento: 'fine' })   // modalità banco
  assert.equal(leggiRiga('Blender 5.3.1'), null)
  assert.equal(leggiRiga('{"evento":"pezzo","glb":"relativo.glb"}'), null)   // percorso non assoluto
  assert.equal(leggiRiga('{"evento": rotto'), null)
})
test('cartelle: una per seme, dentro una per lusso; dentro la cartella dei dati', () => {
  const c = cartellaGenerazione('/d', { id: 'angolo', seme: 7, lusso: 0.05 })
  assert.equal(c, join('/d', 'scene', 'angolo', 'seme-7', 'lusso-0050'))
  assert.ok(dentro('/d', c)); assert.ok(!dentro('/d', '/d/../e/x.glb')); assert.ok(!dentro('/d', '/dati/x.glb'))
})

test('scelte del pannello: controllate, annidate per il motore, nella cartella con un\'impronta', () => {
  const r = ricetta({ id: 'angolo', seme: 5, lusso: 0.5, scelte: { 'sedute.composizione': 'panche', 'sedute.posti': 6, 'scelte.piano': 'rotondo', 'seme': 'x', '__proto__.a': 'b', 'sedute.x': 'NO!', 'sedute.y': 1.5 } })
  assert.deepEqual(r.scelte, { 'sedute.composizione': 'panche', 'sedute.posti': 6, 'scelte.piano': 'rotondo' })
  assert.deepEqual(perMotore(r), { id: 'angolo', seme: 5, lusso: 0.5, sedute: { composizione: 'panche', posti: 6 }, scelte: { piano: 'rotondo' } })
  const senza = cartellaGenerazione('/d', ricetta({ id: 'angolo', seme: 5, lusso: 0.5 }))
  assert.equal(senza, join('/d', 'scene', 'angolo', 'seme-5', 'lusso-0500'))
  const con = cartellaGenerazione('/d', r), usura = cartellaGenerazione('/d', ricetta({ id: 'angolo', seme: 5, lusso: 0.5, cursori: { usura: 2 } }))
  assert.match(con, /lusso-0500-[0-9a-f]{8}$/); assert.notEqual(con, usura); assert.notEqual(usura, senza)
  // lo stesso insieme in un altro ordine dà la stessa cartella
  assert.equal(cartellaGenerazione('/d', ricetta({ id: 'angolo', seme: 5, lusso: 0.5, scelte: { 'scelte.piano': 'rotondo', 'sedute.posti': 6, 'sedute.composizione': 'panche' } })), con)
})

test('riga di avviso del motore', () => {
  assert.deepEqual(leggiRiga('{"evento":"avviso","testo":"  Mobili compenetrati  "}'), { evento: 'avviso', testo: 'Mobili compenetrati' })
  assert.equal(leggiRiga('{"evento":"avviso","testo":""}'), null)
  assert.deepEqual(leggiRiga('{"evento":"passo","nome":"tavolo"}'), { evento: 'passo', nome: 'tavolo' })
})
