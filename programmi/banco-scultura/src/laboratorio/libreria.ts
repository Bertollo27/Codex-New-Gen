// LA LIBRERIA DEI MODELLI (Nico 21/12): su D:, divisa in due parti.
//   <libreria>/originali/<tipo>/<modello>/   i modelli NOSTRI: si vedono, si commentano, si votano e si archiviano qui nel banco
//   <libreria>/studio/<tipo>/<modello>/      i modelli esterni da analizzare: passano dal Banco di dissezione
// Un modello è una cartella con dentro i suoi file (.glb .gltf .obj .stl); le sue sottocartelle con modelli dentro sono
// modelli a sé (es. orco-da-immagine/v3). Accanto ai file il banco tiene due file suoi, che viaggiano col modello se lo
// si sposta: _scheda.json (commenti, voti, archiviato) e _anteprima.webp (l'immagine che si vede passando col cursore).
// La libreria sta in «libreria» di impostazioni.json; senza, accanto alla cartella dei dati (D:\NG-3D\libreria).
import { existsSync, readdirSync, readFileSync, statSync, writeFileSync, renameSync } from 'node:fs'
import { basename, isAbsolute, join, relative, sep } from 'node:path'
import { leggiJson, scriviJson } from '../../../comune/src/disco.ts'
import { ora, registra, type Contesto } from './archivio.ts'
import { ErroreComune } from './errori.ts'
import { formato, type FileModello, MASSIMO } from './tavolo.ts'
import { NOSTRO, unoPerModello } from './convertitore.ts'

export const PARTI = ['originali', 'studio'] as const
export type Parte = typeof PARTI[number]
export const SCHEDA = '_scheda.json'
export const ANTEPRIMA = '_anteprima.webp'
const PROFONDITA = 3                       // tipo / modello / sotto-modello / sotto-sotto

export interface Commento { id: number; testo: string; voto?: number; punto?: [number, number, number]; quando: string }
export interface Scheda { voto?: number; archiviato?: boolean; archiviatoIl?: string; commenti: Commento[] }
export interface VoceLibreria {
  cartella: string                         // relativa alla libreria, con le barre /
  nome: string; tipo: string; file: string[]; livelli: boolean
  daConvertire: boolean                    // ha file non .glb: si convertono quando si apre
  voto?: number; commenti: number; punti: number; archiviato: boolean; anteprima: boolean
}
export interface Libreria { radice: string; esiste: boolean; parte: Parte; tipi: string[]; voci: VoceLibreria[] }

export function radice (ctx: Contesto): string {
  if (!ctx.libreria) throw new ErroreComune('Libreria non impostata', 'BS-0017')
  return ctx.libreria
}

/** Dal percorso relativo che manda la pagina a quello vero, sempre dentro la libreria. */
export function cartellaVera (ctx: Contesto, rel: unknown): string {
  if (typeof rel !== 'string' || !rel || rel.length > 400 || isAbsolute(rel) || rel.split(/[\\/]/).some((p) => !p || p === '..' || p === '.'))
    throw new ErroreComune('Cartella della libreria non valida', 'BS-0017')
  const r = radice(ctx), c = join(r, ...rel.split(/[\\/]/))
  if (!PARTI.includes(rel.split(/[\\/]/)[0] as Parte)) throw new ErroreComune('La cartella non è nella libreria', 'BS-0017')
  if (!existsSync(c) || !statSync(c).isDirectory()) throw new ErroreComune(`Modello della libreria sconosciuto: ${rel}`, 'BS-0017')
  return c
}

/** I file di un modello. Se il dissettore lo ha diviso in pezzi (x.livelli.glb accanto a x.glb), si carica sempre la
 *  versione a livelli al posto dell'originale (Nico 21/12). */
