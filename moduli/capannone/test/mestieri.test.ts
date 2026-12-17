// LE PROVE DEL MOTORE DEI MESTIERI (capannone, filone delle professioni): gradi e soglie, la formula del lavoro (ore,
// sfida, qualità, tag, mentore, tetto della giornata), chi impara (PG sì, PNG solo reclutati e con la conferma), premi
// fissi, tetto del grado primario, fatti «mestiere-grado», ritocchi a mano, Annulla, matrioska del nucleo, e il motore
// sul banco con le sonde verdi e lo stesso stato a parità di seme.

import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { chiama } from '../../../server/porta.ts'
import { Giornale } from '../motori/giornale/giornale.ts'
import { GRADO, Mestieri, fattoreQualita, gradoDaXp, iscriviMestieri, regoleDallaPorta, soglieDa, sottotitolo, valoriBase } from '../motori/mestieri/mestieri.ts'
import { motoreMestieri } from '../banco/motori/mestieri.ts'
import { SCALE } from '../banco/scenario.ts'
import { gira } from '../banco/giro.ts'
import type { MestiereCatalogo, PersonaMestieri } from '../forme/mestieri.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-mestieri-'))
after(() => rmSync(radice, { recursive: true, force: true }))
const GIORNO = 1440
const CATALOGO: MestiereCatalogo[] = [
  { id: 'fabbro', nome: 'Fabbro', specialita: [{ id: 'armi', nome: 'Armi', daGrado: 1 }, { id: 'manutenzione', nome: 'Manutenzione', daGrado: 2 }] },
  { id: 'mercante', nome: 'Mercante' },
  { id: 'falsario', nome: 'Falsario', illegale: true, minigioco: 'precisione' },
  { id: 'contadino', nome: 'Contadino', soloPng: true },
]
const nuovo = (regole?: Record<string, unknown>) => {
  const g = new Giornale(':memory:')
  const base = valoriBase()
  const m = new Mestieri({ file: ':memory:', giornale: g, catalogo: CATALOGO, regole: () => ({ ...base, ...regole }) })
  return { g, m }
}
const pg = (codice: string, grado = 0, x: Partial<PersonaMestieri> = {}): PersonaMestieri => ({ codice, tipo: 'pg', mestieri: [{ mestiere: 'fabbro', grado }], ...x })
const png = (codice: string, grado = 0, x: Partial<PersonaMestieri> = {}): PersonaMestieri => ({ codice, tipo: 'png', gradoPrimario: 'principale', mestieri: [{ mestiere: 'fabbro', grado }], ...x })
const gradiScritti = (g: Giornale, chi: string) => g.leggi({ generi: [GRADO], persona: chi }).map((f) => f.dati.grado)

test('gradi: cinque, soglie crescenti, sottotitolo sotto il nome', () => {
  const s = soglieDa(valoriBase())
  assert.deepEqual(s, [0, 500, 2000, 6000, 15000])
  assert.deepEqual([0, 499, 500, 1999, 2000, 15000, 99999].map((x) => gradoDaXp(x, s)), [0, 0, 1, 1, 2, 4, 4])
  assert.deepEqual(soglieDa({ soglie: [5, 10, 10, null] }), [0, 10, 11, 6000, 15000], 'la prima è 0, sempre crescenti, mancanti dalla base')
  assert.equal(sottotitolo(3, 'Fabbro'), 'Maestro fabbro')
  assert.deepEqual([0, 29, 30, 70, 94, 95].map((q) => fattoreQualita(valoriBase(), q)), [0.5, 0.5, 1, 1.25, 1.25, 1.5])
})

test('la tabella dei mestieri: più mestieri, uno principale, specialità sbloccate dal grado, illegali segnati', () => {
  const { m } = nuovo()
  m.nasce([pg('PG-1', 0, { mestieri: [{ mestiere: 'fabbro', grado: 2 }, { mestiere: 'falsario', grado: 1, principale: true }] })])
  const t = m.mestieri('PG-1')
  assert.deepEqual(t.map((x) => [x.mestiere, x.grado, x.principale, x.illegale]), [['fabbro', 2, false, false], ['falsario', 1, true, true]])
  assert.deepEqual(t[0].specialita, ['armi', 'manutenzione'])
  assert.equal(m.sottotitolo('PG-1'), 'Garzone falsario')
  assert.equal(m.grado('PG-1', 'mercante'), -1, 'non lo fa')
  assert.throws(() => m.nasce([pg('PG-2', 0, { mestieri: [{ mestiere: 'astronauta', grado: 0 }] })]), /sconosciuto/)
})

