// La SCHEDA DELLE VARIABILI: vocabolario della campagna, situazione ereditata dall'alto con l'origine, forzature veloci
// del tavolo, assi del tempo non scrivibili, registro con Annulla.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui } from '../server/azioni/indice.ts'
import { chiudiCampagne } from '../server/db/campagna.ts'
import type { Asse, Entita, SituazioneRisolta, VoceRegistroMotori } from '../condiviso/tipi.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-situazione-'))
after(() => { chiudiCampagne(); rmSync(radice, { recursive: true, force: true }) })
const fai = async <T>(nome: string, dati: Record<string, unknown>, campagna = 'prova') => await esegui({ dati: radice }, nome, { campagna, ...dati }) as T

test('il vocabolario di partenza è quello del Codex di prima e si cambia', async () => {
  const assi = await fai<Asse[]>('situazione.assi', {})
  assert.deepEqual(assi.map((a) => a.nome), ['stagione', 'ora', 'meteo', 'ordine', 'condizione', 'folla', 'evento', 'controllo'])
  assert.equal(assi.find((a) => a.nome === 'meteo')!.madri.temporale, 'pioggia')
  const nuovi = await fai<Asse[]>('situazione.asse', { nome: 'Controllo', parole: ['nessuno', 'Gilda', 'Corona'], base: 'nessuno' })
  assert.deepEqual(nuovi.find((a) => a.nome === 'controllo')!.parole, ['nessuno', 'gilda', 'corona'])
  await fai('situazione.asse', { nome: 'magia', parole: ['quieta', 'agitata', 'selvaggia'], madri: { selvaggia: 'agitata' }, base: 'quieta' })
  await assert.rejects(fai('situazione.asse', { nome: 'giro', parole: ['a', 'b'], madri: { a: 'b', b: 'a' } }), /giro/)
  await assert.rejects(fai('situazione.asse', { nome: 'x', parole: ['a'], base: 'b' }), /base/)
  await fai('situazione.asse.togli', { nome: 'magia' })
  await assert.rejects(fai('situazione.asse.togli', { nome: 'ora' }), /motore del tempo/)
})

test('la situazione si eredita dall\'alto, con l\'origine; le forzature del tavolo vincono e scadono', async () => {
  const c = 'eredita'
  const regione = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Regione' }, c)
  const citta = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Città', dentro: regione.codice }, c)
  const taverna = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Taverna', dentro: citta.codice }, c)
  const oste = await fai<Entita>('entita.crea', { tipo: 'png', nome: 'Oste', dentro: taverna.codice }, c)
  await fai('situazione.scrivi', { entita: regione.codice, asse: 'meteo', parola: 'neve', intensita: 80 }, c)
  await fai('situazione.scrivi', { entita: taverna.codice, asse: 'folla', parola: 'affollata' }, c)
  let s = await fai<SituazioneRisolta>('situazione.leggi', { entita: oste.codice }, c)
  assert.deepEqual(s.meteo, { parola: 'neve', intensita: 80, origine: { da: 'contenitore', entita: regione.codice } })
  assert.deepEqual(s.folla.origine, { da: 'contenitore', entita: taverna.codice })
  assert.deepEqual(s.ordine, { parola: 'vissuto', intensita: null, origine: { da: 'base' } })
  assert.deepEqual(s.ora, { parola: 'mattina', intensita: null, origine: { da: 'tempo' } })
  assert.deepEqual(s.stagione, { parola: 'inverno', intensita: null, origine: { da: 'tempo' } })
  // la città dice altro: vince il contenitore più vicino
  await fai('situazione.scrivi', { entita: citta.codice, asse: 'meteo', parola: 'pioggia' }, c)
  assert.equal((await fai<SituazioneRisolta>('situazione.leggi', { entita: oste.codice }, c)).meteo.parola, 'pioggia')
  // forzatura sulla regione: vince anche sulla città, per tutto quello che contiene
  s = await fai<SituazioneRisolta>('situazione.forza', { entita: regione.codice, asse: 'meteo', parola: 'temporale', motivo: 'scena del drago' }, c)
  const oraOste = await fai<SituazioneRisolta>('situazione.leggi', { entita: oste.codice }, c)
  assert.equal(oraOste.meteo.parola, 'temporale')
  assert.equal(oraOste.meteo.origine.da, 'tavolo')
  const [f] = await fai<{ codice: string }[]>('situazione.forzature', {}, c)
  await fai('situazione.forza.togli', { codice: f.codice }, c)
  assert.equal((await fai<SituazioneRisolta>('situazione.leggi', { entita: oste.codice }, c)).meteo.parola, 'pioggia')
  // tornare all'ereditato
  await fai('situazione.scrivi', { entita: citta.codice, asse: 'meteo', parola: '' }, c)
  assert.equal((await fai<SituazioneRisolta>('situazione.leggi', { entita: oste.codice }, c)).meteo.parola, 'neve')
  // controlli
  await assert.rejects(fai('situazione.scrivi', { entita: citta.codice, asse: 'meteo', parola: 'grandine' }, c), /non è una parola/)
  await assert.rejects(fai('situazione.scrivi', { entita: citta.codice, asse: 'ora', parola: 'notte' }, c), /motore del tempo/)
  await assert.rejects(fai('situazione.scrivi', { entita: citta.codice, asse: 'meteo', parola: 'neve', intensita: 140 }, c), /0 a 100/)
  await assert.rejects(fai('situazione.forza', { entita: citta.codice, asse: 'meteo', parola: 'neve', fine: 'scena' }, c), /Scadenza non disponibile/)
  await assert.rejects(fai('situazione.asse', { nome: 'meteo', parole: ['sereno'] }, c), /usate/)
})

test('ogni cambio va nel registro del nucleo e si annulla', async () => {
  const c = 'annulla'
  const luogo = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Piazza' }, c)
  await fai('situazione.scrivi', { entita: luogo.codice, asse: 'evento', parola: 'mercato' }, c)
  await fai('situazione.scrivi', { entita: luogo.codice, asse: 'evento', parola: 'festa' }, c)
  const reg = await fai<VoceRegistroMotori[]>('motore.registro', { motore: 'situazione' }, c)
  assert.equal(reg.length, 2)
  await assert.rejects(fai('motore.annulla', { numero: reg[1].numero }, c), /annulla prima/)
  await fai('motore.annulla', { numero: reg[0].numero }, c)
  assert.equal((await fai<SituazioneRisolta>('situazione.leggi', { entita: luogo.codice }, c)).evento.parola, 'mercato')
})
