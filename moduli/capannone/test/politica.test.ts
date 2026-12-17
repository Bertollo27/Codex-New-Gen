// LE PROVE DEL MOTORE POLITICO (capannone, filone E, tappa 1): fazioni, ranghi col capo unico, uscite e Annulla, la
// fazione come persona collettiva (sa ciò che sanno i membri, quota per rango), chi conosce una fazione, cosa vedono i
// giocatori, e il motore sul banco con le sonde verdi e lo stesso stato a parità di seme.

import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { Giornale } from '../motori/giornale/giornale.ts'
import { Politica, valoriBase } from '../motori/politica/politica.ts'
import { motorePolitica } from '../banco/motori/politica.ts'
import { motorePaese } from '../banco/motori/paese.ts'
import { SCALE } from '../banco/scenario.ts'
import { gira } from '../banco/giro.ts'
import type { FattoNuovo } from '../forme/fatti.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-politica-'))
after(() => rmSync(radice, { recursive: true, force: true }))
const nuovo = (regole?: Record<string, unknown>) => {
  const g = new Giornale(':memory:')
  const base = valoriBase()
  return { g, p: new Politica(g, regole ? { regole: () => ({ ...base, ...regole }) } : {}) }
}
const fatto = (genere: string, chi: string, a: string, x: Partial<FattoNuovo> = {}): FattoNuovo => ({ genere, chi: [chi], a: [a], quando: 0, origine: 'banco', da: 'prova', ...x })

test('fazioni: nascono col codice fisso, una volta sola, con nome e tipo', () => {
  const { p } = nuovo()
  const f = p.fonda({ codice: 'FZ-1', nome: 'Gilda dei Fabbri', tipo: 'gilda', sede: 'L-1' }, 0)
  assert.deepEqual([f.nome, f.tipo, f.segretezza, f.sede], ['Gilda dei Fabbri', 'gilda', 'pubblica', 'L-1'])
  assert.throws(() => p.fonda({ codice: 'FZ-1', nome: 'Altra', tipo: 'gilda' }, 0), /esiste già/)
  assert.throws(() => p.fonda({ codice: 'GILDA', nome: 'X', tipo: 'gilda' }, 0), /FZ-/)
  assert.throws(() => p.fonda({ codice: 'FZ-2', nome: ' ', tipo: 'gilda' }, 0), /nome e un tipo/)
  assert.deepEqual(p.fazioni().map((x) => x.codice), ['FZ-1'])
})

test('ranghi: il capo è uno solo, il vecchio diventa dignitario; cambio di rango senza buchi', () => {
  const { g, p } = nuovo()
  p.fonda({ codice: 'FZ-1', nome: 'Consiglio', tipo: 'governo' }, 0)
  p.entra('P-1', 'FZ-1', 'capo', 0)
  p.entra('P-2', 'FZ-1', 'membro', 0)
  p.entra('P-2', 'FZ-1', 'capo', 10)
  assert.equal(p.capo('FZ-1')?.persona, 'P-2')
  assert.equal(p.rango('P-1', 'FZ-1'), 'dignitario')
  assert.deepEqual(p.membri('FZ-1').map((m) => `${m.persona}:${m.rango}`), ['P-2:capo', 'P-1:dignitario'])
  assert.deepEqual(p.fazioniDi('P-2').map((m) => m.rango), ['capo'])
  // l'Annulla del cambio riporta P-2 al rango di prima
  g.annulla(p.capo('FZ-1')!.fatto, 'prova')
  assert.equal(p.rango('P-2', 'FZ-1'), 'membro')
  assert.throws(() => p.entra('P-3', 'FZ-9', 'membro', 0), /sconosciuta/)
  // rilette dal giornale le stesse cose
  const p2 = new Politica(g)
  assert.deepEqual(p2.membri('FZ-1').map((m) => `${m.persona}:${m.rango}`), p.membri('FZ-1').map((m) => `${m.persona}:${m.rango}`))
})

test('uscite: resta il fatto, il legame si chiude; annullata l\'uscita si torna dentro', () => {
  const { g, p } = nuovo()
  p.fonda({ codice: 'FZ-1', nome: 'Banda', tipo: 'banda', segretezza: 'segreta' }, 0)
  p.entra('P-1', 'FZ-1', 'dignitario', 0)
  const u = p.esce('P-1', 'FZ-1', 5, { cacciato: true })
  assert.equal(u.dati.motivo, 'cacciato')
  assert.equal(p.rango('P-1', 'FZ-1'), null)
  assert.throws(() => p.esce('P-1', 'FZ-1', 6), /non è nella fazione/)
  g.annulla(u.codice, 'prova')
  assert.equal(p.rango('P-1', 'FZ-1'), 'dignitario')
})