test('la formula del lavoro: ore × ritmo, sfida, qualità, mentore, tetto della giornata', () => {
  const { m } = nuovo()
  m.nasce([pg('PG-1', 1), png('P-M', 3)])
  assert.equal(m.conto('PG-1', { mestiere: 'fabbro', ore: 8 }, 0).xp, 80, 'alla pari: 8 × 10')
  assert.equal(m.conto('PG-1', { mestiere: 'fabbro', ore: 8, difficolta: 2 }, 0).xp, 128, 'difficile ×2 = 160: 120 pieni, poi un quinto dei 40 oltre')
  assert.equal(m.conto('PG-1', { mestiere: 'fabbro', ore: 8, difficolta: 0 }, 0).xp, 32, 'facile ×0,4')
  assert.equal(m.conto('PG-1', { mestiere: 'fabbro', ore: 8, qualita: 20 }, 0).xp, 40, 'lavoro scarso ×0,5')
  assert.equal(m.conto('PG-1', { mestiere: 'fabbro', ore: 4, qualita: 96 }, 0).xp, 60, 'eccellente ×1,5')
  const c = m.conto('PG-1', { mestiere: 'fabbro', ore: 6, mentore: 'P-M' }, 0)
  assert.equal(c.xp, 90)
  assert.match(c.conti.join(' · '), /mentore accanto/)
  // il tetto della giornata conta quello già imparato oggi
  m.lavora(['PG-1'], { mestiere: 'fabbro', ore: 10 }, 0)
  assert.equal(m.conto('PG-1', { mestiere: 'fabbro', ore: 8 }, 60).xp, 32, 'già 100 oggi: 20 pieni, poi un quinto dei 60 oltre')
  assert.equal(m.conto('PG-1', { mestiere: 'fabbro', ore: 8 }, GIORNO).xp, 80, 'il giorno dopo si riparte')
})

test('chi impara: i PG da soli, i PNG solo se reclutati e con la conferma del master; i premi fissi partono da soli', () => {
  const { m } = nuovo()
  m.nasce([pg('PG-1'), png('P-1'), png('P-2', 0, { reclutato: true })])
  const f = m.lavora(['PG-1', 'P-1', 'P-2'], { mestiere: 'fabbro', ore: 8 }, 0)
  assert.equal(m.mestieri('PG-1')[0].xp, 80)
  assert.equal(m.mestieri('P-1')[0].xp, 0, 'un PNG non reclutato non impara lavorando')
  assert.equal(m.mestieri('P-2')[0].xp, 0, 'il reclutato aspetta la conferma')
  assert.equal(m.contaPronti('P-2'), 1)
  const [p] = m.pronti('P-2')
  assert.equal(p.fatto, f.codice)
  assert.equal(p.xp, 80)
  assert.equal(m.conferma([p.id], 10), 1)
  assert.equal(m.mestieri('P-2')[0].xp, 80)
  assert.equal(m.contaPronti('P-2'), 0)
  m.lavora(['P-1'], { mestiere: 'fabbro', xp: 600 }, 20)
  assert.equal(m.grado('P-1', 'fabbro'), 1, 'il premio fisso di un evento parte da solo, anche per un PNG')
  assert.deepEqual(gradiScritti(m.giornale, 'P-1'), [1], 'e il cambio di grado va sul giornale')
})

