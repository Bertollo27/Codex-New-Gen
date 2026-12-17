// Il NUCLEO COMUNE DEI MOTORI: matrioska con profili, ritocchi della campagna, della scheda e del tavolo, registro con Annulla.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui, eseguiDa } from '../server/azioni/indice.ts'
import { campagna, chiudiCampagne } from '../server/db/campagna.ts'
import { registraMotore, registraScadenza, regola } from '../server/nucleo/motori.ts'
import type { Entita, EsitoAnnulla, RegoleMotore, VoceRegistroMotori } from '../condiviso/tipi.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-nucleo-'))
after(() => { chiudiCampagne(); rmSync(radice, { recursive: true, force: true }) })

// un motore di prova, neutro: due blocchi, due profili predefiniti
registraMotore({
  id: 'prova', nome: 'Motore di prova', famiglia: 'simulazione',
  albero: { _nome: 'Prova', scatti: { _nome: 'Scatti', minuti: 15, conferma: true }, meteo: { intensita: 50, tipo: 'sereno' } },
  profili: [
    { codice: 'leggero', nome: 'Leggero', blocco: '', valori: { 'scatti.minuti': 30, 'meteo.intensita': 20 } },
    { codice: 'tempesta', nome: 'Tempesta', blocco: 'meteo', valori: { 'meteo.intensita': 90, 'meteo.tipo': 'temporale' } },
  ],
})
let scena: string | null = 'scena-1'
registraScadenza('scena', () => scena)

let n = 0
const nuova = () => `c${++n}`
const fai = async <T>(c: string, nome: string, dati: Record<string, unknown> = {}) => await esegui({ dati: radice }, nome, { campagna: c, motore: 'prova', ...dati }) as T

test('un motore si iscrive solo con profili coerenti con il suo albero', () => {
  assert.throws(() => registraMotore({ id: 'rotto', nome: 'R', famiglia: 'regole', albero: { a: 1 }, profili: [{ codice: 'x', nome: 'X', blocco: '', valori: { a: 'uno' } }] }), /tipo number/)
  assert.throws(() => registraMotore({ id: 'rotto2', nome: 'R', famiglia: 'regole', albero: { a: { b: 1 }, c: 2 }, profili: [{ codice: 'x', nome: 'X', blocco: 'a', valori: { c: 3 } }] }), /fuori dal blocco/)
  assert.throws(() => registraMotore({ id: 'prova', nome: 'P', famiglia: 'regole', albero: {} }), /già iscritto/)
})

test('matrioska: base, profilo di tutto il motore, profilo di un blocco, ritocco della campagna, ognuno con la sua origine', async () => {
  const c = nuova()
  let r = await fai<RegoleMotore>(c, 'motore.regole')
  assert.deepEqual(r.valori, { 'scatti.minuti': 15, 'scatti.conferma': true, 'meteo.intensita': 50, 'meteo.tipo': 'sereno' })
  assert.equal(r.etichette.scatti, 'Scatti')
  r = await fai(c, 'motore.profilo', { blocco: '', profilo: 'leggero' })
  r = await fai(c, 'motore.profilo', { blocco: 'meteo', profilo: 'tempesta' })
  assert.deepEqual(r.valori, { 'scatti.minuti': 30, 'scatti.conferma': true, 'meteo.intensita': 90, 'meteo.tipo': 'temporale' })
  assert.deepEqual(r.origine, { 'scatti.minuti': 'profilo:leggero', 'scatti.conferma': 'base', 'meteo.intensita': 'profilo:tempesta', 'meteo.tipo': 'profilo:tempesta' })
  r = await fai(c, 'motore.ritocca', { percorso: 'meteo.intensita', valore: 70 })
  assert.equal(r.valori['meteo.intensita'], 70); assert.equal(r.origine['meteo.intensita'], 'campagna')
  // il selettore del blocco più grande cambia tutto il contenuto: via la tempesta e il ritocco
  r = await fai(c, 'motore.profilo', { blocco: '', profilo: 'leggero' })
  assert.deepEqual(r.scelte, { '': 'leggero' }); assert.deepEqual(r.ritocchi, {})
  assert.equal(regola<number>(campagna(radice, c), 'prova', 'meteo.intensita'), 20)
  await assert.rejects(fai(c, 'motore.ritocca', { percorso: 'meteo.intensita', valore: 'tanta' }), /tipo number/)
  await assert.rejects(fai(c, 'motore.ritocca', { percorso: 'meteo.colore', valore: 1 }), /Regola sconosciuta/)
  await assert.rejects(fai(c, 'motore.profilo', { blocco: 'scatti', profilo: 'tempesta' }), /è del blocco meteo/)
  await assert.rejects(fai(c, 'motore.regole', { motore: 'boh' }), /Motore sconosciuto/)
})

