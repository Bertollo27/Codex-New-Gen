// IL TAVOLO: i modelli messi accanto alla scultura per guardarli e confrontarli (modelli studio, modelli importati).
// Il tavolo ricorda solo DOVE stanno i file (percorsi assoluti), mai una copia: il modello resta nella sua cartella.
// Un modello può avere più file (es. destro, sinistro e fondo dello stesso corpo): si mostrano insieme, come un pezzo.
// Ogni finestra del banco ha il suo tavolo (TAV-nnnn), così più finestre lavorano insieme come le schede di un browser;
// le cartelle dei modelli studio invece sono di tutto il banco.
//   <dati>/tavoli/TAV-0001.json = { modelli, scultura? }   <dati>/studio.json = { cartelle: string[] }
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { basename, dirname, extname, isAbsolute, join, normalize, relative } from 'node:path'
import { leggiJson, scriviJson } from '../../../comune/src/disco.ts'
import type { Contesto } from './archivio.ts'
import type { Messaggio } from '../forme/ricetta.ts'
import { registra } from './archivio.ts'
import { ErroreComune } from './errori.ts'

import { FORMATI, formato, nostro, unoPerModello } from './convertitore.ts'
export { FORMATI, formato }
export const MASSIMO = 300 * 1024 * 1024          // 300 MB per modello: oltre, la finestra soffre
export const CODICE_MODELLO = /^MOD-\d{4}$/
export const CODICE_TAVOLO = /^TAV-\d{4}$/

export interface ModelloTavolo {
  codice: string            // MOD-nnnn, fisso finché resta sul tavolo
  nome: string
  file: string[]            // percorsi assoluti
  visibile: boolean
  creta?: boolean           // mostrato color creta, come la scultura (per confrontare le forme senza i colori)
  libreria?: string         // la sua cartella nella libreria (relativa), se viene da lì: ha la scheda con commenti e voti
  originale?: string[]      // scolpito direttamente col pennello: i file di partenza (mai toccati); file = l'ultimo ritocco
  ritocchi?: number         // quanti ritocchi salvati
}
export interface Tavolo { codice: string; nome?: string; modelli: ModelloTavolo[]; scultura?: string; pezzi?: string[] }   // nome = come si chiama la sua scheda   // pezzi = altre sculture sul tavolo, separate

/** Un modello letto per la pagina: i byte di ogni suo file, col nome (che dice il formato). */
export interface FileModello { nome: string; byte: Uint8Array }

/** Una cartella di modelli studio: le sue sottocartelle con dentro modelli, e i modelli sciolti. */
export interface CartellaStudio { cartella: string; nome: string; gruppi: { cartella: string; nome: string; file: string[] }[] }

const fileTavolo = (ctx: Contesto, c: string) => join(ctx.dati, 'tavoli', `${c}.json`)
const fileStudio = (ctx: Contesto) => join(ctx.dati, 'studio.json')
const codiceTavolo = (c: unknown) => { if (typeof c !== 'string' || !CODICE_TAVOLO.test(c)) throw new ErroreComune(`Tavolo non valido: ${String(c)}`, 'BS-0011'); return c }