test('profili: «Tutto automatico» fa partire da sola la crescita dei reclutati, «tutti» fa imparare ogni PNG', () => {
  const { m } = nuovo({ 'conferma.png': false, 'png.imparano': 'tutti' })
  m.nasce([png('P-1')])
  m.lavora(['P-1'], { mestiere: 'fabbro', ore: 8 }, 0)
  assert.equal(m.mestieri('P-1')[0].xp, 80)
  const fermo = nuovo({ 'ritmo.perOra': 0 }).m
  fermo.nasce([pg('PG-1')])
  fermo.lavora(['PG-1'], { mestiere: 'fabbro', ore: 8 }, 0)
  assert.equal(fermo.mestieri('PG-1')[0].xp, 0, 'Fermo: nessuno impara lavorando')
})

test('tetto del grado primario: dai fatti della crescita, più il Talento; un dormiente non cresce', () => {
  const { g, m } = nuovo()
  m.nasce([png('P-1', 2, { gradoPrimario: undefined }), png('P-2', 0, { gradoPrimario: 'dormiente', tag: ['talento:fabbro'] })])
  g.scrivi({ genere: 'crescita-grado', chi: ['P-1'], quando: 0, origine: 'motore', da: 'crescita', dati: { da: 'dormiente', a: 'comprimario' } })
  assert.equal(m.tetto('P-1', 'fabbro'), 2, 'Comprimario: fino ad Artigiano')
  m.lavora(['P-1'], { mestiere: 'fabbro', xp: 50_000 }, 0)
  assert.equal(m.mestieri('P-1')[0].xp, 5999, 'si ferma sotto la soglia di Maestro')
  assert.equal(m.tetto('P-2', 'fabbro'), 0, 'dormiente −1, più il Talento')
  m.lavora(['P-2'], { mestiere: 'fabbro', xp: 1000 }, 0)
  assert.equal(m.grado('P-2', 'fabbro'), 0)
  g.scrivi({ genere: 'crescita-grado', chi: ['P-1'], quando: 1, origine: 'motore', da: 'crescita', dati: { da: 'comprimario', a: 'importante' } })
  assert.equal(m.tetto('P-1', 'fabbro'), 3, 'il grado primario nuovo alza il tetto')
  assert.equal(m.tetto('PG-x', 'fabbro'), undefined, 'chi non è un PNG conosciuto non ha tetto')
})

test('ritocco del master: nuovo punto di partenza, la crescita continua da lì, si annulla dal giornale', () => {
  const { g, m } = nuovo()
  m.nasce([pg('PG-1')])
  const r = m.ritocca('PG-1', 'fabbro', { grado: 3 }, 0)
  assert.equal(m.grado('PG-1', 'fabbro'), 3)
  assert.equal(m.mestieri('PG-1')[0].mano, true)
  m.lavora(['PG-1'], { mestiere: 'fabbro', ore: 8, difficolta: 3 }, 10)
  assert.equal(m.mestieri('PG-1')[0].xp, 6080)
  g.annulla(r.codice, 'sbagliato')
  assert.equal(m.mestieri('PG-1')[0].xp, 80, 'tolto il ritocco resta il lavoro')
  assert.deepEqual(gradiScritti(g, 'PG-1'), [0, 3], 'il ritorno al grado vecchio è un fatto nuovo (più recente per primo)')
  m.ritocca('PG-1', 'mercante', { xp: 700 }, 20)
  assert.equal(m.grado('PG-1', 'mercante'), 1, 'un mestiere nuovo si impara anche a mano')
})

test('Annulla: un lavoro annullato toglie l\'esperienza e scarta le crescite pronte che aveva fatto nascere', () => {
  const { g, m } = nuovo()
  m.nasce([pg('PG-1', 0, { mestieri: [{ mestiere: 'fabbro', grado: 0, xp: 450 }] }), png('P-1', 0, { reclutato: true })])
  const f = m.lavora(['PG-1', 'P-1'], { mestiere: 'fabbro', ore: 8 }, 0)
  assert.equal(m.grado('PG-1', 'fabbro'), 1)
  g.annulla(f.codice, 'non è successo')
  assert.equal(m.grado('PG-1', 'fabbro'), 0)
  assert.deepEqual(gradiScritti(g, 'PG-1'), [0, 1])
  assert.equal(m.contaPronti('P-1'), 0)
  assert.deepEqual(m.somme(), { guadagni: 0, dati: 0 })
  assert.equal(m.conti().scartati, 1)
})

