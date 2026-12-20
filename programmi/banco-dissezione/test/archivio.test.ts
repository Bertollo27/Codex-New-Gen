// Prove dell'archivio (specifiche/001-fascicolo.md): sul disco vero, in una cartella temporanea.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui } from '../src/archivio/azioni.ts'
import { statoCatena, type DefCatena } from '../src/archivio/catena.ts'
import { ErroreBanco } from '../src/archivio/errori.ts'
import { sha256 } from '../src/archivio/firme.ts'
import type { Contesto } from '../src/archivio/fascicolo.ts'
import type { Fascicolo, StatoCatena } from '../src/forme/fascicolo.ts'

const nuovo = (catena?: DefCatena): Contesto => ({ dati: mkdtempSync(join(tmpdir(), 'banco-')), catena })
const az = <T>(ctx: Contesto, nome: string, dati?: unknown) => esegui(ctx, nome, dati) as T
const modello = (testo: string) => ({ impronta: sha256(testo), byte: testo.length })
const apri = (ctx: Contesto, nome: string, testo = 'harley') => az<{ fascicolo: Fascicolo; nuovo: boolean }>(ctx, 'banco.apri', { nome, ...modello(testo) })
const stato = (ctx: Contesto, codice: string, voce: string) => az<StatoCatena[]>(ctx, 'banco.catena', { codice }).find((s) => s.voce === voce)!.stato
const codiceErrore = (f: () => unknown) => { try { f() } catch (e) { assert.ok(e instanceof ErroreBanco, String(e)); return e.codice } assert.fail('nessun errore') }

test('lo stesso file con due nomi dà un solo fascicolo; due file diversi con lo stesso nome ne danno due', () => {
  const ctx = nuovo()
  const a = apri(ctx, 'Harley.glb'), b = apri(ctx, 'harley rinominata.glb')
  assert.equal(a.fascicolo.codice, b.fascicolo.codice)
  assert.ok(a.nuovo && !b.nuovo)
  assert.deepEqual(b.fascicolo.nomi, ['Harley.glb', 'harley rinominata.glb'])
  const c = apri(ctx, 'Harley.glb', 'un altro modello')
  assert.notEqual(c.fascicolo.codice, a.fascicolo.codice)
  assert.equal(az<unknown[]>(ctx, 'banco.elenco').length, 2)
})

test('un dato si salva una volta e si rilegge con la sua firma', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  assert.equal(stato(ctx, codice, 'pattern'), 'manca')
  const m = az<{ firma: string }>(ctx, 'banco.salva', { codice, voce: 'pattern', versione: '1', parametri: { k: 8 }, dati: { per: [1, 2, 3] } })
  assert.equal(stato(ctx, codice, 'pattern'), 'fatto')
  const l = az<{ firma: string; dati: unknown }>(ctx, 'banco.leggi', { codice, voce: 'pattern' })
  assert.equal(l.firma, m.firma); assert.deepEqual(l.dati, { per: [1, 2, 3] })
})

test('un ingresso cambiato rende «da rifare» tutto ciò che sta a valle', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'banco.salva', { codice, voce: 'pattern', versione: '1', dati: 1 })
  az(ctx, 'banco.salva', { codice, voce: 'margini', versione: '1', dati: 2 })
  assert.equal(stato(ctx, codice, 'margini'), 'fatto')
  az(ctx, 'banco.salva', { codice, voce: 'pattern', versione: '1', parametri: { k: 9 }, dati: 3 })
  assert.equal(stato(ctx, codice, 'margini'), 'da rifare')
})

test('caso limite: una versione nuova del calcolo rende «da rifare» il risultato vecchio', () => {
  const cat: DefCatena = { approvazioni: {}, voci: { pattern: { nome: 'Pattern', dopo: [], versione: '2' } } }
  const ctx = nuovo(cat); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'banco.salva', { codice, voce: 'pattern', versione: '1', dati: 0 })
  const s = az<StatoCatena[]>(ctx, 'banco.catena', { codice })[0]
  assert.equal(s.stato, 'da rifare'); assert.match(s.nota, /1 → 2/)
  az(ctx, 'banco.salva', { codice, voce: 'pattern', versione: '2', dati: 0 })
  assert.equal(stato(ctx, codice, 'pattern'), 'fatto')
})

test('cancello: senza approvazione non si salva; un ritocco dopo l\'approvazione la fa decadere', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'banco.salva', { codice, voce: 'scheletro', versione: '1', dati: { punti: 19 } })
  assert.equal(stato(ctx, codice, 'spezzato'), 'cancello')
  assert.equal(codiceErrore(() => az(ctx, 'banco.salva', { codice, voce: 'spezzato', versione: '1', dati: 0 })), 'BD-0007')
  az(ctx, 'banco.approva', { codice, approvazione: 'scheletro_ufficiale' })
  assert.equal(stato(ctx, codice, 'spezzato'), 'manca')
  az(ctx, 'banco.salva', { codice, voce: 'spezzato', versione: '1', dati: 0 })
  assert.equal(stato(ctx, codice, 'spezzato'), 'fatto')
  az(ctx, 'banco.salva', { codice, voce: 'scheletro', versione: '1', dati: { punti: 19, ritocco: true } })
  assert.equal(stato(ctx, codice, 'spezzato'), 'cancello')
  assert.equal(stato(ctx, codice, 'strati'), 'cancello')
})

