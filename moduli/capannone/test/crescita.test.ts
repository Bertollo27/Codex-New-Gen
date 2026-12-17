// LE PROVE DELLA CRESCITA DEI PNG (capannone, filone B): partenza automatica, scatti di storia che partono da soli,
// scatti pronti con icona e conferma (Nico 17/12), scene e megaboost, Nemesi per gradino di stima, tempo ed età,
// ritocchi a mano che non bloccano, Annulla, e il motore sul banco con le sonde verdi e lo stesso stato a parità di seme.

import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { chiama, type Contesto } from '../../../server/porta.ts'
import { Giornale } from '../motori/giornale/giornale.ts'
import { Crescita, regoleDallaPorta, type PgGruppo } from '../motori/crescita/crescita.ts'
import { motoreCrescita } from '../banco/motori/crescita.ts'
import { SCALE } from '../banco/scenario.ts'
import { gira } from '../banco/giro.ts'
import type { FattoNuovo } from '../forme/fatti.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-crescita-'))
after(() => rmSync(radice, { recursive: true, force: true }))
const ctx: Contesto = { dati: radice }
const SOGLIE = [0, 300, 900, 2700, 6500, 14000, 23000, 34000, 48000, 64000, 85000, 100000, 120000, 140000, 165000, 195000, 225000, 265000, 305000, 355000]
const GIORNO = 1440
let n = 0

function nuovo(o: { gruppo?: PgGruppo[] } = {}) {
  const campagna = `crescita-${++n}`
  const giornale = new Giornale(':memory:')
  const gruppo = o.gruppo ?? [{ codice: 'PG-1', livello: 4, presente: true }, { codice: 'PG-2', livello: 4, presente: true }]
  const c = new Crescita({ file: ':memory:', giornale, soglie: SOGLIE, seme: 7, regole: regoleDallaPorta(ctx, campagna), gruppo: () => gruppo })
  return { c, giornale, campagna, gruppo }
}
const fatto = (x: Partial<FattoNuovo> & { genere: string; chi: string[] }): FattoNuovo => ({ quando: 60, origine: 'gioco', da: 'prova', ...x })

test('partenza: stesso seme stesso PNG; grado dall\'importanza o dal popolamento; Anziano e Prodigio dall\'età; i valori a mano restano', () => {
  const { c } = nuovo()
  const [a, b, d, e] = c.nasce([
    { codice: 'P-1', eta: 30, livello: 3, importanza: 'ruolo' },
    { codice: 'P-2', eta: 70, importanza: 'maggiore' },
    { codice: 'P-3', eta: 12, talento: true, importanza: 'contorno' },
    { codice: 'P-4', eta: 40, grado: 'comprimario', pe: 500 },
  ], 0)
  assert.equal(a.grado, 'importante')
  assert.equal(a.livello, 3)
  assert.ok(a.pe >= 900 && a.pe < 900 + 1800 * 0.5, 'PE dentro la prima metà della fascia (varietà 50%)')
  assert.equal(b.grado, 'principale')
  assert.ok(b.tag.some((t) => t.tag === 'anziano') && b.bloccato, 'oltre la mezza età: Anziano blocca la classe')
  assert.deepEqual(d.tag.map((t) => t.tag).sort(), ['prodigio', 'talento-naturale'])
  assert.equal(d.tetto, 1, 'Dormiente: fermo al livello attuale, anche col Talento')
  assert.equal(e.provenienzaGrado, 'mano')
  assert.equal(e.pe, 500)
  const altro = nuovo().c
  assert.deepEqual(altro.nasce([{ codice: 'P-1', eta: 30, livello: 3, importanza: 'ruolo' }], 0)[0], a, 'stesso seme e codice, stessa partenza')
  const villaggio = Array.from({ length: 400 }, (_, i) => ({ codice: `V-${i}`, eta: 30, abitantiLuogo: 400 }))
  const gradi = c.nasce(villaggio, 0).reduce<Record<string, number>>((x, p) => ({ ...x, [p.grado]: (x[p.grado] ?? 0) + 1 }), {})
  assert.ok(gradi.dormiente > 300 && gradi.comprimario > 25 && !gradi.principale, `borgo: soprattutto dormienti (${JSON.stringify(gradi)})`)
  assert.throws(() => c.nasce([{ codice: 'P-1', eta: 3 }], 0), /già nel motore/)
  assert.throws(() => c.nasce([{ codice: 'P 9', eta: 3 }], 0), /non valido/)
  assert.throws(() => c.nasce([{ codice: 'P-9', eta: 3, tratti: ['volante'] }], 0), /sconosciuto/)
})

