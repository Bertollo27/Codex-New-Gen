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

test('l\'importatore mette l\'arpa nell\'Arpa e il clavicembalo nel Clavicembalo, e boccia i campioni che la regola ora esclude', async () => {
  const { execFileSync } = await import('node:child_process')
  const { readFileSync } = await import('node:fs')
  const radice = mkdtempSync(join(tmpdir(), 'ng-importa-'))
  const lib = join(radice, 'suoni'), dati = join(radice, 'dati')
  const pacchetto = (nome: string, strumenti: Record<string, number[]>) => {
    mkdirSync(join(lib, nome), { recursive: true })
    writeFileSync(join(lib, nome, 'pacchetto.json'), JSON.stringify({ nome, autore: 'Ada', licenza: 'https://creativecommons.org/licenses/by/4.0/', fonte: 'https://x' }))
    for (const [s, note] of Object.entries(strumenti)) {
      writeFileSync(join(lib, nome, `${s}.sfz`), note.map((n) => `<region> sample=${s}-${n}.wav key=${n}`).join('\n'))
      for (const n of note) writeFileSync(join(lib, nome, `${s}-${n}.wav`), '')
    }
  }
  pacchetto('vcsl', { 'Harpsichord Sus': [48, 60, 72], 'Tubular Glockenspiel': [72, 84] })
  pacchetto('ethereal', { 'Harp Sus': [48, 60, 72, 84] })
  // un'Arpa composta col clavicembalo, come faceva la regola di prima
  const { eseguiSimulata } = await import('../client/src/simulazioni/catalogo.ts')
  await import('../client/src/simulazioni/indice.ts')
  mkdirSync(join(dati, 'banco'), { recursive: true })
  const f = (k: string) => join(dati, 'banco', `${k}.json`)
  const banco = { leggi: async (k: string) => { try { return JSON.parse(readFileSync(f(k), 'utf8')) } catch { return null } }, scrivi: async (k: string, v: unknown) => writeFileSync(f(k), JSON.stringify(v)) }
  let s = await eseguiSimulata(banco, 'suono.leggi', null) as { strumenti: { codice: string; nome: string; pezzi: { credito: { id: string }; revisione: { stato: string }; asset?: string; filiera?: string }[] }[] }
  const arpa = s.strumenti.find((x) => x.nome === 'Arpa')!
  s = await eseguiSimulata(banco, 'suono.strumento.crea', { nome: 'Glockenspiel', famiglia: 'percussioni', da: 72, a: 108 }) as typeof s
  const glock = s.strumenti.find((x) => x.nome === 'Glockenspiel')!
  await eseguiSimulata(banco, 'suono.strumento.aggiungi', { strumento: glock.codice, nota: 84, risultato: { id: 'vcsl/Tubular Glockenspiel-84.wav', titolo: 'Tubular · Do6', autore: 'Ada', licenza: 'CC BY 4.0', urlLicenza: '', fonte: 'https://x', anteprima: null, tag: [], credito: '', connessione: '', servizio: 'librerie' } })
  await eseguiSimulata(banco, 'suono.strumento.aggiungi', { strumento: arpa.codice, nota: 60, risultato: { id: 'vcsl/Harpsichord Sus-60.wav', titolo: 'Harpsichord · Do4', autore: 'Ada', licenza: 'CC BY 4.0', urlLicenza: '', fonte: 'https://x', anteprima: null, tag: [], credito: '', connessione: '', servizio: 'librerie' } })
  const uscita = execFileSync(process.execPath, ['--no-warnings', 'strumenti/librerie/importa.ts', lib, dati], { encoding: 'utf8' })
  assert.match(uscita, /Arpa: 4 note da «ethereal\/Harp Sus\.sfz», 1 bocciate perché ora escluse/)
  assert.match(uscita, /Clavicembalo: 3 note da «vcsl\/Harpsichord Sus\.sfz»/)
  assert.match(uscita, /Glockenspiel: nessun pacchetto \(1 note bocciate perché ora escluse\)/)
  s = await eseguiSimulata(banco, 'suono.leggi', null) as typeof s
  const pezzi = s.strumenti.find((x) => x.nome === 'Arpa')!.pezzi
  assert.equal(pezzi.find((p) => p.credito.id.includes('Harpsichord'))!.revisione.stato, 'bocciato')
  // le note entrate passano subito dalla filiera: codice ca- e l'esito dell'analisi
  assert.match(uscita, /Filiera: \d+ ok, \d+ da guardare, \d+ da scartare/)
  assert.ok(pezzi.every((p) => /^ca-/.test(p.asset ?? '') && p.filiera), 'ogni nota ha il suo asset e il suo esito')
})