/** I tavoli che ci sono, in ordine. */
export function tavoli (ctx: Contesto): string[] {
  const d = join(ctx.dati, 'tavoli')
  return existsSync(d) ? readdirSync(d).map((f) => f.replace(/\.json$/, '')).filter((c) => CODICE_TAVOLO.test(c)).sort() : []
}
/** L'ultimo tavolo usato (la finestra che ha avuto il fuoco per ultima): all'avvio si riapre quello. */
const fileUltimo = (ctx: Contesto) => join(ctx.dati, 'tavoli', 'ultimo.json')
export function ricordaUltimo (ctx: Contesto, tav: unknown) { scriviJson(fileUltimo(ctx), { tavolo: codiceTavolo(tav) }) }
/** Le schede aperte nella finestra del banco (Nico 21/12: un'unica finestra, i tavoli come le schede di un browser):
 *  all'avvio si riaprono tutte, con davanti quella che era davanti. */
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
  } catch { /* nessun ricordo (o rotto): l'ultimo tavolo usato */ }
  const u = ultimo(ctx)
  return u ? { aperti: [u], davanti: u } : { aperti: [] }
}
/** Dà un nome al tavolo (il nome della sua scheda); vuoto = torna il codice. */
export function nomina (ctx: Contesto, tav: unknown, nome: unknown): Tavolo {
  const t = leggi(ctx, tav)
  if (typeof nome === 'string' && nome.trim()) t.nome = nome.trim().slice(0, 60); else delete t.nome
  scrivi(ctx, t); registra(ctx, 'tavolo.nome', { tavolo: t.codice, nome: t.nome ?? '' })
  return t
}
export function ultimo (ctx: Contesto): string | undefined {
  const tt = tavoli(ctx)
  if (existsSync(fileUltimo(ctx))) { try { const t = JSON.parse(readFileSync(fileUltimo(ctx), 'utf8'))?.tavolo; if (tt.includes(t)) return t } catch { /* ricordo rotto: il più recente */ } }
  return tt[tt.length - 1]
}
/** I tavoli con quanto basta per sceglierli: quanti modelli e i loro nomi. */
export function riassunto (ctx: Contesto) {
  return tavoli(ctx).map((c) => { const t = leggi(ctx, c); return { codice: c, ...(t.nome ? { nome: t.nome } : {}), modelli: t.modelli.map((m) => m.nome) } })
}
/** Un tavolo nuovo e vuoto (una scheda nuova), col nome se lo si dà. */
export function nuovo (ctx: Contesto, nome?: unknown): Tavolo {
  const c = `TAV-${String(Math.max(0, ...tavoli(ctx).map((x) => Number(x.slice(4)))) + 1).padStart(4, '0')}`
  return scrivi(ctx, { codice: c, ...(typeof nome === 'string' && nome.trim() ? { nome: nome.trim().slice(0, 60) } : {}), modelli: [] })
}
/** Quale scultura è aperta su questo tavolo (per riaprirla con la finestra). */
export function apriScultura (ctx: Contesto, tav: unknown, codice: unknown) {
  const t = leggi(ctx, tav)
  if (typeof codice === 'string' && /^SCU-\d{4}$/.test(codice)) { t.scultura = codice; scrivi(ctx, t) } else if (codice === null) { delete t.scultura; scrivi(ctx, t) }   // null = il tavolo resta senza scultura
  return t
}

export function leggi (ctx: Contesto, tav: unknown): Tavolo {
  const c = codiceTavolo(tav)
  if (!existsSync(fileTavolo(ctx, c))) return { codice: c, modelli: [] }
  const t = leggiJson<Tavolo>(fileTavolo(ctx, c), 'BS-0011', `Tavolo ${c}`)
  return { codice: c, ...(typeof t.nome === 'string' && t.nome ? { nome: t.nome } : {}), modelli: Array.isArray(t.modelli) ? t.modelli : [], ...(typeof t.scultura === 'string' ? { scultura: t.scultura } : {}), ...(Array.isArray(t.pezzi) ? { pezzi: t.pezzi.filter((x) => typeof x === 'string' && /^SCU-\d{4}$/.test(x)) } : {}) }
}
function scrivi (ctx: Contesto, t: Tavolo) { scriviJson(fileTavolo(ctx, t.codice), t); return t }

