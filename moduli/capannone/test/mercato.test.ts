// LE PROVE DEL MOTORE DEL MERCATO (capannone, filone D): calcoli di Spento e Semplice, scorte con domanda e offerta,
// scambi scritti e letti dal giornale, Annulla, ritocchi per luogo, e il mercato sul banco con le sonde verdi.

import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { chiama } from '../../../server/porta.ts'
import { Giornale } from '../motori/giornale/giornale.ts'
import { Mercato } from '../motori/mercato/mercato.ts'
import { contoScambio, fattorePrezzo, scortaAdesso, scortaNormale, segnoDi, valuta, vantaggioMercante } from '../motori/mercato/calcoli.ts'
import { motoreMercato } from '../banco/motori/mercato.ts'
import { SCALE } from '../banco/scenario.ts'
import { gira } from '../banco/giro.ts'
import type { Merce } from '../forme/mercato.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-mercato-'))
after(() => rmSync(radice, { recursive: true, force: true }))
const ctx = { dati: radice }
const SEMPLICE = { modo: 'semplice', 'prezzi.ricarico': 1, 'semplice.soglie': [0, 1000, 5000, 25000], 'semplice.piccolo': 500, 'semplice.ricaricoPiccoli': 1.2, 'semplice.abbonda': 0.8, 'semplice.scarseggia': 1.5, 'semplice.scarsitaSoglia': 4 }
const merce = (x: Partial<Merce> = {}): Merce => ({ codice: 'M-1', nome: 'Spada lunga', prezzo: 15, grado: 1, categoria: 'arma', ...x })

test('Spento: prezzo del manuale per il ricarico, tutto ovunque', () => {
  assert.deepEqual(valuta({ modo: 'spento', 'prezzi.ricarico': 1.5 }, merce({ grado: 3 }), { abitanti: 0 }), { disponibile: 'si', prezzo: 22.5, perche: [], segno: null })
  assert.equal(valuta({ modo: 'spento' }, merce({ prezzo: null }), {}).prezzo, null)
})

test('Semplice: soglie di abitanti per rarità, su richiesta oltre l\'ultima, luoghi piccoli più cari', () => {
  assert.equal(valuta(SEMPLICE, merce({ grado: 1 }), { abitanti: 800 }).disponibile, 'no')
  const ok = valuta(SEMPLICE, merce({ grado: 1 }), { abitanti: 1000 })
  assert.equal(ok.disponibile, 'si')
  assert.equal(ok.prezzo, 15)
  assert.equal(valuta(SEMPLICE, merce({ grado: 4 }), { abitanti: 1e6 }).disponibile, 'su richiesta')
  const piccolo = valuta(SEMPLICE, merce({ grado: 0 }), { abitanti: 100 })
  assert.equal(piccolo.prezzo, 18)
  assert.match(piccolo.perche.join(), /Luogo piccolo/)
})

test('Semplice: i segni di lore toccano nome o categoria; abbonda c\'è sempre e costa meno, scarseggia costa di più e vuole più gente', () => {
  assert.deepEqual(segnoDi(merce(), { abbonda: ['Armi'] }), { segno: null, parola: null }, 'parola diversa: niente')
  assert.deepEqual(segnoDi(merce(), { abbonda: ['arma'], scarseggia: ['spada'] }), { segno: 'abbonda', parola: 'arma' })
  const ab = valuta(SEMPLICE, merce({ grado: 3 }), { abitanti: 600, abbonda: ['spada'] })
  assert.equal(ab.disponibile, 'si')
  assert.equal(ab.prezzo, 12)
  const sc = valuta(SEMPLICE, merce({ grado: 1 }), { abitanti: 3000, scarseggia: ['arma'] })
  assert.equal(sc.disponibile, 'no', 'serve 4 volte la soglia: 4000')
  assert.equal(valuta(SEMPLICE, merce({ grado: 1 }), { abitanti: 4000, scarseggia: ['arma'] }).prezzo, 22.5)
  assert.equal(valuta(SEMPLICE, merce({ grado: 1 }), { abitanti: 4000, scarseggia: ['arma'] }, true).prezzo, 15, 'con le scorte il prezzo lo fanno le scorte')
})

