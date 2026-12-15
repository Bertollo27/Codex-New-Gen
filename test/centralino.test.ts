// Il CENTRALINO: registro delle connessioni, ricerca comune per spina, licenze ammesse, crediti, registro delle
// operazioni. Nessuna chiamata di rete: i servizi sono finti, o veri con una rete finta.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui, catalogo } from '../server/azioni/indice.ts'
import { SERVIZI, type DefServizio, type RisultatoGrezzo } from '../server/centralino/servizi.ts'
import type { Connessione, ChiaveCustodita, EsitoRicerca, VoceRegistro } from '../condiviso/tipi.ts'

const SEGRETO = 'chiave-segreta-1a2b3c4d5e'
const grezzo = (id: string, licenza: string, tag: string[] = [], versione?: string): RisultatoGrezzo => ({ id, titolo: `Suono ${id}`, autore: 'Ada', licenza, versione, fonte: `https://esempio.org/${id}`, anteprima: null, tag })

function finto(id: string, risposta: (parole: string, chiave: string | null) => Promise<RisultatoGrezzo[]>, chiedeChiave = false): DefServizio {
  return { id, nome: id.toUpperCase(), tipo: 'online', spine: ['suoni', 'immagini'], chiedeChiave, cerca: (c) => risposta(c.parole, c.chiave), prova: async (c) => `risponde${c.chiave ? ' con la chiave' : ''}` }
}

function luogo(servizi: DefServizio[], extra: Record<string, unknown> = {}) {
  const radice = mkdtempSync(join(tmpdir(), 'ng-centralino-'))
  const ctx = { dati: join(radice, 'dati'), chiaveCassaforte: join(radice, 'fuori', 'chiave'), servizi: new Map(servizi.map((s) => [s.id, s])), tempoMassimo: 200, ...extra }
  const fai = async <T>(nome: string, dati: unknown = null) => await esegui(ctx, nome, dati) as T
  return { radice, ctx, fai, chiudi: () => rmSync(radice, { recursive: true, force: true }) }
}
const tuttiIFile = (d: string): string[] => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? tuttiIFile(p) : [p] })

test('due connessioni sulla stessa spina rispondono in un solo elenco, solo licenze ammesse, col credito scritto', async () => {
  const a = finto('a', async () => [grezzo('1', 'cc0'), grezzo('2', 'by', [], '4.0'), grezzo('3', 'by-nc', [], '4.0'), grezzo('4', 'by', [], '2.0')])
  const b = finto('b', async () => [grezzo('5', 'https://creativecommons.org/licenses/by/3.0/'), grezzo('6', 'http://creativecommons.org/licenses/by-nc/3.0/'), grezzo('7', 'boh')])
  const t = luogo([a, b])
  try {
    await t.fai('centralino.collega', { servizio: 'a' })
    await t.fai('centralino.collega', { servizio: 'b', spine: ['suoni'] })
    const r = await t.fai<EsitoRicerca>('centralino.cerca', { spina: 'suoni', parole: 'martello' })
    assert.deepEqual(r.risultati.map((x) => [x.id, x.licenza]), [['1', 'CC0'], ['2', 'CC BY 4.0'], ['5', 'CC BY 3.0']])
    assert.equal(r.fonti.length, 2)
    assert.ok(r.fonti.every((f) => f.esito === 'ok'))
    assert.equal(r.risultati[1].credito, '«Suono 2» di Ada, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), da A: https://esempio.org/2')
    assert.ok(r.risultati.every((x) => x.credito && x.urlLicenza.startsWith('https://creativecommons.org/')))
    // b serve solo i suoni: sulle immagini risponde solo a
    const i = await t.fai<EsitoRicerca>('centralino.cerca', { spina: 'immagini', parole: 'martello' })
    assert.deepEqual(i.fonti.map((f) => f.nome), ['A'])
  } finally { t.chiudi() }
})

test('i tag filtrano: restano solo i risultati che li hanno tutti', async () => {
  const a = finto('a', async () => [grezzo('1', 'cc0', ['Fucina', 'metallo']), grezzo('2', 'cc0', ['metallo']), grezzo('3', 'cc0')])
  const t = luogo([a])
  try {
    await t.fai('centralino.collega', { servizio: 'a' })
    const r = await t.fai<EsitoRicerca>('centralino.cerca', { spina: 'suoni', parole: 'colpo', tag: ['metallo', 'fucina'] })
    assert.deepEqual(r.risultati.map((x) => x.id), ['1'])
  } finally { t.chiudi() }
})

