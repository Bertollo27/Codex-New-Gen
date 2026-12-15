// Le librerie scaricate (specs/008-editor-suono): lettura degli SFZ, indice, ricerca e file da servire.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'
import { leggiSfz, notaSfz, cercaNellIndice, fileDaServire, librerie, type VoceIndice } from '../server/centralino/librerie.ts'

test('le note SFZ si leggono in numero o per nome', () => {
  assert.equal(notaSfz('60'), 60); assert.equal(notaSfz('c4'), 60); assert.equal(notaSfz('C#4'), 61); assert.equal(notaSfz('db4'), 61); assert.equal(notaSfz('a0'), 21)
  assert.equal(notaSfz('boh'), null)
})

test('un SFZ con control, gruppi, define e include dà le regioni con il percorso vero', () => {
  const d = mkdtempSync(join(tmpdir(), 'sfz-'))
  mkdirSync(join(d, 'Samples'))
  writeFileSync(join(d, 'comune.sfz'), '<group> lovel=1 hivel=127 // commento\n')
  writeFileSync(join(d, 'violino.sfz'), [
    '#define $VEL 90', '<control> default_path=Samples\\', '#include "comune.sfz"',
    '<group> hivel=$VEL', '<region> sample=Vln C4 p.wav pitch_keycenter=c4 lokey=58 hikey=61',
    '<region> sample=Vln E4.wav key=64 seq_position=2', '/* <region> sample=via.wav */',
  ].join('\n'))
  const r = leggiSfz(join(d, 'violino.sfz'))
  assert.equal(r.length, 2)
  assert.equal(r[0].sample, join(d, 'Samples', 'Vln C4 p.wav'))
  assert.deepEqual([r[0].nota, r[0].da, r[0].a, r[0].velA], [60, 58, 61, 90])
  assert.deepEqual([r[1].nota, r[1].seq], [64, 2])
})

test('la ricerca nell\'indice premia chi ha più parole, e si serve solo audio dentro la cartella', async () => {
  const voci: VoceIndice[] = [
    { id: 'vsco/violin/C4.wav', titolo: 'Violin Sus · Do4', autore: 'Versilian', licenza: 'CC0', fonte: 'https://x', tag: ['violin', 'sus'], pacchetto: 'VSCO-2', strumento: 'Violin Sus', nota: 60 },
    { id: 'vsco/viola/C4.wav', titolo: 'Viola Sus · Do4', autore: 'Versilian', licenza: 'CC0', fonte: 'https://x', tag: ['viola', 'sus'], pacchetto: 'VSCO-2', strumento: 'Viola Sus', nota: 60 },
  ]
  const r = cercaNellIndice(voci, 'violin sus note')
  assert.equal(r[0].id, 'vsco/violin/C4.wav')
  assert.equal(r[0].anteprima, '/api/libreria?f=vsco%2Fviolin%2FC4.wav')
  const d = mkdtempSync(join(tmpdir(), 'lib-'))
  writeFileSync(join(d, 'a.wav'), ''); writeFileSync(join(d, 'b.txt'), '')
  assert.equal(fileDaServire(d, 'a.wav'), join(d, 'a.wav'))
  assert.equal(fileDaServire(d, 'b.txt'), null)
  assert.equal(fileDaServire(d, '../a.wav'), null)
  writeFileSync(join(d, 'indice-suoni.json'), JSON.stringify(voci))
  assert.match(await librerie.prova({ parole: '', spina: 'suoni', chiave: null, indirizzo: d, fetch, segnale: new AbortController().signal }), /2 note in 1 pacchetti/)
  assert.throws(() => librerie.leggiIndirizzo!('relativa/x'), /non trovata/)
})