test('scorte: classe dal luogo, curva a gradini e lineare, ritorno al normale, conto pezzo per pezzo', () => {
  assert.equal(scortaNormale({}, 30000, 15, null), 5, 'classe II, fascia fino a 100')
  assert.equal(scortaNormale({}, 30000, 15, 'abbonda'), 15)
  assert.equal(fattorePrezzo({}, 0), 2)
  assert.equal(fattorePrezzo({}, 1), 1)
  assert.equal(fattorePrezzo({}, 10), 0.5)
  assert.ok(fattorePrezzo({}, 0.5) > fattorePrezzo({}, 0.9), 'meno scorte, prezzo più alto')
  assert.equal(fattorePrezzo({ 'curva.modo': 'lineare' }, 1), 1.25)
  assert.equal(scortaAdesso({}, 10, 0, 0, 1440), 1, 'un giorno: 10% della differenza')
  assert.equal(scortaAdesso({}, 10, 0, 1440, 0), 0, 'il tempo all\'indietro non cambia niente')
  const c = contoScambio({}, 10, 5, 5, 2, 0.5)
  assert.equal(c.scorta, 3)
  assert.equal(c.totale, Math.round((10 + 10 * fattorePrezzo({}, 0.8)) * 100) / 100)
  assert.equal(contoScambio({}, 10, null, 0, -2, 0.5).totale, 10, 'senza scorte chi vende prende la quota')
})

function mondo(campagna: string) {
  const regione = chiama<{ codice: string }>(ctx, 'entita.crea', { campagna, tipo: 'luogo', nome: 'Regione' }).codice
  const citta = chiama<{ codice: string }>(ctx, 'entita.crea', { campagna, tipo: 'luogo', nome: 'Città', dentro: regione }).codice
  const borgo = chiama<{ codice: string }>(ctx, 'entita.crea', { campagna, tipo: 'luogo', nome: 'Borgo', dentro: regione }).codice
  const g = new Giornale(':memory:')
  const m = new Mercato(ctx, campagna, g, ':memory:')
  m.listino([merce(), merce({ codice: 'M-2', nome: 'Lingotto di ferro', prezzo: 1, grado: 0, categoria: 'metallo' }), merce({ codice: 'M-3', nome: 'Gemma', prezzo: 5000, grado: 4 })])
  m.piazza(regione, { abitanti: 30000, scarseggia: ['ferro'] })
  m.piazza(borgo, { abitanti: 300, abbonda: ['ferro'] })
  return { regione, citta, borgo, g, m, profilo: (motore: string, profilo: string) => chiama(ctx, 'motore.profilo', { campagna, motore, blocco: '', profilo }) }
}

test('il mercato di un luogo: piazza ereditata dai luoghi sopra, il segno più vicino vince, ritocco permanente solo lì', () => {
  const w = mondo('piazze')
  assert.equal(w.m.mercatoDi(w.citta, 0).modo, 'spento')
  w.profilo('mercato', 'mercato-semplice')
  assert.deepEqual(w.m.piazzaDi(w.citta), { abitanti: 30000, abbonda: [], scarseggia: ['ferro'] })
  assert.deepEqual(w.m.piazzaDi(w.borgo), { abitanti: 300, abbonda: ['ferro'], scarseggia: [] })
  const citta = w.m.mercatoDi(w.citta, 0)
  assert.deepEqual(citta.merci.map((o) => o.disponibile), ['si', 'si', 'su richiesta'])
  assert.equal(citta.merci[1].prezzo, 1.5, 'il ferro scarseggia nella regione')
  assert.equal(w.m.offerta(w.borgo, 'M-2', 0).prezzo, 0.96, 'nel borgo abbonda (×0,8) ma è piccolo (×1,2)')
  chiama(ctx, 'motore.scheda', { campagna: 'piazze', motore: 'mercato', voce: w.citta, percorso: 'prezzi.ricarico', valore: 2, motivo: 'città cara' })
  assert.equal(w.m.offerta(w.citta, 'M-1', 0).prezzo, 30)
  assert.equal(w.m.offerta(w.borgo, 'M-1', 0).disponibile, 'no')
  assert.equal(w.m.mercatoDi(w.citta, 0, 'spada').merci.length, 1)
  w.m.chiudi(); w.g.chiudi()
})