test('errori: dati sbagliati, voce sconosciuta, ingresso mancante, fascicolo inesistente, azione sconosciuta', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  assert.equal(codiceErrore(() => az(ctx, 'banco.apri', { nome: 'x', impronta: 'corta', byte: 1 })), 'BD-0001')
  assert.equal(codiceErrore(() => az(ctx, 'banco.salva', { codice, voce: 'pattern', versione: '1' })), 'BD-0001')
  assert.equal(codiceErrore(() => az(ctx, 'banco.salva', { codice, voce: 'boh', versione: '1', dati: 0 })), 'BD-0005')
  assert.equal(codiceErrore(() => az(ctx, 'banco.salva', { codice, voce: 'margini', versione: '1', dati: 0 })), 'BD-0006')
  assert.equal(codiceErrore(() => az(ctx, 'banco.catena', { codice: 'bd-000000000000' })), 'BD-0002')
  assert.equal(codiceErrore(() => az(ctx, 'banco.nulla')), 'BD-0010')
})

test('fascicolo o analisi rotti sul disco: errore col codice, il resto non si perde', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'banco.salva', { codice, voce: 'pattern', versione: '1', dati: 1 })
  const fa = join(ctx.dati, 'fascicoli', codice, 'analisi', 'pattern.json')
  writeFileSync(fa, '{rotto')
  assert.equal(codiceErrore(() => az(ctx, 'banco.leggi', { codice, voce: 'pattern' })), 'BD-0008')
  const ff = join(ctx.dati, 'fascicoli', codice, 'fascicolo.json'), prima = readFileSync(ff, 'utf8')
  writeFileSync(ff, prima.slice(0, 20))
  assert.equal(codiceErrore(() => az(ctx, 'banco.catena', { codice })), 'BD-0003')
  assert.ok(existsSync(join(ctx.dati, 'fascicoli', codice, 'registro.jsonl')))
})

test('la firma scritta a mano che non torna si vede: «da rifare»', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'banco.salva', { codice, voce: 'pattern', versione: '1', dati: 1 })
  const ff = join(ctx.dati, 'fascicoli', codice, 'fascicolo.json'), x = JSON.parse(readFileSync(ff, 'utf8')) as Fascicolo
  x.voci.pattern.parametri = { truccato: true }; writeFileSync(ff, JSON.stringify(x))
  assert.equal(stato(ctx, codice, 'pattern'), 'da rifare')
})

test('la catena con un giro chiuso si rifiuta', () => {
  const x = { voci: {}, approvazioni: {} } as unknown as Fascicolo
  assert.throws(() => statoCatena(x, { approvazioni: {}, voci: { a: { nome: 'a', dopo: ['b'] }, b: { nome: 'b', dopo: ['a'] } } }), /giro chiuso/)
})

test('ponte col cantiere: il .banco.json di Bryvora entra ed esce uguale', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'BRYVORA — The Iron Bulwark.glb', 'bryvora').fascicolo
  const file = '/tmp/bryvora.banco.json'
  const j = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) as Record<string, unknown>
    : { formato: 'banco-analisi/1', modello: 'b.glb', chiave: 'b', quando: 'x', catena: [], foto: { punti: {} }, pattern: { k: 2 }, margini: { url: 'x' }, pezzi: { formato: 'pezzi/1', n: 3 } }
  const r = az<{ importate: string[] }>(ctx, 'banco.importa', { codice, json: j })
  assert.ok(r.importate.includes('pattern') && r.importate.includes('margini'))
  assert.equal(stato(ctx, codice, 'margini'), 'fatto')
  const e = az<Record<string, unknown>>(ctx, 'banco.esporta', { codice })
  for (const k of ['foto', 'pattern', 'margini', 'pezzi']) if (j[k] != null) assert.deepEqual(e[k], j[k], k)
  assert.equal(e.chiave, 'bryvora_the_iron_bulwark')
  assert.equal(codiceErrore(() => az(ctx, 'banco.importa', { codice, json: { formato: 'altro' } })), 'BD-0009')
  // il definitivo non si sovrascrive: una seconda importazione salta le voci già fatte
  assert.deepEqual(az<{ importate: string[] }>(ctx, 'banco.importa', { codice, json: j }).importate, [])
})

test('dati di un\'analisi cambiati a mano sul disco: si scopre, errore BD-0008', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'banco.salva', { codice, voce: 'pattern', versione: '1', dati: { k: 1 } })
  const fa = join(ctx.dati, 'fascicoli', codice, 'analisi', 'pattern.json'), a = JSON.parse(readFileSync(fa, 'utf8'))
  a.dati = { k: 2 }; writeFileSync(fa, JSON.stringify(a))
  assert.equal(codiceErrore(() => az(ctx, 'banco.leggi', { codice, voce: 'pattern' })), 'BD-0008')
})
