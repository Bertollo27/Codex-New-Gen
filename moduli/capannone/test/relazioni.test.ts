// LE PROVE DEL MOTORE DELLE RELAZIONI (capannone, filone sociale): stima dai fatti conosciuti, legami, memoria,
// ripetizione, tratti (carattere, ideale, difetto, affinità, tratti che cambiano), ritocchi del master, matrioska del
// nucleo, e il motore sul banco con le sonde verdi e lo stesso stato a parità di seme.

import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { chiama } from '../../../server/porta.ts'
import { Giornale, fileDelGiornale } from '../motori/giornale/giornale.ts'
import { Relazioni, gradinoDi, iscriviRelazioni, valoriBase } from '../motori/relazioni/relazioni.ts'
import { motoreRelazioni } from '../banco/motori/relazioni.ts'
import { motorePaese } from '../banco/motori/paese.ts'
import { SCALE } from '../banco/scenario.ts'
import { gira } from '../banco/giro.ts'
import type { FattoNuovo } from '../forme/fatti.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-relazioni-'))
after(() => rmSync(radice, { recursive: true, force: true }))
const GIORNO = 1440
const nuovo = (regole?: Record<string, unknown>) => {
  const g = new Giornale(':memory:')
  const base = valoriBase()
  return { g, r: new Relazioni(g, regole ? { regole: () => ({ ...base, ...regole }) } : {}) }
}
const fatto = (genere: string, chi: string, a: string, x: Partial<FattoNuovo> = {}): FattoNuovo => ({ genere, chi: [chi], a: [a], quando: 0, origine: 'banco', da: 'prova', ...x })

test('gradini: nove da 20 punti, Neutrale largo il doppio', () => {
  assert.deepEqual([-100, -80, -79, -20, -19, 0, 19, 20, 59, 60, 100].map(gradinoDi),
    ['Nemico giurato', 'Nemico giurato', 'Ostile', 'Freddo', 'Neutrale', 'Neutrale', 'Neutrale', 'Cordiale', 'Amichevole', 'Fidato', 'Devoto'])
})

test('la stima nasce dai fatti che si conoscono: chi subisce stima chi fa, il segreto aspetta la scoperta', () => {
  const { g, r } = nuovo()
  g.scrivi(fatto('aiuto', 'PG-1', 'P-1', { testimoni: ['P-9'] }))
  const furto = g.scrivi(fatto('imbroglio', 'PG-1', 'P-2', { segreto: true }))
  const s = r.stimaVerso('P-1', 'PG-1', 0)
  assert.equal(s.punti, 20)
  assert.equal(s.gradino, 'Cordiale')
  assert.equal(s.motivi[0].perche, 'l\'ha subito')
  assert.equal(r.stimaVerso('PG-1', 'P-1', 0).punti, 0, 'chi aiuta non cambia idea su chi è aiutato')
  assert.equal(r.stimaVerso('P-9', 'PG-1', 0).punti, 0, 'un testimone senza legami né ideali non c\'entra')
  assert.equal(r.stimaVerso('P-2', 'PG-1', 0).punti, 0, 'derubato di nascosto: non sa con chi prendersela')
  g.impara('P-2', furto.codice, 10, 'indagine')
  assert.equal(r.stimaVerso('P-2', 'PG-1', 10).punti, -15)
  assert.equal(r.stimaVerso('P-1', 'P-1', 0).punti, 0)
  assert.deepEqual(r.perGiocatori('P-1', 'PG-1', 0), { gradino: 'Cordiale' }, 'ai giocatori solo la parola')
  assert.ok(r.almeno('P-1', 'PG-1', 'cordiale', 0))
  assert.equal(r.almeno('P-1', 'PG-1', 'Amichevole', 0), false)
  assert.throws(() => r.almeno('P-1', 'PG-1', 'Simpatico', 0), /Gradino sconosciuto/)
})