test('scambi senza scorte: il fatto va sul giornale e il mercato lo annota; ciò che non c\'è non si compra, la Mano del master sì', () => {
  const w = mondo('senza-scorte')
  w.profilo('mercato', 'mercato-semplice')
  const e = w.m.scambia({ luogo: w.citta, merce: 'M-1', quantita: 2, chi: ['pg-1'], quando: 60, origine: 'gioco' })
  assert.deepEqual([e.totale, e.prezzoMedio, e.scortaPrima, e.scortaDopo], [30, 15, null, null])
  const f = w.g.fatto(e.fatto)!
  assert.deepEqual([f.genere, f.dove, f.dati.merce, f.dati.quantita, f.dati.totale, f.da], ['scambio', w.citta, 'M-1', 2, 30, 'mercato'])
  assert.equal(w.m.scambia({ luogo: w.citta, merce: 'M-1', quantita: -2, chi: ['pg-1'], quando: 60, origine: 'gioco' }).totale, 15, 'chi vende prende metà')
  assert.throws(() => w.m.scambia({ luogo: w.borgo, merce: 'M-1', quantita: 1, chi: ['pg-1'], quando: 60, origine: 'gioco' }), /non si trova/)
  assert.throws(() => w.m.scambia({ luogo: w.citta, merce: 'M-3', quantita: 1, chi: ['pg-1'], quando: 60, origine: 'gioco' }), /su richiesta/)
  assert.equal(w.m.scambia({ luogo: w.citta, merce: 'M-3', quantita: 1, chi: ['pg-1'], quando: 60, origine: 'master', forza: true }).totale, 5000)
  assert.throws(() => w.m.scambia({ luogo: w.citta, merce: 'M-1', quantita: 0, chi: ['pg-1'], quando: 60, origine: 'gioco' }), /quanti pezzi/)
  assert.deepEqual(w.m.conti(), { scambi: 3, applicati: 0, annotati: 3, tolti: 0 })
  w.m.chiudi(); w.g.chiudi()
})

test('scorte accese: comprare toglie pezzi e alza il prezzo, l\'Annulla li rimette, col tempo tornano, anche dai fatti di altri', () => {
  const w = mondo('scorte')
  w.profilo('scorte', 'scorte-normali')
  assert.equal(w.m.offerta(w.citta, 'M-1', 0).scorta, undefined, 'col Mercato Spento le scorte non valgono')
  assert.match(w.m.offerta(w.citta, 'M-1', 0).perche.join(), /solo col Mercato Semplice/)
  w.profilo('mercato', 'mercato-semplice')
  const prima = w.m.offerta(w.citta, 'M-1', 0)
  assert.equal(prima.scorta!.normale, 5)
  assert.equal(prima.prezzo, 15)
  const e = w.m.scambia({ luogo: w.citta, merce: 'M-1', quantita: 3, chi: ['pg-1'], quando: 0, origine: 'gioco' })
  assert.equal(e.scortaDopo, 2)
  const dopo = w.m.offerta(w.citta, 'M-1', 0)
  assert.ok(dopo.prezzo! > 15, 'prezzo salito')
  assert.throws(() => w.m.scambia({ luogo: w.citta, merce: 'M-1', quantita: 3, chi: ['pg-1'], quando: 0, origine: 'gioco' }), /solo 2/)
  w.g.annulla(e.fatto, 'sbagliato')
  assert.equal(w.m.offerta(w.citta, 'M-1', 0).scorta!.scorta, 5)
  // un fatto scritto da un altro (es. la Mano del master al Tavolo) passa lo stesso dal mercato
  w.g.scrivi({ genere: 'scambio', chi: ['png-9'], dove: w.citta, quando: 0, origine: 'master', da: 'tavolo', dati: { merce: 'M-1', quantita: 5 } })
  assert.equal(w.m.offerta(w.citta, 'M-1', 0).disponibile, 'no')
  assert.equal(w.m.offerta(w.citta, 'M-1', 1440).scorta!.scorta.toFixed(2), '0.50', 'un giorno dopo: 10% del normale')
  assert.equal(w.m.offerta(w.citta, 'M-1', 0).scorta!.scorta, 0, 'leggere non ha scritto niente')
  assert.deepEqual(w.m.conti(), { scambi: 2, applicati: 1, annotati: 0, tolti: 1 })
  w.m.azzera(w.citta)
  assert.equal(w.m.offerta(w.citta, 'M-1', 0).scorta!.scorta, 5)
  assert.equal(w.g.errori().length, 0)
  w.m.chiudi(); w.g.chiudi()
})