test('scatti di storia: un nodo accaduto risveglia il dormiente e gli dà la spinta, da solo e dentro il tetto', () => {
  const { c, giornale } = nuovo()
  c.nasce([{ codice: 'OSTE', eta: 40, importanza: 'contorno' }], 0)
  const s = c.scriviScatto({ chi: ['OSTE'], cosa: { grado: 'comprimario', livelli: 1 }, quando: { fatto: { genere: 'nodo', dati: { nodo: 'figlia-salvata' } } }, nome: 'I PG salvano la figlia dell\'oste' }, 0)
  giornale.scrivi(fatto({ genere: 'nodo', chi: ['PG-1'], dati: { nodo: 'altro' } }))
  assert.equal(c.stato('OSTE')!.grado, 'dormiente', 'un altro nodo non lo tocca')
  giornale.scrivi(fatto({ genere: 'nodo', chi: ['PG-1'], dati: { nodo: 'figlia-salvata' } }))
  const o = c.stato('OSTE')!
  assert.equal(o.grado, 'comprimario')
  assert.equal(o.livello, 2)
  assert.deepEqual(c.contaPronti(), {}, 'la storia è un aggiornamento di stato: niente icona')
  assert.equal(c.scatti().find((x) => x.codice === s.codice)!.chiuso, true, 'una volta sola')
  assert.ok(giornale.leggi({ generi: ['crescita-grado', 'crescita-livello'] }).length === 2, 'la crescita scrive i suoi fatti sul giornale')
  c.scriviScatto({ chi: ['OSTE'], cosa: { livelli: 10 }, tetto: 4, quando: { fatto: { genere: 'nodo-grande' } } }, 0)
  giornale.scrivi(fatto({ genere: 'nodo-grande', chi: ['PG-1'] }))
  assert.equal(c.stato('OSTE')!.livello, 4, 'il tetto dello scatto ferma i livelli')
})

test('scene: Volto noto sale da solo, il salto di grado resta PRONTO con il perché; conferma e Annulla', () => {
  const { c, giornale } = nuovo()
  c.nasce([{ codice: 'GUARDIA', eta: 30, importanza: 'contorno' }], 0)
  giornale.scrivi(fatto({ genere: 'scena', chi: ['GUARDIA'], a: ['PG-1'] }))
  giornale.scrivi(fatto({ genere: 'ruolo-nodo', chi: ['GUARDIA'], a: ['PG-1'] }))
  const s = c.stato('GUARDIA')!
  assert.equal(s.tag.find((t) => t.tag === 'volto-noto')!.valore, 3)
  assert.equal(s.grado, 'dormiente', 'il grado non cambia da solo')
  assert.deepEqual(c.contaPronti(), { GUARDIA: 1 }, 'l\'icona sul PNG')
  const [p] = c.pronti('GUARDIA')
  assert.equal(p.tipo, 'scena')
  assert.match(p.perche[0], /Volto noto arrivato a 3/)
  const n = c.conferma({ png: 'GUARDIA' }, 100)!
  assert.equal(c.stato('GUARDIA')!.grado, 'comprimario')
  assert.deepEqual(c.contaPronti(), {})
  c.annulla(n)
  assert.equal(c.stato('GUARDIA')!.grado, 'dormiente')
  assert.deepEqual(c.contaPronti(), { GUARDIA: 1 }, 'annullata la conferma, lo scatto torna pronto')
  assert.equal(c.scarta({ png: 'GUARDIA' }), 1)
  assert.deepEqual(c.pronti(), [])
})

test('megaboost e Nemesi: la fuga dà Umiliato da sola, il megaboost aspetta; la Nemesi vale solo finché la stima resta ostile', () => {
  const { c, giornale, gruppo } = nuovo()
  c.nasce([{ codice: 'CAPO', eta: 35, livello: 5, importanza: 'ruolo', pe: 6500 }], 0)
  c.stimaAMano('CAPO', 'PG-1', 'Ostile')
  const f = giornale.scrivi(fatto({ genere: 'costretto-fuga', chi: ['CAPO'], a: ['PG-1', 'PG-2'] }))
  let s = c.stato('CAPO')!
  assert.ok(s.tag.some((t) => t.tag === 'umiliato' && t.scade === 60 + 90 * GIORNO))
  assert.ok(s.tag.some((t) => t.tag === 'nemesi' && t.su === 'PG-1' && t.vale))
  assert.ok(!s.tag.some((t) => t.tag === 'nemesi' && t.su === 'PG-2'), 'verso PG-2 la stima non è ostile')
  assert.equal(s.livello, 5)
  assert.deepEqual(c.pronti('CAPO').map((p) => p.tipo), ['megaboost'])
  assert.equal(c.pronti('CAPO')[0].anteprimaPe, 14000 - 6500, 'l\'anteprima dice cosa darebbe')
  c.conferma({ png: 'CAPO' }, 100)
  s = c.stato('CAPO')!
  assert.equal(s.livello, 6)
  assert.equal(s.tetto, 12, 'base: Importante 10 (più del PG al 4 +2), più Umiliato 2')
  assert.equal(s.moltiplicatore, 6, 'Umiliato ×3 e Nemesi ×2')
  gruppo[0].livello = 15
  assert.equal(c.stato('CAPO')!.tetto, 19, 'la Nemesi cresce col suo PG: base 15 + 2, più Umiliato 2')
  c.stimaAMano('CAPO', 'PG-1', 'Freddo')
  s = c.stato('CAPO')!
  assert.equal(s.tag.find((t) => t.tag === 'nemesi')!.vale, false, 'non più ostile: la Nemesi resta ma non vale')
  assert.equal(s.moltiplicatore, 3)
  assert.equal(s.tetto, 12, 'e il tetto torna quello del grado')
  giornale.annulla(f.codice, 'prova')
  s = c.stato('CAPO')!
  assert.ok(!s.tag.some((t) => t.tag === 'umiliato' || t.tag === 'nemesi'), 'annullato il fatto, via i suoi tag')
  assert.equal(s.tag.find((t) => t.tag === 'volto-noto')?.valore ?? 0, 0)
  assert.equal(s.livello, 6, 'quello che il master ha confermato resta, finché non annulla la conferma')
})

