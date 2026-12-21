// Prove della base comune: sul disco vero, in cartelle temporanee, con una catena di prova (quella vera la dà ogni programma).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { azioniFascicolo, esegui } from '../src/azioni.ts'
import { statoCatena, type DefCatena } from '../src/catena.ts'
import { copiaCartella, scriviJson } from '../src/disco.ts'
import { ErroreComune } from '../src/errori.ts'
import type { Contesto } from '../src/fascicolo.ts'
import { codiceDaImpronta, jsonStabile, sha256 } from '../src/firme.ts'
import type { Fascicolo, StatoCatena } from '../src/forme.ts'
import { fileModello, incamera, restituisci } from '../src/libreria.ts'
import { rispondi } from '../src/risposta.ts'

const CATENA: DefCatena = {
  approvazioni: { base_ok: { nome: 'Base approvata', approva: 'base' } },
  voci: {
    base: { nome: 'Base', dopo: [] },
    pattern: { nome: 'Pattern', dopo: [] },
    margini: { nome: 'Margini', dopo: ['pattern'] },
    sopra: { nome: 'Sopra', dopo: ['base'], cancello: 'base_ok' },
    ancora: { nome: 'Ancora sopra', dopo: ['sopra'] },
  },
}
const cartella = (p: string) => mkdtempSync(join(tmpdir(), p))
const nuovo = (catena = CATENA): Contesto => ({ dati: cartella('comune-'), archivio: { prefisso: 'zz', formato: 'prova-fascicolo/1', catena } })
const AZ = azioniFascicolo('prova', 'zz')
const az = <T>(ctx: Contesto, nome: string, dati?: unknown) => esegui(AZ, ctx, nome, dati) as T
const apri = (ctx: Contesto, nome: string, testo = 'harley') => az<{ fascicolo: Fascicolo; nuovo: boolean }>(ctx, 'prova.apri', { nome, impronta: sha256(testo), byte: testo.length })
const stato = (ctx: Contesto, codice: string, voce: string) => az<StatoCatena[]>(ctx, 'prova.catena', { codice }).find((s) => s.voce === voce)!.stato
const codiceErrore = (f: () => unknown) => { try { f() } catch (e) { assert.ok(e instanceof ErroreComune, String(e)); return e.codice } assert.fail('nessun errore') }
const OPZ = { formati: ['glb'], maxByte: 1000 }

test('firme: JSON stabile, codice dall\'impronta col prefisso (bd di base)', () => {
  assert.equal(jsonStabile({ b: 1, a: [2, { d: 3, c: undefined }] }), '{"a":[2,{"d":3}],"b":1}')
  assert.equal(codiceDaImpronta('0123456789abcdef'), 'bd-0123456789ab')
  assert.equal(codiceDaImpronta('0123456789abcdef', 'bp'), 'bp-0123456789ab')
})

test('lo stesso file con due nomi dà un solo fascicolo; due file diversi con lo stesso nome ne danno due', () => {
  const ctx = nuovo()
  const a = apri(ctx, 'Harley.glb'), b = apri(ctx, 'harley rinominata.glb')
  assert.equal(a.fascicolo.codice, b.fascicolo.codice); assert.match(a.fascicolo.codice, /^zz-/)
  assert.equal(a.fascicolo.formato, 'prova-fascicolo/1')
  assert.ok(a.nuovo && !b.nuovo)
  assert.deepEqual(b.fascicolo.nomi, ['Harley.glb', 'harley rinominata.glb'])
  assert.notEqual(apri(ctx, 'Harley.glb', 'un altro').fascicolo.codice, a.fascicolo.codice)
  assert.equal(az<unknown[]>(ctx, 'prova.elenco').length, 2)
})