test('un servizio in errore o lento non ferma gli altri, e la chiave negli errori è coperta', async () => {
  const lento = finto('lento', () => new Promise(() => {}))
  const rotto = finto('rotto', async (_p, chiave) => { throw new Error(`rifiutata la chiave ${chiave} (${encodeURIComponent(chiave ?? '')})`) }, true)
  const buono = finto('buono', async () => [grezzo('1', 'cc0')])
  const t = luogo([lento, rotto, buono])
  try {
    for (const s of ['lento', 'buono']) await t.fai('centralino.collega', { servizio: s })
    await t.fai('centralino.collega', { servizio: 'rotto', chiave: SEGRETO + ' &=' })
    const inizio = Date.now()
    const r = await t.fai<EsitoRicerca>('centralino.cerca', { spina: 'suoni', parole: 'vento' })
    assert.ok(Date.now() - inizio < 2000)
    assert.deepEqual(r.risultati.map((x) => x.id), ['1'])
    assert.deepEqual(r.fonti.map((f) => f.esito), ['errore', 'ok', 'errore'])
    assert.match(r.fonti[0].messaggio!, /nessuna risposta/)
    assert.ok(!JSON.stringify(r).includes(SEGRETO), 'la chiave è uscita in un errore')
    assert.match(r.fonti[2].messaggio!, /•••/)
  } finally { t.chiudi() }
})

test('la chiave entra ma non esce: né dalle azioni, né dal registro, né in chiaro nei dati', async () => {
  let vista: string | null = null
  const s = finto('fs', async (_p, chiave) => { vista = chiave; return [grezzo('1', 'cc0')] }, true)
  const t = luogo([s])
  try {
    await assert.rejects(t.fai('centralino.collega', { servizio: 'fs' }), /chiave è vuota/)
    await assert.rejects(t.fai('centralino.collega', { servizio: 'fs', chiave: '   ' }), /chiave è vuota/)
    const c = await t.fai<Connessione>('centralino.collega', { servizio: 'fs', chiave: SEGRETO })
    assert.match(c.codice, /^cn-[0-9A-Z]{4}$/)
    assert.match(c.chiave!, /^ch-/)
    await t.fai('centralino.cerca', { spina: 'suoni', parole: 'pioggia' })
    assert.equal(vista, SEGRETO, 'il servizio riceve la chiave dentro il server')
    await t.fai('centralino.prova', { codice: c.codice })
    await t.fai('centralino.cambia', { codice: c.codice, chiave: SEGRETO + '-nuova' })
    // ogni azione del catalogo (tranne scollega, che la toglierebbe) chiamata col codice della connessione: nessuna risposta contiene la chiave
    const risposte: unknown[] = []
    for (const a of catalogo().filter((a) => a.nome !== 'centralino.scollega')) { try { risposte.push(await t.fai(a.nome, { codice: c.codice })) } catch { /* azioni che chiedono altri dati */ } }
    const testo = JSON.stringify(risposte)
    assert.ok(!testo.includes(SEGRETO), 'una risposta contiene la chiave')
    for (const f of tuttiIFile(t.ctx.dati)) assert.ok(!readFileSync(f, 'utf8').includes(SEGRETO), `chiave in chiaro in ${f}`)
    const chiavi = await t.fai<ChiaveCustodita[]>('cassaforte.elenco')
    assert.deepEqual(chiavi.map((k) => [k.codice, k.connessione, k.leggibile]), [[c.chiave, c.codice, true]])
  } finally { t.chiudi() }
})

test('spenta non si interroga; scollegata porta via la sua chiave; ogni passo finisce nel registro', async () => {
  let chiamate = 0
  const s = finto('fs', async () => { chiamate++; return [] }, true)
  const t = luogo([s])
  try {
    const c = await t.fai<Connessione>('centralino.collega', { servizio: 'fs', chiave: SEGRETO })
    await t.fai('centralino.cambia', { codice: c.codice, accesa: false })
    const r = await t.fai<EsitoRicerca>('centralino.cerca', { spina: 'suoni', parole: 'mare' })
    assert.equal(chiamate, 0); assert.deepEqual(r.fonti, [])
    await t.fai('centralino.cambia', { codice: c.codice, accesa: true })
    await t.fai('centralino.cerca', { spina: 'suoni', parole: 'mare' })
    assert.equal(chiamate, 1)
    const p = await t.fai<Connessione>('centralino.prova', { codice: c.codice })
    assert.equal(p.ultimoEsito, 'risponde con la chiave')
    await t.fai('centralino.scollega', { codice: c.codice })
    assert.deepEqual(await t.fai('centralino.connessioni'), [])
    assert.deepEqual(await t.fai('cassaforte.elenco'), [])
    const reg = await t.fai<VoceRegistro[]>('centralino.registro')
    assert.deepEqual(reg.map((v) => v.operazione).reverse(), ['collega', 'cambia', 'cerca suoni', 'cambia', 'cerca suoni', 'prova', 'scollega'])
    assert.ok(!JSON.stringify(reg).includes(SEGRETO))
  } finally { t.chiudi() }
})