test('legami: la stima passa per tipo (famiglia metà, alleanza un quarto, lavoro niente)', () => {
  const { g, r } = nuovo()
  r.lega('P-1', 'P-2', 'famiglia', 0)
  r.lega('P-1', 'P-3', 'alleanza', 0)
  r.lega('P-1', 'P-4', 'lavoro', 0)
  for (const vittima of ['P-2', 'P-3', 'P-4']) g.scrivi(fatto('rissa', 'PG-1', vittima, { testimoni: ['P-1'] }))
  const s = r.stimaVerso('P-1', 'PG-1', 0)
  assert.deepEqual(s.motivi.map((m) => m.punti), [-13, -6], 'famiglia −12,5 → −13, alleanza −6,25 → −6, lavoro niente')
  assert.match(s.motivi[0].perche, /P-2 \(famiglia\)/)
  assert.equal(s.punti, -19)
  assert.deepEqual(r.legami('P-2'), [{ con: 'P-1', tipo: 'famiglia', fatto: 'FT-1' }], 'il legame vale nei due versi')
  assert.throws(() => r.lega('P-1', 'P-1', 'famiglia', 0), /due persone/)
  assert.throws(() => r.lega('P-1', 'P-2', 'Famiglia!', 0), /Tipo/)
})

test('memoria: lievi e medi sbiadiscono in 30 giorni, seri ed enormi restano', () => {
  const { g, r } = nuovo()
  g.scrivi(fatto('dono', 'PG-1', 'P-1'))
  g.scrivi(fatto('rissa', 'PG-2', 'P-1'))
  assert.equal(r.stimaVerso('P-1', 'PG-1', 15 * GIORNO).punti, 5, 'a metà strada vale metà')
  assert.equal(r.stimaVerso('P-1', 'PG-1', 30 * GIORNO).punti, 0)
  assert.equal(r.stimaVerso('P-1', 'PG-2', 300 * GIORNO).punti, -25)
  assert.equal(r.stimaVerso('P-1', 'PG-1', -1).punti, 0, 'un fatto del futuro non conta ancora')
})

test('ripetizione: la stessa cortesia alla stessa persona vale sempre meno', () => {
  const { g, r } = nuovo()
  for (let i = 0; i < 4; i++) g.scrivi(fatto('cortesia', 'PG-1', 'P-1'))
  g.scrivi(fatto('cortesia', 'PG-1', 'P-2', { testimoni: ['P-1'] }))
  assert.deepEqual(r.stimaVerso('P-1', 'PG-1', 0).motivi.map((m) => m.punti), [5, 3, 1, 1], '5, poi metà (2,5 → 3), un quarto (1,25 → 1), un ottavo (0,6 → 1)')
})

test('tratti di carattere e difetti: pesi, memoria, temi', () => {
  const { g, r } = nuovo()
  r.daiTratto('P-1', 'rancoroso', 0)
  r.daiTratto('P-2', 'freddo', 0)
  r.daiTratto('P-3', 'orgoglioso', 0)
  r.daiTratto('P-4', 'indulgente', 0)
  for (const p of ['P-1', 'P-2', 'P-4']) g.scrivi(fatto('insulto', 'PG-1', p))
  g.scrivi(fatto('sconfitto-vivo', 'P-3', 'PG-1'))
  assert.equal(r.stimaVerso('P-1', 'PG-1', 0).punti, -8, 'rancoroso ×1,5 sui negativi: −7,5 → −8')
  assert.equal(r.stimaVerso('P-1', 'PG-1', 100 * GIORNO).punti, -8, 'e non dimentica i torti')
  assert.equal(r.stimaVerso('P-2', 'PG-1', 0).punti, -3, 'freddo ×0,5: −2,5 → −3')
  assert.equal(r.stimaVerso('P-4', 'PG-1', 5 * GIORNO).punti, -3, 'indulgente: dopo 5 giorni su 10 vale metà')
  assert.equal(r.stimaVerso('P-4', 'PG-1', 10 * GIORNO).punti, 0)
  assert.equal(r.stimaVerso('P-3', 'PG-1', 0).punti, -60, 'sconfitto e lasciato vivo: il PNG sconfitto stima il PG, orgoglioso ×2')
  assert.throws(() => r.daiTratto('P-1', 'simpatico', 0), /sconosciuto/)
})

