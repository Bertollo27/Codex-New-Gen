// L'ARCHIVIO DEGLI SPARTITI (Nico 15/12/2026: «inizia dal collegamento per scaricare gli spartiti e archiviarli come
// asset»). Raccolte libere (Mutopia, OpenScore, PDMX…) scaricate una volta in una cartella del PC del master: il
// centralino le tratta come un servizio locale della spina «spartiti». La ricerca legge l'indice della cartella
// (indice-spartiti.json, scritto da strumenti/librerie/importa-spartiti.ts); la licenza si controlla brano per brano.
// Qui stanno anche le letture dei file (MIDI, MusicXML, schede RDF di Mutopia) usate dall'importatore.

import { existsSync } from 'node:fs'
import { extname, resolve, sep } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import { cartellaValida, leggiIndice } from './librerie.ts'
import type { DefServizio, RisultatoGrezzo } from './servizi.ts'

/** Un brano dell'indice: il file (percorso dentro la cartella), chi l'ha scritto, licenza e fonte del brano. */
export interface VoceSpartito {
  id: string; titolo: string; autore: string; licenza: string; fonte: string; tag: string[]; raccolta: string
  formato: 'midi' | 'musicxml'; metro: string | null; tonalita: string | null
  /** Quello che serve al direttore (DO11: tonalità, sezioni, ruoli…), se la raccolta lo dà in brani.json. */
  direttore?: unknown
}
export const FILE_INDICE_SPARTITI = 'indice-spartiti.json'
export const FORMATI: Record<string, { formato: VoceSpartito['formato']; tipo: string }> = {
  '.mid': { formato: 'midi', tipo: 'audio/midi' }, '.midi': { formato: 'midi', tipo: 'audio/midi' },
  '.musicxml': { formato: 'musicxml', tipo: 'application/vnd.recordare.musicxml+xml' }, '.xml': { formato: 'musicxml', tipo: 'application/vnd.recordare.musicxml+xml' },
  '.mxl': { formato: 'musicxml', tipo: 'application/vnd.recordare.musicxml' },
}

// ---------- tag ----------
/** Le parole delle fonti (stile, titolo, tag) tradotte nei tag della libreria: epoca, genere, forma. */
const PAROLE: [RegExp, string[]][] = [
  [/\bmedi(a)?eval\b|medioev/i, ['medievale']], [/renaissance|rinasc/i, ['rinascimentale']], [/baroque|barocc/i, ['barocco']],
  [/\bfolk\b|traditional|tradizional|popolar/i, ['popolare']],
  [/estampie|istampitta|saltarell|pavan|galliard|gagliard|bran(s)?le|basse ?danse|allemand|courant|corrente|volta\b|gavott|bourr[ée]e|minuet|minuett|jig\b|giga\b|reel\b|hornpipe|dance|danza|danse|tanz|ronde\b|tourdion|morisc/i, ['danza']],
  [/\bsong\b|\bsongs\b|\blied\b|lieder|chanson|canzon|canto|ballad|ballata|carol\b|villancico|frottol|madrigal/i, ['canto']],
  [/hymn|inno\b|chant|psalm|salmo|mass\b|messa\b|motet|mottett|kyrie|gloria\b|sacred|sacro|cantiga/i, ['sacro']],
  [/\bmarch\b|marcia|marche\b/i, ['marcia']],
]
export function tagDa(...testi: (string | undefined)[]): string[] {
  const t = testi.filter(Boolean).join(' ')
  return [...new Set(PAROLE.flatMap(([re, tag]) => (re.test(t) ? tag : [])))]
}

/** Il metro come tag (i tag non tengono la barra): «3/4» → «3 quarti», «6/8» → «6 ottavi». */
export function metroTag(m: string): string {
  const [n, d] = m.split('/')
  return `${n} ${({ '1': 'interi', '2': 'mezzi', '4': 'quarti', '8': 'ottavi', '16': 'sedicesimi' } as Record<string, string>)[d] ?? `su ${d}`}`
}

