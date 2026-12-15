// La RUBRICA del PC del master (specs/004-telefoni-al-tavolo): i profili dei giocatori legati a questo PC, i loro
// dispositivi ricordati e gli inviti. Un profilo nasce una volta, con un invito; da lì il giocatore entra da qualunque
// dispositivo col suo nome e la sua parola, e un dispositivo ricordato non si abbina mai più.
// Della parola resta solo l'impronta scrypt, del gettone del dispositivo solo l'impronta sha256: il file non apre niente.
// Accesso da un dispositivo mai visto (Nico 15/12/2026): se il profilo ha un'email e il master ha collegato la posta,
// il dispositivo resta in attesa finché il giocatore non apre il link che gli arriva per mail.
// Profili e amici (Nico 15/12/2026, specs/005-profili-amici): un profilo si crea anche senza invito; gli amici si
// propongono fra chi condivide almeno una partita e si cercano per nome; ogni profilo ha il suo registro delle attività.
// File: <dati>/accoglienza/rubrica.json (+ registro.jsonl). Il legame profilo → PG sta nella campagna (gioco_partecipanti);
// la rubrica tiene solo l'indice profilo → campagne, per rispondere senza aprire tutte le campagne.

import { createHash, randomBytes, randomInt, scryptSync, timingSafeEqual } from 'node:crypto'
import { appendFileSync, existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import { nuovoCodice } from '../nucleo/codici.ts'
import { emailValida } from '../centralino/smtp.ts'
import type { AttivitaProfilo, Amici, Dispositivo, Invito, ProfiloGiocatore, ProfiloPubblico } from '../../condiviso/tipi.ts'

interface ProfiloSalvato extends ProfiloGiocatore { sale: string; impronta: string }
interface DispositivoSalvato extends Dispositivo { impronta: string; conferma: { impronta: string; scade: string } | null }
interface Amicizia { da: string; a: string; stato: 'richiesta' | 'amici'; quando: string }
interface Rubrica { profili: ProfiloSalvato[]; dispositivi: DispositivoSalvato[]; inviti: Invito[]; tunnel: boolean; partite: Record<string, string[]>; amicizie: Amicizia[] }
export interface LuogoRubrica { dati: string }

const DURATA_INVITO = 24 * 3600_000
const DURATA_CONFERMA = 3600_000
const SEGNI_INVITO = '23456789ABCDEFGHJKMNPQRSTVWXYZ'
const file = (l: LuogoRubrica) => join(l.dati, 'accoglienza', 'rubrica.json')
const adesso = () => new Date().toISOString()

function leggi(l: LuogoRubrica): Rubrica {
  const f = file(l)
  const r = existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) as Partial<Rubrica> : {}
  return { profili: [], dispositivi: [], inviti: [], tunnel: false, partite: {}, amicizie: [], ...r }
}
function scrivi(l: LuogoRubrica, r: Rubrica) {
  const f = file(l)
  mkdirSync(dirname(f), { recursive: true })
  r.inviti = r.inviti.filter((i) => Date.parse(i.scade) > Date.now())
  writeFileSync(f + '.tmp', JSON.stringify(r, null, 1)); renameSync(f + '.tmp', f)
}

const improntaParola = (parola: string, sale: string) => scryptSync(parola, Buffer.from(sale, 'base64'), 32).toString('base64')
const improntaGettone = (gettone: string) => createHash('sha256').update(gettone).digest('base64')
const profiloPulito = ({ sale: _s, impronta: _i, ...p }: ProfiloSalvato): ProfiloGiocatore => ({ ...p, presentazione: p.presentazione ?? '' })
const pubblico = (p: ProfiloSalvato): ProfiloPubblico => ({ codice: p.codice, nome: p.nome, presentazione: p.presentazione ?? '' })
const dispositivoPulito = ({ impronta: _i, conferma: _c, ...d }: DispositivoSalvato): Dispositivo => d

function nomeValido(x: unknown): string {
  const n = typeof x === 'string' ? x.trim() : ''
  if (!n || n.length > 40) throw new Errore('Il nome del profilo va da 1 a 40 segni')
  return n
}
function parolaValida(x: unknown): string {
  if (typeof x !== 'string' || x.length < 4 || x.length > 200) throw new Errore('La parola d\'accesso vuole almeno 4 segni')
  return x
}

