// IL TAVOLO: un set di cose da guardare insieme, in una scheda sua. Ricorda solo DOVE stanno i file (percorsi
// assoluti), mai una copia. Un elemento è un modello 3D (con le sue animazioni e le sue espressioni) o un effetto
// grafico. Il tavolo ha un cartellino: cosa guardare e la domanda per Nico (Nico 21/12: per ogni set dire
// esattamente cosa guardare e cosa si chiede).
//   <dati>/tavoli/TAV-0001.json   <dati>/tavoli/aperti.json = { aperti, davanti }
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { basename, dirname, extname, isAbsolute, join, normalize } from 'node:path'
import { leggiJson, scriviJson } from '../../../comune/src/disco.ts'
import { type Contesto, registra } from './archivio.ts'
import * as E from './effetti.ts'
import { ErroreComune } from './errori.ts'

export const CODICE_TAVOLO = /^TAV-\d{4}$/
export const CODICE_ELEMENTO = /^ELM-\d{4}$/
export const MODELLI = ['.glb', '.gltf', '.vrm', '.bvh'] as const
export const MASSIMO = 300 * 1024 * 1024          // 300 MB per file: oltre, la finestra soffre

export type Tipo = 'modello' | 'effetto'
export interface Elemento {
  codice: string            // ELM-nnnn, fisso finché resta sul tavolo
  tipo: Tipo
  nome: string
  file: string              // percorso assoluto
  visibile: boolean
  clip?: string             // l'animazione scelta (vuoto = riposo)
  espressione?: string      // il morph scelto per «suona espressione» (vuoto = nessuno)
  nota?: string             // cosa guardare in QUESTO elemento
}
export interface Cartellino { guarda?: string; domanda?: string }
export interface Tavolo {
  codice: string
  nome?: string
  cartellino?: Cartellino
  elementi: Elemento[]
  velocita?: number         // della riproduzione, per tutto il tavolo (1 = vera)
}

const fileTavolo = (ctx: Contesto, c: string) => join(ctx.dati, 'tavoli', `${c}.json`)
export const codiceTavolo = (c: unknown) => { if (typeof c !== 'string' || !CODICE_TAVOLO.test(c)) throw new ErroreComune(`Tavolo non valido: ${String(c)}`, 'MV-0002'); return c }
const corto = (x: unknown, n: number) => typeof x === 'string' && x.trim() ? x.trim().slice(0, n) : undefined

/** I tavoli che ci sono, in ordine. */
export function tavoli (ctx: Contesto): string[] {
  const d = join(ctx.dati, 'tavoli')
  return existsSync(d) ? readdirSync(d).map((f) => f.replace(/\.json$/, '')).filter((c) => CODICE_TAVOLO.test(c)).sort() : []
}

export function leggi (ctx: Contesto, tav: unknown): Tavolo {
  const c = codiceTavolo(tav)
  if (!existsSync(fileTavolo(ctx, c))) throw new ErroreComune(`Tavolo sconosciuto: ${c}`, 'MV-0002')
  const t = leggiJson<Tavolo>(fileTavolo(ctx, c), 'MV-0002', `Tavolo ${c}`)
  return {
    codice: c,
    ...(corto(t.nome, 60) ? { nome: corto(t.nome, 60) } : {}),
    ...(t.cartellino && (t.cartellino.guarda || t.cartellino.domanda) ? { cartellino: t.cartellino } : {}),
    elementi: Array.isArray(t.elementi) ? t.elementi.filter((e) => e && CODICE_ELEMENTO.test(e.codice)) : [],
    ...(typeof t.velocita === 'number' ? { velocita: t.velocita } : {}),
  }
}
function scrivi (ctx: Contesto, t: Tavolo) { scriviJson(fileTavolo(ctx, t.codice), t); return t }

/** Un tavolo nuovo, col nome e il cartellino se ci sono. */
export function nuovo (ctx: Contesto, nome?: unknown, cartellino?: unknown): Tavolo {
  const c = `TAV-${String(Math.max(0, ...tavoli(ctx).map((x) => Number(x.slice(4)))) + 1).padStart(4, '0')}`
  const t: Tavolo = { codice: c, ...(corto(nome, 60) ? { nome: corto(nome, 60) } : {}), elementi: [] }
  const k = pulisciCartellino(cartellino); if (k) t.cartellino = k
  scrivi(ctx, t); registra(ctx, 'tavolo.nuovo', { tavolo: c, nome: t.nome ?? '' })
  return t
}