test('storico: ogni salvataggio tiene la versione di prima; annulla torna indietro una alla volta, anche dopo una chiusura', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  for (let i = 1; i <= 3; i++) az(ctx, 'prova.salva', { codice, voce: 'pattern', versione: '1', dati: { giro: i } })
  assert.equal(az<number>(ctx, 'prova.storico', { codice, voce: 'pattern' }), 2)
  az(ctx, 'prova.salva', { codice, voce: 'pattern', versione: '1', dati: { giro: 3 } })   // identico: non va nello storico
  assert.equal(az<number>(ctx, 'prova.storico', { codice, voce: 'pattern' }), 2)
  const r = az<{ restano: number }>(ctx, 'prova.annulla', { codice, voce: 'pattern' })
  assert.equal(r.restano, 1); assert.deepEqual(az<{ dati: unknown }>(ctx, 'prova.leggi', { codice, voce: 'pattern' }).dati, { giro: 2 })
  // un contesto nuovo (il programma riaperto) ritrova lo storico sul disco
  const ctx2 = { ...ctx }
  az(ctx2, 'prova.annulla', { codice, voce: 'pattern' }); assert.deepEqual(az<{ dati: unknown }>(ctx2, 'prova.leggi', { codice, voce: 'pattern' }).dati, { giro: 1 })
  assert.equal(stato(ctx2, codice, 'pattern'), 'fatto')
  assert.throws(() => az(ctx2, 'prova.annulla', { codice, voce: 'pattern' }), (e: unknown) => e instanceof ErroreComune && e.codice === 'BC-0013')
  // ↷ ripeti: tornano avanti una alla volta, l'annulla dice quante se ne possono ripetere
  const p1 = az<{ restano: number; ripeti: number }>(ctx2, 'prova.ripeti', { codice, voce: 'pattern' })
  assert.deepEqual([p1.restano, p1.ripeti], [1, 1]); assert.deepEqual(az<{ dati: unknown }>(ctx2, 'prova.leggi', { codice, voce: 'pattern' }).dati, { giro: 2 })
  az(ctx2, 'prova.ripeti', { codice, voce: 'pattern' }); assert.deepEqual(az<{ dati: unknown }>(ctx2, 'prova.leggi', { codice, voce: 'pattern' }).dati, { giro: 3 })
  assert.throws(() => az(ctx2, 'prova.ripeti', { codice, voce: 'pattern' }), (e: unknown) => e instanceof ErroreComune && e.codice === 'BC-0013')
  assert.equal(az<{ ripeti: number }>(ctx2, 'prova.annulla', { codice, voce: 'pattern' }).ripeti, 1)
  az(ctx2, 'prova.salva', { codice, voce: 'pattern', versione: '1', dati: { giro: 'nuovo' } })
  assert.throws(() => az(ctx2, 'prova.ripeti', { codice, voce: 'pattern' }), (e: unknown) => e instanceof ErroreComune && e.codice === 'BC-0013')
  // se ne tengono al massimo STORICO
  for (let i = 0; i < 25; i++) az(ctx, 'prova.salva', { codice, voce: 'pattern', versione: '1', dati: { n: i } })
  assert.equal(az<number>(ctx, 'prova.storico', { codice, voce: 'pattern' }), 20)
})

test('un dato si salva una volta e si rilegge con la sua firma; un ingresso cambiato rende «da rifare» la valle', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  assert.equal(stato(ctx, codice, 'pattern'), 'manca')
  const m = az<{ firma: string }>(ctx, 'prova.salva', { codice, voce: 'pattern', versione: '1', parametri: { k: 8 }, dati: { per: [1, 2, 3] } })
  const l = az<{ firma: string; dati: unknown }>(ctx, 'prova.leggi', { codice, voce: 'pattern' })
  assert.equal(l.firma, m.firma); assert.deepEqual(l.dati, { per: [1, 2, 3] })
  az(ctx, 'prova.salva', { codice, voce: 'margini', versione: '1', dati: 2 })
  assert.equal(stato(ctx, codice, 'margini'), 'fatto')
  az(ctx, 'prova.salva', { codice, voce: 'pattern', versione: '1', dati: 3 })   // ritocco: stessi parametri, dati diversi
  assert.equal(stato(ctx, codice, 'margini'), 'da rifare')
})

test('caso limite: una versione nuova del calcolo rende «da rifare» il risultato vecchio', () => {
  const ctx = nuovo({ approvazioni: {}, voci: { pattern: { nome: 'Pattern', dopo: [], versione: '2' } } }); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'prova.salva', { codice, voce: 'pattern', versione: '1', dati: 0 })
  const s = az<StatoCatena[]>(ctx, 'prova.catena', { codice })[0]
  assert.equal(s.stato, 'da rifare'); assert.match(s.nota, /1 → 2/)
})

test('cancello: senza approvazione non si salva; un ritocco dopo l\'approvazione la fa decadere', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'prova.salva', { codice, voce: 'base', versione: '1', dati: { punti: 19 } })
  assert.equal(stato(ctx, codice, 'sopra'), 'cancello')
  assert.equal(codiceErrore(() => az(ctx, 'prova.salva', { codice, voce: 'sopra', versione: '1', dati: 0 })), 'BC-0007')
  az(ctx, 'prova.approva', { codice, approvazione: 'base_ok' })
  az(ctx, 'prova.salva', { codice, voce: 'sopra', versione: '1', dati: 0 })
  az(ctx, 'prova.salva', { codice, voce: 'ancora', versione: '1', dati: 0 })
  assert.equal(stato(ctx, codice, 'ancora'), 'fatto')
  az(ctx, 'prova.salva', { codice, voce: 'base', versione: '1', dati: { punti: 19, ritocco: true } })
  assert.equal(stato(ctx, codice, 'sopra'), 'cancello')
  assert.equal(stato(ctx, codice, 'ancora'), 'da rifare')
})