// tentativi sbagliati per nome: dopo 5 in 10 minuti il nome aspetta
const SBAGLI = new Map<string, number[]>()
function controllaSbagli(nome: string) {
  const k = nome.toLowerCase()
  const recenti = (SBAGLI.get(k) ?? []).filter((t) => Date.now() - t < 10 * 60_000)
  SBAGLI.set(k, recenti)
  if (recenti.length >= 5) throw new Errore('Troppi tentativi sbagliati: riprova fra qualche minuto')
}

/** Un dispositivo nuovo per il profilo: il gettone esce una volta sola, qui. */
function ricorda(r: Rubrica, profilo: string, nome: unknown, daConfermare: boolean): { gettone: string; dispositivo: Dispositivo; conferma: string | null } {
  const gettone = randomBytes(32).toString('base64url')
  const conferma = daConfermare ? randomBytes(24).toString('base64url') : null
  const d: DispositivoSalvato = {
    codice: nuovoCodice('dv', r.dispositivi.map((x) => x.codice)), profilo,
    nome: typeof nome === 'string' && nome.trim() ? nome.trim().slice(0, 40) : 'Dispositivo', confermato: !conferma, creato: adesso(), visto: adesso(),
    impronta: improntaGettone(gettone), conferma: conferma ? { impronta: improntaGettone(conferma), scade: new Date(Date.now() + DURATA_CONFERMA).toISOString() } : null,
  }
  r.dispositivi.push(d)
  return { gettone, dispositivo: dispositivoPulito(d), conferma }
}

// ---------- il master ----------
export function invita(l: LuogoRubrica, campagna: string, pg: string | null): Invito {
  const r = leggi(l)
  const presi = new Set(r.inviti.map((i) => i.codice))
  let codice = ''
  do { codice = Array.from({ length: 6 }, () => SEGNI_INVITO[randomInt(SEGNI_INVITO.length)]).join('') } while (presi.has(codice))
  const invito: Invito = { codice, campagna, pg, scade: new Date(Date.now() + DURATA_INVITO).toISOString() }
  r.inviti.push(invito)
  scrivi(l, r)
  return invito
}
export const inviti = (l: LuogoRubrica): Invito[] => leggi(l).inviti.filter((i) => Date.parse(i.scade) > Date.now())

export function profili(l: LuogoRubrica): (ProfiloGiocatore & { dispositivi: Dispositivo[] })[] {
  const r = leggi(l)
  return r.profili.map((p) => ({ ...profiloPulito(p), dispositivi: r.dispositivi.filter((d) => d.profilo === p.codice).map((d) => dispositivoPulito(d)) }))
}
export function profilo(l: LuogoRubrica, codice: unknown): ProfiloGiocatore {
  const p = leggi(l).profili.find((x) => x.codice === codice)
  if (!p) throw new Errore(`Profilo sconosciuto: ${String(codice)}`)
  return profiloPulito(p)
}

/** Toglie un dispositivo (il master, o il giocatore dal suo): il suo gettone non apre più. */
export function dimentica(l: LuogoRubrica, codice: unknown): boolean {
  const r = leggi(l)
  const prima = r.dispositivi.length
  r.dispositivi = r.dispositivi.filter((d) => d.codice !== codice)
  if (r.dispositivi.length === prima) throw new Errore(`Dispositivo sconosciuto: ${String(codice)}`)
  scrivi(l, r)
  return true
}

export const tunnelScelto = (l: LuogoRubrica) => leggi(l).tunnel
export function scegliTunnel(l: LuogoRubrica, acceso: boolean) {
  const r = leggi(l)
  r.tunnel = acceso
  scrivi(l, r)
}