// ---------- la CHAT DEL TAVOLO: note, puntine e frecce sui modelli quando non c'è una scultura aperta (Nico 21/12).
// <dati>/tavoli/TAV-nnnn.chat.json; le regole lavorano solo sulle sculture, quindi ogni messaggio lo legge Claude.
const fileChat = (ctx: Contesto, c: string) => join(ctx.dati, 'tavoli', `${c}.chat.json`)
/** L'id dell'avviso di un messaggio del tavolo (abbina stato e risposta). */
export const idAvviso = (tavolo: string, messaggio: string) => `${tavolo}-${messaggio}`
export function chat (ctx: Contesto, tav: unknown): Messaggio[] {
  const c = leggi(ctx, tav).codice, f = fileChat(ctx, c)
  return existsSync(f) ? leggiJson<Messaggio[]>(f, 'BS-0011', `Chat del tavolo ${c}`) : []
}
export function scriviChat (ctx: Contesto, tav: unknown, m: Omit<Messaggio, 'id' | 'quando'>): Messaggio[] {
  const c = leggi(ctx, tav).codice, tutti = chat(ctx, c)
  const nuovo: Messaggio = { ...m, id: `m${String(tutti.length + 1).padStart(4, '0')}`, quando: new Date().toISOString(), perClaude: true }
  if (m.punto || m.freccia) nuovo.pin = Math.max(0, ...tutti.map((x) => x.pin ?? 0)) + 1
  tutti.push(nuovo); mkdirSync(dirname(fileChat(ctx, c)), { recursive: true }); scriviJson(fileChat(ctx, c), tutti)
  registra(ctx, 'tavolo.scrivi', { tavolo: c, id: nuovo.id })
  // e parte verso Claude (Nico 22/12: «le note o la chat ti avvisano, se no non serve a molto»); se manca la rete aspetta in coda
  const t = leggi(ctx, c), mod = nuovo.masse?.find((x) => /^MOD-\d{4}/.test(x))
  void ctx.avvisi?.metti({ id: idAvviso(c, nuovo.id), scheda: { codice: c, nome: t.nome ?? c }, testo: nuovo.testo || '(solo il segno sul modello)', modello: mod, punto: nuovo.punto, freccia: nuovo.freccia }).catch(() => undefined)
  return tutti
}

const assoluto = (f: unknown, cosa: string): string => {
  if (typeof f !== 'string' || !isAbsolute(f) || f.length > 1000) throw new ErroreComune(`${cosa}: serve un percorso assoluto`, 'BS-0010')
  return normalize(f)
}

/** Mette sul tavolo un modello fatto di uno o più file (stesso modello, pezzi diversi). Ogni file entra nel nostro
 *  formato: se non è .glb lo converte il convertitore (una volta sola, accanto all'originale). */
export async function metti (ctx: Contesto, tav: unknown, file: unknown, nome?: unknown, libreria?: string): Promise<ModelloTavolo> {
  if (!Array.isArray(file) || !file.length || file.length > 64) throw new ErroreComune('Nessun file da mettere sul tavolo', 'BS-0010')
  const ff = file.map((f) => assoluto(f, 'File del modello'))
  for (const f of ff) {
    if (!formato(f)) throw new ErroreComune(`Il banco apre solo ${FORMATI.join(', ')}: ${basename(f)}`, 'BS-0010')
    if (!existsSync(f)) throw new ErroreComune(`Il file non c'è più: ${f}`, 'BS-0010')
  }
  const n = typeof nome === 'string' && nome.trim() ? nome.trim().slice(0, 120) : nomeDa(ff)
  const glb: string[] = []
  for (const f of ff) glb.push(await nostro(ctx, f))
  const t = leggi(ctx, tav), usati = t.modelli.map((m) => Number(m.codice.slice(4)))
  const codice = `MOD-${String(Math.max(0, ...usati) + 1).padStart(4, '0')}`
  const m: ModelloTavolo = { codice, nome: n, file: glb, visibile: true }
  if (libreria) m.libreria = libreria
  t.modelli.push(m); scrivi(ctx, t); registra(ctx, 'tavolo.metti', { tavolo: t.codice, codice, nome: n, file: ff.length })
  return m
}
/** Il nome di un modello: la cartella se ha più file, sennò il file senza estensione. */
const nomeDa = (ff: string[]) => ff.length > 1 ? basename(dirname(ff[0])) : basename(ff[0], extname(ff[0]))

const trovaModello = (t: Tavolo, codice: unknown) => {
  const m = typeof codice === 'string' && CODICE_MODELLO.test(codice) ? t.modelli.find((x) => x.codice === codice) : undefined
  if (!m) throw new ErroreComune(`Modello sconosciuto sul tavolo: ${String(codice)}`, 'BS-0011')
  return m
}

