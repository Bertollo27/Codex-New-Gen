// Il MOTORE DEL TEMPO: calendario dalle regole, anteprima senza scritture, porta unica, PG in differita che si
// ricongiungono, Mano del master, Riporta (Annulla), scadenza «giorno», ganci con le fasce, stagione e ora nella scheda.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui } from '../server/azioni/indice.ts'
import { chiudiCampagne } from '../server/db/campagna.ts'
import { alPassareDelTempo } from '../server/tempo/tempo.ts'
import { data, fasceAttraversate, minutiDi, scriviDurata, type Calendario } from '../server/tempo/calendario.ts'
import type { AnteprimaTempo, Entita, Orologio, SituazioneRisolta, VoceRegistroMotori } from '../condiviso/tipi.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-tempo-'))
after(() => { chiudiCampagne(); rmSync(radice, { recursive: true, force: true }) })
const fai = async <T>(nome: string, dati: Record<string, unknown>, campagna = 'prova') => await esegui({ dati: radice }, nome, { campagna, ...dati }) as T
const orologi = async (c: string) => (await fai<{ orologi: Orologio[] }>('tempo.orologi', {}, c)).orologi

const CAL: Calendario = { mesi: ['A', 'B'], giorni: [10, 20], stagioni: ['inverno', 'estate'], fasce: { alba: 5, mattina: 7, notte: 20 } }

test('il calendario: minuti ↔ data, fasce, durate', () => {
  const m = minutiDi(CAL, { anno: 2, mese: 2, giorno: 3, ora: 21, minuto: 5 })!
  assert.deepEqual(data(CAL, m), { minuti: m, anno: 2, mese: 2, nomeMese: 'B', giorno: 3, ora: 21, minuto: 5, fascia: 'notte', stagione: 'estate' })
  assert.equal(data(CAL, 60).fascia, 'notte', 'all\'una di notte vale ancora la notte del giorno prima')
  assert.equal(minutiDi(CAL, { mese: 1, giorno: 11 }), null)
  const f = fasceAttraversate(CAL, 0, 3 * 1440)
  assert.equal(f.tutte, 9)
  assert.deepEqual(f.prime.slice(0, 2).map((x) => x.fascia), ['alba', 'mattina'])
  assert.equal(fasceAttraversate(CAL, 0, 400 * 1440).tutte, 1200)
  assert.equal(scriviDurata(1440 + 195), '1 g 3 h 15 min')
})

test('anteprima senza scritture, poi la porta unica; Riporta è l\'Annulla del registro', async () => {
  const c = 'porta'
  const ant = await fai<AnteprimaTempo>('tempo.anteprima', { fino: { fase: 'tramonto' } }, c)
  assert.equal(ant.da.ora, 8)
  assert.equal(ant.a.ora, 18)
  assert.equal(ant.testo, '10 h')
  assert.equal(ant.chiedi, true, 'oltre 60 minuti chiede conferma')
  assert.deepEqual(ant.fasce.prime.map((x) => x.fascia), ['pomeriggio', 'tramonto'])
  assert.equal((await orologi(c))[0].data.ora, 8, 'l\'anteprima non scrive')
  assert.equal((await fai<AnteprimaTempo>('tempo.anteprima', { minuti: 30 }, c)).chiedi, false)
  assert.equal((await fai<AnteprimaTempo>('tempo.anteprima', { minuti: 30, genere: 'riposo' }, c)).chiedi, true)
  await fai('tempo.scorri', { minuti: 8 * 60, genere: 'riposo', motivo: 'riposo lungo' }, c)
  assert.equal((await orologi(c))[0].data.ora, 16)
  const viaggio = await fai<AnteprimaTempo>('tempo.scorri', { fino: { mese: 3, giorno: 1, fase: 'mattina' }, genere: 'viaggio' }, c)
  assert.deepEqual(viaggio.stagioni, ['inverno', 'primavera'])
  assert.equal(viaggio.giorni, 60)
  await assert.rejects(fai('tempo.scorri', { minuti: -5 }, c), /più di zero/)
  await assert.rejects(fai('tempo.scorri', { fino: { mese: 1, giorno: 1 } }, c), /già passato/)
  await assert.rejects(fai('tempo.scorri', { fino: { fase: 'merenda' } }, c), /Fascia sconosciuta/)
  // Riporta indietro: l'ultimo passo si annulla
  const [ultimo] = await fai<VoceRegistroMotori[]>('motore.registro', { motore: 'tempo' }, c)
  await fai('motore.annulla', { numero: ultimo.numero }, c)
  assert.deepEqual([(await orologi(c))[0].data.mese, (await orologi(c))[0].data.ora], [1, 16])
  // il profilo «Automatico» non chiede mai
  await fai('motore.profilo', { motore: 'tempo', blocco: 'conferma', profilo: 'automatico' }, c)
  assert.equal((await fai<AnteprimaTempo>('tempo.anteprima', { minuti: 5000, genere: 'viaggio' }, c)).chiedi, false)
})

