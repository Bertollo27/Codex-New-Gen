// IL MOTORE DEI MODELLI visto dal banco: il banco non genera niente da sé. Chiama il motore procedurale (la catena di
// anelli della libreria di regole, in Python con bpy) con una ricetta, e ne legge le righe di risposta.
// Punto di contatto concordato col thread della libreria di regole (24/12/2026):
//   chiamata:  <python> catena.py RICETTA CARTELLA   (dalla cartella del codice del motore)
//              RICETTA = testo json { id, seme, lusso 0..1, cursori?, …scelte }  (scelte del pannello: un campo
//              «sedute.composizione» diventa { "sedute": { "composizione": … } }, vedi perMotore)
//   risposta:  su stdout una riga json per evento, solo quelle che iniziano con {"evento"
//              {"evento":"pezzo","glb":"<assoluto>","nome":"sedia","n":3}   glb già montato in coordinate della scena
//              {"evento":"passo","nome":"tavolo"}  (facoltativo) il pezzo che il motore comincia: il banco lo scrive
//              {"evento":"avviso","testo":"…"}   qualcosa da far vedere al master (es. mobili compenetrati)
//              {"evento":"fine","json":"<assoluto>"}   (json manca in modalità banco)
//   pannello:  <regole>/pannello.json = i cursori da mostrare (vedi pannello.ts)
// Il motore resta in un posto solo: qui ci sono solo la chiamata e la lettura delle risposte.
import { createHash } from 'node:crypto'
import { spawn, type ChildProcess } from 'node:child_process'
import { existsSync, mkdirSync } from 'node:fs'
import { isAbsolute, join, resolve, sep } from 'node:path'
import { ErroreComune } from './errori.ts'

/** scelte: campo del pannello («sedute.composizione», «scelte.piano») → valore scelto; manca = automatico. */
export interface Ricetta { id: string; seme: number; lusso: number; cursori?: Record<string, number>; scelte?: Record<string, string | number> }
export type Evento =
  | { evento: 'pezzo'; glb: string; nome: string; n: number }
  | { evento: 'avviso'; testo: string }
  | { evento: 'passo'; nome: string }
  | { evento: 'fine'; json?: string }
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
  if (d.scelte && typeof d.scelte === 'object') {
    const c: Record<string, string | number> = {}
    for (const [k, v] of Object.entries(d.scelte as Record<string, unknown>).slice(0, 30)) {
      if (!CAMPO.test(k) || PROIBITI.has(k.split('.')[0]!)) continue
      if ((typeof v === 'string' && /^[a-z0-9_]{1,30}$/.test(v)) || (typeof v === 'number' && Number.isInteger(v) && v >= 0 && v <= 99)) c[k] = v
    }
    if (Object.keys(c).length) r.scelte = c
  }
  return r
}
const CAMPO = /^[a-z_]{1,30}(\.[a-z_]{1,30})?$/
const PROIBITI = new Set(['id', 'seme', 'lusso', 'cursori', 'banco', '__proto__', 'constructor', 'prototype'])

/** La ricetta come la vuole il motore: le scelte, scritte per campo, tornano oggetti annidati. */
export function perMotore (r: Ricetta): Record<string, unknown> {
  const o: Record<string, unknown> = { id: r.id, seme: r.seme, lusso: r.lusso, ...(r.cursori ? { cursori: r.cursori } : {}) }
  for (const [k, v] of Object.entries(r.scelte ?? {})) {
    const [a, b] = k.split('.') as [string, string | undefined]
    if (b === undefined) o[a] = v
    else { const dentro = (o[a] && typeof o[a] === 'object' ? o[a] : (o[a] = {})) as Record<string, unknown>; dentro[b] = v }
  }
  return o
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
  if (d.evento === 'passo' && typeof d.nome === 'string' && d.nome.trim()) return { evento: 'passo', nome: d.nome.trim().slice(0, 60) }
  if (d.evento === 'avviso' && typeof d.testo === 'string' && d.testo.trim()) return { evento: 'avviso', testo: d.testo.trim().slice(0, 400) }
  if (d.evento === 'fine') return typeof d.json === 'string' ? { evento: 'fine', json: d.json } : { evento: 'fine' }   // in modalità banco json manca
  return null
}

