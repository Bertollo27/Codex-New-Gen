// IL MOTORE DEI MODELLI visto dal banco: il banco non genera niente da sé. Chiama il motore procedurale (la catena di
// anelli della libreria di regole, in Python con bpy) con una ricetta, e ne legge le righe di risposta.
// Punto di contatto concordato col thread della libreria di regole (24/12/2026):
//   chiamata:  <python> catena.py RICETTA CARTELLA   (dalla cartella del codice del motore)
//              RICETTA = testo json { id, seme, lusso 0..1, cursori? }
//   risposta:  su stdout una riga json per evento, solo quelle che iniziano con {"evento"
//              {"evento":"pezzo","glb":"<assoluto>","nome":"sedia","n":3}   glb già montato in coordinate della scena
//              {"evento":"fine","json":"<assoluto>"}
//   pannello:  <regole>/pannello.json = i cursori da mostrare (vedi pannello.ts)
// Il motore resta in un posto solo: qui ci sono solo la chiamata e la lettura delle risposte.
import { spawn, type ChildProcess } from 'node:child_process'
import { existsSync, mkdirSync, readdirSync, cpSync } from 'node:fs'
import { dirname, isAbsolute, join, resolve, sep } from 'node:path'
import { ErroreComune } from './errori.ts'

export interface Ricetta { id: string; seme: number; lusso: number; cursori?: Record<string, number> }
export type Evento =
  | { evento: 'pezzo'; glb: string; nome: string; n: number }
  | { evento: 'fine'; json: string }
export interface Motore {
  python: string                         // eseguibile Python con bpy 5.x (o un altro programma che risponde allo stesso modo)
  codice: string                         // cartella del codice del motore (catena.py)
  script: string                         // di solito catena.py
}

const SEME_MAX = 999_999

/** La ricetta controllata: id corto e semplice, seme intero positivo, lusso fra 0 e 1, cursori numerici. */
export function ricetta (x: unknown): Ricetta {
  const d = (x && typeof x === 'object' ? x : {}) as Record<string, unknown>
  const id = typeof d.id === 'string' && /^[a-z0-9-]{1,40}$/.test(d.id) ? d.id : ''
  if (!id) throw new ErroreComune('Ricetta senza un nome valido', 'SC-0002')
  const seme = Number(d.seme)
  if (!Number.isInteger(seme) || seme < 1 || seme > SEME_MAX) throw new ErroreComune(`Seme non valido (da 1 a ${SEME_MAX})`, 'SC-0002')
  const lusso = Number(d.lusso)
  if (!Number.isFinite(lusso) || lusso < 0 || lusso > 1) throw new ErroreComune('Lusso non valido (da 0 a 1)', 'SC-0002')
  const r: Ricetta = { id, seme, lusso: Math.round(lusso * 1000) / 1000 }
  if (d.cursori && typeof d.cursori === 'object') {
    const c: Record<string, number> = {}
    for (const [k, v] of Object.entries(d.cursori as Record<string, unknown>).slice(0, 30)) {
      if (/^[a-z_]{1,30}$/.test(k) && typeof v === 'number' && Number.isFinite(v)) c[k] = v
    }
    if (Object.keys(c).length) r.cursori = c
  }
  return r
}

/** Un seme nuovo, diverso da quello di adesso. */
export function semeNuovo (adesso: number, caso: () => number = Math.random): number {
  for (;;) { const s = 1 + Math.floor(caso() * SEME_MAX); if (s !== adesso) return s }
}

/** Una riga di stdout del motore: un evento, oppure null (le altre righe sono registro di Blender e si scartano). */
export function leggiRiga (riga: string): Evento | null {
  const s = riga.trim()
  if (!s.startsWith('{"evento"')) return null
  let d: Record<string, unknown>
  try { d = JSON.parse(s) } catch { return null }
  if (d.evento === 'pezzo' && typeof d.glb === 'string' && isAbsolute(d.glb)) {
    return { evento: 'pezzo', glb: d.glb, nome: typeof d.nome === 'string' ? d.nome.slice(0, 60) : 'pezzo', n: Number.isInteger(d.n) ? d.n as number : 0 }
  }
  if (d.evento === 'fine' && typeof d.json === 'string') return { evento: 'fine', json: d.json }
  return null
}