test('ideale da testimone e legame insieme: l\'esempio di Mira nel doc', () => {
  const { g, r } = nuovo()
  r.daiTratto('MIRA', 'generoso', 0)
  r.daiTratto('MIRA', 'comunita', 0)
  r.lega('MIRA', 'MERCANTE', 'famiglia', 0)
  g.scrivi(fatto('imbroglio', 'PG-1', 'MERCANTE', { testimoni: ['MIRA'] }))
  const s = r.stimaVerso('MIRA', 'PG-1', 0)
  assert.deepEqual(s.motivi.map((m) => [m.punti, m.perche]), [[-8, 'è toccato a MERCANTE (famiglia)'], [-4, 'crede in Comunità']])
  assert.equal(s.punti, -12)
  r.daiTratto('RICCO', 'ricchezza', 0)
  g.scrivi(fatto('imbroglio', 'PG-1', 'MERCANTE', { testimoni: ['RICCO'], quando: 1 }))
  assert.equal(r.stimaVerso('RICCO', 'PG-1', 1).punti, 0, 'chi crede nella Ricchezza non batte ciglio')
})

test('affinità di partenza solo fra chi si conosce; tratti che cambiano e Annulla', () => {
  const { g, r } = nuovo()
  r.daiTratto('P-1', 'fede', 0)
  r.daiTratto('P-2', 'fede', 0)
  r.daiTratto('P-3', 'fede', 0)
  r.daiTratto('P-4', 'avido', 0)
  r.daiTratto('P-1', 'generoso', 0)
  assert.equal(r.stimaVerso('P-1', 'P-2', 0).punti, 0, 'non si conoscono: niente')
  r.lega('P-1', 'P-2', 'lavoro', 0)
  r.lega('P-1', 'P-4', 'lavoro', 0)
  assert.equal(r.stimaVerso('P-1', 'P-2', 0).punti, 10, 'stessa fede: +10')
  assert.equal(r.stimaVerso('P-1', 'P-4', 0).punti, -10, 'generoso e avido: −10')
  assert.equal(r.stimaVerso('P-1', 'P-3', 0).punti, 0)
  const tradimento = g.scrivi(fatto('tradimento', 'PG-1', 'P-1', { quando: 10 }))
  assert.deepEqual(r.trattiDi('P-1', 10).map((t) => t.tratto).sort(), ['diffidente', 'fede', 'generoso'])
  assert.equal(r.stimaVerso('P-1', 'P-2', 10).punti, 0, 'diffidente: −10 verso chiunque conosca')
  assert.equal(r.trattiDi('P-1', 10 + 90 * GIORNO).some((t) => t.tratto === 'diffidente'), false, 'dopo 90 giorni passa')
  g.annulla(tradimento.codice, 'sbagliato')
  assert.equal(r.trattiDi('P-1', 20).some((t) => t.tratto === 'diffidente'), false, 'annullato il tradimento, sparisce anche il tratto')
  assert.equal(r.stimaVerso('P-1', 'PG-1', 20).punti, 0)
  assert.deepEqual(g.errori(), [])
})

test('ritocchi del master: si sommano, i flussi continuano sopra; i veloci si chiudono a fine scena', () => {
  const { g, r } = nuovo()
  r.daiTratto('P-1', 'freddo', 0)
  g.scrivi(fatto('aiuto', 'PG-1', 'P-1'))
  r.ritocca('P-1', 'PG-1', 30, 1, { motivo: 'gli ricorda il figlio' })
  assert.equal(r.stimaVerso('P-1', 'PG-1', 1).punti, 40, 'il ritocco non passa dai tratti: 10 + 30')
  r.ritocca('P-1', 'PG-1', -50, 2, { veloce: true })
  assert.equal(r.stimaVerso('P-1', 'PG-1', 2).punti, -10)
  assert.equal(r.stimaVerso('PG-1', 'P-1', 2).punti, 0)
  assert.equal(g.conosce('PG-1', 'FT-4'), false, 'il ritocco lo sa solo chi stima')
  assert.equal(r.chiudiVeloci(), 1)
  assert.equal(r.stimaVerso('P-1', 'PG-1', 3).punti, 40)
  assert.throws(() => r.ritocca('P-1', 'PG-1', 0, 3), /quanti punti/)
})

test('la memoria dei calcoli: stessa domanda stessa risposta, ma ogni cambio del giornale la rifà', () => {
  const { g, r } = nuovo()
  const furto = g.scrivi(fatto('imbroglio', 'PG-1', 'P-1', { segreto: true }))
  const prima = r.stimaVerso('P-1', 'PG-1', 5)
  assert.equal(prima.punti, 0)
  assert.equal(r.stimaVerso('P-1', 'PG-1', 5), prima, 'la seconda volta risponde dalla memoria')
  g.impara('P-1', furto.codice, 5, 'indagine')
  assert.equal(r.stimaVerso('P-1', 'PG-1', 5).punti, -15, 'imparare un fatto rifà il calcolo')
  g.annulla(furto.codice, 'sbagliato')
  assert.equal(r.stimaVerso('P-1', 'PG-1', 5).punti, 0, 'annullare rifà il calcolo')
  r.ritocca('P-1', 'PG-1', 10, 5)
  assert.equal(r.stimaVerso('P-1', 'PG-1', 5).punti, 10)
})

