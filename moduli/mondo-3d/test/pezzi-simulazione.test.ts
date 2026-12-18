// La logica SIMULATA della pagina «Pezzi» (fasce del voto, priorità di cosa rifare, tag a lista chiusa, varianti per
// famiglia, tocchi correttivi): è quella che il back dovrà rifare uguale quando il processo diventa vero.
import { test, beforeEach } from 'node:test'
import assert from 'node:assert/strict'
import { eseguiSimulata as az } from '../client/src/simulazioni/indice.ts'
import { fascia, ricomincia } from '../client/src/simulazioni/pezzi.ts'
import type { EditorPezzo, Esiti, ElencoPezzi, GrigliaPezzo, Ramo, Variante } from '../forme/pezzi.ts'

beforeEach(() => ricomincia())

test('le fasce del voto sono quelle decise da Nico', () => {
  assert.deepEqual([null, 1, 3, 4, 6, 7, 9, 10].map(fascia), ['davotare', 'togli', 'togli', 'rifare', 'rifare', 'ok', 'ok', 'esempio'])
})

test('il voto va da 1 a 10 e cambia la fascia', () => {
  const v = az('mondo3d.variante.vota', { variante: 'sg-0001-03', voto: 5 }) as Variante
  assert.equal(v.fascia, 'rifare')
  assert.throws(() => az('mondo3d.variante.vota', { variante: 'sg-0001-03', voto: 11 }), /da 1 a 10/)
  assert.throws(() => az('mondo3d.variante.vota', { variante: 'sg-0001-03', voto: 2.5 }), /da 1 a 10/)
})

test('il navigatore conta le varianti da votare e i filtri si sommano', () => {
  const a = az('mondo3d.pezzi.albero') as Ramo[]
  assert.equal(a[0].livello, 0)
  assert.ok(a[0].davotare > 0)
  const tutte = az('mondo3d.pezzi.elenco', { fascia: 'tutti' }) as ElencoPezzi
  const osteria = az('mondo3d.pezzi.elenco', { tag: ['osteria'] }) as ElencoPezzi
  const osteriaLegno = az('mondo3d.pezzi.elenco', { tag: ['osteria', 'pietra'] }) as ElencoPezzi
  assert.ok(tutte.totale > osteria.totale && osteria.totale > osteriaLegno.totale)
  const ok = az('mondo3d.pezzi.elenco', { fascia: 'ok-esempio' }) as ElencoPezzi
  assert.ok(ok.gruppi.flatMap((g) => g.varianti).every((v) => v.fascia === 'ok' || v.fascia === 'esempio'))
})

test('da rifare: prima il voto basso, la variante più usata e con più note negative', () => {
  const e = az('mondo3d.pezzi.esiti') as Esiti
  assert.ok(e.rifare.every((r) => r.variante.fascia === 'rifare'))
  for (let i = 1; i < e.rifare.length; i++) assert.ok(e.rifare[i - 1].punti >= e.rifare[i].punti)
  assert.ok(e.togliere.every((r) => r.variante.voto! <= 3))
  assert.ok(e.gusti.length > 0 && e.piace.length > 0 && e.nonPiace.length > 0)
})

test('togli e rimetti: la variante torna al suo posto', () => {
  az('mondo3d.variante.togli', { variante: 'sg-0006-03' })
  assert.ok(!(az('mondo3d.pezzi.elenco', {}) as ElencoPezzi).gruppi.flatMap((g) => g.varianti).some((v) => v.codice === 'sg-0006-03'))
  az('mondo3d.variante.rimetti', { variante: 'sg-0006-03' })
  const cassa = (az('mondo3d.pezzo.leggi', { pezzo: 'cassa' }) as { varianti: Variante[] }).varianti
  assert.equal(cassa[2].codice, 'sg-0006-03')
})

test('i tag vengono solo dalla lista chiusa; toccare un tag dell\u2019IA lo rende a mano', () => {
  assert.throws(() => az('mondo3d.variante.tag', { variante: 'sg-0001-01', aggiungi: 'astronave' }), /lista dei tag/)
  const v = az('mondo3d.variante.tag', { variante: 'sg-0001-01', aggiungi: 'casa' }) as Variante
  assert.equal(v.tag.find((t) => t.tag === 'casa')?.da, 'mano')
})

test('la nota col punto resta ancorata', () => {
  const v = az('mondo3d.variante.nota', { variante: 'sg-0002-01', segno: '+', testo: 'bello lo schienale', punto: { x: 40.4, y: 22.6 }, parte: 'schienale' }) as Variante
  const n = v.note.at(-1)!
  assert.deepEqual([n.segno, n.punto, n.parte], ['+', { x: 40, y: 23 }, 'schienale'])
  assert.throws(() => az('mondo3d.variante.nota', { variante: 'sg-0002-01', segno: '-', testo: '  ' }), /vuota/)
})

test('la pietra non fa assi: cambiando famiglia cambiano finitura, trama e forma, con avviso', () => {
  const e = az('mondo3d.editor.parte', { variante: 'sg-0001-01', parte: 'piano', famiglia: 'pietra' }) as EditorPezzo & { avviso?: string }
  assert.equal(e.variante.forma, 'lastra')
  assert.equal(e.parti[0].trama, 'grana')
  assert.match(e.avviso!, /pietra/)
  assert.throws(() => az('mondo3d.editor.parte', { variante: 'sg-0001-01', parte: 'piano', forma: 'assi' }), /non ammessa/)
  const g = az('mondo3d.pezzo.griglia', { pezzo: 'tavolo', righe: 'materiale', colonne: 'forma' }) as GrigliaPezzo
  assert.ok(g.celle.some((c) => c.esclusa))
  const a = az('mondo3d.editor.annulla', { variante: 'sg-0001-01' }) as EditorPezzo
  assert.equal(a.variante.famiglia, 'legno')
})

test('i tocchi correttivi: grado 0-1 su una parte, la venatura solo sul legno, salvati col pezzo', () => {
  const e = az('mondo3d.editor.tocco', { variante: 'sg-0005-01', strumento: 't-scheggia', grado: 0.3, zona: 'doghe' }) as EditorPezzo
  assert.ok(e.tocchi.some((t) => t.strumento === 't-scheggia' && t.grado === 0.3))
  assert.throws(() => az('mondo3d.editor.tocco', { variante: 'sg-0005-01', strumento: 't-scheggia', grado: 2, zona: 'doghe' }), /da 0 a 1/)
  assert.throws(() => az('mondo3d.editor.tocco', { variante: 'sg-0005-01', strumento: 't-venatura', grado: 0.5, zona: 'cerchi' }), /legno/)
  assert.throws(() => az('mondo3d.editor.tocco', { variante: 'sg-0005-01', strumento: 'pennello', grado: 0.5, zona: 'doghe' }), /tocco/)
  const t = az('mondo3d.editor.tocco.togli', { variante: 'sg-0005-01', strumento: 't-scheggia' }) as EditorPezzo
  assert.ok(!t.tocchi.some((x) => x.strumento === 't-scheggia'))
})

test('ogni strumento dice per iscritto cosa fa', () => {
  const l = az('mondo3d.pezzi.strumenti') as { cosa: string; opzioni?: string }[]
  assert.ok(l.every((s) => s.cosa.length > 30))
  assert.equal(l.filter((s) => s.opzioni === 'tocco').length, 5)
})