/** La cartella di una generazione: una per seme e, dentro, una per livello di lusso, così tornare a un lusso già
 *  visto non rigenera niente. (La stanza si rifà sempre: le sedie si mettono secondo le misure del tavolo, che
 *  cambiano col lusso.) */
export function cartellaGenerazione (dati: string, r: Ricetta): string {
  const lusso = `lusso-${String(Math.round(r.lusso * 1000)).padStart(4, '0')}`
  // cursori e scelte cambiano la scena: un'impronta corta per ogni combinazione (senza, il nome resta quello di sempre)
  const altro = [...Object.entries(r.cursori ?? {}), ...Object.entries(r.scelte ?? {})].sort(([a], [b]) => a < b ? -1 : 1)
  const impronta = altro.length ? '-' + createHash('sha1').update(JSON.stringify(altro)).digest('hex').slice(0, 8) : ''
  return join(dati, 'scene', r.id, `seme-${r.seme}`, lusso + impronta)
}

/** Il file sta davvero dentro la cartella dei dati (la pagina può chiedere solo i glb del banco). */
export function dentro (dati: string, file: string): boolean {
  const a = resolve(dati) + sep, f = resolve(file)
  return f.startsWith(a)
}

export interface Lavoro {
  ricetta: Ricetta
  /** ms dall'avvio alla prima riga del motore e al primo evento (quanto pesano Python e l'import di bpy) */
  tempi: { primaRiga?: number; primoEvento?: number }
  cartella: string
  processo: ChildProcess
  fermato: boolean
  finito: Promise<{ ok: boolean; codice: number | null; coda: string }>
}

/** Lancia il motore. A ogni evento chiama suEvento; finito dice com'è andata (coda = ultime righe, per l'avviso).
 *  Sempre in modalità banco (MOTORE_BANCO=1: un glb per pezzo, niente .blend né montaggio finale); cache = dove il
 *  motore ricorda i pezzi costosi già fatti (la decimazione della stanza), così un cambio di lusso non rifà i muri. */
export function genera (m: Motore, r: Ricetta, cartella: string, suEvento: (e: Evento) => void, cache?: string): Lavoro {
  if (!existsSync(join(m.codice, m.script))) throw new ErroreComune(`Motore non trovato: manca ${join(m.codice, m.script)}`, 'SC-0003')
  mkdirSync(cartella, { recursive: true }); if (cache) mkdirSync(cache, { recursive: true })
  const p = spawn(m.python, [m.script, JSON.stringify(perMotore(r)), cartella], { cwd: m.codice, windowsHide: true, detached: process.platform !== 'win32', env: { ...process.env, PYTHONIOENCODING: 'utf-8', PYTHONUNBUFFERED: '1', MOTORE_BANCO: '1', ...(cache ? { MOTORE_CACHE: cache } : {}) } })
  const t0 = Date.now(), tempi: Lavoro['tempi'] = {}
  const l: Partial<Lavoro> = { ricetta: r, cartella, processo: p, fermato: false, tempi }
  let resto = '', coda: string[] = []
  const ricorda = (s: string) => { for (const x of s.split(/\r?\n/)) if (x.trim()) coda.push(x.slice(0, 400)); if (coda.length > 30) coda = coda.slice(-30) }
  p.stdout.setEncoding('utf8'); p.stderr.setEncoding('utf8')
  p.stdout.on('data', (s: string) => {
    tempi.primaRiga ??= Date.now() - t0
    resto += s
    const righe = resto.split(/\r?\n/); resto = righe.pop() ?? ''
    for (const riga of righe) { const e = leggiRiga(riga); if (e) { tempi.primoEvento ??= Date.now() - t0; suEvento(e) } else ricorda(riga) }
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
  // con un gestore d'errore: senza, un taskkill che non parte farebbe chiudere tutto il programma
  if (process.platform === 'win32' && l.processo.pid) spawn('taskkill', ['/pid', String(l.processo.pid), '/t', '/f'], { windowsHide: true }).on('error', () => { try { l.processo.kill() } catch { /* già chiuso */ } })
  // altrove il motore ha un gruppo suo (detached): si ferma il gruppo intero, perché catena.py lancia stanza.py e i
  // pezzi come processi figli, che col solo kill del padre resterebbero a girare (provato il 24/12)
  else if (l.processo.pid) { try { process.kill(-l.processo.pid, 'SIGTERM') } catch { l.processo.kill() } }
  else l.processo.kill()
}
