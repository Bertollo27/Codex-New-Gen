// L'ACCOGLIENZA dei giocatori (specs/004-telefoni-al-tavolo): invito una volta, poi il dispositivo entra al tavolo come
// il suo PG senza riabbinarsi; dispositivi nuovi confermati per mail; tunnel aperto e chiuso con la sessione.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { createServer } from 'node:net'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui } from '../server/azioni/indice.ts'
import { chiudiCampagne } from '../server/db/campagna.ts'
import { SERVIZI, type DefServizio } from '../server/centralino/servizi.ts'
import { parla } from '../server/centralino/smtp.ts'
import type { Mail } from '../server/centralino/smtp.ts'
import type { Tailscale } from '../server/centralino/tunnel.ts'
import type { Contesto } from '../server/azioni/indice.ts'
import type { Entita, Invito, StatoAccoglienza } from '../condiviso/tipi.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-accoglienza-'))
const posta: Mail[] = []
const postaFinta: DefServizio = { ...SERVIZI.get('posta')!, prova: async () => 'ok', invia: async (_c, m) => { posta.push(m); return `spedita a ${m.a}` } }
const ctx: Contesto = { dati: radice, chiaveCassaforte: join(radice, 'fuori', 'chiave'), servizi: new Map([...SERVIZI, ['posta', postaFinta]]), portaGiocatori: 0, reteGiocatori: '127.0.0.1' }
after(async () => { await esegui(ctx, 'sessione.termina', {}); chiudiCampagne(); rmSync(radice, { recursive: true, force: true }) })

const master = async <T>(nome: string, dati: Record<string, unknown> = {}) => await esegui(ctx, nome, dati) as T
async function giocatore<T>(st: StatoAccoglienza, nome: string, dati: Record<string, unknown> = {}, gettone?: string): Promise<T> {
  const r = await fetch(`${st.indirizzi.casa.length ? `http://127.0.0.1:${new URL(st.indirizzi.casa[0]).port}` : ''}/api/giocatore`, {
    method: 'POST', headers: { 'content-type': 'application/json', ...(gettone ? { authorization: `Bearer ${gettone}` } : {}) }, body: JSON.stringify({ nome, dati }),
  })
  const j = await r.json() as { ok: boolean; esito?: T; errore?: string }
  if (!j.ok) throw new Error(j.errore)
  return j.esito as T
}

test('invito una volta, poi il dispositivo entra al tavolo come il suo PG a ogni sessione', async () => {
  const pg = await master<Entita>('entita.crea', { campagna: 'tavolo', tipo: 'pg', nome: 'Aria' })
  const altro = await master<Entita>('entita.crea', { campagna: 'tavolo', tipo: 'pg', nome: 'Bren' })
  const invito = await master<Invito>('accoglienza.invito', { campagna: 'tavolo', pg: pg.codice })
  assert.match(invito.codice, /^[2-9A-HJKMNP-TV-Z]{6}$/)
  let st = await master<StatoAccoglienza>('sessione.avvia', { campagna: 'tavolo' })
  assert.equal(st.aperta, true)
  const e = await giocatore<{ gettone: string; profilo: { codice: string } }>(st, 'giocatore.entra', { invito: invito.codice.toLowerCase(), nome: 'Sara', parola: 'segreta', dispositivo: 'Telefono' })
  await assert.rejects(giocatore(st, 'giocatore.entra', { invito: invito.codice, nome: 'Altra', parola: 'segreta' }), /Invito sconosciuto/)
  const t = await giocatore<{ pg: Entita[] }>(st, 'giocatore.tavolo', {}, e.gettone)
  assert.deepEqual(t.pg.map((x) => x.nome), ['Aria'])
  await assert.rejects(giocatore(st, 'giocatore.siedi', { pg: altro.codice }, e.gettone), /non è tuo/)
  // nuova sessione: stesso gettone, nessun abbinamento
  await master('sessione.termina')
  await assert.rejects(fetch(`http://127.0.0.1:${new URL(st.indirizzi.casa[0] ?? 'http://x:1').port}/api/catalogo`))
  st = await master<StatoAccoglienza>('sessione.avvia', { campagna: 'tavolo' })
  assert.equal((await giocatore<Entita>(st, 'giocatore.siedi', { pg: pg.codice }, e.gettone)).nome, 'Aria')
  assert.equal((await master<StatoAccoglienza>('sessione.stato')).seduti, 1)
  // dalla porta dei giocatori non passa nessuna azione del master
  const porta = new URL(st.indirizzi.casa[0]).port
  assert.equal((await fetch(`http://127.0.0.1:${porta}/api/azione`, { method: 'POST', body: '{"nome":"accoglienza.profili"}' })).status, 404)
  await assert.rejects(giocatore(st, 'accoglienza.profili', {}, e.gettone), /Azione sconosciuta/)
  // il file della rubrica non contiene né parole né gettoni
  const file = readFileSync(join(radice, 'accoglienza', 'rubrica.json'), 'utf8')
  assert.ok(!file.includes('segreta') && !file.includes(e.gettone))
  // un dispositivo tolto non entra più
  await giocatore(st, 'giocatore.esci', {}, e.gettone)
  await assert.rejects(giocatore(st, 'giocatore.tavolo', {}, e.gettone), /Dispositivo sconosciuto/)
  await assert.rejects(master('sessione.avvia', { campagna: 'altra' }), /già una sessione aperta/)
  await master('sessione.termina')
})