test('fatti sbiaditi riassunti (Nico 17/12): via dal giornale, resta il conto, le stime non cambiano', () => {
  const { g, r } = nuovo()
  r.daiTratto('RANC', 'rancoroso', 0)
  r.lega('P-1', 'P-2', 'famiglia', 0)
  g.scriviTanti([
    fatto('insulto', 'PG-1', 'P-1', { testimoni: ['P-3'] }),
    fatto('cortesia', 'PG-1', 'P-2'),
    fatto('insulto', 'PG-1', 'RANC'),
    fatto('rissa', 'PG-1', 'P-1'),
    fatto('cortesia', 'PG-2', 'P-1', { quando: 20 * GIORNO }),
  ])
  const adesso = 40 * GIORNO
  const persone = ['P-1', 'P-2', 'P-3', 'RANC']
  const prima = persone.map((p) => [...r.stimeDi(p, adesso)!].sort())
  assert.equal(r.riassumiSbiaditi(adesso), 2, 'via l\'insulto e la cortesia del primo giorno; restano rissa, rancoroso e il recente')
  assert.deepEqual(persone.map((p) => [...r.stimeDi(p, adesso)!].sort()), prima, 'le stime sono le stesse')
  assert.deepEqual(g.leggi().map((f) => f.genere).filter((x) => x !== 'legame' && x !== 'tratto').sort(), ['cortesia', 'insulto', 'rissa'])
  assert.equal(r.stimaVerso('RANC', 'PG-1', adesso).punti, -8, 'il rancoroso ricorda ancora')
  assert.deepEqual(g.riassunti('P-1'), [{ mese: 0, genere: 'insulto', ruolo: 'a', quanti: 1 }])
  assert.deepEqual(g.riassunti('PG-1').map((x) => [x.genere, x.quanti]), [['cortesia', 1], ['insulto', 1]])
  assert.equal(r.riassumiSbiaditi(adesso), 0, 'la seconda volta non c\'è più niente')
  assert.equal(g.conosciuti('P-3', 100).length, 0, 'il testimone non lo sa più: è un conto')
  assert.deepEqual(r.stimaVerso('P-1', 'PG-2', 60 * GIORNO).punti, 0)
})

test('regole: spento, profili e la scala resta dentro −100..+100', () => {
  const spento = nuovo({ acceso: false })
  spento.g.scrivi(fatto('aiuto', 'PG-1', 'P-1'))
  assert.deepEqual(spento.r.stimaVerso('P-1', 'PG-1', 0), { punti: 0, gradino: 'Neutrale', motivi: [], spento: true })
  assert.equal(spento.r.stimeDi('P-1', 0), null)
  const { g, r } = nuovo({ 'ripetizione.fattore': 1 })
  for (let i = 0; i < 4; i++) g.scrivi(fatto('uccisione', 'PG-1', 'P-1', { quando: i }))
  assert.equal(r.stimaVerso('P-1', 'PG-1', 4).punti, -100)
  assert.equal(r.stimaVerso('P-1', 'PG-1', 4).motivi.length, 4)
})

test('la lettura veloce della coppia dà la stessa stima del calcolo pieno', () => {
  const { g, r } = nuovo()
  r.lega('P-1', 'P-2', 'famiglia', 0)
  r.daiTratto('P-1', 'giustizia', 0)
  r.daiTratto('PG-1', 'giustizia', 0)
  r.daiTratto('P-2', 'giustizia', 0)
  g.scriviTanti([fatto('rapina', 'PG-1', 'P-2', { testimoni: ['P-1'] }), fatto('aiuto', 'PG-1', 'P-1', { quando: 5 }), fatto('cortesia', 'PG-2', 'P-1')])
  const tutte = r.stimeDi('P-1', 10)!
  assert.deepEqual([...tutte.keys()].sort(), ['P-2', 'PG-1', 'PG-2'])
  for (const [verso, s] of tutte) assert.deepEqual(r.stimaVerso('P-1', verso, 10), s)
  assert.deepEqual(g.conosciuti('P-1', 100, 'PG-2').map((f) => f.genere), ['cortesia'])
})