test('persona collettiva: la fazione sa ciò che sanno i membri e pesa i torti per rango', () => {
  const { g, p } = nuovo()
  p.fonda({ codice: 'FZ-1', nome: 'Casata Corvo', tipo: 'casata' }, 0)
  p.entra('P-capo', 'FZ-1', 'capo', 0)
  p.entra('P-dig', 'FZ-1', 'dignitario', 0)
  p.entra('P-mem', 'FZ-1', 'membro', 0)
  g.scrivi(fatto('tradimento', 'PG-1', 'P-capo'))
  g.scrivi(fatto('tradimento', 'PG-2', 'P-dig'))
  g.scrivi(fatto('tradimento', 'PG-3', 'P-mem'))
  g.scrivi(fatto('tradimento', 'PG-4', 'P-fuori'))
  const pieni = Math.abs(p.stimaVerso('FZ-1', 'PG-1', 0).punti)
  assert.ok(pieni > 0)
  assert.equal(Math.abs(p.stimaVerso('FZ-1', 'PG-2', 0).punti), Math.round(pieni / 2), 'dignitario metà')
  assert.equal(Math.abs(p.stimaVerso('FZ-1', 'PG-3', 0).punti), Math.round(pieni / 4), 'membro un quarto')
  assert.equal(p.stimaVerso('FZ-1', 'PG-4', 0).punti, 0, 'chi non è membro non conta')
  // un torto segreto al membro: la fazione non lo sa finché il membro non lo sa
  g.scrivi(fatto('imbroglio', 'PG-5', 'P-capo', { segreto: true }))
  assert.equal(p.stimaVerso('FZ-1', 'PG-5', 0).punti, 0)
  // un fatto fatto alla fazione intera
  g.scrivi(fatto('aiuto', 'PG-6', 'FZ-1'))
  assert.ok(p.stimaVerso('FZ-1', 'PG-6', 0).punti > 0)
  // fazione verso fazione: stessa scala
  p.fonda({ codice: 'FZ-2', nome: 'Gilda', tipo: 'gilda' }, 0)
  g.scrivi(fatto('tradimento', 'FZ-2', 'FZ-1'))
  assert.ok(p.stimaVerso('FZ-1', 'FZ-2', 0).punti < 0)
  // ritocco del master sulla fazione
  p.ritocca('FZ-1', 'PG-4', 30, 0, { motivo: 'favore del re' })
  assert.equal(p.stimaVerso('FZ-1', 'PG-4', 0).punti, 30)
})

test('spento: fazioni e ranghi restano, nessuna stima e nessun apprendimento', () => {
  const { g, p } = nuovo({ acceso: false })
  p.fonda({ codice: 'FZ-1', nome: 'Culto', tipo: 'culto' }, 0)
  p.entra('P-1', 'FZ-1', 'capo', 0)
  const f = g.scrivi(fatto('tradimento', 'PG-1', 'P-1'))
  assert.equal(g.conosce('FZ-1', f.codice), false)
  assert.equal(p.stimaVerso('FZ-1', 'PG-1', 0).spento, true)
  assert.equal(p.rango('P-1', 'FZ-1'), 'capo')
})

test('giocatori: vedono solo le fazioni che conoscono, con la parola del gradino e il proprio rango', () => {
  const { g, p } = nuovo()
  p.fonda({ codice: 'FZ-1', nome: 'Corona', tipo: 'governo' }, 0)
  p.fonda({ codice: 'FZ-2', nome: 'Mano Nera', tipo: 'banda', segretezza: 'segreta' }, 0)
  p.fonda({ codice: 'FZ-3', nome: 'Gilda', tipo: 'gilda', segretezza: 'discreta' }, 0)
  p.entra('PG-1', 'FZ-3', 'affiliato', 0)
  g.scrivi(fatto('aiuto', 'PG-1', 'FZ-1'))
  assert.deepEqual(p.perGiocatori('PG-1', 0).map((x) => `${x.codice}:${x.gradino}:${x.rango}`), ['FZ-1:Cordiale:null', 'FZ-3:Neutrale:affiliato'])
  assert.equal(p.conosce('PG-1', 'FZ-2'), false)
  p.faConoscere('PG-1', 'FZ-2', 5, 'conoscenza comune')
  assert.equal(p.conosce('PG-1', 'FZ-2'), true)
  assert.ok(!JSON.stringify(p.perGiocatori('PG-1', 5)).includes('punti'), 'mai i punti')
})

test('banco: sonde verdi e stesso stato a parità di seme', () => {
  let n = 0
  const giro = (seme: number) => gira({ dati: radice, campagna: `banco-${++n}`, ricetta: SCALE['50'], seme, scatti: 200, motori: [motorePaese(), motorePolitica()] })
  const a = giro(5), b = giro(5), c = giro(6)
  assert.deepEqual(a.problemi, [])
  assert.equal(a.impronta, b.impronta)
  assert.notEqual(a.impronta, c.impronta)
  assert.ok(Object.keys(a.distribuzioni.politica.gradini).length > 1, 'le stime delle fazioni non restano tutte uguali')
})
