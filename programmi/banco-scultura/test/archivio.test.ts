// Prove dell'archivio, delle azioni e delle regole dello scultore, su cartelle temporanee vere.
import assert from 'node:assert/strict'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { test } from 'node:test'
import type { Messaggio, Scultura, Versione } from '../src/forme/ricetta.ts'
import { esegui } from '../src/laboratorio/azioni.ts'
import { leggi } from '../src/laboratorio/regole.ts'
import { busto, codiceErrore, nuovo } from './aiuto.ts'

type Risposta = { messaggio: Messaggio; risposta: Messaggio; versione?: number }

test('una scultura nuova ha codice fisso, v1 dello scultore e chat vuota; i codici crescono', () => {
  const ctx = nuovo(), s = esegui(ctx, 'scultura.nuova', { ricetta: busto() }) as { codice: string }
  assert.equal(s.codice, 'SCU-0001')
  assert.equal((esegui(ctx, 'scultura.nuova', { ricetta: busto(), nome: 'Secondo' }) as { codice: string }).codice, 'SCU-0002')
  const a = esegui(ctx, 'scultura.apri', { codice: 'SCU-0001' }) as { versioni: Versione[]; chat: Messaggio[] }
  assert.equal(a.versioni.length, 1); assert.equal(a.versioni[0].da, 'scultore'); assert.deepEqual(a.chat, [])
  assert.ok(existsSync(join(ctx.dati, 'registro.jsonl')))
})

test('ricette e ritocchi sbagliati non entrano (BS-0001, BS-0003, BS-0006, BS-0004, BC-0009)', () => {
  const ctx = nuovo()
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.nuova', { ricetta: { formato: 'altro' } })), 'BS-0001')
  const r = busto(); r.masse.push(structuredClone(r.masse[0]))
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.nuova', { ricetta: r })), 'BS-0003')
  esegui(ctx, 'scultura.nuova', { ricetta: busto() })
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.salvaVersione', { codice: 'SCU-0001', da: 'nico', ricetta: busto(), tratti: [[{ t: 'martello', p: [0, 0, 0], r: 0.01, f: 1 }]] })), 'BS-0006')
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.apri', { codice: 'SCU-0099' })), 'BS-0004')
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.cancella', {})), 'BC-0009')
})

test('le versioni si aggiungono e non si riscrivono; annullare lascia il file', () => {
  const ctx = nuovo(); esegui(ctx, 'scultura.nuova', { ricetta: busto() })
  const v = esegui(ctx, 'scultura.salvaVersione', { codice: 'SCU-0001', da: 'nico', nota: 'prova', ricetta: busto(), tratti: [[{ t: 'gonfia', p: [0.1, -0.1, 0.4], r: 0.02, f: 0.5 }]] }) as Versione
  assert.equal(v.n, 2)
  esegui(ctx, 'scultura.annullaVersione', { codice: 'SCU-0001', n: 2 })
  const a = esegui(ctx, 'scultura.apri', { codice: 'SCU-0001' }) as { versioni: Versione[] }
  assert.equal(a.versioni.length, 2); assert.equal(a.versioni[1].annullata, true); assert.equal(a.versioni[1].tratti.length, 1)
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.annullaVersione', { codice: 'SCU-0001', n: 1 })), 'BS-0005')
})

test('le tre correzioni di Nico del 21/12 diventano proposte dello scultore', () => {
  const ctx = nuovo(); esegui(ctx, 'scultura.nuova', { ricetta: busto() })
  const pett = esegui(ctx, 'scultura.scrivi', { codice: 'SCU-0001', base: 1, testo: 'pettorali più abbondanti' }) as Risposta
  assert.equal(pett.versione, 2); assert.equal(pett.risposta.proposta, 2); assert.ok(pett.risposta.lista!.some((x) => x.startsWith('Pettorale')))
  const add = esegui(ctx, 'scultura.scrivi', { codice: 'SCU-0001', base: 2, testo: 'stendi gli addominali verso i dorsali' }) as Risposta
  assert.equal(add.versione, 3); assert.ok(add.risposta.lista!.some((x) => x.startsWith('Addominale')))
  const am = esegui(ctx, 'scultura.scrivi', { codice: 'SCU-0001', base: 3, testo: 'amalgama il pettorale verso ascella e spalla' }) as Risposta
  assert.equal(am.versione, 4); assert.ok(am.risposta.lista!.some((x) => /Deltoide.*raccordo/.test(x)))
})