// ---------- il giocatore ----------
/** Usa un invito: crea il profilo (o entra in quello che ha già, con la sua parola) e ricorda il dispositivo. */
export function usaInvito(l: LuogoRubrica, d: { invito?: unknown; nome?: unknown; parola?: unknown; email?: unknown; dispositivo?: unknown }) {
  const r = leggi(l)
  const codice = String(d.invito ?? '').trim().toUpperCase()
  const invito = r.inviti.find((i) => i.codice === codice && Date.parse(i.scade) > Date.now())
  if (!invito) throw new Errore('Invito sconosciuto o scaduto: chiedine uno nuovo al master')
  const nome = nomeValido(d.nome)
  const parola = parolaValida(d.parola)
  let p = r.profili.find((x) => x.nome.toLowerCase() === nome.toLowerCase())
  if (p) {
    controllaSbagli(nome)
    if (!timingSafeEqual(Buffer.from(improntaParola(parola, p.sale)), Buffer.from(p.impronta))) {
      SBAGLI.get(nome.toLowerCase())!.push(Date.now())
      throw new Errore('Questo nome c\'è già e la parola non è la sua')
    }
  } else {
    const sale = randomBytes(16).toString('base64')
    p = { codice: nuovoCodice('pf', r.profili.map((x) => x.codice)), nome, email: null, presentazione: '', creato: adesso(), sale, impronta: improntaParola(parola, sale) }
    r.profili.push(p)
  }
  if (d.email !== undefined && d.email !== null && d.email !== '') {
    if (!emailValida(d.email)) throw new Errore('Email non valida')
    p.email = d.email.trim()
  }
  r.inviti = r.inviti.filter((i) => i !== invito)
  const { gettone, dispositivo } = ricorda(r, p.codice, d.dispositivo, false)
  scrivi(l, r)
  return { gettone, dispositivo, profilo: profiloPulito(p), invito }
}

/** Accesso da un dispositivo nuovo col nome e la parola del profilo: niente invito, niente master. Con posta = true e un'email
 * nel profilo il dispositivo aspetta la conferma: il codice di conferma torna SOLO a chi spedisce la mail, mai al dispositivo. */
export function accedi(l: LuogoRubrica, d: { nome?: unknown; parola?: unknown; dispositivo?: unknown }, posta: boolean) {
  const nome = nomeValido(d.nome)
  controllaSbagli(nome)
  const r = leggi(l)
  const p = r.profili.find((x) => x.nome.toLowerCase() === nome.toLowerCase())
  const ok = p && timingSafeEqual(Buffer.from(improntaParola(parolaValida(d.parola), p.sale)), Buffer.from(p.impronta))
  if (!p || !ok) {
    SBAGLI.set(nome.toLowerCase(), [...(SBAGLI.get(nome.toLowerCase()) ?? []), Date.now()])
    throw new Errore('Nome o parola sbagliati')
  }
  const ricordato = ricorda(r, p.codice, d.dispositivo, posta && !!p.email)
  scrivi(l, r)
  return { ...ricordato, profilo: profiloPulito(p) }
}

/** Il link della mail: conferma il dispositivo in attesa. */
export function conferma(l: LuogoRubrica, codice: unknown): Dispositivo {
  if (typeof codice !== 'string' || codice.length < 20) throw new Errore('Link di conferma non valido')
  const r = leggi(l)
  const impronta = improntaGettone(codice)
  const d = r.dispositivi.find((x) => x.conferma?.impronta === impronta)
  if (!d || Date.parse(d.conferma!.scade) < Date.now()) throw new Errore('Link di conferma sconosciuto o scaduto: accedi di nuovo dal dispositivo')
  d.confermato = true; d.conferma = null
  scrivi(l, r)
  return dispositivoPulito(d)
}

/** Il master conferma a mano un dispositivo in attesa (per esempio se la mail non è arrivata). */
export function confermaDalMaster(l: LuogoRubrica, codice: unknown): Dispositivo {
  const r = leggi(l)
  const d = r.dispositivi.find((x) => x.codice === codice)
  if (!d) throw new Errore(`Dispositivo sconosciuto: ${String(codice)}`)
  d.confermato = true; d.conferma = null
  scrivi(l, r)
  return dispositivoPulito(d)
}

/** Il master scrive o toglie l'email di un profilo. */
export function cambiaEmail(l: LuogoRubrica, codice: unknown, email: unknown): ProfiloGiocatore {
  const r = leggi(l)
  const p = r.profili.find((x) => x.codice === codice)
  if (!p) throw new Errore(`Profilo sconosciuto: ${String(codice)}`)
  if (email === null || email === '') p.email = null
  else if (emailValida(email)) p.email = email.trim()
  else throw new Errore('Email non valida')
  scrivi(l, r)
  return profiloPulito(p)
}

/** Il dispositivo che porta questo gettone, o null (gettone sconosciuto o tolto). Aggiorna «visto» al massimo ogni minuto. */
export function chiE(l: LuogoRubrica, gettone: unknown): Dispositivo | null {
  if (typeof gettone !== 'string' || gettone.length < 20) return null
  const r = leggi(l)
  const impronta = improntaGettone(gettone)
  const d = r.dispositivi.find((x) => x.impronta === impronta)
  if (!d) return null
  if (Date.now() - Date.parse(d.visto) > 60_000) { d.visto = adesso(); scrivi(l, r) }
  return dispositivoPulito(d)
}

