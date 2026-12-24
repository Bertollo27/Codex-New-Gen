// COPIE DATATE (Nico 22/12, dopo i punti di Vulkaros persi: «tenere un log per qualche giorno che si pulisce in
// automatico… se non pesano poi troppo i salvataggi»). Una copia dei dati alla chiusura e una ogni ora di lavoro, in
// <dati>/copie-datate/AAAA-MM-GG_HH-MM_<motivo>/. Si tengono tutte per 7 giorni, poi l'ultima di ogni giorno fino a
// 30 giorni; le durate stanno in <dati>/copie-datate/regole.json (si cambiano lì). Pesano poco: un file uguale alla
// copia precedente non si ricopia ma si collega (collegamento fisso allo stesso contenuto, zero spazio in più);
// si copiano solo i file cambiati. Se nulla è cambiato non nasce una copia nuova. Qui non si importa Electron.
import { copyFile, link, mkdir, readdir, readFile, rename, rm, stat, writeFile } from 'node:fs/promises'
import { existsSync, readFileSync } from 'node:fs'
import { join, relative, sep } from 'node:path'

export const CARTELLA_COPIE = 'copie-datate'

export interface RegoleCopie {
  /** ogni quante ore di lavoro (programma aperto) si fa una copia */
  ogniOre: number
  /** fino a quanti giorni si tengono tutte */
  giorniTutte: number
  /** fino a quanti giorni si tiene l'ultima di ogni giorno */
  giorniUnaAlGiorno: number
  /** i file più grandi di così non si copiano (MB) */
  maxMB: number
  /** cartelle o file da lasciar fuori, per nome (es. lavori rifacibili, modelli d'origine che non cambiano) */
  escludi: string[]
}

export const REGOLE_BASE: RegoleCopie = { ogniOre: 1, giorniTutte: 7, giorniUnaAlGiorno: 30, maxMB: 50, escludi: [] }

interface Voce { b: number; t: number }
interface Indice { formato: 'copia-datata/1'; quando: string; motivo: string; file: Record<string, Voce>; copiati: number; collegati: number; byteNuovi: number; saltati: string[] }

/** cartella = la copia nuova; null se niente è cambiato dall'ultima, che allora sta in «ultima» e vale come copia di adesso. */
export interface EsitoCopia { cartella: string | null; ultima?: string; copiati: number; collegati: number; byteNuovi: number; saltati: string[]; tolte: string[] }

/** Le regole: quelle del file (se c'è) sopra quelle del banco sopra quelle di base. Il file nasce alla prima copia. */
export function regoleCopie (dati: string, delBanco: Partial<RegoleCopie> = {}): RegoleCopie {
  const r = { ...REGOLE_BASE, ...delBanco }
  try { Object.assign(r, JSON.parse(readFileSync(join(dati, CARTELLA_COPIE, 'regole.json'), 'utf8'))) } catch { /* nessun file: valgono queste */ }
  return r
}

const due = (n: number) => String(n).padStart(2, '0')
export const nomeCopia = (d: Date, motivo: string) => `${d.getFullYear()}-${due(d.getMonth() + 1)}-${due(d.getDate())}_${due(d.getHours())}-${due(d.getMinutes())}_${motivo}`
const RE_COPIA = /^(\d{4})-(\d\d)-(\d\d)_(\d\d)-(\d\d)_/

async function elenca (dir: string, base: string, r: RegoleCopie, out: Map<string, { b: number; t: number }>, saltati: string[]) {
  let voci
  try { voci = await readdir(dir, { withFileTypes: true }) } catch { return }
  for (const v of voci) {
    const p = join(dir, v.name), rel = relative(base, p).split(sep).join('/')
    if (rel === CARTELLA_COPIE || r.escludi.includes(v.name) || v.name.endsWith('.tmp')) continue
    if (v.isDirectory()) await elenca(p, base, r, out, saltati)
    else if (v.isFile()) {
      const s = await stat(p)
      if (s.size > r.maxMB * 1048576) { saltati.push(rel); continue }
      out.set(rel, { b: s.size, t: Math.floor(s.mtimeMs) })
    }
  }
}

/** Le copie già fatte, dalla più vecchia alla più nuova (solo quelle complete, con il loro indice). */
export async function copie (dati: string): Promise<string[]> {
  const dir = join(dati, CARTELLA_COPIE)
  let n: string[] = []
  try { n = await readdir(dir) } catch { return [] }
  return n.filter((x) => RE_COPIA.test(x) && existsSync(join(dir, x, 'copia.json'))).sort()
}

