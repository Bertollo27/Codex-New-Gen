// I SERVIZI che il centralino sa chiamare. Ognuno dice quali spine può servire, se è online o un programma locale,
// se chiede una chiave, e come si cerca e si prova. Qui non si custodisce niente: la chiave arriva dal centralino
// al momento della chiamata e non esce dal server. Un servizio nuovo = una voce in più in SERVIZI.

import { Errore } from '../azioni/catalogo.ts'
import type { Servizio, Spina } from '../../condiviso/tipi.ts'
import { emailValida, parla, serverDi, type Mail } from './smtp.ts'
import { librerie } from './librerie.ts'
import { archivioSpartiti, tagDa } from './spartiti.ts'

export interface Chiamata { parole: string; spina: Spina; chiave: string | null; indirizzo: string | null; fetch: typeof fetch; segnale: AbortSignal }
/** Un risultato come lo scrive il servizio, prima del filtro delle licenze. */
export interface RisultatoGrezzo { id: string; titolo: string; autore: string; licenza: string; versione?: string; fonte: string; anteprima: string | null; tag: string[] }
export interface DefServizio extends Omit<Servizio, 'cerca'> {
  cerca?(c: Chiamata): Promise<RisultatoGrezzo[]>
  /** Risponde con una riga su com'è andata, o lancia un errore. */
  prova(c: Chiamata): Promise<string>
  /** Per i servizi con un indirizzo speciale (la posta: l'email del master; le librerie: una cartella): lo controlla e lo rende pulito. */
  leggiIndirizzo?(x: unknown): string
  /** Un risultato rifatto dal servizio stesso (il server non si fida della pagina), con il file da scaricare: indirizzo web o percorso locale. */
  dettagli?(c: Chiamata, id: string): Promise<RisultatoGrezzo & { file: string; direttore?: unknown; tecnica?: Tecnica }>
  /** La spina della posta: spedisce una mail. */
  invia?(c: Chiamata, mail: Mail): Promise<string>
}