export const LIVELLI = '.livelli.glb'
const modelliIn = (c: string) => {
  let ff: string[] = []
  try { ff = unoPerModello(readdirSync(c, { withFileTypes: true }).filter((e) => e.isFile() && formato(e.name)).map((e) => e.name).sort()) } catch { return [] }
  const livelli = new Set(ff.filter((f) => f.toLowerCase().endsWith(LIVELLI)).map((f) => f.slice(0, -LIVELLI.length).toLowerCase()))
  return ff.filter((f) => !livelli.has(f.replace(/\.[^.]+$/, '').toLowerCase()) || f.toLowerCase().endsWith(LIVELLI))
}
const sottocartelle = (c: string) => {
  try { return readdirSync(c, { withFileTypes: true }).filter((e) => (e.isDirectory() || e.isSymbolicLink()) && !e.name.startsWith('.') && !e.name.startsWith('_')).map((e) => e.name).sort((a, b) => a.localeCompare(b, 'it')) } catch { return [] }
}

export function scheda (c: string): Scheda {
  const f = join(c, SCHEDA)
  if (!existsSync(f)) return { commenti: [] }
  const s = leggiJson<Scheda>(f, 'BS-0017', 'Scheda del modello')
  return { ...s, commenti: Array.isArray(s.commenti) ? s.commenti : [] }
}

/** Tutti i modelli di una parte, tipo per tipo; gli archiviati ci sono ma segnati (la pagina li nasconde di norma). */
export function sfoglia (ctx: Contesto, parte: unknown = 'originali'): Libreria {
  if (!PARTI.includes(parte as Parte)) throw new ErroreComune('Parte della libreria non valida', 'BS-0017')
  const r = radice(ctx), base = join(r, parte as string)
  const out: Libreria = { radice: r, esiste: existsSync(base), parte: parte as Parte, tipi: [], voci: [] }
  if (!out.esiste) return out
  for (const tipo of sottocartelle(base)) {
    out.tipi.push(tipo)
    const giro = (d: string, livello: number) => {
      const ff = modelliIn(d)
      if (ff.length) {
        const s = scheda(d), rel = relative(r, d).split(sep).join('/')
        out.voci.push({
          cartella: rel, nome: relative(join(base, tipo), d).split(sep).join(' · '), tipo, file: ff, livelli: ff.some((f) => f.toLowerCase().endsWith(LIVELLI)), daConvertire: ff.some((f) => !f.toLowerCase().endsWith(NOSTRO)),
          voto: s.voto, commenti: s.commenti.length, punti: s.commenti.filter((x) => x.punto).length,
          archiviato: !!s.archiviato, anteprima: existsSync(join(d, ANTEPRIMA)),
        })
      }
      if (livello < PROFONDITA) for (const n of sottocartelle(d)) giro(join(d, n), livello + 1)
    }
    giro(join(base, tipo), 1)
  }
  return out
}

/** I file di un modello della libreria, per metterlo sul tavolo (percorsi assoluti). */
export function percorsi (ctx: Contesto, rel: unknown): string[] {
  const c = cartellaVera(ctx, rel), ff = modelliIn(c)
  if (!ff.length) throw new ErroreComune('Nessun modello in questa cartella', 'BS-0010')
  return ff.map((f) => join(c, f))
}

const voto = (v: unknown) => {
  if (v == null) return undefined
  if (typeof v !== 'number' || !Number.isInteger(v) || v < 1 || v > 5) throw new ErroreComune('Il voto va da 1 a 5', 'BC-0001')
  return v
}
const punto = (p: unknown): Commento['punto'] => {
  if (p == null) return undefined
  if (!Array.isArray(p) || p.length !== 3 || !p.every((x) => typeof x === 'number' && Number.isFinite(x) && Math.abs(x) < 100000)) throw new ErroreComune('Punto non valido', 'BC-0001')
  return p.map((x) => Math.round(x * 10000) / 10000) as Commento['punto']
}
function scrivi (ctx: Contesto, c: string, s: Scheda) { scriviJson(join(c, SCHEDA), s); registra(ctx, 'libreria.scheda', { cartella: relative(radice(ctx), c) }) }