/** La cartella di una generazione: una per seme (il motore riusa la stanza già fatta per quel seme) e, dentro, una
 *  per livello di lusso, così tornare a un lusso già visto non rigenera niente. */
export function cartellaGenerazione (dati: string, r: Ricetta): string {
  return join(dati, 'scene', r.id, `seme-${r.seme}`, `lusso-${String(Math.round(r.lusso * 1000)).padStart(4, '0')}`)
}

/** Prima di generare un lusso nuovo, si porta la stanza già fatta per lo stesso seme (pezzi/01-*): il motore la
 *  trova e rigenera solo i mobili. La stanza non dipende dal lusso. */
export function portaStanza (cartella: string): boolean {
  const dest = join(cartella, 'pezzi')
  if (existsSync(dest) && readdirSync(dest).some((f) => f.startsWith('01-'))) return false
  const seme = dirname(cartella)
  if (!existsSync(seme)) return false
  for (const altra of readdirSync(seme)) {
    const p = join(seme, altra, 'pezzi')
    if (join(seme, altra) === cartella || !existsSync(join(seme, altra, 'fatto.json')) || !existsSync(p)) continue
    const stanza = readdirSync(p).filter((f) => f.startsWith('01-'))
    if (!stanza.length) continue
    mkdirSync(dest, { recursive: true })
    for (const f of stanza) cpSync(join(p, f), join(dest, f), { recursive: true })
    return true
  }
  return false
}

/** Il file sta davvero dentro la cartella dei dati (la pagina può chiedere solo i glb del banco). */
export function dentro (dati: string, file: string): boolean {
  const a = resolve(dati) + sep, f = resolve(file)
  return f.startsWith(a)
}

export interface Lavoro {
  ricetta: Ricetta
  cartella: string
  processo: ChildProcess
  fermato: boolean
  finito: Promise<{ ok: boolean; codice: number | null; coda: string }>
}

/** Lancia il motore. A ogni evento chiama suEvento; finito dice com'è andata (coda = ultime righe, per l'avviso). */
export function genera (m: Motore, r: Ricetta, cartella: string, suEvento: (e: Evento) => void): Lavoro {
  if (!existsSync(join(m.codice, m.script))) throw new ErroreComune(`Motore non trovato: manca ${join(m.codice, m.script)}`, 'SC-0003')
  mkdirSync(cartella, { recursive: true })
  portaStanza(cartella)
  const p = spawn(m.python, [m.script, JSON.stringify(r), cartella], { cwd: m.codice, windowsHide: true, env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUNBUFFERED: '1' } })
  const l: Partial<Lavoro> = { ricetta: r, cartella, processo: p, fermato: false }
  let resto = '', coda: string[] = []
  const ricorda = (s: string) => { for (const x of s.split(/\r?\n/)) if (x.trim()) coda.push(x.slice(0, 400)); if (coda.length > 30) coda = coda.slice(-30) }
  p.stdout.setEncoding('utf8'); p.stderr.setEncoding('utf8')
  p.stdout.on('data', (s: string) => {
    resto += s
    const righe = resto.split(/\r?\n/); resto = righe.pop() ?? ''
    for (const riga of righe) { const e = leggiRiga(riga); if (e) suEvento(e); else ricorda(riga) }
  })
  p.stderr.on('data', (s: string) => ricorda(s))
  l.finito = new Promise((ok) => {
    p.on('error', (e) => { ricorda(`Non parte: ${e.message}`); ok({ ok: false, codice: null, coda: coda.join('\n') }) })
    p.on('close', (codice) => {
      const e = resto ? leggiRiga(resto) : null; if (e) suEvento(e)
      ok({ ok: codice === 0, codice, coda: coda.join('\n') })
    })
  })
  return l as Lavoro
}

/** Ferma un lavoro in corso (cursore mosso di nuovo, seme nuovo, scheda chiusa). Su Windows chiude anche i figli. */
export function ferma (l: Lavoro) {
  if (l.fermato || l.processo.exitCode !== null) return
  l.fermato = true
  if (process.platform === 'win32' && l.processo.pid) spawn('taskkill', ['/pid', String(l.processo.pid), '/t', '/f'], { windowsHide: true })
  else l.processo.kill()
}