test('servizi, spine e indirizzi sbagliati si rifiutano con un messaggio chiaro', async () => {
  const t = luogo([finto('a', async () => [])])
  try {
    await assert.rejects(t.fai('centralino.collega', { servizio: 'nessuno' }), /Servizio sconosciuto/)
    await assert.rejects(t.fai('centralino.collega', { servizio: 'a', spine: ['modelli-3d'] }), /serve solo/)
    await assert.rejects(t.fai('centralino.cerca', { spina: 'odori', parole: 'x' }), /Spina sconosciuta/)
    await assert.rejects(t.fai('centralino.cerca', { spina: 'suoni', parole: ' ' }), /almeno una parola/)
    await assert.rejects(t.fai('centralino.cambia', { codice: 'cn-0000' }), /Connessione sconosciuta/)
  } finally { t.chiudi() }
})

test('i servizi veri: Freesound legge la risposta e scarta le non commerciali, Forge locale si prova al suo indirizzo', async () => {
  const visti: string[] = []
  const rete = (async (url: string | URL) => {
    const u = String(url); visti.push(u)
    if (u.startsWith('https://freesound.org/apiv2/search/')) return Response.json({ count: 2, results: [
      { id: 1, name: 'Martello', username: 'ada', license: 'https://creativecommons.org/licenses/by/4.0/', tags: ['hammer'], url: 'https://freesound.org/s/1/', previews: { 'preview-lq-mp3': 'https://cdn/1.mp3' } },
      { id: 2, name: 'Incudine', username: 'bea', license: 'http://creativecommons.org/licenses/by-nc/3.0/', tags: [], url: 'https://freesound.org/s/2/' },
    ] })
    if (u === 'http://127.0.0.1:7861/sdapi/v1/sd-models') return Response.json([{}, {}])
    return new Response('no', { status: 404 })
  }) as typeof fetch
  const t = luogo([...SERVIZI.values()], { fetch: rete })
  try {
    await t.fai('centralino.collega', { servizio: 'freesound', chiave: SEGRETO })
    const r = await t.fai<EsitoRicerca>('centralino.cerca', { spina: 'suoni', parole: 'martello' })
    assert.deepEqual(r.risultati.map((x) => [x.titolo, x.licenza, x.anteprima]), [['Martello', 'CC BY 4.0', 'https://cdn/1.mp3']])
    const f = await t.fai<Connessione>('centralino.collega', { servizio: 'forge', indirizzo: 'http://127.0.0.1:7861/' })
    assert.equal(f.indirizzo, 'http://127.0.0.1:7861')
    assert.equal((await t.fai<Connessione>('centralino.prova', { codice: f.codice })).ultimoEsito, 'risponde (2 modelli caricati)')
    await assert.rejects(t.fai('centralino.collega', { servizio: 'forge', indirizzo: 'c:\\forge' }), /Indirizzo non valido/)
  } finally { t.chiudi() }
})

test('un asset scartato per sempre non torna nelle ricerche finché non si riprende', async () => {
  const a = finto('a', async () => [grezzo('1', 'cc0'), grezzo('2', 'cc0')])
  const b = finto('b', async () => [grezzo('1', 'cc0')])
  const t = luogo([a, b])
  try {
    await t.fai('centralino.collega', { servizio: 'a' })
    await t.fai('centralino.collega', { servizio: 'b' })
    await t.fai('centralino.scarta', { servizio: 'a', id: '1', titolo: 'Suono 1' })
    await t.fai('centralino.scarta', { servizio: 'a', id: '1' })
    assert.equal((await t.fai<unknown[]>('centralino.scarti')).length, 1, 'niente doppioni')
    const r = await t.fai<EsitoRicerca>('centralino.cerca', { spina: 'suoni', parole: 'x' })
    assert.deepEqual(r.risultati.map((x) => `${x.servizio}:${x.id}`), ['a:2', 'b:1'], 'lo stesso codice di un altro servizio resta')
    await t.fai('centralino.riprendi', { servizio: 'a', id: '1' })
    assert.equal((await t.fai<EsitoRicerca>('centralino.cerca', { spina: 'suoni', parole: 'x' })).risultati.length, 3)
    await assert.rejects(t.fai('centralino.riprendi', { servizio: 'a', id: '1' }), /non era scartato/)
    await assert.rejects(t.fai('centralino.scarta', { servizio: 'a', id: ' ' }), /Manca il codice/)
  } finally { t.chiudi() }
})

test('i dati (cassaforte, connessioni, registro) restano fuori dal repository', () => {
  assert.match(readFileSync(join(import.meta.dirname, '..', '.gitignore'), 'utf8'), /^dati\/$/m)
})