test('errori: dati sbagliati, voce sconosciuta, ingresso mancante, fascicolo inesistente, azione sconosciuta', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  assert.equal(codiceErrore(() => az(ctx, 'prova.apri', { nome: 'x', impronta: 'corta', byte: 1 })), 'BC-0001')
  assert.equal(codiceErrore(() => az(ctx, 'prova.salva', { codice, voce: 'pattern', versione: '1' })), 'BC-0001')
  assert.equal(codiceErrore(() => az(ctx, 'prova.salva', { codice, voce: 'boh', versione: '1', dati: 0 })), 'BC-0005')
  assert.equal(codiceErrore(() => az(ctx, 'prova.salva', { codice, voce: 'margini', versione: '1', dati: 0 })), 'BC-0006')
  assert.equal(codiceErrore(() => az(ctx, 'prova.catena', { codice: 'zz-000000000000' })), 'BC-0002')
  assert.equal(codiceErrore(() => az(ctx, 'prova.catena', { codice: 'bd-000000000000' })), 'BC-0001')
  assert.equal(codiceErrore(() => az(ctx, 'prova.nulla')), 'BC-0009')
  assert.equal(codiceErrore(() => az(ctx, 'toString')), 'BC-0009')
})

test('fascicolo o analisi rotti o cambiati a mano: errore col codice, firma truccata = «da rifare»', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'prova.salva', { codice, voce: 'pattern', versione: '1', dati: { k: 1 } })
  const fa = join(ctx.dati, 'fascicoli', codice, 'analisi', 'pattern.json'), a = JSON.parse(readFileSync(fa, 'utf8'))
  a.dati = { k: 2 }; writeFileSync(fa, JSON.stringify(a))
  assert.equal(codiceErrore(() => az(ctx, 'prova.leggi', { codice, voce: 'pattern' })), 'BC-0008')
  writeFileSync(fa, '{rotto')
  assert.equal(codiceErrore(() => az(ctx, 'prova.leggi', { codice, voce: 'pattern' })), 'BC-0008')
  const ff = join(ctx.dati, 'fascicoli', codice, 'fascicolo.json'), x = JSON.parse(readFileSync(ff, 'utf8')) as Fascicolo
  x.voci.pattern.parametri = { truccato: true }; writeFileSync(ff, JSON.stringify(x))
  assert.equal(stato(ctx, codice, 'pattern'), 'da rifare')
  writeFileSync(ff, '{rotto')
  assert.equal(codiceErrore(() => az(ctx, 'prova.catena', { codice })), 'BC-0003')
  assert.ok(existsSync(join(ctx.dati, 'fascicoli', codice, 'registro.jsonl')))
})

test('la catena con un giro chiuso si rifiuta', () => {
  const x = { voci: {}, approvazioni: {} } as unknown as Fascicolo
  assert.throws(() => statoCatena(x, { approvazioni: {}, voci: { a: { nome: 'a', dopo: ['b'] }, b: { nome: 'b', dopo: ['a'] } } }), /giro chiuso/)
})

test('libreria: il file entra (l\'originale lascia la cartella), il doppione resta, restituisci lo rimette', () => {
  const ctx = nuovo(), dir = cartella('origine-'), f = join(dir, 'h.glb'), doppio = join(cartella('o-'), 'copia.glb')
  writeFileSync(f, 'uguale'); writeFileSync(doppio, 'uguale'); writeFileSync(join(dir, 'h.note'), 'nota')
  const r = incamera(ctx, f, { ...OPZ, accanto: (p) => [{ file: p.replace(/\.glb$/, '.note'), sotto: 'extra' }] })
  assert.ok(!existsSync(f) && !existsSync(join(dir, 'h.note')))
  assert.equal(readFileSync(fileModello(ctx, r.fascicolo.codice), 'utf8'), 'uguale')
  assert.equal(r.accanto.length, 1); assert.equal(readFileSync(r.accanto[0], 'utf8'), 'nota')
  const d = incamera(ctx, doppio, OPZ)
  assert.ok(d.giaDentro && existsSync(doppio))
  restituisci(ctx, r.fascicolo.codice)
  assert.equal(readFileSync(f, 'utf8'), 'uguale')
  assert.equal(codiceErrore(() => fileModello(ctx, r.fascicolo.codice)), 'BC-0010')
})

