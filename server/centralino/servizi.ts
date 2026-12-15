// I SERVIZI che il centralino sa chiamare. Ognuno dice quali spine può servire, se è online o un programma locale,
// se chiede una chiave, e come si cerca e si prova. Qui non si custodisce niente: la chiave arriva dal centralino
// al momento della chiamata e non esce dal server. Un servizio nuovo = una voce in più in SERVIZI.

import { Errore } from '../azioni/catalogo.ts'
import type { Servizio, Spina } from '../../condiviso/tipi.ts'
import { emailValida, parla, serverDi, type Mail } from './smtp.ts'
import { librerie } from './librerie.ts'
import { archivioSpartiti } from './spartiti.ts'

export interface Chiamata { parole: string; spina: Spina; chiave: string | null; indirizzo: string | null; fetch: typeof fetch; segnale: AbortSignal }
/** Un risultato come lo scrive il servizio, prima del filtro delle licenze. */
export interface RisultatoGrezzo { id: string; titolo: string; autore: string; licenza: string; versione?: string; fonte: string; anteprima: string | null; tag: string[] }
export interface DefServizio extends Omit<Servizio, 'cerca'> {
  cerca?(c: Chiamata): Promise<RisultatoGrezzo[]>
  /** Risponde con una riga su com'è andata, o lancia un errore. */
  prova(c: Chiamata): Promise<string>
  /** Per i servizi con un indirizzo speciale (la posta: l'email del master; le librerie: una cartella): lo controlla e lo rende pulito. */
  leggiIndirizzo?(x: unknown): string
  /** La spina della posta: spedisce una mail. */
  invia?(c: Chiamata, mail: Mail): Promise<string>
}

const AGENTE = { 'user-agent': 'CodexNewGen/0.0.1' }

async function json(c: Chiamata, url: string, intestazioni: Record<string, string> = {}): Promise<unknown> {
  let r: Response
  try { r = await c.fetch(url, { headers: { ...AGENTE, ...intestazioni }, signal: c.segnale }) } catch (e) {
    if (c.segnale.aborted) throw e
    throw new Error('non risponde (rete spenta o programma chiuso?)')
  }
  if (!r.ok) throw new Error(`il servizio risponde ${r.status}${r.status === 401 || r.status === 403 ? ' (chiave non valida?)' : ''}`)
  return r.json()
}

// Freesound: suoni, CC0 e CC BY (e anche non commerciali, che il centralino scarta). Chiave personale gratuita.
interface FsSuono { id: number; name: string; username: string; license: string; tags?: string[]; url: string; previews?: Record<string, string> }
const freesound: DefServizio = {
  id: 'freesound', nome: 'Freesound', tipo: 'online', spine: ['suoni'], chiedeChiave: true,
  async cerca(c) {
    const q = new URLSearchParams({ query: c.parole, fields: 'id,name,username,license,tags,url,previews', page_size: '30', filter: 'license:("Creative Commons 0" OR "Attribution")', token: c.chiave ?? '' })
    const r = await json(c, `https://freesound.org/apiv2/search/?${q}`) as { results?: FsSuono[] }
    return (r.results ?? []).map((s) => ({ id: String(s.id), titolo: s.name, autore: s.username, licenza: s.license, fonte: s.url, anteprima: s.previews?.['preview-lq-mp3'] ?? null, tag: s.tags ?? [] }))
  },
  async prova(c) {
    const q = new URLSearchParams({ query: 'prova', page_size: '1', fields: 'id', token: c.chiave ?? '' })
    const r = await json(c, `https://freesound.org/apiv2/search/?${q}`) as { count?: number }
    return `risponde (${r.count ?? 0} suoni per «prova»)`
  },
}

// Openverse: immagini e suoni con licenze aperte, senza chiave (con un limite di richieste).
interface OvVoce { id: string; title?: string; creator?: string; license: string; license_version?: string; foreign_landing_url: string; thumbnail?: string; url?: string; tags?: { name: string }[] }
const openverse: DefServizio = {
  id: 'openverse', nome: 'Openverse', tipo: 'online', spine: ['immagini', 'suoni'], chiedeChiave: false,
  async cerca(c) {
    const tipo = c.spina === 'suoni' ? 'audio' : 'images'
    const q = new URLSearchParams({ q: c.parole, license: 'cc0,pdm,by', page_size: '30' })
    const r = await json(c, `https://api.openverse.org/v1/${tipo}/?${q}`) as { results?: OvVoce[] }
    return (r.results ?? []).map((v) => ({ id: v.id, titolo: v.title ?? 'senza titolo', autore: v.creator ?? '', licenza: v.license, versione: v.license_version, fonte: v.foreign_landing_url, anteprima: tipo === 'audio' ? v.url ?? null : v.thumbnail ?? v.url ?? null, tag: (v.tags ?? []).map((t) => t.name) })) // per i suoni l'anteprima è il file audio, non la copertina
  },
  async prova(c) {
    const r = await json(c, `https://api.openverse.org/v1/images/?${new URLSearchParams({ q: 'prova', page_size: '1' })}`) as { result_count?: number }
    return `risponde (${r.result_count ?? 0} immagini per «prova»)`
  },
}

