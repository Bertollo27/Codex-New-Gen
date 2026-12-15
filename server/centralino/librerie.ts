// LE LIBRERIE SCARICATE (Nico 15/12/2026): pacchetti di campioni liberi (VSCO-2, VCSL, Freepats, Karoryfer…) scaricati
// una volta in una cartella del PC del master. Il centralino li tratta come un servizio locale della spina «suoni»:
// la ricerca legge l'indice della cartella (indice-suoni.json, scritto da strumenti/librerie/importa.ts) e risponde come
// Freesound, una nota alla volta; l'ascolto passa dal server (/api/libreria), che serve solo file audio di quella cartella.
// Qui sta anche la lettura degli SFZ (il formato di questi pacchetti), usata dall'importatore.

import { readFileSync, statSync, existsSync } from 'node:fs'
import { dirname, join, resolve, sep, extname } from 'node:path'
import { isAbsolute } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import type { DefServizio, RisultatoGrezzo } from './servizi.ts'

/** Una voce dell'indice: un file audio con la sua nota, il pacchetto e la licenza del pacchetto. */
export interface VoceIndice { id: string; titolo: string; autore: string; licenza: string; fonte: string; tag: string[]; pacchetto: string; strumento: string; nota: number | null }
export const FILE_INDICE = 'indice-suoni.json'
export const AUDIO: Record<string, string> = { '.wav': 'audio/wav', '.flac': 'audio/flac', '.ogg': 'audio/ogg', '.mp3': 'audio/mpeg' }