/** Le altre sculture sul tavolo (pezzi separati da quella su cui si lavora). */
export function pezzi (ctx: Contesto, tav: unknown, lista: unknown) {
  if (!Array.isArray(lista) || lista.length > 40 || !lista.every((x) => typeof x === 'string' && /^SCU-\d{4}$/.test(x))) throw new ErroreComune('Pezzi del tavolo non validi', 'BS-0011')
  const t = leggi(ctx, tav); t.pezzi = [...new Set(lista as string[])].filter((x) => x !== t.scultura); return scrivi(ctx, t)
}

/** Cambia come si vede un modello (visibile, creta, nome). */
export function cambia (ctx: Contesto, tav: unknown, codice: unknown, d: { visibile?: unknown; creta?: unknown; nome?: unknown }): ModelloTavolo {
  const t = leggi(ctx, tav), m = trovaModello(t, codice)
  if (typeof d.visibile === 'boolean') m.visibile = d.visibile
  if (typeof d.creta === 'boolean') m.creta = d.creta
  if (typeof d.nome === 'string' && d.nome.trim()) m.nome = d.nome.trim().slice(0, 120)
  scrivi(ctx, t); return m
}
/** Toglie un modello dal tavolo (il file resta dov'è: si toglie solo il segno). */
export function togli (ctx: Contesto, tav: unknown, codice: unknown) {
  const t = leggi(ctx, tav), m = trovaModello(t, codice)
  t.modelli = t.modelli.filter((x) => x !== m); scrivi(ctx, t); registra(ctx, 'tavolo.togli', { tavolo: t.codice, codice: m.codice })
  return t
}
/** Sposta un modello di un posto nella fila (−1 verso la scultura, +1 lontano). */
export function sposta (ctx: Contesto, tav: unknown, codice: unknown, verso: unknown) {
  const t = leggi(ctx, tav), m = trovaModello(t, codice), i = t.modelli.indexOf(m), j = i + (verso === -1 ? -1 : 1)
  if (j >= 0 && j < t.modelli.length) { t.modelli[i] = t.modelli[j]; t.modelli[j] = m; scrivi(ctx, t) }
  return t
}

// ---------- ritocchi: un modello scolpito direttamente si salva nel banco, mai sopra il suo file
//   <dati>/ritocchi/<TAV>-<MOD>/r0001.glb … (restano gli ultimi TENUTI; l'originale resta dov'è)
const TENUTI = 5
const GLB = 0x46546c67
/** Salva il ritocco di un modello (un .glb intero, fatto dalla pagina) e da lì in poi il tavolo apre quello. */
export function ritocco (ctx: Contesto, tav: unknown, codice: unknown, byte: unknown): ModelloTavolo {
  if (!(byte instanceof Uint8Array) || byte.length < 20 || byte.length > MASSIMO || new DataView(byte.buffer, byte.byteOffset, 4).getUint32(0, true) !== GLB) throw new ErroreComune('Ritocco non valido: serve un .glb', 'BS-0020')
  const t = leggi(ctx, tav), m = trovaModello(t, codice), d = join(ctx.dati, 'ritocchi', `${t.codice}-${m.codice}`)
  mkdirSync(d, { recursive: true })
  const n = (m.ritocchi ?? 0) + 1, f = join(d, `r${String(n).padStart(4, '0')}.glb`), tmp = f + '.tmp'
  writeFileSync(tmp, byte); renameSync(tmp, f)
  m.originale ??= m.file; m.file = [f]; m.ritocchi = n
  scrivi(ctx, t); registra(ctx, 'tavolo.ritocco', { tavolo: t.codice, codice: m.codice, n })
  for (const x of readdirSync(d).filter((y) => /^r\d{4}\.glb$/.test(y)).sort().slice(0, -TENUTI)) rmSync(join(d, x), { force: true })
  return m
}
/** Torna ai file di partenza (i ritocchi restano nella cartella finché non se ne salvano altri). */
export function originale (ctx: Contesto, tav: unknown, codice: unknown): ModelloTavolo {
  const t = leggi(ctx, tav), m = trovaModello(t, codice)
  if (m.originale) { m.file = m.originale; delete m.originale; scrivi(ctx, t); registra(ctx, 'tavolo.originale', { tavolo: t.codice, codice: m.codice }) }
  return m
}

