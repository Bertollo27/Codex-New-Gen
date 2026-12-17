// TEMPI DI RISPOSTA E CODA DELLE ATTESE (Nico 16/12/2026): ogni clic risponde subito, il sigillo d'attesa compare
// dopo 0,6 s, si aggiorna al massimo 5 volte al secondo, oltre 8 in un riquadro diventa uno solo. Una sola coda.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { TEMPI, entra, parte, avanza, esce, leggi, lunghe, inAttesa, impostaSoglie, alLento, type AttesaLenta } from '../client/src/attesa.ts'

test('i tempi sono quelli decisi da Nico', () => {
  assert.deepEqual(TEMPI, { rispostaClicMs: 100, rispostaAzioneMs: 200, indicatoreDopoMs: 600, aggiornamentiAlSecondo: 5, massimoPerRiquadro: 8 })
})

test('la coda dà il posto, l\'avanzamento e libera chi ha finito', () => {
  const a = entra('a', 0), b = entra('b', 0), c = entra('c', 0)
  assert.equal(leggi(a)?.posto, 1); assert.equal(leggi(c)?.posto, 3)
  parte(a); avanza(a, .4)
  assert.equal(leggi(a)?.posto, null); assert.equal(leggi(a)?.avanzamento, .4); assert.equal(leggi(b)?.posto, 1)
  avanza(a, 7); assert.equal(leggi(a)?.avanzamento, 1)
  esce(a); esce(b); assert.equal(leggi(a), null); assert.equal(leggi(c)?.posto, 1)
  assert.deepEqual(lunghe(599).map((x) => x.id), []); assert.deepEqual(lunghe(600).map((x) => x.id), ['c'])
  esce(c)
})

test('ogni azione passa dalla coda ed esce anche se fallisce', async () => {
  let dentro: unknown
  await inAttesa(async () => { dentro = leggi('pezzo') }, 'pezzo')
  assert.equal((dentro as { posto: unknown }).posto, null); assert.equal(leggi('pezzo'), null)
  await assert.rejects(inAttesa(async () => { throw new Error('no') }, 'rotto')); assert.equal(leggi('rotto'), null)
  assert.match(readFileSync('client/src/server.ts', 'utf8'), /return inAttesa\(/, 'azione() passa dalla coda delle attese')
})

test('ogni bottone risponde al clic e il sigillo gira solo con lo stile', () => {
  const css = readFileSync('client/src/stile.css', 'utf8')
  assert.match(css, /button:not\(:disabled\):active\s*\{/)
  assert.match(css, /@keyframes ng-gira\s*\{\s*to\s*\{\s*transform: rotate/)
  assert.match(css, /prefers-reduced-motion: reduce\)\s*\{\s*\.ng-attesa::before\s*\{\s*animation: none/)
})

test('oltre la soglia del suo tipo l\'attesa è lenta e a fine attesa si segnala, una volta', () => {
  const visti: AttesaLenta[] = [], via = alLento((a) => visti.push(a))
  entra('m', 0, 'mappa.leggi', 'anteprima'); esce('m', 9000)
  assert.deepEqual(visti, [], 'senza soglie dal server nessuna attesa è lenta')
  impostaSoglie({ azione: 2000, anteprima: 5000, grosso: 20000 })
  entra('m', 0, 'mappa.leggi', 'anteprima')
  assert.equal(leggi('m', 4999)?.lenta, false); assert.equal(leggi('m', 5000)?.lenta, true)
  esce('m', 6000); esce('m', 7000)
  entra('v', 0, 'nota.lascia'); esce('v', 1500)
  assert.deepEqual(visti, [{ cosa: 'mappa.leggi', tipo: 'anteprima', durataMs: 6000 }])
  via(); impostaSoglie(null)
})