/** Il nome del tavolo (il nome della sua scheda); vuoto = torna il codice. */
export function nomina (ctx: Contesto, tav: unknown, nome: unknown): Tavolo {
  const t = leggi(ctx, tav), n = corto(nome, 60)
  if (n) t.nome = n; else delete t.nome
  scrivi(ctx, t); registra(ctx, 'tavolo.nome', { tavolo: t.codice, nome: n ?? '' })
  return t
}

function pulisciCartellino (x: unknown): Cartellino | undefined {
  if (x == null) return undefined
  if (typeof x !== 'object' || Array.isArray(x)) throw new ErroreComune('Cartellino non valido', 'BC-0001')
  const o = x as Record<string, unknown>, k: Cartellino = {}
  const g = corto(o.guarda, 2000), d = corto(o.domanda, 1000)
  if (g) k.guarda = g
  if (d) k.domanda = d
  return g || d ? k : undefined
}
/** Il cartellino del set: cosa guardare e la domanda. Vuoto = lo toglie. */
export function cartellino (ctx: Contesto, tav: unknown, x: unknown): Tavolo {
  const t = leggi(ctx, tav), k = pulisciCartellino(x)
  if (k) t.cartellino = k; else delete t.cartellino
  scrivi(ctx, t); registra(ctx, 'tavolo.cartellino', { tavolo: t.codice })
  return t
}

export const tipoDi = (f: string): Tipo | undefined => {
  const l = f.toLowerCase()
  if (E.ESTENSIONI.some((x) => l.endsWith(x))) return 'effetto'
  return (MODELLI as readonly string[]).includes(extname(l)) ? 'modello' : undefined
}
const nomeDa = (f: string) => basename(f).replace(/\.(effetto|particelle)\.json$/i, '').replace(/\.[^.]+$/, '').replace(/[-_]+/g, ' ')

/** Mette sul tavolo un modello (.glb .gltf .vrm) o un effetto (.effetto.json). */
export function metti (ctx: Contesto, tav: unknown, file: unknown, opz: { nome?: unknown; clip?: unknown; nota?: unknown } = {}): Elemento {
  if (typeof file !== 'string' || !isAbsolute(file) || file.length > 1000) throw new ErroreComune('Serve il percorso assoluto del file', 'MV-0003')
  const f = normalize(file), tipo = tipoDi(f)
  if (!tipo) throw new ErroreComune(`Il banco apre solo ${MODELLI.join(', ')}, ${E.ESTENSIONI.join(' e ')}: ${basename(f)}`, 'MV-0003')
  if (!existsSync(f)) throw new ErroreComune(`Il file non c'è: ${f}`, 'MV-0003')
  if (statSync(f).size > MASSIMO) throw new ErroreComune(`Il file è troppo grande (oltre 300 MB): ${basename(f)}`, 'MV-0003')
  if (tipo === 'effetto') E.leggi(f)                      // un effetto rotto non entra sul tavolo
  const t = leggi(ctx, tav)
  const codice = `ELM-${String(Math.max(0, ...t.elementi.map((e) => Number(e.codice.slice(4)))) + 1).padStart(4, '0')}`
  const e: Elemento = { codice, tipo, nome: corto(opz.nome, 120) ?? nomeDa(f), file: f, visibile: true }
  const c = corto(opz.clip, 120); if (c) e.clip = c
  const n = corto(opz.nota, 1000); if (n) e.nota = n
  t.elementi.push(e); scrivi(ctx, t); registra(ctx, 'tavolo.metti', { tavolo: t.codice, elemento: codice, file: f })
  return e
}

const elemento = (t: Tavolo, c: unknown) => {
  const e = t.elementi.find((x) => x.codice === c)
  if (!e) throw new ErroreComune(`Elemento sconosciuto sul tavolo ${t.codice}: ${String(c)}`, 'MV-0003')
  return e
}
/** Cambia cosa si ricorda di un elemento: visibile, animazione, espressione, nome, nota. */
export function cambia (ctx: Contesto, tav: unknown, cod: unknown, d: Record<string, unknown>): Elemento {
  const t = leggi(ctx, tav), e = elemento(t, cod)
  if (typeof d.visibile === 'boolean') e.visibile = d.visibile
  for (const k of ['clip', 'espressione'] as const) if (typeof d[k] === 'string') { const v = corto(d[k], 120); if (v) e[k] = v; else delete e[k] }
  if (typeof d.nome === 'string' && corto(d.nome, 120)) e.nome = corto(d.nome, 120)!
  if (typeof d.nota === 'string') { const v = corto(d.nota, 1000); if (v) e.nota = v; else delete e.nota }
  scrivi(ctx, t)
  return e
}
export function togli (ctx: Contesto, tav: unknown, cod: unknown): Tavolo {
  const t = leggi(ctx, tav), e = elemento(t, cod)
  t.elementi = t.elementi.filter((x) => x !== e); scrivi(ctx, t); registra(ctx, 'tavolo.togli', { tavolo: t.codice, elemento: e.codice })
  return t
}
export function velocita (ctx: Contesto, tav: unknown, v: unknown): Tavolo {
  if (typeof v !== 'number' || !Number.isFinite(v) || v < 0.05 || v > 4) throw new ErroreComune('Velocità fra 0,05 e 4', 'BC-0001')
  const t = leggi(ctx, tav); t.velocita = v; return scrivi(ctx, t)
}