// ---------- letture dei file ----------
const MAGGIORI = ['Do', 'Sol', 'Re', 'La', 'Mi', 'Si', 'Fa#', 'Do#']
const MAGGIORI_B = ['Do', 'Fa', 'Sib', 'Mib', 'Lab', 'Reb', 'Solb', 'Dob']
const MINORI = ['La', 'Mi', 'Si', 'Fa#', 'Do#', 'Sol#', 'Re#', 'La#']
const MINORI_B = ['La', 'Re', 'Sol', 'Do', 'Fa', 'Sib', 'Mib', 'Lab']
/** La tonalità in italiano dalle alterazioni in chiave (positive = diesis) e dal modo. */
export function tonalita(alterazioni: number, minore: boolean): string | null {
  if (!Number.isInteger(alterazioni) || Math.abs(alterazioni) > 7) return null
  const nomi = minore ? (alterazioni < 0 ? MINORI_B : MINORI) : (alterazioni < 0 ? MAGGIORI_B : MAGGIORI)
  return `${nomi[Math.abs(alterazioni)]} ${minore ? 'minore' : 'maggiore'}`
}
/** Metro e tonalità di un file MIDI: il primo evento di tempo in chiave (FF 58) e di tonalità (FF 59). */
export function leggiMidi(b: Uint8Array): { metro: string | null; tonalita: string | null } {
  let metro: string | null = null, ton: string | null = null
  if (String.fromCharCode(...b.subarray(0, 4)) !== 'MThd') return { metro, tonalita: ton }
  for (let i = 14; i + 4 < b.length && (!metro || !ton); i++) {
    if (b[i] !== 0xff) continue
    if (!metro && b[i + 1] === 0x58 && b[i + 2] === 0x04) metro = `${b[i + 3]}/${2 ** b[i + 4]}`
    if (!ton && b[i + 1] === 0x59 && b[i + 2] === 0x02) ton = tonalita(b[i + 3] > 127 ? b[i + 3] - 256 : b[i + 3], b[i + 4] === 1)
  }
  return { metro, tonalita: ton }
}
const primo = (testo: string, tag: string) => { const v = new RegExp(`<${tag}>\\s*([^<]*?)\\s*</${tag}>`).exec(testo)?.[1]; return v === undefined ? null : entita(v) }
/** Titolo, autore, metro e tonalità di un MusicXML non compresso. */
export function leggiMusicXml(testo: string): { titolo: string | null; autore: string | null; metro: string | null; tonalita: string | null } {
  const quinte = primo(testo, 'fifths'), battiti = primo(testo, 'beats'), unita = primo(testo, 'beat-type')
  return {
    titolo: primo(testo, 'work-title') ?? primo(testo, 'movement-title'),
    autore: /<creator type="composer">\s*([^<]*?)\s*<\/creator>/.exec(testo)?.[1] ?? null,
    metro: battiti && unita ? `${battiti}/${unita}` : null,
    tonalita: quinte === null ? null : tonalita(Number(quinte), primo(testo, 'mode') === 'minor'),
  }
}
/** Le entità XML (anche ripetute, come «&amp;amp;» in certe schede) tornano segni veri. */
export function entita(t: string): string {
  let prima = ''
  while (prima !== t) {
    prima = t
    t = t.replace(/&(amp|lt|gt|quot|apos);|&#(\d+);|&#x([0-9a-f]+);/gi, (_, n: string, d: string, h: string) => n ? ({ amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" } as Record<string, string>)[n.toLowerCase()] : String.fromCodePoint(d ? Number(d) : parseInt(h, 16)))
  }
  return t
}
/** La scheda RDF di un brano di Mutopia: titolo, compositore, stile, licenza, file MIDI e pagina del brano. */
export function leggiRdfMutopia(testo: string): { titolo: string; autore: string; stile: string; licenza: string; midi: string | null; fonte: string } {
  const campo = (k: string) => entita(new RegExp(`<mp:${k}>\\s*([\\s\\S]*?)\\s*</mp:${k}>`).exec(testo)?.[1]?.trim() ?? '')
  const numero = /-(\d+)$/.exec(campo('id'))?.[1]
  return {
    titolo: campo('title'), autore: campo('composer'), stile: campo('style'), licenza: campo('licence') || campo('license'),
    midi: campo('midFile') || campo('midiFile') || null, fonte: numero ? `https://www.mutopiaproject.org/cgibin/piece-info.cgi?id=${numero}` : 'https://www.mutopiaproject.org/',
  }
}

// ---------- il servizio del centralino ----------
/** La ricerca nell'indice: vince chi ha più parole in comune (titolo, autore, raccolta, tag); al massimo 80 brani. */
export function cercaSpartiti(voci: VoceSpartito[], parole: string): RisultatoGrezzo[] {
  const p = parole.toLowerCase().split(/\s+/).filter((x) => x.length > 1)
  return voci.map((v) => ({ v, punti: p.filter((x) => [v.titolo, v.autore, v.raccolta, ...v.tag].join(' ').toLowerCase().includes(x)).length }))
    .filter((x) => x.punti > 0).sort((a, b) => b.punti - a.punti || a.v.titolo.localeCompare(b.v.titolo)).slice(0, 80)
    .map(({ v }) => ({
      id: v.id, titolo: v.titolo, autore: v.autore, licenza: v.licenza, fonte: v.fonte, anteprima: null,
      tag: [...v.tag, v.formato, ...(v.metro ? [v.metro] : []), ...(v.tonalita ? [v.tonalita] : [])],
    }))
}
/** Il file di uno spartito, solo se sta dentro la cartella ed è uno spartito; altrimenti null. */
export function fileSpartito(cartella: string, id: string): string | null {
  const radice = resolve(cartella), f = resolve(radice, id)
  return f.startsWith(radice + sep) && FORMATI[extname(f).toLowerCase()] && existsSync(f) ? f : null
}

export const archivioSpartiti: DefServizio = {
  id: 'archivio-spartiti', nome: 'Spartiti scaricati', tipo: 'locale', spine: ['spartiti'], chiedeChiave: false,
  leggiIndirizzo: (x) => cartellaValida(x, 'degli spartiti'),
  async cerca(c) { return cercaSpartiti(leggiIndice<VoceSpartito>(c.indirizzo ?? '', FILE_INDICE_SPARTITI), c.parole) },
  async dettagli(c, id) {
    const v = leggiIndice<VoceSpartito>(c.indirizzo ?? '', FILE_INDICE_SPARTITI).find((x) => x.id === id)
    const file = v && fileSpartito(c.indirizzo ?? '', v.id)
    if (!v || !file) throw new Errore(`Brano non trovato nell'archivio: ${id}`)
    return { id: v.id, titolo: v.titolo, autore: v.autore, licenza: v.licenza, fonte: v.fonte, anteprima: null, tag: [...v.tag, v.raccolta], file, ...(v.direttore === undefined ? {} : { direttore: v.direttore }) }
  },
  async prova(c) {
    const v = leggiIndice<VoceSpartito>(c.indirizzo ?? '', FILE_INDICE_SPARTITI)
    return `risponde (${v.length} brani in ${new Set(v.map((x) => x.raccolta)).size} raccolte)`
  },
}