// ---------- SFZ ----------
/** Una regione di un file SFZ, già con le impostazioni ereditate da control, global, master e group. */
export interface Regione { sample: string; nota: number | null; da: number; a: number; velDa: number; velA: number; seq: number }
const CLASSI: Record<string, number> = { c: 0, d: 2, e: 4, f: 5, g: 7, a: 9, b: 11 }
/** Numero MIDI da un valore SFZ: «60», «c4», «c#4», «db4». */
export function notaSfz(v: string | undefined): number | null {
  if (v === undefined) return null
  if (/^-?\d+$/.test(v.trim())) return Number(v)
  const m = /^([a-g])(#|b)?(-?\d)$/i.exec(v.trim())
  if (!m) return null
  return (Number(m[3]) + 1) * 12 + CLASSI[m[1].toLowerCase()] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0)
}
function testoSfz(file: string, leggi: (f: string) => string, profondita = 0): string {
  if (profondita > 8) return ''
  const dir = dirname(file)
  return leggi(file).replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '')
    .replace(/#include\s+"([^"]+)"/g, (_, p: string) => { const f = resolve(dir, p.replace(/\\/g, '/')); try { return testoSfz(f, leggi, profondita + 1) } catch { return '' } })
}
/** Le regioni di un file SFZ, con il percorso vero del campione. */
export function leggiSfz(file: string, leggi: (f: string) => string = (f) => readFileSync(f, 'utf8')): Regione[] {
  let testo = testoSfz(file, leggi)
  const definiti: Record<string, string> = {}
  testo = testo.replace(/#define\s+(\$\w+)\s+([^\s]+)/g, (_, k: string, v: string) => { definiti[k] = v; return '' })
  for (const [k, v] of Object.entries(definiti).sort((a, b) => b[0].length - a[0].length)) testo = testo.split(k).join(v)
  const livelli: Record<string, Record<string, string>> = { control: {}, global: {}, master: {}, group: {} }
  const out: Regione[] = []
  for (const pezzo of testo.split(/(?=<\w+>)/)) {
    const h = /^<(\w+)>/.exec(pezzo)
    if (!h) continue
    const op: Record<string, string> = {}
    const corpo = pezzo.slice(h[0].length)
    const inizi = [...corpo.matchAll(/(?:^|\s)(\w+)=/g)]
    inizi.forEach((m, i) => { op[m[1]] = corpo.slice(m.index! + m[0].length, i + 1 < inizi.length ? inizi[i + 1].index : undefined).trim() })
    const nome = h[1].toLowerCase()
    if (nome === 'control') livelli.control = { ...livelli.control, ...op }
    else if (nome === 'global') { livelli.global = op; livelli.master = {}; livelli.group = {} }
    else if (nome === 'master') { livelli.master = op; livelli.group = {} }
    else if (nome === 'group') livelli.group = op
    else if (nome === 'region') {
      const r = { ...livelli.global, ...livelli.master, ...livelli.group, ...op }
      if (!r.sample || r.sample.startsWith('*')) continue
      const spostamento = Number(livelli.control.note_offset ?? 0) + 12 * Number(livelli.control.octave_offset ?? 0)
      const da = notaSfz(r.lokey ?? r.key), a = notaSfz(r.hikey ?? r.key)
      const centro = notaSfz(r.pitch_keycenter) ?? notaSfz(r.key) ?? da
      out.push({
        sample: resolve(dirname(file), ((livelli.control.default_path ?? '') + r.sample).replace(/\\/g, '/')),
        nota: centro === null ? null : centro + spostamento, da: (da ?? 0) + spostamento, a: (a ?? 127) + spostamento,
        velDa: Number(r.lovel ?? 1), velA: Number(r.hivel ?? 127), seq: Number(r.seq_position ?? 1),
      })
    }
  }
  return out
}

// ---------- il servizio del centralino ----------
const cache = new Map<string, { quando: number; voci: unknown[] }>()
/** Le voci dell'indice di una cartella scaricata, rilette solo quando il file cambia (suoni e spartiti). */
export function leggiIndice<T = VoceIndice>(cartella: string, nomeFile = FILE_INDICE): T[] {
  const file = join(cartella, nomeFile)
  if (!existsSync(file)) throw new Error(`nella cartella manca ${nomeFile}: va importata`)
  const quando = statSync(file).mtimeMs, gia = cache.get(file)
  if (gia?.quando === quando) return gia.voci as T[]
  const voci = JSON.parse(readFileSync(file, 'utf8')) as T[]
  cache.set(file, { quando, voci })
  return voci
}
/** Una cartella assoluta che esiste: l'indirizzo dei servizi delle cartelle scaricate. */
export function cartellaValida(x: unknown, cosa: string): string {
  const cartella = String(x ?? '').trim()
  if (!isAbsolute(cartella) || !existsSync(cartella) || !statSync(cartella).isDirectory()) throw new Errore(`Cartella ${cosa} non trovata: ${cartella || '(vuota)'}`)
  return cartella
}
/** La ricerca nell'indice: vince chi ha più parole in comune (nome, strumento, pacchetto, tag); al massimo 80 note. */
export function cercaNellIndice(voci: VoceIndice[], parole: string): RisultatoGrezzo[] {
  const p = parole.toLowerCase().split(/\s+/).filter((x) => x.length > 1)
  return voci.map((v) => {
    const testo = [v.titolo, v.strumento, v.pacchetto, ...v.tag].join(' ').toLowerCase()
    return { v, punti: p.filter((x) => testo.includes(x)).length }
  }).filter((x) => x.punti > 0).sort((a, b) => b.punti - a.punti || a.v.strumento.localeCompare(b.v.strumento) || (a.v.nota ?? 0) - (b.v.nota ?? 0)).slice(0, 80)
    .map(({ v }) => ({ id: v.id, titolo: v.titolo, autore: v.autore, licenza: v.licenza, fonte: v.fonte, anteprima: `/api/libreria?f=${encodeURIComponent(v.id)}`, tag: v.tag }))
}
/** Il file audio da servire per l'ascolto, solo se sta dentro la cartella ed è audio; altrimenti null. */
export function fileDaServire(cartella: string, id: string): string | null {
  const radice = resolve(cartella), f = resolve(radice, id)
  return f.startsWith(radice + sep) && AUDIO[extname(f).toLowerCase()] && existsSync(f) ? f : null
}

export const librerie: DefServizio = {
  id: 'librerie', nome: 'Librerie scaricate', tipo: 'locale', spine: ['suoni'], chiedeChiave: false,
  leggiIndirizzo: (x) => cartellaValida(x, 'delle librerie'),
  async cerca(c) { return cercaNellIndice(leggiIndice(c.indirizzo ?? ''), c.parole) },
  async prova(c) { const v = leggiIndice(c.indirizzo ?? ''); return `risponde (${v.length} note in ${new Set(v.map((x) => x.pacchetto)).size} pacchetti)` },
}