test('PG in differita: orologio suo, poi si ricongiunge; la Mano del master mette l\'ora', async () => {
  const c = 'differita'
  const a = await fai<Entita>('entita.crea', { tipo: 'pg', nome: 'Aria' }, c)
  const b = await fai<Entita>('entita.crea', { tipo: 'pg', nome: 'Bren' }, c)
  await fai('tempo.scorri', { chi: [a.codice], minuti: 120 }, c)
  let o = await orologi(c)
  assert.deepEqual(o.map((x) => [x.chi, x.data.ora]), [['mondo', 8], [a.codice, 10]])
  await assert.rejects(fai('tempo.scorri', { chi: [a.codice, b.codice], minuti: 10 }, c), /orologi diversi/)
  // il mondo arriva alle 10: Aria torna a seguirlo
  await fai('tempo.scorri', { minuti: 120 }, c)
  o = await orologi(c)
  assert.deepEqual(o.map((x) => x.chi), ['mondo'])
  // la Mano del master, anche indietro
  await fai('tempo.imposta', { data: { anno: 1, mese: 1, giorno: 1, ora: 6, minuto: 0 } }, c)
  assert.equal((await orologi(c))[0].data.fascia, 'alba')
  await fai('tempo.imposta', { chi: [b.codice], data: { anno: 1, mese: 7, giorno: 1, ora: 22 } }, c)
  // stagione e ora nella scheda delle variabili valgono per il PG
  const luogo = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Bosco' }, c)
  assert.deepEqual([(await fai<SituazioneRisolta>('situazione.leggi', { entita: luogo.codice }, c)).ora.parola, (await fai<SituazioneRisolta>('situazione.leggi', { entita: luogo.codice }, c)).stagione.parola], ['alba', 'inverno'])
  const perBren = await fai<SituazioneRisolta>('situazione.leggi', { entita: luogo.codice, per: b.codice }, c)
  assert.deepEqual([perBren.ora.parola, perBren.stagione.parola], ['notte', 'estate'])
  await fai('tempo.riallinea', { pg: b.codice }, c)
  await assert.rejects(fai('tempo.riallinea', { pg: b.codice }, c), /segue già/)
})

test('scadenza «giorno» dei ritocchi veloci e ganci di chi vuole sapere che il tempo passa', async () => {
  const c = 'ganci'
  const luogo = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Piazza' }, c)
  await fai('situazione.forza', { entita: luogo.codice, asse: 'evento', parola: 'mercato', fine: 'giorno' }, c)
  assert.equal((await fai<SituazioneRisolta>('situazione.leggi', { entita: luogo.codice }, c)).evento.parola, 'mercato')
  const visti: string[] = []
  alPassareDelTempo('prova-recite', (_db, p) => { if (!p.prova) visti.push(p.fasce.prime.map((f) => f.fascia).join(',')); return p.fasce.tutte ? `${p.fasce.tutte} cambi di fascia` : null })
  const ant = await fai<AnteprimaTempo>('tempo.anteprima', { fino: { fase: 'notte' } }, c)
  assert.deepEqual(ant.ganci, [{ nome: 'prova-recite', testo: '3 cambi di fascia' }])
  assert.deepEqual(visti, [])
  await fai('tempo.scorri', { minuti: 24 * 60 }, c)
  assert.equal(visti.length, 1)
  assert.equal((await fai<SituazioneRisolta>('situazione.leggi', { entita: luogo.codice }, c)).evento.parola, 'normale', 'il giorno è finito: la forzatura è scaduta')
})