test('dispositivo nuovo: senza email entra con nome e parola, con email aspetta il link della mail', async () => {
  const pg = await master<Entita>('entita.crea', { campagna: 'mail', tipo: 'pg', nome: 'Kel' })
  const st = await master<StatoAccoglienza>('sessione.avvia', { campagna: 'mail' })
  const invito = await master<Invito>('accoglienza.invito', { campagna: 'mail', pg: pg.codice })
  const primo = await giocatore<{ profilo: { codice: string } }>(st, 'giocatore.entra', { invito: invito.codice, nome: 'Luca', parola: 'parola1' })
  // senza email: dal tablet basta nome e parola
  const tablet = await giocatore<{ gettone: string; attesa: boolean }>(st, 'giocatore.accedi', { nome: 'luca', parola: 'parola1', dispositivo: 'Tablet' })
  assert.equal(tablet.attesa, false)
  assert.equal((await giocatore<{ pg: Entita[] }>(st, 'giocatore.tavolo', {}, tablet.gettone)).pg[0].nome, 'Kel')
  await assert.rejects(giocatore(st, 'giocatore.accedi', { nome: 'Luca', parola: 'sbagliata' }), /Nome o parola sbagliati/)
  // con email e posta collegata: il PC nuovo aspetta la conferma
  await master('accoglienza.email', { profilo: primo.profilo.codice, email: 'luca@esempio.it' })
  await master('centralino.collega', { servizio: 'posta', chiave: 'password-app', indirizzo: 'master@gmail.com' })
  const pc = await giocatore<{ gettone: string; attesa: boolean }>(st, 'giocatore.accedi', { nome: 'Luca', parola: 'parola1', dispositivo: 'PC' })
  assert.equal(pc.attesa, true)
  await assert.rejects(giocatore(st, 'giocatore.tavolo', {}, pc.gettone), /aspetta la conferma/)
  const mail = posta.at(-1)!
  assert.equal(mail.a, 'luca@esempio.it')
  const link = /http:\/\/\S+\/conferma\/\S+/.exec(mail.testo)![0]
  assert.ok(!JSON.stringify(pc).includes(link.split('/conferma/')[1]), 'il codice della mail non torna al dispositivo')
  const r = await fetch(`http://127.0.0.1:${new URL(st.indirizzi.casa[0]).port}/conferma/${link.split('/conferma/')[1]}`)
  assert.equal(r.status, 200)
  assert.equal((await giocatore<{ pg: Entita[] }>(st, 'giocatore.tavolo', {}, pc.gettone)).pg[0].nome, 'Kel')
  // invito spedito per mail con il link al tavolo
  const inv = await master<{ spedito: string }>('accoglienza.invito', { campagna: 'mail', email: 'nuovo@esempio.it' })
  assert.match(inv.spedito, /nuovo@esempio.it/)
  assert.match(posta.at(-1)!.testo, /\?invito=[2-9A-Z]{6}/)
  await master('sessione.termina')
})

test('il master lega, slega e conferma a mano; un PG ha un solo giocatore', async () => {
  const pg = await master<Entita>('entita.crea', { campagna: 'legami', tipo: 'pg', nome: 'Mira' })
  const png = await master<Entita>('entita.crea', { campagna: 'legami', tipo: 'png', nome: 'Oste' })
  const st = await master<StatoAccoglienza>('sessione.avvia', { campagna: 'legami' })
  const a = await giocatore<{ profilo: { codice: string } }>(st, 'giocatore.entra', { invito: (await master<Invito>('accoglienza.invito', { campagna: 'legami' })).codice, nome: 'Anna', parola: 'anna1' })
  const b = await giocatore<{ profilo: { codice: string } }>(st, 'giocatore.entra', { invito: (await master<Invito>('accoglienza.invito', { campagna: 'legami' })).codice, nome: 'Bea', parola: 'bea12' })
  assert.deepEqual((await master<{ pg: string | null }[]>('accoglienza.partecipanti', { campagna: 'legami' })).map((p) => p.pg), [null, null])
  await master('accoglienza.lega', { campagna: 'legami', profilo: a.profilo.codice, pg: pg.codice })
  await assert.rejects(master('accoglienza.lega', { campagna: 'legami', profilo: b.profilo.codice, pg: pg.codice }), /già di un altro giocatore/)
  await assert.rejects(master('accoglienza.lega', { campagna: 'legami', profilo: b.profilo.codice, pg: png.codice }), /non è un PG/)
  assert.deepEqual((await master<{ profilo: string; pg: string | null }[]>('accoglienza.partecipanti', { campagna: 'legami' })).map((p) => [p.profilo, p.pg]).sort(), [[a.profilo.codice, pg.codice], [b.profilo.codice, null]].sort())
  await master('accoglienza.slega', { campagna: 'legami', profilo: a.profilo.codice, pg: pg.codice })
  await master('sessione.termina')
})

