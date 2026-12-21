// Prove dell'archivio del Banco (specifiche/001-fascicolo.md): la catena vera del Banco e il ponte col cantiere, sul
// disco vero. Il motore (firme, fascicolo, cancelli, errori) è provato nella base comune: ../comune/test/.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { ordine } from '../../comune/src/catena.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { CATENA, contesto } from '../src/archivio/archivio.ts'
import { AZIONI, esegui } from '../src/archivio/azioni.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import type { Contesto } from '../../comune/src/fascicolo.ts'
import type { Fascicolo, StatoCatena } from '../src/forme/fascicolo.ts'

const nuovo = (): Contesto => contesto(mkdtempSync(join(tmpdir(), 'banco-')))
const az = <T>(ctx: Contesto, nome: string, dati?: unknown) => esegui(ctx, nome, dati) as T
const apri = (ctx: Contesto, nome: string, testo = 'harley') => az<{ fascicolo: Fascicolo; nuovo: boolean }>(ctx, 'banco.apri', { nome, impronta: sha256(testo), byte: testo.length })
const stato = (ctx: Contesto, codice: string, voce: string) => az<StatoCatena[]>(ctx, 'banco.catena', { codice }).find((s) => s.voce === voce)!.stato
const codiceErrore = (f: () => unknown) => { try { f() } catch (e) { assert.ok(e instanceof ErroreComune, String(e)); return e.codice } assert.fail('nessun errore') }

test('il fascicolo del Banco: codice bd-, formato banco-fascicolo/1, tutte le azioni banco.*', () => {
  const ctx = nuovo(), { fascicolo } = apri(ctx, 'h.glb')
  assert.match(fascicolo.codice, /^bd-[0-9a-f]{12}$/); assert.equal(fascicolo.formato, 'banco-fascicolo/1')
  assert.deepEqual(Object.keys(AZIONI).sort(), ['banco.annulla', 'banco.ripeti', 'banco.approva', 'banco.apri', 'banco.bambola', 'banco.bozza', 'banco.bozza-leggi', 'banco.storico', 'banco.catena', 'banco.colore', 'banco.elenco', 'banco.esporta', 'banco.famiglie', 'banco.importa', 'banco.leggi', 'banco.pieghe', 'banco.restituisci', 'banco.riferimenti', 'banco.riferimento', 'banco.salva', 'banco.scheletro', 'banco.scheletro-segnato', 'banco.spezzato', 'banco.strati', 'banco.gusci', 'banco.pelle', 'banco.livelli', 'banco.misure'].sort())
  assert.equal(ordine(CATENA).length, Object.keys(CATENA.voci).length)
})

test('la catena del Banco: spezzato dietro scheletro e bambola e lo scheletro ufficiale, strati dietro il manichino', () => {
  const ctx = nuovo(); const { codice } = apri(ctx, 'h.glb').fascicolo
  az(ctx, 'banco.salva', { codice, voce: 'scheletro_foto', versione: '1', dati: { punti: 19 } })
  az(ctx, 'banco.salva', { codice, voce: 'scheletro', versione: '1', dati: { punti: 19 } })
  az(ctx, 'banco.salva', { codice, voce: 'bambola', versione: '1', dati: { rif: 'RIF-0001-v1' } })
  assert.equal(stato(ctx, codice, 'spezzato'), 'cancello')
  assert.equal(codiceErrore(() => az(ctx, 'banco.salva', { codice, voce: 'spezzato', versione: '1', dati: 0 })), 'BC-0007')
  az(ctx, 'banco.approva', { codice, approvazione: 'scheletro_ufficiale' })
  az(ctx, 'banco.salva', { codice, voce: 'spezzato', versione: '1', dati: 0 })
  assert.equal(stato(ctx, codice, 'spezzato'), 'fatto')
  assert.equal(stato(ctx, codice, 'strati'), 'cancello')
  az(ctx, 'banco.salva', { codice, voce: 'scheletro', versione: '1', dati: { punti: 19, ritocco: true } })
  assert.equal(stato(ctx, codice, 'spezzato'), 'cancello')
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

test('bozza: la scelta a metà si scrive, si rilegge dopo una riapertura e si toglie; nomi sbagliati e bozze rotte non bloccano', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-bozza-'))), { codice } = az<{ fascicolo: { codice: string } }>(ctx, 'banco.apri', { nome: 'h.glb', impronta: 'a'.repeat(64), byte: 1 }).fascicolo
  assert.equal(az(ctx, 'banco.bozza-leggi', { codice, nome: 'scelta_colore' }), null)
  az(ctx, 'banco.bozza', { codice, nome: 'scelta_colore', dati: { punti: 4, scelta: 'AQ==' } })
  assert.deepEqual(az(contesto(ctx.dati), 'banco.bozza-leggi', { codice, nome: 'scelta_colore' }), { punti: 4, scelta: 'AQ==' })
  az(ctx, 'banco.bozza', { codice, nome: 'scelta_colore', dati: null })
  assert.equal(az(ctx, 'banco.bozza-leggi', { codice, nome: 'scelta_colore' }), null)
  assert.throws(() => az(ctx, 'banco.bozza', { codice, nome: '../fuori', dati: 1 }), /nome non valido/)
})

test('livelli: il .glb a livelli va accanto al posto d\'origine del modello, col nome <nome>.livelli.glb; file non .glb rifiutati', () => {
  const ctx = nuovo(), { fascicolo } = apri(ctx, 'Vulkaros.glb'), codice = fascicolo.codice
  // senza modello incamerato non c'è un posto d'origine
  assert.equal(codiceErrore(() => az(ctx, 'banco.livelli', { codice, byte: new Uint8Array(24), pezzi: 1 })), 'BC-0010')
  const dir = mkdtempSync(join(tmpdir(), 'banco-origine-')), origine = join(dir, 'Vulkaros.glb')
  const f = JSON.parse(readFileSync(join(ctx.dati, 'fascicoli', codice, 'fascicolo.json'), 'utf8'))
  f.modello = { file: 'Vulkaros.glb', compagni: [], origine, quando: '2026-12-21T16:00:00' }
  writeFileSync(join(ctx.dati, 'fascicoli', codice, 'fascicolo.json'), JSON.stringify(f))
  const glb = new Uint8Array(32); glb.set([0x67, 0x6c, 0x54, 0x46, 2, 0, 0, 0])
  const r = az<{ percorso: string; byte: number }>(ctx, 'banco.livelli', { codice, byte: glb, pezzi: 3 })
  assert.equal(r.percorso, join(dir, 'Vulkaros.livelli.glb')); assert.equal(r.byte, 32)
  assert.deepEqual(new Uint8Array(readFileSync(r.percorso)), glb)
  assert.equal(codiceErrore(() => az(ctx, 'banco.livelli', { codice, byte: new Uint8Array(32), pezzi: 3 })), 'BC-0001')
  assert.equal(codiceErrore(() => az(ctx, 'banco.livelli', { codice, byte: 'glTF', pezzi: 3 })), 'BC-0001')
})
