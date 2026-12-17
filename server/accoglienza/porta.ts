// La PORTA D'ACCOGLIENZA dei giocatori (specs/004-telefoni-al-tavolo, Nico 15/12/2026). Si apre con «Avvia sessione» e si
// chiude con «Termina sessione»; è separata dalla porta del master (che resta solo su questo PC) e risponde SOLO alle
// azioni dei giocatori. Due vie, aperte e chiuse insieme: la rete di casa (sempre) e il tunnel (se scelto nelle
// Impostazioni). Il dispositivo le tiene tutte e due, prova prima casa e passa al tunnel da solo.
// Ogni dispositivo ha la sua coda (C11): le sue richieste vanno in fila, quelle degli altri non aspettano.

import { createServer, type IncomingMessage, type Server } from 'node:http'
import { networkInterfaces } from 'node:os'
import { Errore, type Contesto } from '../azioni/catalogo.ts'
import { codiceDi } from '../../condiviso/errori.ts'
import { campagna } from '../db/campagna.ts'
import * as anagrafe from '../nucleo/anagrafe.ts'
import * as rubrica from './rubrica.ts'
import * as partecipanti from './partecipanti.ts'
import * as tunnel from '../centralino/tunnel.ts'
import { postaPronta, spedisci } from '../centralino/centralino.ts'
import type { Dispositivo, Indirizzi, PaginaProfilo, StatoAccoglienza, VoceCatalogo } from '../../condiviso/tipi.ts'

/** Dove lavora l'accoglienza: i dati, il tunnel (finto nelle prove), la porta e la rete (nelle prove: porta 0, solo questo PC). */
export interface LuogoAccoglienza extends tunnel.LuogoTunnel { portaGiocatori?: number; reteGiocatori?: string }
const PORTA = 4501

interface Sessione { server: Server; porta: number; campagna: string; fuori: string | null; problema?: string; link?: string; seduti: Map<string, string> }
let sessione: Sessione | null = null

/** Gli indirizzi di casa: gli IPv4 della rete locale del PC. */
function casa(porta: number): string[] {
  return Object.values(networkInterfaces()).flat().filter((x) => x && x.family === 'IPv4' && !x.internal).slice(0, 4).map((x) => `http://${x!.address}:${porta}`)
}
export function indirizzi(l: LuogoAccoglienza): Indirizzi {
  return { casa: casa(sessione?.porta ?? l.portaGiocatori ?? PORTA), fuori: sessione?.fuori ?? null }
}
/** L'indirizzo da mettere nei link delle mail: il tunnel se c'è (vale ovunque), se no la rete di casa. */
const base = (l: LuogoAccoglienza) => { const i = indirizzi(l); return i.fuori ?? i.casa[0] ?? `http://127.0.0.1:${sessione?.porta ?? PORTA}` }

export function stato(l: LuogoAccoglienza): StatoAccoglienza {
  const t: StatoAccoglienza['tunnel'] = { scelto: rubrica.tunnelScelto(l) }
  if (sessione?.problema) t.problema = sessione.problema
  if (sessione?.link) t.link = sessione.link
  return { aperta: !!sessione, campagna: sessione?.campagna ?? null, porta: sessione?.porta ?? null, indirizzi: indirizzi(l), tunnel: t, seduti: sessione?.seduti.size ?? 0 }
}

// ---------- le azioni dei giocatori (solo queste passano dalla porta d'accoglienza) ----------
interface AzioneGiocatore extends VoceCatalogo { conGettone: boolean; esegui(l: LuogoAccoglienza, dati: Record<string, unknown>, chi: Dispositivo | null): unknown }
const AZIONI = new Map<string, AzioneGiocatore>()
const area = 'Giocatore'
const azione = (a: AzioneGiocatore) => AZIONI.set(a.nome, a)