/** Una copia datata adesso. Se nulla è cambiato dall'ultima non ne fa una nuova (cartella null). Poi pulisce. */
export async function copiaDatata (dati: string, motivo: string, delBanco: Partial<RegoleCopie> = {}, adesso = new Date()): Promise<EsitoCopia> {
  const r = regoleCopie(dati, delBanco), radice = join(dati, CARTELLA_COPIE)
  await mkdir(radice, { recursive: true })
  if (!existsSync(join(radice, 'regole.json'))) await writeFile(join(radice, 'regole.json'), JSON.stringify(r, null, 1))
  const ora = new Map<string, Voce>(), saltati: string[] = []
  await elenca(dati, dati, r, ora, saltati)
  const fatte = await copie(dati), ultima = fatte.at(-1)
  let prima: Indice | null = null
  if (ultima) try { prima = JSON.parse(await readFile(join(radice, ultima, 'copia.json'), 'utf8')) as Indice } catch { prima = null }
  const uguale = (k: string, v: Voce) => { const p = prima?.file[k]; return !!p && p.b === v.b && p.t === v.t }
  const cambiato = !prima || ora.size !== Object.keys(prima.file).length || [...ora].some(([k, v]) => !uguale(k, v))
  if (!cambiato) return { cartella: null, ultima: join(radice, ultima!), copiati: 0, collegati: 0, byteNuovi: 0, saltati, tolte: await pulisci(dati, r, adesso) }
  let nome = nomeCopia(adesso, motivo), i = 2
  while (existsSync(join(radice, nome))) nome = nomeCopia(adesso, motivo) + '-' + i++
  const dest = join(radice, nome), tmp = dest + '.tmp'
  await rm(tmp, { recursive: true, force: true })
  let copiati = 0, collegati = 0, byteNuovi = 0
  const file: Record<string, Voce> = {}
  for (const [k, v] of ora) {
    const a = join(tmp, ...k.split('/'))
    await mkdir(join(a, '..'), { recursive: true })
    if (ultima && uguale(k, v)) {
      try { await link(join(radice, ultima, ...k.split('/')), a); collegati++; file[k] = v; continue } catch { /* disco senza collegamenti: si copia */ }
    }
    try { await copyFile(join(dati, ...k.split('/')), a); copiati++; byteNuovi += v.b; file[k] = v } catch { saltati.push(k) /* sparito o occupato: alla prossima */ }
  }
  const indice: Indice = { formato: 'copia-datata/1', quando: adesso.toISOString(), motivo, file, copiati, collegati, byteNuovi, saltati }
  await writeFile(join(tmp, 'copia.json'), JSON.stringify(indice))
  await rename(tmp, dest)
  return { cartella: dest, copiati, collegati, byteNuovi, saltati, tolte: await pulisci(dati, r, adesso) }
}

/**
 * La copia che protegge i dati adesso: quella nuova, o l'ultima se niente è cambiato. Prima di scrivere nei dati con uno
 * strumento: senza una copia che si possa indicare, si ferma (errore), mai si scrive senza (Nico 24/12, portatile).
 */
export function copiaCheProtegge (e: EsitoCopia): string {
  const c = e.cartella ?? e.ultima
  if (!c || !existsSync(join(c, 'copia.json'))) throw new Error('Copia datata non fatta: non tocco niente.')
  return c
}

/** Tiene tutte le copie degli ultimi giorniTutte giorni, poi l'ultima di ogni giorno fino a giorniUnaAlGiorno. */
export async function pulisci (dati: string, r: RegoleCopie, adesso = new Date()): Promise<string[]> {
  const radice = join(dati, CARTELLA_COPIE), giorno = 86400000, tolte: string[] = []
  const tutte = await copie(dati)
  const data = (n: string) => { const m = RE_COPIA.exec(n)!; return new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5]) }
  const ultimaDelGiorno = new Map<string, string>()
  for (const n of tutte) ultimaDelGiorno.set(n.slice(0, 10), n)
  for (const n of tutte) {
    if (n === tutte.at(-1)) continue                 // l'ultima resta sempre
    const eta = (adesso.getTime() - data(n).getTime()) / giorno
    const tieni = eta <= r.giorniTutte || (eta <= r.giorniUnaAlGiorno && ultimaDelGiorno.get(n.slice(0, 10)) === n)
    if (!tieni) { await rm(join(radice, n), { recursive: true, force: true }); tolte.push(n) }
  }
  // avanzi di copie interrotte
  try { for (const n of await readdir(radice)) if (n.endsWith('.tmp')) await rm(join(radice, n), { recursive: true, force: true }) } catch { /* niente */ }
  return tolte
}

/**
 * Per il programma: una copia ogni ogniOre di lavoro e una alla chiusura. `allaChiusura()` va atteso prima di uscire.
 * Gli errori non fermano mai il programma: finiscono nel registro (se c'è).
 */
export function avviaCopieDatate (dati: string, delBanco: Partial<RegoleCopie> = {}, registro?: (riga: string) => void) {
  let corsa: Promise<unknown> = Promise.resolve()
  const fai = (motivo: string) => {
    corsa = corsa.then(() => copiaDatata(dati, motivo, delBanco)).then((e) => {
      if (e.cartella) registro?.(`copia ${motivo}: ${e.copiati} file copiati (${(e.byteNuovi / 1048576).toFixed(1)} MB), ${e.collegati} uguali collegati${e.tolte.length ? `, tolte ${e.tolte.length} vecchie` : ''}`)
    }, (err) => registro?.(`copia ${motivo} non riuscita: ${(err as Error).message}`))
    return corsa
  }
  const ore = Math.max(0.05, regoleCopie(dati, delBanco).ogniOre)
  const t = setInterval(() => void fai('ora'), ore * 3600000)
  ;(t as { unref?: () => void }).unref?.()
  return { allaChiusura: async () => { clearInterval(t); await fai('chiusura') }, adesso: (motivo = 'mano') => fai(motivo) }
}
