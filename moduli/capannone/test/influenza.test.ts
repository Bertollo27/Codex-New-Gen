// LE PROVE DELL'INFLUENZA (capannone, motore politico, tappa 4): valori 0-100, controllo con soglia e margine, area
// contesa o libera, eredità a matrioska e stacco, Annulla (anche a cascata), semina dal seme, cosa vedono i giocatori.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Giornale } from '../motori/giornale/giornale.ts'
import { Politica } from '../motori/politica/politica.ts'
import { Influenza } from '../motori/politica/influenza.ts'

const MADRE: Record<string, string> = { 'A-PORTO': 'A-CITTA', 'A-MOLO': 'A-PORTO', 'A-MERCATO': 'A-CITTA' }
function mondo() {
  const g = new Giornale(':memory:')
  const p = new Politica(g)
  p.fonda({ codice: 'FZ-GILDA', nome: 'Gilda dei Mercanti', tipo: 'gilda' }, 0)
  p.fonda({ codice: 'FZ-CULTO', nome: 'Culto del Fiume', tipo: 'culto', segretezza: 'segreta' }, 0)
  p.fonda({ codice: 'FZ-RE', nome: 'Corona', tipo: 'governo' }, 0)
  const inf = new Influenza(p, { padre: (a) => MADRE[a] ?? null })
  return { g, p, inf }
}

test('controllo: sopra la soglia e col margine; sotto è contesa; nessuno è libera', () => {
  const { inf } = mondo()
  assert.deepEqual(inf.controllo('A-CITTA'), { area: 'A-CITTA', stato: 'libera', fazione: null, valore: 0, margine: 0 })
  inf.imposta('FZ-RE', 'A-CITTA', 60, 0)
  inf.imposta('FZ-GILDA', 'A-CITTA', 40, 0)
  assert.equal(inf.controllo('A-CITTA').stato, 'controllata')
  assert.equal(inf.controlla('FZ-RE', 'A-CITTA'), true)
  inf.sposta('FZ-GILDA', 'A-CITTA', +10, 5) // 60 contro 50: margine 10 < 15
  assert.equal(inf.controllo('A-CITTA').stato, 'contesa')
  assert.equal(inf.controlla('FZ-RE', 'A-CITTA'), false)
  inf.imposta('FZ-RE', 'A-CITTA', 45, 6) // nessuno sopra 50
  assert.equal(inf.controllo('A-CITTA').stato, 'contesa')
  // i valori restano fra 0 e 100
  inf.sposta('FZ-GILDA', 'A-CITTA', +200, 7)
  assert.equal(inf.valore('FZ-GILDA', 'A-CITTA'), 100)
  assert.equal(inf.imposta('FZ-CULTO', 'A-CITTA', -20, 8).dati.valore, 0)
})

test('matrioska: il quartiere eredita dalla città finché non viene scritto; lo spostamento parte dal valore ereditato', () => {
  const { inf } = mondo()
  inf.imposta('FZ-RE', 'A-CITTA', 70, 0)
  inf.imposta('FZ-GILDA', 'A-CITTA', 20, 0)
  assert.equal(inf.valore('FZ-RE', 'A-MOLO'), 70) // molo → porto → città
  assert.equal(inf.controllo('A-MOLO').fazione, 'FZ-RE')
  // la Gilda conquista il porto: lo stacca per sé, il molo lo segue
  inf.sposta('FZ-GILDA', 'A-PORTO', +45, 10)
  assert.equal(inf.valore('FZ-GILDA', 'A-PORTO'), 65)
  assert.equal(inf.valore('FZ-GILDA', 'A-MOLO'), 65)
  assert.equal(inf.valore('FZ-GILDA', 'A-MERCATO'), 20)
  assert.deepEqual(inf.influenze('A-PORTO').map((x) => [x.fazione, x.valore, x.propria]), [['FZ-RE', 70, false], ['FZ-GILDA', 65, true]])
  // staccato: se la città cambia, il porto della Gilda no; quello della Corona sì (non è stato scritto)
  inf.imposta('FZ-GILDA', 'A-CITTA', 5, 20)
  inf.imposta('FZ-RE', 'A-CITTA', 30, 20)
  assert.equal(inf.valore('FZ-GILDA', 'A-PORTO'), 65)
  assert.equal(inf.valore('FZ-RE', 'A-PORTO'), 30)
  assert.equal(inf.controllo('A-PORTO').fazione, 'FZ-GILDA')
})

test("Annulla: torna il valore di prima; annullata la causa, si annulla l'influenza che aveva spostato", () => {
  const { g, inf } = mondo()
  inf.imposta('FZ-RE', 'A-CITTA', 60, 0)
  const s = inf.sposta('FZ-RE', 'A-CITTA', -20, 5)
  assert.equal(inf.valore('FZ-RE', 'A-CITTA'), 40)
  g.annulla(s.codice, 'prova')
  assert.equal(inf.valore('FZ-RE', 'A-CITTA'), 60)
  // una «mossa» (qui un fatto qualunque) che sposta influenza col suo per
  const mossa = g.scrivi({ genere: 'mossa-fazione', chi: ['FZ-GILDA'], quando: 10, origine: 'banco', da: 'prova' })
  inf.sposta('FZ-GILDA', 'A-PORTO', +30, 10, { per: mossa.codice })
  inf.sposta('FZ-RE', 'A-PORTO', -10, 10, { per: mossa.codice })
  assert.equal(inf.valore('FZ-GILDA', 'A-PORTO'), 30)
  assert.equal(inf.valore('FZ-RE', 'A-PORTO'), 50)
  g.annulla(mossa.codice, 'prova')
  assert.equal(inf.valore('FZ-GILDA', 'A-PORTO'), 0)
  assert.equal(inf.valore('FZ-RE', 'A-PORTO'), 60) // di nuovo ereditato dalla città
})

test('semina: chi governa la parte grossa, gli altri un po', () => {
  const a = mondo(), b = mondo()
  const voci = [{ fazione: 'FZ-RE', governa: true }, { fazione: 'FZ-GILDA' }, { fazione: 'FZ-CULTO' }]
  const ia = a.inf.semina('A-CITTA', voci, 0, 42)
  assert.equal(ia[0].fazione, 'FZ-RE')
  assert.ok(ia[0].valore >= 55 && ia[0].valore <= 75)
  for (const x of ia.slice(1)) assert.ok(x.valore >= 3 && x.valore <= 30)
  assert.deepEqual(b.inf.semina('A-CITTA', voci, 0, 42), ia)
  // rifarla non cambia chi ha già un valore
  a.inf.imposta('FZ-GILDA', 'A-CITTA', 90, 1)
  assert.equal(a.inf.semina('A-CITTA', voci, 2, 42).find((x) => x.fazione === 'FZ-GILDA')!.valore, 90)
})

test('giocatori: vedono chi controlla solo se conoscono la fazione, mai i numeri', () => {
  const { p, inf } = mondo()
  inf.imposta('FZ-CULTO', 'A-MOLO', 80, 0)
  assert.deepEqual(inf.perGiocatori('P-pg', 'A-MOLO'), { area: 'A-MOLO', stato: 'controllata', fazione: null })
  p.faConoscere('P-pg', 'FZ-CULTO', 5, 'indagine')
  assert.deepEqual(inf.perGiocatori('P-pg', 'A-MOLO'), { area: 'A-MOLO', stato: 'controllata', fazione: 'Culto del Fiume' })
  assert.equal(Object.values(inf.perGiocatori('P-pg', 'A-MOLO')).some((x) => typeof x === 'number'), false)
})