// ---------- registro delle attività dei profili ----------
const fileRegistro = (l: LuogoRubrica) => join(l.dati, 'accoglienza', 'registro.jsonl')
/** Annota un'attività di un profilo (mai parole, gettoni o codici di conferma). */
export function annota(l: LuogoRubrica, profilo: string, cosa: string) {
  const f = fileRegistro(l)
  mkdirSync(dirname(f), { recursive: true })
  appendFileSync(f, JSON.stringify({ profilo, quando: adesso(), cosa }) + '\n')
}
/** Le ultime attività di un profilo, dalla più recente. */
export function attivita(l: LuogoRubrica, profilo: string, quante = 50): AttivitaProfilo[] {
  const f = fileRegistro(l)
  if (!existsSync(f)) return []
  const tutte = readFileSync(f, 'utf8').split('\n').filter(Boolean).map((r) => JSON.parse(r) as AttivitaProfilo & { profilo: string })
  return tutte.filter((r) => r.profilo === profilo).slice(-quante).reverse().map(({ quando, cosa }) => ({ quando, cosa }))
}

// ---------- creazione e cura del profilo ----------
/** Crea un profilo senza invito (entrerà nelle campagne con un invito o col master) e ricorda il dispositivo. */
export function registra(l: LuogoRubrica, d: { nome?: unknown; parola?: unknown; email?: unknown; dispositivo?: unknown }) {
  const r = leggi(l)
  const nome = nomeValido(d.nome)
  if (r.profili.some((x) => x.nome.toLowerCase() === nome.toLowerCase())) throw new Errore('Questo nome è già preso: scegline un altro')
  const parola = parolaValida(d.parola)
  const email = d.email === undefined || d.email === null || d.email === '' ? null : emailValida(d.email) ? d.email.trim() : (() => { throw new Errore('Email non valida') })()
  const sale = randomBytes(16).toString('base64')
  const p: ProfiloSalvato = { codice: nuovoCodice('pf', r.profili.map((x) => x.codice)), nome, email, presentazione: '', creato: adesso(), sale, impronta: improntaParola(parola, sale) }
  r.profili.push(p)
  const { gettone, dispositivo } = ricorda(r, p.codice, d.dispositivo, false)
  scrivi(l, r)
  return { gettone, dispositivo, profilo: profiloPulito(p) }
}

/** Il giocatore cambia il suo profilo: nome, email, presentazione; la parola solo dando quella vecchia. */
export function modifica(l: LuogoRubrica, codice: string, d: { nome?: unknown; email?: unknown; presentazione?: unknown; parola?: unknown; vecchia?: unknown }): ProfiloGiocatore {
  const r = leggi(l)
  const p = r.profili.find((x) => x.codice === codice)
  if (!p) throw new Errore(`Profilo sconosciuto: ${codice}`)
  if (d.nome !== undefined) {
    const nome = nomeValido(d.nome)
    if (r.profili.some((x) => x !== p && x.nome.toLowerCase() === nome.toLowerCase())) throw new Errore('Questo nome è già preso: scegline un altro')
    p.nome = nome
  }
  if (d.email !== undefined) {
    if (d.email === null || d.email === '') p.email = null
    else if (emailValida(d.email)) p.email = d.email.trim()
    else throw new Errore('Email non valida')
  }
  if (d.presentazione !== undefined) p.presentazione = String(d.presentazione ?? '').trim().slice(0, 500)
  if (d.parola !== undefined) {
    if (typeof d.vecchia !== 'string' || !timingSafeEqual(Buffer.from(improntaParola(d.vecchia, p.sale)), Buffer.from(p.impronta))) throw new Errore('La parola vecchia non è giusta')
    p.sale = randomBytes(16).toString('base64')
    p.impronta = improntaParola(parolaValida(d.parola), p.sale)
  }
  scrivi(l, r)
  return profiloPulito(p)
}

export const dispositiviDi = (l: LuogoRubrica, profilo: string): Dispositivo[] => leggi(l).dispositivi.filter((d) => d.profilo === profilo).map(dispositivoPulito)