test('il mercante guadagna fra luoghi, non nello stesso mercato; il grado dà sconti e quota più alta (Nico 17/12)', () => {
  assert.deepEqual(vantaggioMercante({}, 0), { sconto: 0, quota: 0.5 })
  assert.deepEqual(vantaggioMercante({}, -1), { sconto: 0, quota: 0.5 }, 'senza il mestiere')
  assert.deepEqual(vantaggioMercante({}, 2), { sconto: 0.1, quota: 0.7 })
  assert.deepEqual(vantaggioMercante({}, 4), { sconto: 0.2, quota: 0.9 }, 'Gran Maestro: i tetti')
  const w = mondo('mercante')
  w.profilo('mercato', 'mercato-semplice')
  const g = (x: number) => ({ genere: 'mestiere-grado', chi: ['png-7'], quando: x, origine: 'motore' as const, da: 'mestieri', dati: { mestiere: 'mercante', grado: x } })
  // stesso mercato: comprare e rivendere subito non rende, nemmeno a un buon grado
  w.g.scrivi(g(2))
  const c = w.m.scambia({ luogo: w.borgo, merce: 'M-2', quantita: 20, chi: ['png-7'], quando: 0, origine: 'gioco' })
  const v = w.m.scambia({ luogo: w.borgo, merce: 'M-2', quantita: -10, chi: ['png-7'], quando: 0, origine: 'gioco' })
  assert.deepEqual([c.grado, c.sconto, v.quota], [2, 0.1, 0.7])
  assert.ok(v.totale < c.totale / 2, 'nello stesso mercato si perde')
  const fv = w.g.fatto(v.fatto)!
  assert.ok(Number(fv.dati.guadagno) < 0 && fv.dati.pezziPropri === 10, 'il fatto dice quanto ha perso')
  const fc = w.g.fatto(c.fatto)!
  assert.deepEqual([fc.dati.rarita, fc.dati.listino], [0, Math.round((c.totale / 0.9) * 100) / 100], 'a prezzo pieno, senza lo sconto del 10%')
  assert.equal(fv.dati.listino, Math.round((v.totale / 0.7) * 0.5 * 100) / 100, 'vendendo: con la quota di base')
  // fra luoghi: il ferro abbonda nel borgo e scarseggia nella città
  const venduto = w.m.scambia({ luogo: w.citta, merce: 'M-2', quantita: -10, chi: ['png-7'], quando: 0, origine: 'gioco' })
  assert.ok(venduto.totale > c.totale / 2, `guadagno: comprato ${c.totale / 2}, venduto ${venduto.totale}`)
  const fg = w.g.fatto(venduto.fatto)!
  assert.equal(fg.dati.costo, Math.round((c.totale / 2) * 100) / 100)
  assert.ok(Number(fg.dati.guadagno) > 0, 'il fatto dice quanto ha guadagnato')
  assert.deepEqual(w.m.magazzino('png-7'), [], 'venduto tutto')
  w.g.annulla(venduto.fatto, 'prova')
  assert.equal(w.m.magazzino('png-7')[0].pezzi, 10, 'l\'Annulla rimette i pezzi nel magazzino')
  const principiante = w.m.scambia({ luogo: w.citta, merce: 'M-2', quantita: -10, chi: ['png-8'], quando: 0, origine: 'gioco' })
  assert.ok(principiante.totale < venduto.totale, 'chi non è mercante prende meno')
  // l'Annulla del fatto di grado riporta al grado di prima
  const su = w.g.scrivi(g(4))
  assert.equal(w.m.gradoDi('png-7', 'mercante'), 4)
  w.g.annulla(su.codice, 'sbagliato')
  assert.equal(w.m.gradoDi('png-7', 'mercante'), 2)
  chiama(ctx, 'motore.profilo', { campagna: 'mercante', motore: 'mercato', blocco: 'mercante', profilo: 'mercante-nessuno' })
  assert.equal(w.m.scambia({ luogo: w.citta, merce: 'M-2', quantita: -1, chi: ['png-7'], quando: 0, origine: 'gioco' }).quota, 0.5)
  assert.equal(w.g.errori().length, 0)
  w.m.chiudi(); w.g.chiudi()
})