/** I byte di un elemento, per la pagina (che non tocca mai il disco). Un effetto arriva già controllato. */
export function file (ctx: Contesto, tav: unknown, cod: unknown): { tipo: Tipo; byte?: Uint8Array; effetto?: ReturnType<typeof E.leggi> } {
  const e = elemento(leggi(ctx, tav), cod)
  if (!existsSync(e.file)) throw new ErroreComune(`Il file non c'è più: ${e.file}`, 'MV-0003')
  if (e.tipo === 'effetto') return { tipo: 'effetto', effetto: E.leggi(e.file) }
  if (extname(e.file).toLowerCase() === '.gltf') return { tipo: 'modello', byte: new TextEncoder().encode(gltfIntero(e.file)) }
  return { tipo: 'modello', byte: new Uint8Array(readFileSync(e.file)) }
}

/** Un .gltf coi suoi file accanto (.bin, immagini) messi dentro come data: URI, così la pagina lo apre da solo senza
 *  toccare il disco. Solo file nella stessa cartella o sotto: un riferimento che esce dalla cartella non si segue. */
export function gltfIntero (file: string): string {
  let g: { buffers?: { uri?: string }[]; images?: { uri?: string; mimeType?: string }[] }
  try { g = JSON.parse(readFileSync(file, 'utf8')) } catch (x) { throw new ErroreComune(`Il .gltf non si legge: ${(x as Error).message}`, 'MV-0003') }
  const cartella = dirname(file)
  const dentro = (uri: string, tipo: string) => {
    if (uri.startsWith('data:')) return uri
    const rel = decodeURIComponent(uri)
    if (isAbsolute(rel) || rel.split(/[\\/]/).includes('..')) throw new ErroreComune(`Il .gltf punta fuori dalla sua cartella: ${uri}`, 'MV-0003')
    const f = join(cartella, rel)
    if (!existsSync(f)) throw new ErroreComune(`Manca il file che il .gltf usa: ${rel}`, 'MV-0003')
    return `data:${tipo};base64,${readFileSync(f).toString('base64')}`
  }
  for (const b of g.buffers ?? []) if (b.uri) b.uri = dentro(b.uri, 'application/octet-stream')
  for (const i of g.images ?? []) if (i.uri) i.uri = dentro(i.uri, i.mimeType ?? (i.uri.toLowerCase().endsWith('.png') ? 'image/png' : 'image/jpeg'))
  return JSON.stringify(g)
}

// ---------- le schede aperte (all'avvio si riaprono tutte, con davanti quella che era davanti)
const fileAperti = (ctx: Contesto) => join(ctx.dati, 'tavoli', 'aperti.json')
export function ricordaAperti (ctx: Contesto, aperti: unknown[], davanti: unknown) {
  scriviJson(fileAperti(ctx), { aperti: aperti.map(codiceTavolo), davanti: codiceTavolo(davanti) })
}
export function aperti (ctx: Contesto): { aperti: string[]; davanti?: string } {
  const tt = tavoli(ctx)
  try {
    const a = JSON.parse(readFileSync(fileAperti(ctx), 'utf8')) as { aperti?: unknown; davanti?: unknown }
    const lista = Array.isArray(a.aperti) ? [...new Set(a.aperti.filter((x): x is string => typeof x === 'string' && tt.includes(x)))] : []
    if (lista.length) return { aperti: lista, davanti: typeof a.davanti === 'string' && lista.includes(a.davanti) ? a.davanti : lista[lista.length - 1] }
  } catch { /* nessun ricordo (o rotto): l'ultimo tavolo */ }
  const u = tt[tt.length - 1]
  return u ? { aperti: [u], davanti: u } : { aperti: [] }
}