test('fatti di prima dal giornale, fatti nuovi dalla memoria: stessa stima del calcolo pieno (segreti, voci, Annulla, riassunti)', () => {
  const g = new Giornale(':memory:')
  // prima dell'apertura: due fatti, uno saputo dopo
  g.scrivi(fatto('aiuto', 'PG-1', 'P-1', { testimoni: ['P-3'] }))
  const vecchio = g.scrivi(fatto('insulto', 'PG-1', 'P-2', { segreto: true }))
  const r = new Relazioni(g)
  const pieno = (da: string, verso: string, t: number) => r.stimeDi(da, t)?.get(verso)?.punti ?? 0
  const uguali = (t: number) => { for (const da of ['P-1', 'P-2', 'P-3', 'P-4']) assert.equal(r.stimaVerso(da, 'PG-1', t).punti, pieno(da, 'PG-1', t), `${da} al minuto ${t}`) }
  uguali(0)
  // dopo: un segreto, un fatto saputo per voce, uno con punti propri di un altro motore, uno annullato
  const segreto = g.scrivi(fatto('imbroglio', 'PG-1', 'P-4', { segreto: true, quando: 10 }))
  g.scrivi(fatto('dono', 'PG-1', 'P-2', { quando: 20 }))
  g.scrivi({ genere: 'favore-strano', chi: ['PG-1'], a: ['P-3'], quando: 30, origine: 'banco', da: 'altro', dati: { punti: 7 } })
  const via = g.scrivi(fatto('rissa', 'PG-1', 'P-1', { quando: 40 }))
  uguali(50)
  assert.equal(r.stimaVerso('P-4', 'PG-1', 50).punti, 0, 'il segreto non si sa')
  g.impara('P-4', segreto.codice, 60, 'voce')
  g.impara('P-2', vecchio.codice, 60, 'voce')
  g.annulla(via.codice, 'prova')
  uguali(70)
  assert.ok(r.stimaVerso('P-4', 'PG-1', 70).punti < 0, 'saputo per voce, conta')
  // dopo i riassunti la memoria non tiene fatti tolti dal giornale
  r.riassumiSbiaditi(200 * GIORNO)
  uguali(200 * GIORNO)
  r.chiudi()
})

test('il motore si iscrive al nucleo dalla porta e legge la matrioska; legami e tratti si rileggono dal file', () => {
  iscriviRelazioni()
  iscriviRelazioni()
  const c = { campagna: 'relazioni' }
  const regole = chiama<{ valori: Record<string, unknown>; profili: { codice: string }[] }>({ dati: radice }, 'motore.regole', { ...c, motore: 'relazioni' })
  assert.equal(regole.valori['legami.famiglia'], 0.5)
  assert.ok(regole.profili.some((p) => p.codice === 'relazioni-permalosi'))
  const file = fileDelGiornale(radice, 'relazioni')
  const g = new Giornale(file)
  const r = new Relazioni(g)
  r.lega('P-1', 'P-2', 'famiglia', 0)
  r.daiTratto('P-1', 'rancoroso', 0)
  r.chiudi(); g.chiudi()
  const h = new Giornale(file)
  const s = new Relazioni(h)
  assert.equal(s.legami('P-2')[0].con, 'P-1')
  assert.equal(s.trattiDi('P-1', 0)[0].tratto, 'rancoroso')
  s.chiudi(); h.chiudi()
})

test('sul banco: sonde verdi, stesso seme stesso stato, seme diverso stato diverso', () => {
  let n = 0
  const giro = (seme: number) => gira({ dati: radice, campagna: `banco-${++n}`, ricetta: SCALE['50'], seme, scatti: 200, motori: [motorePaese(), motoreRelazioni()] })
  const a = giro(5), b = giro(5), c = giro(6)
  assert.deepEqual(a.problemi, [])
  assert.equal(a.impronta, b.impronta)
  assert.notEqual(a.impronta, c.impronta)
  assert.ok(Object.keys(a.distribuzioni.relazioni.gradini).length > 2, 'le stime non restano tutte uguali')
})