test('profili con un nome: si salvano dai valori attuali, si scelgono, si tolgono; i predefiniti restano', async () => {
  const c = nuova()
  await fai(c, 'motore.profilo', { blocco: 'meteo', profilo: 'tempesta' })
  await fai(c, 'motore.ritocca', { percorso: 'meteo.intensita', valore: 99 })
  let r = await fai<RegoleMotore>(c, 'motore.salva', { blocco: 'meteo', nome: 'Uragano' })
  const mio = r.profili.find((p) => p.nome === 'Uragano')!
  assert.match(mio.codice, /^pr-/)
  assert.deepEqual(mio.valori, { 'meteo.intensita': 99, 'meteo.tipo': 'temporale' })
  assert.deepEqual(r.scelte, { meteo: mio.codice }); assert.deepEqual(r.ritocchi, {})
  r = await fai(c, 'motore.togli', { profilo: mio.codice })
  assert.equal(r.valori['meteo.intensita'], 50)
  await assert.rejects(fai(c, 'motore.togli', { profilo: 'leggero' }), /predefiniti/)
  await assert.rejects(fai(c, 'motore.salva', { blocco: 'meteo', nome: ' ' }), /nome/)
})

test('ritocco permanente di una scheda: vale solo per quella entità, e se ne va con lei', async () => {
  const c = nuova()
  const png = await esegui({ dati: radice }, 'entita.crea', { campagna: c, tipo: 'png', nome: 'Fabbro' }) as Entita
  const altro = await esegui({ dati: radice }, 'entita.crea', { campagna: c, tipo: 'png', nome: 'Oste' }) as Entita
  let r = await fai<RegoleMotore>(c, 'motore.scheda', { voce: png.codice, percorso: 'scatti.minuti', valore: 60, motivo: 'lavora lento' })
  assert.equal(r.valori['scatti.minuti'], 60); assert.equal(r.origine['scatti.minuti'], 'scheda')
  assert.equal((await fai<RegoleMotore>(c, 'motore.regole', { voce: altro.codice })).valori['scatti.minuti'], 15)
  assert.equal((await fai<RegoleMotore>(c, 'motore.regole')).valori['scatti.minuti'], 15)
  // la campagna cambia, la scheda ritoccata resta sulla sua programmazione
  await fai(c, 'motore.profilo', { blocco: '', profilo: 'leggero' })
  assert.equal((await fai<RegoleMotore>(c, 'motore.regole', { voce: png.codice })).valori['scatti.minuti'], 60)
  r = await fai(c, 'motore.scheda', { voce: png.codice, percorso: 'scatti.minuti', valore: null })
  assert.equal(r.valori['scatti.minuti'], 30)
  await fai(c, 'motore.scheda', { voce: altro.codice, percorso: 'scatti.minuti', valore: 5 })
  await esegui({ dati: radice }, 'entita.togli', { campagna: c, codice: altro.codice })
  assert.equal(campagna(radice, c).prepare('SELECT count(*) n FROM mondo_ritocchi').get()!.n, 0)
})

test('ritocco veloce: vale sopra tutto finché la sua scadenza non cambia, poi si torna da soli alla programmazione', async () => {
  const c = nuova()
  const png = await esegui({ dati: radice }, 'entita.crea', { campagna: c, tipo: 'png', nome: 'Guardia' }) as Entita
  await fai(c, 'motore.scheda', { voce: png.codice, percorso: 'meteo.tipo', valore: 'nebbia' })
  scena = 'scena-1'
  let r = await fai<RegoleMotore>(c, 'motore.veloce', { percorso: 'meteo.tipo', valore: 'grandine', fine: 'scena' })
  assert.equal(r.valori['meteo.tipo'], 'grandine'); assert.equal(r.origine['meteo.tipo'], 'tavolo')
  assert.equal((await fai<RegoleMotore>(c, 'motore.regole', { voce: png.codice })).valori['meteo.tipo'], 'grandine', 'il tavolo vince anche sulla scheda')
  scena = 'scena-2'
  assert.equal((await fai<RegoleMotore>(c, 'motore.regole')).valori['meteo.tipo'], 'sereno', 'scena finita: si torna al programma')
  assert.equal((await fai<RegoleMotore>(c, 'motore.regole', { voce: png.codice })).valori['meteo.tipo'], 'nebbia')
  r = await fai(c, 'motore.veloce', { percorso: 'scatti.minuti', valore: 5, voce: png.codice })
  const v = r.veloci[0]
  assert.equal(v.fine, 'mano'); assert.equal(r.valori['scatti.minuti'], 5)
  assert.equal((await fai<RegoleMotore>(c, 'motore.regole')).valori['scatti.minuti'], 15, 'quello di una scheda non tocca le altre')
  r = await fai(c, 'motore.programma', { codice: v.codice })
  assert.equal(r.valori['scatti.minuti'], 15)
  scena = null
  await assert.rejects(fai(c, 'motore.veloce', { percorso: 'scatti.minuti', valore: 5, fine: 'scena' }), /non disponibile/)
  await assert.rejects(fai(c, 'motore.veloce', { percorso: 'scatti.minuti', valore: 5, fine: 'sessione' }), /non disponibile/)
})