azione({ nome: 'giocatore.entra', area, conGettone: false, descrizione: 'Primo ingresso con un invito del master: { invito, nome, parola, email?, dispositivo? } → gettone del dispositivo, profilo, indirizzi', esegui(l, d) {
  const r = rubrica.usaInvito(l, d)
  rubrica.annota(l, r.profilo.codice, `Entrato con un invito dal dispositivo «${r.dispositivo.nome}»`)
  partecipanti.lega(l, r.invito.campagna, r.profilo.codice, r.invito.pg)
  return { gettone: r.gettone, dispositivo: r.dispositivo, profilo: r.profilo, campagna: r.invito.campagna, indirizzi: indirizzi(l) }
} })
azione({ nome: 'giocatore.accedi', area, conGettone: false, descrizione: 'Accesso da un dispositivo nuovo col nome e la parola del profilo: { nome, parola, dispositivo? }; se il profilo ha un\'email il dispositivo aspetta il link della mail', async esegui(l, d) {
  const posta = postaPronta(l)
  const r = rubrica.accedi(l, d, posta)
  rubrica.annota(l, r.profilo.codice, `Accesso da un dispositivo nuovo («${r.dispositivo.nome}»)${r.dispositivo.confermato ? '' : ', in attesa della mail'}`)
  if (r.conferma && r.profilo.email) {
    await spedisci(l, { a: r.profilo.email, oggetto: 'Conferma il nuovo dispositivo', testo: [
      `Ciao ${r.profilo.nome},`, '', `qualcuno è entrato nel tuo profilo da un dispositivo nuovo («${r.dispositivo.nome}»).`,
      'Se sei tu, apri questo link DA QUEL DISPOSITIVO entro un\'ora:', '', `${base(l)}/conferma/${r.conferma}`, '',
      'Se non sei tu, ignora questa mail: senza il link quel dispositivo non entra.',
    ].join('\n') }).catch(() => { throw new Errore('Il dispositivo aspetta la conferma, ma la mail non è partita: chiedi al master di confermarlo') })
  }
  return { gettone: r.gettone, dispositivo: r.dispositivo, profilo: r.profilo, attesa: !r.dispositivo.confermato, indirizzi: indirizzi(l) }
} })
azione({ nome: 'giocatore.tavolo', area, conGettone: true, descrizione: 'Il tavolo aperto: campagna, i miei PG, gli indirizzi aggiornati (casa e tunnel)', esegui(l, _d, chi) {
  const s = sessione!
  const db = campagna(l.dati, s.campagna)
  if (!partecipanti.partecipa(db, chi!.profilo)) throw new Errore('Non sei in questa campagna: chiedi un invito al master')
  return { campagna: s.campagna, pg: partecipanti.pgDi(db, chi!.profilo), seduto: s.seduti.get(chi!.codice) ?? null, indirizzi: indirizzi(l) }
} })
azione({ nome: 'giocatore.siedi', area, conGettone: true, descrizione: 'Entra al tavolo come uno dei miei PG: { pg }', esegui(l, d, chi) {
  const s = sessione!
  const db = campagna(l.dati, s.campagna)
  const pg = partecipanti.pgDi(db, chi!.profilo).find((e) => e.codice === d.pg)
  if (!pg) throw new Errore('Questo PG non è tuo')
  s.seduti.set(chi!.codice, pg.codice)
  rubrica.annota(l, chi!.profilo, `Al tavolo di ${s.campagna} come ${pg.nome}`)
  return anagrafe.leggi(db, pg.codice)
} })
azione({ nome: 'giocatore.esci', area, conGettone: true, descrizione: 'Toglie questo dispositivo dal profilo: il suo gettone non apre più', esegui(l, _d, chi) {
  sessione?.seduti.delete(chi!.codice)
  rubrica.annota(l, chi!.profilo, `Tolto il dispositivo «${chi!.nome}»`)
  return rubrica.dimentica(l, chi!.codice)
} })