test('il tempo: ritmo di base pronto e sommato, scadenze, età che porta Anziano, cadenze; profilo «Tutto automatico»', () => {
  const { c, campagna } = nuovo()
  c.nasce([{ codice: 'FABBRO', eta: 44, livello: 4, importanza: 'ruolo', pe: 2700 }, { codice: 'ZIO', eta: 20, importanza: 'contorno' }], 0)
  c.tagAMano('FABBRO', 'temprato', true, 0)
  c.alTempo(0, 400 * GIORNO)
  const p = c.pronti('FABBRO').find((x) => x.tipo === 'ritmo')!
  assert.ok(p.perche.length >= 6, `ritmo ogni 60 giorni, più volte in 400 giorni (${p.perche.length})`)
  assert.equal(p.cosa.fascia, 5 * p.perche.length)
  assert.deepEqual(c.contaPronti(), { FABBRO: 1 }, 'un\'icona sola per tutto il ritmo; il dormiente non ha ritmo')
  const s = c.stato('FABBRO')!
  assert.ok(!s.tag.some((t) => t.tag === 'temprato'), 'Temprato è scaduto')
  assert.ok(s.eta >= 45 && s.tag.some((t) => t.tag === 'anziano'), 'compiuti 45 anni: Anziano')
  c.conferma({ png: 'FABBRO' }, 400 * GIORNO)
  assert.equal(c.stato('FABBRO')!.pe, 2700, 'Anziano blocca la classe: la conferma non dà niente')
  c.tagAMano('FABBRO', 'anziano', false, 400 * GIORNO)
  c.alTempo(400 * GIORNO, 600 * GIORNO)
  assert.ok(!c.stato('FABBRO')!.tag.some((t) => t.tag === 'anziano'), 'tolto a mano, l\'età non lo rimette')
  chiama(ctx, 'motore.profilo', { campagna, motore: 'crescita', blocco: 'conferma', profilo: 'conferma-niente' })
  const prima = c.stato('FABBRO')!.pe
  c.alTempo(600 * GIORNO, 700 * GIORNO)
  assert.ok(c.stato('FABBRO')!.pe > prima, 'con «Tutto automatico» il ritmo cresce da solo')
  c.scriviScatto({ chi: ['ZIO'], cosa: { grado: 'comprimario' }, quando: { ogniGiorni: 30 }, nome: 'Bottega migliorata' }, 700 * GIORNO)
  c.alTempo(700 * GIORNO, 740 * GIORNO)
  assert.equal(c.stato('ZIO')!.grado, 'comprimario')
})

test('le scelte a mano non bloccano la programmazione; «Torna all\'automatico»; la conservazione dei PE', () => {
  const { c, giornale } = nuovo()
  c.nasce([{ codice: 'MAGO', eta: 30, importanza: 'contorno', livello: 2 }], 0)
  c.ritocca('MAGO', { grado: 'comprimario', pe: 1000 }, 0)
  assert.equal(c.stato('MAGO')!.provenienzaGrado, 'mano')
  for (let i = 0; i < 8; i++) giornale.scrivi(fatto({ genere: 'scena', chi: ['MAGO'], a: ['PG-1'] }))
  c.conferma({ png: 'MAGO' }, 10)
  assert.equal(c.stato('MAGO')!.grado, 'importante', 'messo Comprimario a mano, Volto noto a 8 lo porta lo stesso a Importante')
  c.tornaAllAutomatico('MAGO', 'grado', 20)
  assert.equal(c.stato('MAGO')!.grado, 'dormiente')
  c.tornaAllAutomatico('MAGO', 'pe', 20)
  assert.equal(c.stato('MAGO')!.provenienzaGrado, 'automatico')
  const k = c.conti()
  assert.equal(k.pe, k.pe0 + k.registro, 'i PE di oggi = partenza + registro')
})

test('il motore sul banco: sonde verdi per un mese a 50 PNG, stesso seme stesso stato', () => {
  const giro = (seme: number) => gira({ dati: radice, campagna: `banco-${++n}`, ricetta: SCALE['50'], seme, scatti: 96 * 30, motori: [motoreCrescita()] })
  const a = giro(5), b = giro(5)
  assert.deepEqual(a.problemi, [])
  assert.equal(a.impronta, b.impronta)
  const d = a.distribuzioni.crescita
  assert.ok(d.gradi.dormiente > 0)
  assert.ok((d.attivita.confermati ?? 0) > 0, `il master del banco conferma degli scatti (${JSON.stringify(d.attivita)})`)
})