export function leggiScheda (ctx: Contesto, rel: unknown): Scheda & { cartella: string } {
  return { ...scheda(cartellaVera(ctx, rel)), cartella: rel as string }
}

/** Un commento sul modello intero o su un punto (coordinate del modello), con o senza voto. */
export function commenta (ctx: Contesto, rel: unknown, d: { testo?: unknown; voto?: unknown; punto?: unknown }): Scheda {
  const c = cartellaVera(ctx, rel), s = scheda(c)
  const t = typeof d.testo === 'string' ? d.testo.trim().slice(0, 2000) : ''
  const v = voto(d.voto), p = punto(d.punto)
  if (!t && v == null) throw new ErroreComune('Scrivi un commento o dai un voto', 'BC-0001')
  const n: Commento = { id: Math.max(0, ...s.commenti.map((x) => x.id)) + 1, testo: t, quando: ora(ctx) }
  if (v != null) n.voto = v
  if (p) n.punto = p
  s.commenti.push(n); scrivi(ctx, c, s); return s
}
export function togliCommento (ctx: Contesto, rel: unknown, id: unknown): Scheda {
  const c = cartellaVera(ctx, rel), s = scheda(c), prima = s.commenti.length
  s.commenti = s.commenti.filter((x) => x.id !== id)
  if (s.commenti.length === prima) throw new ErroreComune('Commento sconosciuto', 'BS-0017')
  scrivi(ctx, c, s); return s
}
/** Il voto generale del modello (null lo toglie). */
export function vota (ctx: Contesto, rel: unknown, v: unknown): Scheda {
  const c = cartellaVera(ctx, rel), s = scheda(c), n = voto(v)
  if (n == null) delete s.voto; else s.voto = n
  scrivi(ctx, c, s); return s
}
/** Archiviato = non compare più nel banco; i file restano dove sono, come rimando e per completezza di studio. */
export function archivia (ctx: Contesto, rel: unknown, si: unknown): Scheda {
  if (typeof si !== 'boolean') throw new ErroreComune('«archiviato» non valido', 'BC-0001')
  const c = cartellaVera(ctx, rel), s = scheda(c)
  if (si) { s.archiviato = true; s.archiviatoIl = ora(ctx) } else { delete s.archiviato; delete s.archiviatoIl }
  scrivi(ctx, c, s); return s
}

const LIMITE_ANTEPRIMA = 2 * 1024 * 1024
export function salvaAnteprima (ctx: Contesto, rel: unknown, byte: unknown) {
  if (!(byte instanceof Uint8Array) || byte.length < 12 || byte.length > LIMITE_ANTEPRIMA) throw new ErroreComune('Anteprima non valida', 'BS-0017')
  if (String.fromCharCode(...byte.subarray(0, 4)) !== 'RIFF' || String.fromCharCode(...byte.subarray(8, 12)) !== 'WEBP') throw new ErroreComune('L\'anteprima deve essere WebP', 'BS-0017')
  const f = join(cartellaVera(ctx, rel), ANTEPRIMA), t = f + '.tmp'
  writeFileSync(t, byte); renameSync(t, f)
  return true
}
export function leggiAnteprima (ctx: Contesto, rel: unknown): Uint8Array | null {
  const f = join(cartellaVera(ctx, rel), ANTEPRIMA)
  return existsSync(f) ? new Uint8Array(readFileSync(f)) : null
}

/** I file di un modello della libreria come li legge la pagina (per le anteprime fatte senza metterlo sul tavolo). */
export function file (ctx: Contesto, rel: unknown): FileModello[] {
  return percorsi(ctx, rel).map((p) => {
    if (statSync(p).size > MASSIMO) throw new ErroreComune(`Modello troppo grande: ${basename(p)}`, 'BS-0010')
    return { nome: basename(p), byte: new Uint8Array(readFileSync(p)) }
  })
}