test('quello che le regole non capiscono va a Claude; gli esiti si segnano', () => {
  const ctx = nuovo(); esegui(ctx, 'scultura.nuova', { ricetta: busto() })
  const r = esegui(ctx, 'scultura.scrivi', { codice: 'SCU-0001', base: 1, testo: 'rendilo più eroico' }) as Risposta
  assert.equal(r.versione, undefined)
  const chat = JSON.parse(readFileSync(join(ctx.dati, 'sculture', 'SCU-0001', 'chat.json'), 'utf8')) as Messaggio[]
  assert.equal(chat[0].perClaude, true); assert.equal(chat[1].chi, 'regole')
  const p = esegui(ctx, 'scultura.scrivi', { codice: 'SCU-0001', base: 1, testo: 'gonfia qui', punto: [0.09, -0.13, 0.4], masse: ['pett'] }) as Risposta
  assert.equal(p.messaggio.pin, 1)
  esegui(ctx, 'scultura.esito', { codice: 'SCU-0001', id: p.risposta.id, esito: 'Annullata' })
  const a = esegui(ctx, 'scultura.apri', { codice: 'SCU-0001' }) as { versioni: Versione[] }
  assert.equal(a.versioni[p.versione! - 1].annullata, true)
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.scrivi', { codice: 'SCU-0001', base: 1, testo: '  ' })), 'BS-0007')
})

test('le regole leggono i nomi dalla ricetta, non dal programma', () => {
  const r = busto(); for (const m of r.masse) delete m.parole
  const l = leggi({ testo: 'pettorali più abbondanti' }, r)
  assert.ok(!('verbo' in l))
})

test('un archivio rotto sul disco dà BS-0008, non un errore senza codice', () => {
  const ctx = nuovo(); esegui(ctx, 'scultura.nuova', { ricetta: busto() })
  writeFileSync(join(ctx.dati, 'sculture', 'SCU-0001', 'chat.json'), '{rotto')
  assert.equal(codiceErrore(() => esegui(ctx, 'scultura.apri', { codice: 'SCU-0001' })), 'BS-0008')
})

test('una scultura archiviata non compare più nel banco, i file restano e il codice non si riusa', () => {
  const ctx = nuovo()
  const a = esegui(ctx, 'scultura.nuova', { ricetta: JSON.parse(readFileSync(new URL('../esempi/busto.json', import.meta.url), 'utf8')) }) as Scultura
  esegui(ctx, 'scultura.archivia', { codice: a.codice })
  assert.deepEqual(esegui(ctx, 'scultura.elenco'), [])
  assert.equal((esegui(ctx, 'scultura.apri', { codice: a.codice }) as { scultura: Scultura }).scultura.archiviata, true)
  const b = esegui(ctx, 'scultura.nuova', { ricetta: JSON.parse(readFileSync(new URL('../esempi/busto.json', import.meta.url), 'utf8')) }) as Scultura
  assert.notEqual(b.codice, a.codice)
  esegui(ctx, 'scultura.archivia', { codice: a.codice, archiviata: false })
  assert.equal((esegui(ctx, 'scultura.elenco') as Scultura[]).length, 2)
  esegui(ctx, 'tavolo.scultura', { tavolo: 'TAV-0001', codice: b.codice })
  assert.equal((esegui(ctx, 'tavolo.scultura', { tavolo: 'TAV-0001', codice: null }) as { scultura?: string }).scultura, undefined)
})
