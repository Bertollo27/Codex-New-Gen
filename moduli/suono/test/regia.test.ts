// La regia dei cambi di mood (F31): graduale a piccoli passi con ponte, netto con sigla fissa, isteresi.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Improvvisatore, STRUMENTO } from '../cantieri/compositore/improvvisatore/improvvisatore.ts'
import { Regia } from '../cantieri/direttore/regia/regia.ts'

const COLPI = ['tamburo-a-cornice', 'tamburello', 'darbuka', 'rullante', 'gran-cassa', 'piatti', 'gong', 'triangolo', 'legni', 'timpani']
const cap = Object.fromEntries([...new Set([...Object.values(STRUMENTO), 'trombone', 'contrabbasso', 'corno', 'fagotto', 'tromba'])].map((s) => [s, COLPI.includes(s)
  ? { basso: 36, alto: 60, tipo: 'colpi' as const, colpi: { colpo: { tasto: 36 }, 'crash-mazza': { tasto: 37 }, 'tam-tam': { tasto: 38 } } }
  : { basso: 24, alto: 108, tipo: 'tenuto' as const }]))
const nuova = (mood = 'sereno') => { const r = new Regia(new Improvvisatore(cap, 5)); r.chiedi(mood, { modo: 'netto' }); r.battuta(); for (let i = 0; i < 12; i++) r.battuta(); return r }

test('graduale: la tensione va a piccoli passi, il brano cambia solo dopo un ponte di 2 battute, il tempo scivola', () => {
  const r = nuova('sereno'); r.imp.tieni(30)
  r.chiedi('epico')
  let prima = r.imp.posizione().tensione, ponti = 0, entrato = -1, fattore = r.imp.fattoreTempo
  for (let i = 0; i < 40; i++) {
    const b = r.battuta(), t = r.imp.posizione().tensione
    assert.ok(Math.abs(t - prima) <= 6 + 1e-9 || b.sezione === 'ponte', `salto di tensione ${prima}→${t} alla battuta ${i}`)
    if (b.sezione === 'ponte') { ponti++; assert.ok(b.note.length > 0, 'il ponte suona'); assert.equal(entrato, -1) }
    if (b.brano === 'pericolo' && entrato < 0 && b.sezione !== 'ponte') entrato = i
    if (entrato >= 0 && b.sezione !== 'ponte') assert.ok(Math.abs(r.imp.fattoreTempo / fattore - 1) <= 0.031 || i === entrato, 'tempo oltre il 3%')
    fattore = r.imp.fattoreTempo; prima = t
  }
  assert.equal(ponti, 2); assert.ok(entrato > 0 && entrato <= 8 + 3, `entrato alla battuta ${entrato}`)
  assert.equal(r.imp.posizione().tensione, 90)
})

test('netto: alla battuta dopo una sigla fissa nella tonalità nuova, poi il brano nuovo da capo', () => {
  const r = nuova('sereno')
  r.chiedi('cupo', { modo: 'netto' })
  const s = r.battuta()
  assert.equal(s.sezione, 'sigla'); assert.ok(s.note.some((n) => n.strumento === 'contrabbasso' && n.midi % 12 === 0), 'il contrabbasso batte la tonica di do minore')
  const b = r.battuta(); assert.equal(b.brano, 'cripta'); assert.equal(b.indice, 0)
})

test('isteresi: lo stesso mood non cambia brano, una richiesta nuova prima del ponte sostituisce la vecchia', () => {
  const r = nuova('sereno')
  r.chiedi('sereno', { tensione: 50 })
  for (let i = 0; i < 6; i++) assert.notEqual(r.battuta().sezione, 'ponte')
  assert.equal(r.imp.posizione().tensione, 50)
  r.chiedi('cupo'); r.chiedi('festoso')
  const st = r.stato(); assert.equal(st.chiesto, 'Festoso')
  const tutte = Array.from({ length: 24 }, () => r.battuta())
  assert.ok(tutte[0].perche.some((p) => p.includes('lascio cadere')), 'il registro dice cosa ha lasciato cadere')
  assert.ok(!tutte.some((b) => b.brano === 'cripta' && b.sezione !== 'ponte'), 'il cupo lasciato cadere non suona')
  assert.ok(tutte.some((b) => b.brano === 'mercato'))
})