test('libreria, errori: formato, file assente, troppo grande, restituzione su un file già presente', () => {
  const ctx = nuovo(), dir = cartella('origine-')
  writeFileSync(join(dir, 'x.txt'), 'x')
  assert.equal(codiceErrore(() => incamera(ctx, join(dir, 'x.txt'), OPZ)), 'BC-0001')
  assert.equal(codiceErrore(() => incamera(ctx, join(dir, 'manca.glb'), OPZ)), 'BC-0010')
  writeFileSync(join(dir, 'grande.glb'), 'x'.repeat(2000))
  assert.equal(codiceErrore(() => incamera(ctx, join(dir, 'grande.glb'), OPZ)), 'BC-0001')
  writeFileSync(join(dir, 'h.glb'), 'h')
  const { fascicolo } = incamera(ctx, join(dir, 'h.glb'), OPZ)
  writeFileSync(join(dir, 'h.glb'), 'un altro file con lo stesso nome')
  assert.equal(codiceErrore(() => restituisci(ctx, fascicolo.codice)), 'BC-0012')
  assert.ok(existsSync(fileModello(ctx, fascicolo.codice)))
})

test('copia di una cartella intera: l\'originale resta, la destinazione esistente si rifiuta', () => {
  const da = cartella('pacchetto-'), a = join(cartella('stili-'), 'STL-0001', 'v1')
  mkdirSync(join(da, 'trame')); writeFileSync(join(da, 'stile.json'), '{}'); writeFileSync(join(da, 'trame', 'carta.png'), 'png')
  assert.deepEqual(copiaCartella(da, a), ['stile.json', 'trame/carta.png'])
  assert.equal(readFileSync(join(a, 'trame', 'carta.png'), 'utf8'), 'png')
  assert.ok(existsSync(join(da, 'stile.json')))
  assert.equal(codiceErrore(() => copiaCartella(da, a)), 'BC-0012')
  assert.equal(codiceErrore(() => copiaCartella(join(da, 'manca'), join(a, 'x'))), 'BC-0010')
})

test('risposte: risultato, errore col codice, errore imprevisto col codice interno del programma', () => {
  assert.deepEqual(rispondi(() => 3, 'BP-0001'), { ok: true, valore: 3 })
  assert.deepEqual(rispondi(() => { throw new ErroreComune('no', 'BC-0001') }, 'BP-0001'), { ok: false, codice: 'BC-0001', messaggio: 'no' })
  const err = console.error; console.error = () => {}
  try { assert.equal(rispondi(() => { throw new Error('boh') }, 'BP-0001').ok === false && (rispondi(() => { throw new Error('boh') }, 'BP-0001') as { codice: string }).codice, 'BP-0001') } finally { console.error = err }
  assert.throws(() => new ErroreComune('x', 'sbagliato'), /malformato/)
  const f = join(cartella('json-'), 'a', 'b.json'); scriviJson(f, { a: 1 }); assert.equal(readFileSync(f, 'utf8'), '{"a":1}')
})

test('lavoro mai perso: a monte «da rifare» si salva lo stesso (resta da rifare); i dati del ponte valgono come fatti', () => {
  const C: DefCatena = { approvazioni: {}, voci: { foto: { nome: 'Foto', dopo: [], versione: '2' }, punti: { nome: 'Punti', dopo: ['foto'], versione: '1' } } }
  const ctx = nuovo(C); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'prova.salva', { codice, voce: 'foto', versione: '1', dati: 1 })            // calcolo vecchio: da rifare
  assert.equal(stato(ctx, codice, 'foto'), 'da rifare')
  az(ctx, 'prova.salva', { codice, voce: 'punti', versione: '1', dati: { a: 1 } })    // si salva lo stesso
  assert.equal(stato(ctx, codice, 'punti'), 'da rifare')
  const ctx2 = nuovo({ ...C, ponte: ['cantiere'] }); const c2 = apri(ctx2, 'h.glb').fascicolo.codice
  az(ctx2, 'prova.salva', { codice: c2, voce: 'foto', versione: 'cantiere', dati: 1 })
  assert.equal(stato(ctx2, c2, 'foto'), 'fatto')
  az(ctx2, 'prova.salva', { codice: c2, voce: 'punti', versione: '1', dati: { a: 1 } })
  assert.equal(stato(ctx2, c2, 'punti'), 'fatto')
})