test('il grado si può leggere da fuori: il motore dei mestieri sostituisce la lettura', () => {
  const campagna = 'grado-da-fuori'
  const luogo = chiama<{ codice: string }>(ctx, 'entita.crea', { campagna, tipo: 'luogo', nome: 'Porto' }).codice
  const g = new Giornale(':memory:')
  const m = new Mercato(ctx, campagna, g, ':memory:', (p) => (p === 'png-1' ? 2 : 0))
  m.listino([merce({ grado: 0 })])
  assert.equal(m.scambia({ luogo, merce: 'M-1', quantita: 1, chi: ['png-1'], quando: 0, origine: 'gioco' }).totale, 13.5)
  m.chiudi(); g.chiudi()
})

test('i fatti «scambio» che il mercato non può mettere in una piazza (senza luogo, merce fuori listino) si lasciano stare', () => {
  const w = mondo('scambi-altrui')
  w.g.scrivi({ genere: 'scambio', chi: ['png-1'], quando: 0, origine: 'gioco', da: 'prova', dati: {} })
  w.g.scrivi({ genere: 'scambio', chi: ['png-1'], quando: 0, origine: 'banco', da: 'mestieri', dati: { merce: 'M-1', quantita: -1, totale: 10, costo: 8, guadagno: 2, pezziPropri: 1, rarita: 0 } })
  w.g.scrivi({ genere: 'scambio', chi: ['png-1'], dove: w.citta, quando: 0, origine: 'gioco', da: 'prova', dati: { merce: 'X-99', quantita: 1, totale: 3 } })
  assert.deepEqual(w.g.errori(), [])
  assert.equal(w.m.conti().scambi, 0)
  assert.deepEqual(w.m.magazzino('png-1'), [])
  w.m.chiudi(); w.g.chiudi()
})

test('sul banco: sonde verdi, stesso seme stesso mercato, seme diverso mercato diverso', () => {
  let n = 0
  const giro = (seme: number) => gira({ dati: radice, campagna: `banco-${++n}`, ricetta: SCALE['50'], seme, scatti: 96 * 4, motori: [motoreMercato()] })
  const a = giro(5), b = giro(5), c = giro(6)
  assert.deepEqual(a.problemi, [])
  assert.equal(a.impronta, b.impronta)
  assert.notEqual(a.impronta, c.impronta)
  assert.ok(a.distribuzioni.mercato.mercato.scambi > 0)
})