/** I dati tecnici che la fonte stessa ha misurato (durata in secondi, campionamento in Hz, volume in LUFS…): passo 2 della filiera. */
export type Tecnica = Record<string, number | string | boolean>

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
const CAMPI_FS = 'id,name,username,license,tags,url,previews'
const TECNICA_FS = ['duration', 'samplerate', 'channels', 'bitdepth', 'type', 'filesize', 'loudness', 'loopable', 'silence_rate', 'start_time', 'single_event']
const freesound: DefServizio = {
  id: 'freesound', nome: 'Freesound', tipo: 'online', spine: ['suoni'], chiedeChiave: true,
  async cerca(c) {
    const q = new URLSearchParams({ query: c.parole, fields: 'id,name,username,license,tags,url,previews', page_size: '30', filter: 'license:("Creative Commons 0" OR "Attribution")', token: c.chiave ?? '' })
    const r = await json(c, `https://freesound.org/apiv2/search/?${q}`) as { results?: FsSuono[] }
    return (r.results ?? []).map((s) => ({ id: String(s.id), titolo: s.name, autore: s.username, licenza: s.license, fonte: s.url, anteprima: s.previews?.['preview-lq-mp3'] ?? null, tag: s.tags ?? [] }))
  },
  // il file è l'anteprima di qualità alta (mp3): l'originale vuole l'accesso OAuth dell'utente. Freesound misura già
  // durata, campionamento, volume (LUFS), silenzi e ciclo: sono i dati tecnici della fonte
  async dettagli(c, id) {
    if (!/^\d+$/.test(id)) throw new Errore('Suono di Freesound sconosciuto')
    const q = new URLSearchParams({ fields: `${CAMPI_FS},${TECNICA_FS.join(',')}`, token: c.chiave ?? '' })
    const s = await json(c, `https://freesound.org/apiv2/sounds/${id}/?${q}`) as FsSuono & Record<string, unknown>
    const file = s.previews?.['preview-hq-mp3'] ?? s.previews?.['preview-lq-mp3']
    if (!file) throw new Errore('Freesound non dà il file di questo suono')
    const tecnica: Tecnica = {}
    for (const k of TECNICA_FS) if (typeof s[k] === 'number' || typeof s[k] === 'string' || typeof s[k] === 'boolean') tecnica[k] = s[k] as number | string | boolean
    return { id: String(s.id), titolo: s.name, autore: s.username, licenza: s.license, fonte: s.url, anteprima: s.previews?.['preview-lq-mp3'] ?? null, tag: s.tags ?? [], file, tecnica }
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
  // solo i suoni: dà il file e i pochi dati tecnici che Openverse conosce
  async dettagli(c, id) {
    if (!/^[0-9a-f-]{36}$/i.test(id)) throw new Errore('Suono di Openverse sconosciuto')
    const v = await json(c, `https://api.openverse.org/v1/audio/${id}/`) as OvVoce & { duration?: number; sample_rate?: number; filetype?: string; filesize?: number }
    if (!v.url) throw new Errore('Openverse non dà il file di questo suono')
    const tecnica: Tecnica = {}
    if (typeof v.duration === 'number') tecnica.duration = v.duration / 1000
    if (typeof v.sample_rate === 'number') tecnica.samplerate = v.sample_rate
    if (v.filetype) tecnica.type = v.filetype
    if (typeof v.filesize === 'number') tecnica.filesize = v.filesize
    return { id: v.id, titolo: v.title ?? 'senza titolo', autore: v.creator ?? '', licenza: v.license, versione: v.license_version, fonte: v.foreign_landing_url, anteprima: v.url, tag: (v.tags ?? []).map((t) => t.name), file: v.url, tecnica }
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

// Wikimedia Commons: spartiti in MIDI con licenze libere, senza chiave. Commons ne fa anche un audio (mp3), che è
// l'ascolto dell'anteprima. Le licenze ShareAlike, che lì sono molte, il centralino le scarta.
interface WmPagina { title: string; imageinfo?: { url: string; descriptionurl: string; extmetadata?: Record<string, { value?: string }> }[]; videoinfo?: { derivatives?: { src: string; type?: string }[] }[] }
const testo = (h: string | undefined) => (h ?? '').replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&#0?39;|&apos;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, ' ').trim()
/** L'audio che Commons ricava dal MIDI: dai derivati, se li dà, se no dal percorso «transcoded». */
function ascoltoCommons(p: WmPagina): string | null {
  const d = p.videoinfo?.[0]?.derivatives?.find((x) => /audio\/(mpeg|ogg)/.test(x.type ?? '') || /\.(mp3|ogg)$/.test(x.src))
  if (d) return d.src
  const u = /^(https:\/\/upload\.wikimedia\.org\/wikipedia\/commons)\/(\w\/\w\w)\/([^/]+)$/.exec(p.imageinfo?.[0]?.url ?? '')
  return u ? `${u[1]}/transcoded/${u[2]}/${u[3]}/${u[3]}.mp3` : null
}
function dalCommons(p: WmPagina): RisultatoGrezzo & { file: string } {
  const i = p.imageinfo?.[0], m = i?.extmetadata ?? {}
  const titolo = testo(m.ObjectName?.value) || p.title.replace(/^File:/, '').replace(/\.midi?$/i, '').replace(/_/g, ' ')
  const lic = m.LicenseShortName?.value ?? ''
  return {
    id: p.title, titolo, autore: testo(m.Artist?.value), licenza: lic.toLowerCase().startsWith('public domain') ? 'public domain' : lic, fonte: i?.descriptionurl ?? '',
    anteprima: ascoltoCommons(p), tag: tagDa(titolo, testo(m.ImageDescription?.value)), file: i?.url ?? '',
  }
}
/** Commons, quando la ricerca è carica, risponde 200 con un errore dentro («too busy»): si riprova una volta, poi è un errore vero. */
async function commonsJson(c: Chiamata, url: string): Promise<unknown> {
  for (let giro = 0; ; giro++) {
    const r = await json(c, url) as { error?: { code?: string; info?: string } }
    if (!r.error) return r
    if (giro === 0 && /too-busy|ratelimit|maxlag/.test(r.error.code ?? '')) { await new Promise((ok) => setTimeout(ok, 800)); continue }
    throw new Error(r.error.code?.includes('too-busy') ? 'Commons è troppo carico in questo momento: riprova fra poco' : `Commons risponde: ${r.error.info ?? r.error.code}`)
  }
}
async function commons(c: Chiamata, per: Record<string, string>): Promise<WmPagina[]> {
  const q = new URLSearchParams({ action: 'query', format: 'json', formatversion: '2', prop: 'imageinfo|videoinfo', iiprop: 'url|extmetadata', iiextmetadatafilter: 'LicenseShortName|Artist|ObjectName|ImageDescription', viprop: 'derivatives', ...per })
  return ((await commonsJson(c, `https://commons.wikimedia.org/w/api.php?${q}`)) as { query?: { pages?: WmPagina[] } }).query?.pages ?? []
}
const wikimedia: DefServizio = {
  id: 'wikimedia', nome: 'Wikimedia Commons', tipo: 'online', spine: ['spartiti'], chiedeChiave: false,
  async cerca(c) { return (await commons(c, { generator: 'search', gsrsearch: `filemime:audio/midi ${c.parole}`, gsrnamespace: '6', gsrlimit: '40' })).map(dalCommons) },
  async dettagli(c, id) {
    const p = (await commons(c, { titles: id }))[0]
    if (!p?.imageinfo?.length) throw new Error(`${id} non c'è più su Commons`)
    return dalCommons(p)
  },
  async prova(c) {
    const q = new URLSearchParams({ action: 'query', format: 'json', list: 'search', srsearch: 'filemime:audio/midi dance', srnamespace: '6', srlimit: '1' })
    const r = await commonsJson(c, `https://commons.wikimedia.org/w/api.php?${q}`) as { query?: { searchinfo?: { totalhits?: number } } }
    return `risponde (${r.query?.searchinfo?.totalhits ?? 0} spartiti MIDI per «dance»)`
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

export const SERVIZI: ReadonlyMap<string, DefServizio> = new Map([freesound, openverse, polyhaven, forge, posta, librerie, archivioSpartiti, wikimedia].map((s) => [s.id, s]))
