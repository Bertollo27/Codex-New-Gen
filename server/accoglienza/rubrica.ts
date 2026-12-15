// La RUBRICA del PC del master (specs/004-telefoni-al-tavolo): i profili dei giocatori legati a questo PC, i loro
// dispositivi ricordati e gli inviti. Un profilo nasce una volta, con un invito; da lì il giocatore entra da qualunque
// dispositivo col suo nome e la sua parola, e un dispositivo ricordato non si abbina mai più.
// Della parola resta solo l'impronta scrypt, del gettone del dispositivo solo l'impronta sha256: il file non apre niente.
// Accesso da un dispositivo mai visto (Nico 15/12/2026): se il profilo ha un'email e il master ha collegato la posta,
// il dispositivo resta in attesa finché il giocatore non apre il link che gli arriva per mail.
// File: <dati>/accoglienza/rubrica.json. Il legame profilo → PG sta nella campagna (gioco_partecipanti).

import { createHash, randomBytes, randomInt, scryptSync, timingSafeEqual } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import { nuovoCodice } from '../nucleo/codici.ts'
import { emailValida } from '../centralino/smtp.ts'
import type { Dispositivo, Invito, ProfiloGiocatore } from '../../condiviso/tipi.ts'

interface ProfiloSalvato extends ProfiloGiocatore { sale: string; impronta: string }
interface DispositivoSalvato extends Dispositivo { impronta: string; conferma: { impronta: string; scade: string } | null }
interface Rubrica { profili: ProfiloSalvato[]; dispositivi: DispositivoSalvato[]; inviti: Invito[]; tunnel: boolean }
export interface LuogoRubrica { dati: string }

const DURATA_INVITO = 24 * 3600_000
const DURATA_CONFERMA = 3600_000
const SEGNI_INVITO = '23456789ABCDEFGHJKMNPQRSTVWXYZ'
const file = (l: LuogoRubrica) => join(l.dati, 'accoglienza', 'rubrica.json')
const adesso = () => new Date().toISOString()

function leggi(l: LuogoRubrica): Rubrica {
  const f = file(l)
  return existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) as Rubrica : { profili: [], dispositivi: [], inviti: [], tunnel: false }
}
function scrivi(l: LuogoRubrica, r: Rubrica) {
  const f = file(l)
  mkdirSync(dirname(f), { recursive: true })
  r.inviti = r.inviti.filter((i) => Date.parse(i.scade) > Date.now())
  writeFileSync(f + '.tmp', JSON.stringify(r, null, 1)); renameSync(f + '.tmp', f)
}

const improntaParola = (parola: string, sale: string) => scryptSync(parola, Buffer.from(sale, 'base64'), 32).toString('base64')
const improntaGettone = (gettone: string) => createHash('sha256').update(gettone).digest('base64')
const profiloPulito = ({ sale: _s, impronta: _i, ...p }: ProfiloSalvato): ProfiloGiocatore => p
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
    p = { codice: nuovoCodice('pf', r.profili.map((x) => x.codice)), nome, email: null, creato: adesso(), sale, impronta: improntaParola(parola, sale) }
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