// ---------- profilo e amici (Nico 15/12/2026, specs/005-profili-amici) ----------
azione({ nome: 'giocatore.registra', area, conGettone: false, descrizione: 'Crea un profilo senza invito e ricorda il dispositivo: { nome, parola, email?, dispositivo? }', esegui(l, d) {
  const r = rubrica.registra(l, d)
  rubrica.annota(l, r.profilo.codice, `Profilo creato dal dispositivo «${r.dispositivo.nome}»`)
  return { ...r, indirizzi: indirizzi(l) }
} })
azione({ nome: 'giocatore.profilo', area, conGettone: true, descrizione: 'La pagina del profilo personale: profilo, dispositivi, partite coi PG, amici e richieste, ultime attività', esegui(l, _d, chi) {
  const codice = chi!.profilo
  return {
    profilo: rubrica.profilo(l, codice), dispositivi: rubrica.dispositiviDi(l, codice),
    partite: rubrica.partiteDi(l, codice).map((c) => ({ campagna: c, pg: partecipanti.pgDi(campagna(l.dati, c), codice).map((e) => ({ codice: e.codice, nome: e.nome })) })),
    amici: rubrica.amici(l, codice), attivita: rubrica.attivita(l, codice),
  } satisfies PaginaProfilo
} })
azione({ nome: 'giocatore.modifica', area, conGettone: true, descrizione: 'Cambia il proprio profilo: { nome?, email?, presentazione?, parola? + vecchia }', esegui(l, d, chi) {
  const p = rubrica.modifica(l, chi!.profilo, d)
  rubrica.annota(l, chi!.profilo, `Profilo cambiato (${Object.keys(d).filter((k) => k !== 'vecchia').join(', ') || 'niente'})`)
  return p
} })
azione({ nome: 'giocatore.amici', area, conGettone: true, descrizione: 'I miei amici e le richieste ricevute e mandate', esegui: (l, _d, chi) => rubrica.amici(l, chi!.profilo) })
azione({ nome: 'giocatore.amici.proposti', area, conGettone: true, descrizione: 'I giocatori con cui condivido almeno una partita e non sono ancora amici', esegui: (l, _d, chi) => rubrica.proposti(l, chi!.profilo) })
azione({ nome: 'giocatore.amici.cerca', area, conGettone: true, descrizione: 'Cerca i profili per nome: { testo }', esegui: (l, d, chi) => rubrica.cercaProfili(l, chi!.profilo, d.testo) })
azione({ nome: 'giocatore.amici.chiedi', area, conGettone: true, descrizione: 'Chiede l\'amicizia a un profilo (se l\'aveva già chiesta lui, si diventa amici): { profilo }', esegui: (l, d, chi) => rubrica.chiediAmicizia(l, chi!.profilo, d.profilo) })
azione({ nome: 'giocatore.amici.accetta', area, conGettone: true, descrizione: 'Accetta una richiesta d\'amicizia ricevuta: { profilo }', esegui: (l, d, chi) => rubrica.accettaAmicizia(l, chi!.profilo, d.profilo) })
azione({ nome: 'giocatore.amici.togli', area, conGettone: true, descrizione: 'Rifiuta una richiesta, ritira la propria o toglie un amico: { profilo }', esegui: (l, d, chi) => rubrica.togliAmicizia(l, chi!.profilo, d.profilo) })

export const catalogoGiocatore = (): VoceCatalogo[] => [...AZIONI.values()].map(({ nome, descrizione, area }) => ({ nome, descrizione, area }))

/** Esegue un'azione del giocatore: il gettone dice chi è, il server decide (il giudice è lui). */
export async function eseguiGiocatore(l: LuogoAccoglienza, nome: string, dati: unknown, gettone: string | null): Promise<unknown> {
  const a = AZIONI.get(nome)
  if (!a) throw new Errore(`Azione sconosciuta: ${nome}`)
  if (!sessione) throw new Errore('Il tavolo è chiuso')
  let chi: Dispositivo | null = null
  if (a.conGettone) {
    chi = rubrica.chiE(l, gettone)
    if (!chi) throw new Errore('Dispositivo sconosciuto o tolto: accedi di nuovo')
    if (!chi.confermato) throw new Errore('Il dispositivo aspetta la conferma: apri il link della mail da qui')
  }
  return a.esegui(l, dati && typeof dati === 'object' ? dati as Record<string, unknown> : {}, chi)
}

// ---------- la coda per dispositivo (C11) ----------
const CODE = new Map<string, Promise<unknown>>()
function inFila<T>(chi: string, fai: () => Promise<T>): Promise<T> {
  const prima = CODE.get(chi) ?? Promise.resolve()
  const questa = prima.catch(() => undefined).then(fai)
  const coda = questa.catch(() => undefined)
  CODE.set(chi, coda)
  void coda.then(() => { if (CODE.get(chi) === coda) CODE.delete(chi) })
  return questa
}

const corpo = (req: IncomingMessage) => new Promise<string>((ok, no) => {
  let c = ''
  req.on('data', (x) => { c += x; if (c.length > 1e6) { req.destroy(); no(new Errore('Troppi dati')) } })
  req.on('end', () => ok(c))
})