// ---------- indice profilo → campagne ----------
export function segnaPartita(l: LuogoRubrica, profilo: string, campagna: string, dentro: boolean) {
  const r = leggi(l)
  const prima = r.partite[profilo] ?? []
  const dopo = dentro ? [...new Set([...prima, campagna])] : prima.filter((c) => c !== campagna)
  if (dopo.length === prima.length && dopo.every((c, i) => c === prima[i])) return
  if (dopo.length) r.partite[profilo] = dopo
  else delete r.partite[profilo]
  scrivi(l, r)
}
export const partiteDi = (l: LuogoRubrica, profilo: string): string[] => leggi(l).partite[profilo] ?? []

// ---------- amici ----------
const coppia = (a: Amicizia, x: string, y: string) => (a.da === x && a.a === y) || (a.da === y && a.a === x)

export function amici(l: LuogoRubrica, profilo: string): Amici {
  const r = leggi(l)
  const di = (c: string) => pubblico(r.profili.find((p) => p.codice === c)!)
  const mie = r.amicizie.filter((a) => a.da === profilo || a.a === profilo)
  return {
    amici: mie.filter((a) => a.stato === 'amici').map((a) => di(a.da === profilo ? a.a : a.da)),
    ricevute: mie.filter((a) => a.stato === 'richiesta' && a.a === profilo).map((a) => di(a.da)),
    mandate: mie.filter((a) => a.stato === 'richiesta' && a.da === profilo).map((a) => di(a.a)),
  }
}

/** I proposti: chi condivide almeno una partita, senza amicizie o richieste già in corso. */
export function proposti(l: LuogoRubrica, profilo: string): (ProfiloPubblico & { insieme: string[] })[] {
  const r = leggi(l)
  const mie = new Set(r.partite[profilo] ?? [])
  return r.profili.filter((p) => p.codice !== profilo && !r.amicizie.some((a) => coppia(a, profilo, p.codice)))
    .map((p) => ({ ...pubblico(p), insieme: (r.partite[p.codice] ?? []).filter((c) => mie.has(c)) }))
    .filter((p) => p.insieme.length)
}

/** Ricerca per nome fra i profili di questo PC (al massimo 20). */
export function cercaProfili(l: LuogoRubrica, profilo: string, testo: unknown): ProfiloPubblico[] {
  const t = String(testo ?? '').trim().toLowerCase()
  if (t.length < 2) throw new Errore('Scrivi almeno 2 lettere del nome')
  return leggi(l).profili.filter((p) => p.codice !== profilo && p.nome.toLowerCase().includes(t)).slice(0, 20).map(pubblico)
}

/** Chiede l'amicizia; se l'altro l'aveva già chiesta, si diventa amici. */
export function chiediAmicizia(l: LuogoRubrica, da: string, a: unknown): Amici {
  const r = leggi(l)
  const altro = r.profili.find((p) => p.codice === a)
  if (!altro || altro.codice === da) throw new Errore('Profilo sconosciuto')
  const gia = r.amicizie.find((x) => coppia(x, da, altro.codice))
  if (gia?.stato === 'amici') throw new Errore('Siete già amici')
  if (gia?.da === da) throw new Errore('Richiesta già mandata')
  if (gia) { gia.stato = 'amici'; gia.quando = adesso() }
  else r.amicizie.push({ da, a: altro.codice, stato: 'richiesta', quando: adesso() })
  scrivi(l, r)
  const nomeDa = r.profili.find((p) => p.codice === da)!.nome
  if (gia) { annota(l, da, `Ora sei amico di ${altro.nome}`); annota(l, altro.codice, `Ora sei amico di ${nomeDa}`) }
  else { annota(l, da, `Chiesta l'amicizia a ${altro.nome}`); annota(l, altro.codice, `${nomeDa} ti chiede l'amicizia`) }
  return amici(l, da)
}
/** Accetta una richiesta ricevuta. */
export function accettaAmicizia(l: LuogoRubrica, profilo: string, da: unknown): Amici {
  const r = leggi(l)
  const x = r.amicizie.find((a) => a.da === da && a.a === profilo && a.stato === 'richiesta')
  if (!x) throw new Errore('Nessuna richiesta da questo profilo')
  return chiediAmicizia(l, profilo, da)
}
/** Rifiuta una richiesta, ritira la propria o toglie un amico. */
export function togliAmicizia(l: LuogoRubrica, profilo: string, altro: unknown): Amici {
  const r = leggi(l)
  const prima = r.amicizie.length
  r.amicizie = r.amicizie.filter((a) => !coppia(a, profilo, String(altro)))
  if (r.amicizie.length === prima) throw new Errore('Nessuna amicizia o richiesta con questo profilo')
  scrivi(l, r)
  return amici(l, profilo)
}
