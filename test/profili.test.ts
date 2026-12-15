// PROFILI E AMICI (specs/005-profili-amici): profilo senza invito, pagina personale, amici proposti fra chi condivide
// una partita, ricerca per nome, richieste, registro delle attività.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui, type Contesto } from '../server/azioni/indice.ts'
import { chiudiCampagne } from '../server/db/campagna.ts'
import type { Amici, Entita, Invito, PaginaProfilo, ProfiloPubblico, StatoAccoglienza } from '../condiviso/tipi.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-profili-'))
const ctx: Contesto = { dati: radice, chiaveCassaforte: join(radice, 'fuori', 'chiave'), portaGiocatori: 0, reteGiocatori: '127.0.0.1' }
after(async () => { await esegui(ctx, 'sessione.termina', {}); chiudiCampagne(); rmSync(radice, { recursive: true, force: true }) })

const master = async <T>(nome: string, dati: Record<string, unknown> = {}) => await esegui(ctx, nome, dati) as T
let porta = ''
async function g<T>(nome: string, dati: Record<string, unknown> = {}, gettone?: string): Promise<T> {
  const r = await fetch(`http://127.0.0.1:${porta}/api/giocatore`, { method: 'POST', headers: gettone ? { authorization: `Bearer ${gettone}` } : {}, body: JSON.stringify({ nome, dati }) })
  const j = await r.json() as { ok: boolean; esito?: T; errore?: string }
  if (!j.ok) throw new Error(j.errore)
  return j.esito as T
}
type Entrata = { gettone: string; profilo: { codice: string; nome: string } }

test('profilo, pagina personale, amici proposti e cercati, richieste e registro', async () => {
  const pg = await master<Entita>('entita.crea', { campagna: 'gruppo', tipo: 'pg', nome: 'Aria' })
  const st = await master<StatoAccoglienza>('sessione.avvia', { campagna: 'gruppo' })
  porta = String(st.porta)
  // tre profili: due nella stessa campagna, uno creato senza invito
  const sara = await g<Entrata>('giocatore.entra', { invito: (await master<Invito>('accoglienza.invito', { campagna: 'gruppo', pg: pg.codice })).codice, nome: 'Sara', parola: 'sara1' })
  const luca = await g<Entrata>('giocatore.entra', { invito: (await master<Invito>('accoglienza.invito', { campagna: 'gruppo' })).codice, nome: 'Luca', parola: 'luca1' })
  const ugo = await g<Entrata>('giocatore.registra', { nome: 'Ugo', parola: 'ugo12', dispositivo: 'PC' })
  await assert.rejects(g('giocatore.registra', { nome: 'sara', parola: 'altra' }), /già preso/)
  // proposti: solo chi condivide una partita
  const proposti = await g<(ProfiloPubblico & { insieme: string[] })[]>('giocatore.amici.proposti', {}, sara.gettone)
  assert.deepEqual(proposti.map((p) => [p.nome, p.insieme]), [['Luca', ['gruppo']]])
  // ricerca per nome
  assert.deepEqual((await g<ProfiloPubblico[]>('giocatore.amici.cerca', { testo: 'ug' }, sara.gettone)).map((p) => p.nome), ['Ugo'])
  await assert.rejects(g('giocatore.amici.cerca', { testo: 'u' }, sara.gettone), /almeno 2/)
  // richiesta e accettazione
  await g<Amici>('giocatore.amici.chiedi', { profilo: luca.profilo.codice }, sara.gettone)
  await assert.rejects(g('giocatore.amici.chiedi', { profilo: luca.profilo.codice }, sara.gettone), /già mandata/)
  assert.deepEqual((await g<Amici>('giocatore.amici', {}, luca.gettone)).ricevute.map((p) => p.nome), ['Sara'])
  const amiciLuca = await g<Amici>('giocatore.amici.accetta', { profilo: sara.profilo.codice }, luca.gettone)
  assert.deepEqual(amiciLuca.amici.map((p) => p.nome), ['Sara'])
  assert.deepEqual(await g('giocatore.amici.proposti', {}, sara.gettone), [])
  // richiesta incrociata: se l'altro l'aveva già chiesta si diventa amici subito
  await g('giocatore.amici.chiedi', { profilo: sara.profilo.codice }, ugo.gettone)
  assert.deepEqual((await g<Amici>('giocatore.amici.chiedi', { profilo: ugo.profilo.codice }, sara.gettone)).amici.map((p) => p.nome).sort(), ['Luca', 'Ugo'])
  await g('giocatore.amici.togli', { profilo: ugo.profilo.codice }, sara.gettone)
  // pagina del profilo
  await g('giocatore.modifica', { presentazione: 'Gioco il martedì', email: 'sara@esempio.it' }, sara.gettone)
  await assert.rejects(g('giocatore.modifica', { parola: 'nuova1', vecchia: 'sbagliata' }, sara.gettone), /parola vecchia/)
  await g('giocatore.modifica', { parola: 'nuova1', vecchia: 'sara1' }, sara.gettone)
  await g('giocatore.siedi', { pg: pg.codice }, sara.gettone)
  const pagina = await g<PaginaProfilo>('giocatore.profilo', {}, sara.gettone)
  assert.equal(pagina.profilo.presentazione, 'Gioco il martedì')
  assert.deepEqual(pagina.partite, [{ campagna: 'gruppo', pg: [{ codice: pg.codice, nome: 'Aria' }] }])
  assert.deepEqual(pagina.amici.amici.map((p) => p.nome), ['Luca'])
  assert.equal(pagina.dispositivi.length, 1)
  assert.match(pagina.attivita[0].cosa, /Al tavolo di gruppo come Aria/)
  assert.ok(pagina.attivita.some((a) => /Nella campagna gruppo come Aria/.test(a.cosa)))
  assert.ok(!JSON.stringify(pagina).includes('nuova1'))
  // la nuova parola vale per un dispositivo nuovo
  await g('giocatore.accedi', { nome: 'Sara', parola: 'nuova1' })
  // tolto dalla campagna: sparisce dalle partite e dai proposti
  await master('accoglienza.slega', { campagna: 'gruppo', profilo: luca.profilo.codice, pg: null })
  assert.deepEqual((await g<PaginaProfilo>('giocatore.profilo', {}, luca.gettone)).partite, [])
  await master('sessione.termina')
})