test('mercante (Nico 17/12): ogni compravendita è tempo di lavoro, la qualità è il guadagno o lo sconto strappato, la merce rara dà un bonus', () => {
  const { g, m } = nuovo()
  m.nasce([pg('PG-M', 0, { mestieri: [{ mestiere: 'mercante', grado: 1 }] }), pg('PG-X')])
  const scambio = (chi: string, dati: Record<string, number | string>, quando = 0) =>
    g.scrivi({ genere: 'scambio', chi: [chi], dove: 'L-1', quando, origine: 'gioco', da: 'mercato', dati: { merce: 'M-1', ...dati } })
  const xp = () => m.mestieri('PG-M').find((x) => x.mestiere === 'mercante')!.xp - 500
  scambio('PG-M', { quantita: -2, totale: 30, costo: 20, guadagno: 10, pezziPropri: 2 })
  assert.equal(xp(), 15, 'un\'ora di lavoro (10), guadagno del 50%: qualità 100, eccellente ×1,5')
  const prima = xp()
  scambio('PG-M', { quantita: -1, totale: 8, costo: 10, guadagno: -2, pezziPropri: 1 }, GIORNO)
  assert.equal(xp() - prima, 10, 'in perdita del 20%: qualità 30, ancora normale')
  const p1 = xp()
  scambio('PG-M', { quantita: -1, totale: 5, costo: 10, guadagno: -5, pezziPropri: 1 }, GIORNO + 60)
  assert.equal(xp() - p1, 5, 'in perdita del 50%: qualità 0, scarsa ×0,5')
  const p2 = xp()
  scambio('PG-M', { quantita: 3, totale: 24, listino: 30 }, 2 * GIORNO)
  assert.equal(xp() - p2, 13, 'sconto strappato del 20%: qualità 70, buono ×1,25')
  const p3 = xp()
  scambio('PG-M', { quantita: -1, totale: 100, costo: 100, guadagno: 0, rarita: 4 }, 3 * GIORNO)
  assert.equal(xp() - p3, 20, 'a pari prezzo, merce rarissima: ×2')
  const f = scambio('PG-X', { quantita: -1, totale: 10, costo: 1, guadagno: 9 })
  assert.equal(m.grado('PG-X', 'mercante'), -1, 'chi non fa il mercante non impara dalle compravendite')
  g.annulla(f.codice, 'prova')
  const ultimo = g.leggi({ generi: ['scambio'], persona: 'PG-M', limite: 1 })[0]
  g.annulla(ultimo.codice, 'prova')
  assert.equal(xp(), p3, 'uno scambio annullato toglie la sua esperienza')
})

test('mestieri solo da PNG e anche da PG (Nico 17/12): il PG non li prende, gli spunti arrivano col grado', () => {
  const g = new Giornale(':memory:')
  const catalogo: MestiereCatalogo[] = [...CATALOGO.slice(0, 3), { id: 'contadino', nome: 'Contadino', soloPng: true },
    { id: 'pescatore', nome: 'Pescatore', minigioco: 'tensione', spunti: [{ tipo: 'incarico', testo: 'il pesce per il banchetto' }, { tipo: 'evento', testo: 'un pesce leggendario', daGrado: 3 }] }]
  const m = new Mestieri({ file: ':memory:', giornale: g, catalogo })
  assert.throws(() => m.nasce([pg('PG-1', 0, { mestieri: [{ mestiere: 'contadino', grado: 0 }] })]), /solo da PNG/)
  m.nasce([png('P-1', 0, { mestieri: [{ mestiere: 'contadino', grado: 1 }] }), pg('PG-1', 1, { mestieri: [{ mestiere: 'pescatore', grado: 1 }] })])
  assert.equal(m.grado('P-1', 'contadino'), 1, 'un PNG sì')
  assert.throws(() => m.ritocca('PG-1', 'contadino', { grado: 2 }, 0), /solo da PNG/)
  m.lavora(['PG-1'], { mestiere: 'contadino', ore: 8 }, 0)
  assert.equal(m.grado('PG-1', 'contadino'), -1, 'lavorare nei campi non gli dà il mestiere')
  assert.deepEqual(m.mestieriDaPg().map((x) => x.id), ['fabbro', 'mercante', 'falsario', 'pescatore'])
  assert.deepEqual(m.spunti('PG-1', 'pescatore').map((s) => s.testo), ['il pesce per il banchetto'])
  m.ritocca('PG-1', 'pescatore', { grado: 3 }, 10)
  assert.deepEqual(m.spunti('PG-1', 'pescatore', 'evento').map((s) => s.testo), ['un pesce leggendario'])
  assert.deepEqual(m.spunti('PG-1', 'fabbro'), [], 'senza il mestiere niente spunti')
})