test('il tunnel si apre con la sessione solo se scelto, e si chiude con lei', async () => {
  const comandi: string[] = []
  let attivo = false
  const ts: Tailscale = async (arg) => {
    comandi.push(arg.join(' '))
    if (arg[0] === 'status') return { errore: false, testo: JSON.stringify({ BackendState: 'Running', Self: { DNSName: 'pc.rete.ts.net.' } }) }
    if (arg.join(' ') === 'funnel status --json') {
      const porta = comandi.find((c) => c.startsWith('funnel --bg'))?.split(':').at(-1)
      return { errore: false, testo: JSON.stringify(attivo ? { AllowFunnel: { 'pc.rete.ts.net:443': true }, Web: { 'pc.rete.ts.net:443': { Handlers: { '/': { Proxy: `http://127.0.0.1:${porta}` } } } } } : {}) }
    }
    if (arg[1] === '--bg') attivo = true
    if (arg.at(-1) === 'off') attivo = false
    return { errore: false, testo: '' }
  }
  const conTunnel: Contesto = { ...ctx, tailscale: ts }
  await esegui(conTunnel, 'sessione.avvia', { campagna: 'tunnel' })
  assert.ok(!comandi.some((c) => c.startsWith('funnel --bg')), 'non scelto: niente tunnel')
  await esegui(conTunnel, 'sessione.termina', {})
  await esegui(conTunnel, 'accoglienza.tunnel', { acceso: true })
  const st = await esegui(conTunnel, 'sessione.avvia', { campagna: 'tunnel' }) as StatoAccoglienza
  assert.equal(st.indirizzi.fuori, 'https://pc.rete.ts.net')
  assert.ok(st.indirizzi.casa.length >= 0)
  await esegui(conTunnel, 'sessione.termina', {})
  assert.equal(attivo, false)
  assert.ok(comandi.includes('funnel --https=443 off'))
  // senza Tailscale la sessione si apre lo stesso e dice cosa manca
  const st2 = await esegui({ ...ctx, tailscale: async () => null }, 'sessione.avvia', { campagna: 'tunnel' }) as StatoAccoglienza
  assert.equal(st2.aperta, true)
  assert.match(st2.tunnel.problema ?? '', /non c'è Tailscale/)
  await esegui({ ...ctx, tailscale: async () => null }, 'sessione.termina', {})
  await esegui(ctx, 'accoglienza.tunnel', { acceso: false })
})

test('la posta: il client SMTP entra e spedisce', async () => {
  const ricevuto: string[] = []
  const server = createServer((s) => {
    s.write('220 pronto\r\n')
    let dati = false
    s.on('data', (x) => {
      for (const riga of x.toString().split('\r\n').filter(Boolean)) {
        ricevuto.push(riga)
        if (dati) { if (riga === '.') { dati = false; s.write('250 ok\r\n') } continue }
        if (riga.startsWith('EHLO')) s.write('250-ciao\r\n250 AUTH LOGIN\r\n')
        else if (riga === 'AUTH LOGIN' || ricevuto.length === 3) s.write('334 VXNlcm5hbWU6\r\n')
        else if (ricevuto.length === 4) s.write('235 dentro\r\n')
        else if (riga === 'DATA') { dati = true; s.write('354 vai\r\n') }
        else if (riga === 'QUIT') s.end('221 ciao\r\n')
        else s.write('250 ok\r\n')
      }
    })
  })
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok))
  const porta = (server.address() as { port: number }).port
  const esito = await parla({ host: '127.0.0.1', porta, sicurezza: 'nessuna' }, 'master@esempio.it', 'pw', { a: 'g@esempio.it', oggetto: 'Prova è', testo: 'Riga\n.punto' })
  server.close()
  assert.equal(esito, 'spedita a g@esempio.it')
  assert.ok(ricevuto.includes('RCPT TO:<g@esempio.it>'))
  assert.ok(ricevuto.includes('..punto'))
  assert.ok(ricevuto.includes(Buffer.from('pw').toString('base64')))
})
