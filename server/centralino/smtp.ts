// La POSTA del master (Nico 15/12/2026, specs/004-telefoni-al-tavolo): un piccolo client SMTP con la sola libreria di
// Node. Spedisce dall'account di posta del master (per Gmail: password per le app, custodita in cassaforte) e passa
// solo dal centralino (A34). Basta a mandare testi semplici: conferme dei dispositivi e inviti.

import { connect as tcp, type Socket } from 'node:net'
import { connect as tls, type TLSSocket } from 'node:tls'

export interface Server { host: string; porta: number; sicurezza: 'tls' | 'starttls' | 'nessuna' }
export interface Mail { a: string; oggetto: string; testo: string }

// i server dei fornitori più comuni, dal dominio dell'indirizzo del master
const NOTI: Record<string, Server> = {
  'gmail.com': { host: 'smtp.gmail.com', porta: 465, sicurezza: 'tls' },
  'googlemail.com': { host: 'smtp.gmail.com', porta: 465, sicurezza: 'tls' },
  'libero.it': { host: 'smtp.libero.it', porta: 465, sicurezza: 'tls' },
  'yahoo.com': { host: 'smtp.mail.yahoo.com', porta: 465, sicurezza: 'tls' },
  'yahoo.it': { host: 'smtp.mail.yahoo.com', porta: 465, sicurezza: 'tls' },
  'icloud.com': { host: 'smtp.mail.me.com', porta: 587, sicurezza: 'starttls' },
  'me.com': { host: 'smtp.mail.me.com', porta: 587, sicurezza: 'starttls' },
}

export const emailValida = (x: unknown): x is string => typeof x === 'string' && /^[^\s@<>]+@[^\s@<>]+\.[a-z]{2,}$/i.test(x)

/** Il server di un indirizzo: noto dal dominio, o scritto come «indirizzo@dominio smtp.server:porta». */
export function serverDi(indirizzo: string): Server | null {
  const [email, scritto] = indirizzo.trim().split(/\s+/)
  if (scritto) {
    const m = /^([\w.-]+):(\d+)$/.exec(scritto)
    if (!m) return null
    const porta = Number(m[2])
    return { host: m[1], porta, sicurezza: porta === 465 ? 'tls' : 'starttls' }
  }
  return NOTI[email.split('@')[1]?.toLowerCase() ?? ''] ?? null
}

/** Una conversazione SMTP: manda righe, aspetta il codice atteso. */
class Linea {
  private buffer = ''
  private attesa: ((r: string) => void) | null = null
  private sbaglio: ((e: Error) => void) | null = null
  presa: Socket | TLSSocket
  constructor(presa: Socket | TLSSocket) { this.presa = presa; this.aggancia() }
  aggancia() {
    this.presa.on('data', (x: Buffer) => {
      this.buffer += x.toString('utf8')
      // una risposta finisce con una riga «NNN testo» (senza il trattino delle righe intermedie)
      const righe = this.buffer.split('\r\n')
      const ultima = righe.length >= 2 ? righe[righe.length - 2] : ''
      if (/^\d{3} /.test(ultima) && this.attesa) { const r = this.buffer; this.buffer = ''; const a = this.attesa; this.attesa = null; a(r) }
    })
    this.presa.on('error', (e) => this.sbaglio?.(e))
  }
  risposta(attesi: number[]): Promise<string> {
    return new Promise((ok, no) => {
      this.sbaglio = no
      this.attesa = (r) => attesi.includes(Number(r.slice(0, 3))) ? ok(r) : no(new Error(`il server di posta risponde: ${r.trim().split('\r\n').at(-1)}`))
    })
  }
  async manda(riga: string, attesi: number[]) { const r = this.risposta(attesi); this.presa.write(riga + '\r\n'); return r }
}

const apri = (s: Server, tempo: number): Promise<Socket | TLSSocket> => new Promise((ok, no) => {
  const presa = s.sicurezza === 'tls' ? tls({ host: s.host, port: s.porta, servername: s.host }) : tcp({ host: s.host, port: s.porta })
  presa.setTimeout(tempo, () => presa.destroy(new Error(`nessuna risposta dal server di posta in ${tempo / 1000} s`)))
  presa.once(s.sicurezza === 'tls' ? 'secureConnect' : 'connect', () => ok(presa))
  presa.once('error', no)
})

/** Entra nel server con l'account del master; con una mail la spedisce, senza fa solo la prova. */
export async function parla(s: Server, utente: string, parola: string, mail: Mail | null, tempo = 15_000): Promise<string> {
  let linea = new Linea(await apri(s, tempo))
  try {
    await linea.risposta([220])
    await linea.manda('EHLO codex-new-gen', [250])
    if (s.sicurezza === 'starttls') {
      await linea.manda('STARTTLS', [220])
      const sicura = await new Promise<TLSSocket>((ok, no) => { const t = tls({ socket: linea.presa, servername: s.host }, () => ok(t)); t.once('error', no) })
      sicura.setTimeout(tempo, () => sicura.destroy(new Error('nessuna risposta dal server di posta')))
      linea = new Linea(sicura)
      await linea.manda('EHLO codex-new-gen', [250])
    }
    await linea.manda('AUTH LOGIN', [334])
    await linea.manda(Buffer.from(utente).toString('base64'), [334])
    await linea.manda(Buffer.from(parola).toString('base64'), [235])
    if (!mail) return 'entra nell\'account di posta'
    await linea.manda(`MAIL FROM:<${utente}>`, [250])
    await linea.manda(`RCPT TO:<${mail.a}>`, [250, 251])
    await linea.manda('DATA', [354])
    const testo = mail.testo.replace(/\r?\n/g, '\r\n').replace(/^\./gm, '..')
    const intestazioni = [
      `From: Codex New Gen <${utente}>`, `To: <${mail.a}>`, `Subject: =?UTF-8?B?${Buffer.from(mail.oggetto).toString('base64')}?=`,
      `Date: ${new Date().toUTCString()}`, 'MIME-Version: 1.0', 'Content-Type: text/plain; charset=utf-8', 'Content-Transfer-Encoding: 8bit',
    ]
    await linea.manda(`${intestazioni.join('\r\n')}\r\n\r\n${testo}\r\n.`, [250])
    return `spedita a ${mail.a}`
  } finally {
    linea.presa.end('QUIT\r\n')
  }
}