function apriServer(l: LuogoAccoglienza): Server {
  return createServer(async (req, res) => {
    const url = new URL(req.url ?? '/', 'http://x')
    const json = (code: number, x: unknown) => { res.writeHead(code, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }); res.end(JSON.stringify(x)) }
    const testo = (code: number, t: string) => { res.writeHead(code, { 'content-type': 'text/plain; charset=utf-8' }); res.end(t) }
    try {
      if (url.pathname === '/api/catalogo' && req.method === 'GET') return json(200, catalogoGiocatore())
      const c = /^\/conferma\/([\w-]{20,100})$/.exec(url.pathname)
      if (c && req.method === 'GET') { const dv = rubrica.conferma(l, c[1]); rubrica.annota(l, dv.profilo, `Confermato dalla mail il dispositivo «${dv.nome}»`); return testo(200, 'Dispositivo confermato: torna al Codex, sei dentro.') }
      if (url.pathname === '/api/giocatore' && req.method === 'POST') {
        const r = JSON.parse(await corpo(req) || '{}') as { nome?: unknown; dati?: unknown }
        const gettone = /^Bearer (\S+)$/.exec(req.headers.authorization ?? '')?.[1] ?? null
        const fila = gettone ? `g:${gettone.slice(0, 16)}` : `ip:${req.socket.remoteAddress ?? ''}`
        return json(200, { ok: true, esito: await inFila(fila, () => eseguiGiocatore(l, String(r.nome ?? ''), r.dati, gettone)) })
      }
      return testo(404, 'Qui c\'è solo la porta dei giocatori')
    } catch (e) {
      if (url.pathname.startsWith('/conferma/')) return testo(400, (e as Error).message)
      return json(e instanceof Errore || e instanceof SyntaxError ? 400 : 500, { ok: false, errore: (e as Error).message, codice: codiceDi(e) })
    }
  })
}

/** «Avvia sessione»: apre la porta d'accoglienza per una campagna e, se scelto, il tunnel. */
export async function avvia(l: LuogoAccoglienza, id: unknown): Promise<StatoAccoglienza> {
  campagna(l.dati, id)
  if (sessione) {
    if (sessione.campagna === id) return stato(l)
    throw new Errore(`C'è già una sessione aperta (${sessione.campagna}): terminala prima`)
  }
  const server = apriServer(l)
  const porta = await new Promise<number>((ok, no) => {
    server.once('error', (e: NodeJS.ErrnoException) => no(new Errore(e.code === 'EADDRINUSE' ? `La porta ${l.portaGiocatori ?? PORTA} è già usata da un altro programma` : e.message)))
    server.listen(l.portaGiocatori ?? PORTA, l.reteGiocatori ?? '0.0.0.0', () => { const a = server.address(); ok(typeof a === 'object' && a ? a.port : PORTA) })
  })
  sessione = { server, porta, campagna: id as string, fuori: null, seduti: new Map() }
  if (rubrica.tunnelScelto(l)) {
    const t = await tunnel.apri(l, porta)
    sessione.fuori = t.indirizzo
    if (t.problema) sessione.problema = t.problema
    if (t.link) sessione.link = t.link
  }
  return stato(l)
}

/** «Termina sessione»: chiude il tunnel e la porta; i dispositivi restano ricordati per la prossima volta. */
export async function termina(l: LuogoAccoglienza): Promise<StatoAccoglienza> {
  const s = sessione
  if (!s) return stato(l)
  if (s.fuori || rubrica.tunnelScelto(l)) await tunnel.chiudi(l, s.porta)
  sessione = null
  await new Promise<void>((ok) => { s.server.close(() => ok()); s.server.closeAllConnections() })
  return stato(l)
}

/** Manda per mail un invito: il link porta al tavolo e insegna al dispositivo gli indirizzi (il QR resta l'alternativa). */
export async function mandaInvito(l: LuogoAccoglienza, invito: { codice: string; campagna: string }, email: string) {
  return spedisci(l, { a: email, oggetto: 'Sei invitato al tavolo', testo: [
    'Ciao,', '', `il master ti invita nella campagna «${invito.campagna}».`,
    'Apri questo link dal telefono o dal PC con cui giocherai (vale 24 ore):', '', `${base(l)}/?invito=${invito.codice}`, '',
    `Oppure scrivi il codice ${invito.codice} nel Codex.`,
  ].join('\n') })
}