/** I byte dei file di un modello sul tavolo. Solo modelli del tavolo: la pagina non sceglie percorsi a piacere. */
export function fileDelModello (ctx: Contesto, tav: unknown, codice: unknown): FileModello[] {
  const m = trovaModello(leggi(ctx, tav), codice)
  let tot = 0
  return m.file.map((f) => {
    if (!existsSync(f)) throw new ErroreComune(`Il file di «${m.nome}» non c'è più: ${f}`, 'BS-0010')
    tot += statSync(f).size
    if (tot > MASSIMO) throw new ErroreComune(`«${m.nome}» è troppo grande per il banco (oltre ${MASSIMO / 1048576} MB)`, 'BS-0010')
    return { nome: basename(f), byte: new Uint8Array(readFileSync(f)) }
  })
}

// ---------- modelli studio: cartelle che Nico indica una volta, poi si sfogliano dal banco
export function cartelleStudio (ctx: Contesto): string[] {
  if (!existsSync(fileStudio(ctx))) return []
  const c = leggiJson<{ cartelle?: unknown }>(fileStudio(ctx), 'BS-0012', 'Cartelle dei modelli studio').cartelle
  return Array.isArray(c) ? c.filter((x): x is string => typeof x === 'string') : []
}
export function aggiungiStudio (ctx: Contesto, cartella: unknown): string[] {
  const c = assoluto(cartella, 'Cartella dei modelli studio')
  if (!existsSync(c) || !statSync(c).isDirectory()) throw new ErroreComune(`Cartella non trovata: ${c}`, 'BS-0012')
  const cc = cartelleStudio(ctx)
  if (!cc.includes(c)) { cc.push(c); scriviJson(fileStudio(ctx), { cartelle: cc }); registra(ctx, 'studio.aggiungi', { cartella: c }) }
  return cc
}
export function togliStudio (ctx: Contesto, cartella: unknown): string[] {
  const cc = cartelleStudio(ctx), c = typeof cartella === 'string' ? normalize(cartella) : ''
  if (!cc.includes(c)) throw new ErroreComune(`Cartella dei modelli studio sconosciuta: ${String(cartella)}`, 'BS-0012')
  const resto = cc.filter((x) => x !== c); scriviJson(fileStudio(ctx), { cartelle: resto }); return resto
}

const modelliIn = (c: string) => {
  try { return unoPerModello(readdirSync(c, { withFileTypes: true }).filter((e) => e.isFile() && formato(e.name)).map((e) => e.name).sort()).map((n) => join(c, n)) } catch { return [] }
}
/** Ogni cartella studio: i modelli sciolti e le sottocartelle (fino a due livelli) che hanno modelli dentro. */
/** Una cartella archiviata dalla libreria: la sua _scheda.json dice «archiviato». */
function archiviata (d: string): boolean {
  try { return JSON.parse(readFileSync(join(d, '_scheda.json'), 'utf8'))?.archiviato === true } catch { return false }
}
export function sfoglia (ctx: Contesto): CartellaStudio[] {
  return cartelleStudio(ctx).map((c) => {
    const gruppi: CartellaStudio['gruppi'] = []
    const giro = (d: string, livello: number) => {
      if (archiviata(d)) return   // archiviata nella libreria (Nico 21/12: archiviare = non vederla più qui), con le sue sottocartelle
      const ff = modelliIn(d)
      if (ff.length) gruppi.push({ cartella: d, nome: relative(c, d) || basename(d), file: ff })
      if (livello >= 2) return
      let sotto: string[] = []
      try { sotto = readdirSync(d, { withFileTypes: true }).filter((e) => e.isDirectory() && !e.name.startsWith('.')).map((e) => join(d, e.name)).sort() } catch { /* cartella non leggibile: si salta */ }
      for (const s of sotto) giro(s, livello + 1)
    }
    if (existsSync(c)) giro(c, 0)
    return { cartella: c, nome: basename(c), gruppi }
  })
}