test('registro con Annulla: ogni cambio si annulla, ma non sotto un cambio più recente sulle stesse regole', async () => {
  const c = nuova()
  await fai(c, 'motore.profilo', { blocco: 'meteo', profilo: 'tempesta' })
  await fai(c, 'motore.salva', { blocco: 'scatti', nome: 'Mio' })
  let reg = await fai<VoceRegistroMotori[]>(c, 'motore.registro')
  assert.deepEqual(reg.map((x) => x.descrizione), ['Nuovo profilo «Mio»', 'Profilo «Tempesta» su meteo'])
  await assert.rejects(fai(c, 'motore.annulla', { numero: reg[1].numero }), /annulla prima i cambi più recenti/)
  let r = await fai<RegoleMotore>(c, 'motore.annulla', { numero: reg[0].numero })
  assert.ok(!r.profili.some((p) => p.nome === 'Mio'), 'il profilo salvato se ne va con il suo Annulla')
  assert.deepEqual(r.scelte, { meteo: 'tempesta' })
  r = await fai(c, 'motore.annulla', { numero: reg[1].numero })
  assert.deepEqual(r.scelte, {})
  reg = await fai(c, 'motore.registro')
  assert.equal(reg.length, 4)
  assert.ok(reg[2].annullata && reg[3].annullata)
  await assert.rejects(fai(c, 'motore.annulla', { numero: reg[3].numero }), /già stata annullata/)
})

test('Maiusc+⌫: annulla l\'ultima azione attiva e dice da quale schermata era partita', async () => {
  const c = nuova()
  await assert.rejects(fai(c, 'motore.annulla.ultima'), (e: Error & { codice?: string }) => e.codice === 'NG-0005')
  await eseguiDa({ dati: radice }, 'motore.profilo', { campagna: c, motore: 'prova', blocco: 'meteo', profilo: 'tempesta' }, 'tavolo-mappa')
  await eseguiDa({ dati: radice }, 'motore.salva', { campagna: c, motore: 'prova', blocco: 'scatti', nome: 'Mio' }, 'officina-glifo')
  await eseguiDa({ dati: radice }, 'motore.ritocca', { campagna: c, motore: 'prova', percorso: 'scatti.minuti', valore: 20 }, '../fuori') // schermata non valida: non si segna
  let reg = await fai<VoceRegistroMotori[]>(c, 'motore.registro')
  assert.deepEqual(reg.map((x) => x.dove), [null, 'officina-glifo', 'tavolo-mappa'])
  let x = await fai<EsitoAnnulla>(c, 'motore.annulla.ultima')
  assert.deepEqual([x.numero, x.dove], [reg[0].numero, null])
  x = await fai<EsitoAnnulla>(c, 'motore.annulla.ultima')
  assert.deepEqual([x.descrizione, x.dove], ['Nuovo profilo «Mio»', 'officina-glifo'], 'salta l\'Annulla appena scritto e prende l\'azione prima')
  x = await fai<EsitoAnnulla>(c, 'motore.annulla.ultima')
  assert.equal(x.dove, 'tavolo-mappa')
  assert.deepEqual((await fai<RegoleMotore>(c, 'motore.regole')).scelte, {})
  await assert.rejects(fai(c, 'motore.annulla.ultima'), /Niente da annullare/)
  reg = await fai(c, 'motore.registro')
  assert.equal(reg.length, 6)
})

test('i motori leggono dalla memoria: 10.000 letture di una regola in meno di 50 ms', async () => {
  const c = nuova()
  await fai(c, 'motore.profilo', { blocco: '', profilo: 'leggero' })
  const db = campagna(radice, c)
  regola(db, 'prova', 'scatti.minuti')
  const inizio = performance.now()
  for (let i = 0; i < 10_000; i++) regola(db, 'prova', 'scatti.minuti')
  const ms = performance.now() - inizio
  assert.ok(ms < 50, `${ms.toFixed(1)} ms`)
})