// Poly Haven: modelli 3D, tutti CC0, senza chiave. L'elenco si scarica intero (non ha una ricerca): lo si tiene un'ora.
interface PhAsset { name: string; tags?: string[]; categories?: string[]; authors?: Record<string, string> }
let polyhavenElenco: { quando: number; voci: Record<string, PhAsset> } | null = null
const polyhaven: DefServizio = {
  id: 'polyhaven', nome: 'Poly Haven', tipo: 'online', spine: ['modelli-3d'], chiedeChiave: false,
  async cerca(c) {
    if (!polyhavenElenco || Date.now() - polyhavenElenco.quando > 3_600_000) polyhavenElenco = { quando: Date.now(), voci: await json(c, 'https://api.polyhaven.com/assets?t=models') as Record<string, PhAsset> }
    const parole = c.parole.toLowerCase().split(/\s+/).filter(Boolean)
    return Object.entries(polyhavenElenco.voci).filter(([id, a]) => {
      const testo = [id, a.name, ...(a.tags ?? []), ...(a.categories ?? [])].join(' ').toLowerCase()
      return parole.every((p) => testo.includes(p))
    }).slice(0, 30).map(([id, a]) => ({ id, titolo: a.name, autore: Object.keys(a.authors ?? {}).join(', '), licenza: 'cc0', fonte: `https://polyhaven.com/a/${id}`, anteprima: `https://cdn.polyhaven.com/asset_img/thumbs/${id}.png?height=256`, tag: [...(a.tags ?? []), ...(a.categories ?? [])] }))
  },
  async prova(c) {
    const r = await json(c, 'https://api.polyhaven.com/assets?t=models') as Record<string, unknown>
    return `risponde (${Object.keys(r).length} modelli)`
  },
}

// Forge: il programma locale che dipinge le immagini. Per ora il centralino sa solo se risponde all'indirizzo registrato.
const forge: DefServizio = {
  id: 'forge', nome: 'Forge', tipo: 'locale', spine: ['immagini'], chiedeChiave: false, indirizzo: 'http://127.0.0.1:7860',
  async prova(c) {
    const r = await json(c, `${(c.indirizzo ?? '').replace(/\/$/, '')}/sdapi/v1/sd-models`) as unknown[]
    return `risponde (${Array.isArray(r) ? r.length : 0} modelli caricati)`
  },
}

// La posta del master (Nico 15/12/2026): l'indirizzo è la sua email (più il server, se il fornitore non è noto),
// la chiave è la password per le app del suo account.
function serverDellaPosta(c: Chiamata) {
  const s = serverDi(c.indirizzo ?? '')
  if (!s) throw new Error('server di posta sconosciuto: scrivi l\'indirizzo come «tu@dominio smtp.server:porta»')
  return s
}
const posta: DefServizio = {
  id: 'posta', nome: 'Posta del master', tipo: 'online', spine: ['posta'], chiedeChiave: true,
  leggiIndirizzo(x) {
    const testo = String(x ?? '').trim()
    if (!emailValida(testo.split(/\s+/)[0]) || !serverDi(testo)) throw new Errore('Scrivi la tua email (per i fornitori poco noti: «tu@dominio smtp.server:porta»)')
    return testo
  },
  prova: (c) => parla(serverDellaPosta(c), (c.indirizzo ?? '').split(/\s+/)[0], c.chiave ?? '', null),
  invia: (c, mail) => parla(serverDellaPosta(c), (c.indirizzo ?? '').split(/\s+/)[0], c.chiave ?? '', mail),
}

export const SERVIZI: ReadonlyMap<string, DefServizio> = new Map([freesound, openverse, polyhaven, forge, posta, librerie, archivioSpartiti].map((s) => [s.id, s]))