test('un mestiere fuori catalogo nel fatto non ferma il giornale: finisce negli errori degli ascoltatori', () => {
  const { g, m } = nuovo()
  m.nasce([pg('PG-1')])
  g.scrivi({ genere: 'lavoro', chi: ['PG-1'], quando: 0, origine: 'gioco', da: 'tavolo', dati: { mestiere: 'astronauta', ore: 8 } })
  assert.match(g.errori()[0].errore, /Mestiere sconosciuto/)
})

test('un «lavoro» senza mestiere vale per il mestiere principale; chi non ha mestieri lo ignora, senza errori', () => {
  const { g, m } = nuovo()
  m.nasce([pg('PG-1')])
  const xp = () => m.mestieri('PG-1')[0].xp
  const prima = xp()
  g.scrivi({ genere: 'lavoro', chi: ['PG-1', 'P-ignoto'], quando: 0, origine: 'banco', da: 'paese', dati: { ore: 8 } })
  g.scrivi({ genere: 'lavoro', chi: ['PG-1'], quando: 1, origine: 'banco', da: 'paese', dati: { scatto: 3 } })
  assert.equal(g.errori().length, 0)
  assert.ok(xp() > prima)
})

test('ruggine (spenta di base): chi smette un mestiere alto perde un po\' di esperienza ogni giorno', () => {
  const { m } = nuovo({ 'ruggine.attiva': true })
  m.nasce([pg('PG-1', 3)])
  m.lavora(['PG-1'], { mestiere: 'fabbro', ore: 1, difficolta: 3 }, 0)
  assert.equal(m.alTempo(0, 20 * GIORNO), 0, 'dentro i 30 giorni niente')
  m.alTempo(20 * GIORNO, 40 * GIORNO)
  assert.equal(m.mestieri('PG-1')[0].xp, 6000 + 10 - 10 * 5)
  const spenta = nuovo().m
  spenta.nasce([pg('PG-1', 3)])
  assert.equal(spenta.alTempo(0, 400 * GIORNO), 0)
})

test('matrioska del nucleo: il motore si iscrive, la campagna sceglie il profilo «Rapido»', () => {
  iscriviMestieri()
  const ctx = { dati: radice }
  chiama(ctx, 'motore.profilo', { campagna: 'prova-mestieri', motore: 'mestieri', blocco: '', profilo: 'mestieri-rapido' })
  const r = regoleDallaPorta(ctx, 'prova-mestieri')()
  assert.equal(r['ritmo.perOra'], 25)
  const g = new Giornale(':memory:')
  const m = new Mestieri({ file: ':memory:', giornale: g, catalogo: CATALOGO, regole: regoleDallaPorta(ctx, 'prova-mestieri') })
  m.nasce([pg('PG-1')])
  assert.equal(m.conto('PG-1', { mestiere: 'fabbro', ore: 8 }, 0).xp, 200)
})

test('sul banco: sonde verdi e stesso stato a parità di seme', () => {
  let n = 0
  const giro = (seme: number) => gira({ dati: radice, campagna: `banco-${++n}`, ricetta: SCALE['50'], seme, scatti: 96 * 8, motori: [motoreMestieri()] })
  const a = giro(5), b = giro(5), c = giro(6)
  assert.deepEqual(a.problemi, [])
  assert.equal(a.impronta, b.impronta)
  assert.notEqual(a.impronta, c.impronta)
  assert.ok(a.distribuzioni.mestieri.mestieri.confermati > 0, 'il master ha confermato crescite pronte')
  assert.ok(a.distribuzioni.mestieri.mestieri.annullati > 0)
})
