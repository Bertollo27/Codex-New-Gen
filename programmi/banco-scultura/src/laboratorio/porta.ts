// LA PORTA DI CLAUDE: Claude lavora sul banco da fuori scrivendo comandi in una cartella, e trova lì gli esiti e le
// foto. Il banco li esegue uno alla volta, in ordine di nome, con le stesse azioni della pagina: niente di più.
//   <dati>/porta/entrata/<nome>.json   →  <dati>/porta/uscita/<nome>.esito.json (+ <nome>.png per le foto)
//   il comando eseguito finisce in <dati>/porta/fatti/<nome>.json (mai cancellato: è il diario del lavoro diretto)
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync } from 'node:fs'
import { join } from 'node:path'
import { scriviJson } from '../../../comune/src/disco.ts'
import type { Contesto } from './archivio.ts'
import { ora, registra } from './archivio.ts'
import { ErroreComune } from './errori.ts'

/** Un comando di Claude: un'azione del banco, una foto della finestra, una finestra da aprire o uno script. */
export interface Comando {
  nome: string               // il nome del file, senza .json: dà l'ordine e il nome dell'esito
  comando: string            // es. «tavolo.metti», «finestra.foto», «finestra.apri», «script.lancia»
  dati: Record<string, unknown>
}
export const NOME_COMANDO = /^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$/
export const VISTE = ['com-è', 'fronte', 'retro', 'lato', 'lato-destro', 'tre-quarti', 'alto'] as const

export const cartelle = (ctx: Contesto) => {
  const base = join(ctx.dati, 'porta')
  return { entrata: join(base, 'entrata'), uscita: join(base, 'uscita'), fatti: join(base, 'fatti') }
}
export function preparaPorta (ctx: Contesto) { for (const c of Object.values(cartelle(ctx))) mkdirSync(c, { recursive: true }) }

/** I comandi in attesa, in ordine di nome (Claude li numera: 001-…, 002-…). */
export function inAttesa (ctx: Contesto): string[] {
  const { entrata } = cartelle(ctx)
  if (!existsSync(entrata)) return []
  return readdirSync(entrata).filter((f) => f.endsWith('.json') && NOME_COMANDO.test(f.slice(0, -5))).sort().map((f) => f.slice(0, -5))
}

/** Legge e controlla un comando. Un file rotto non ferma la porta: diventa un esito con l'errore. */
export function leggiComando (ctx: Contesto, nome: string): Comando {
  if (!NOME_COMANDO.test(nome)) throw new ErroreComune(`Nome di comando non valido: ${nome}`, 'BS-0013')
  let x: unknown
  try { x = JSON.parse(readFileSync(join(cartelle(ctx).entrata, `${nome}.json`), 'utf8').replace(/^\uFEFF/, '')) } catch (e) { throw new ErroreComune(`Il comando ${nome} non si legge: ${(e as Error).message}`, 'BS-0013') }
  if (!x || typeof x !== 'object' || Array.isArray(x)) throw new ErroreComune(`Il comando ${nome} non è un oggetto`, 'BS-0013')
  const o = x as Record<string, unknown>
  if (typeof o.comando !== 'string' || !/^[a-z]+\.[A-Za-z]+$/.test(o.comando)) throw new ErroreComune(`Il comando ${nome} non dice quale comando («comando»)`, 'BS-0013')
  const dati = o.dati == null ? {} : o.dati
  if (typeof dati !== 'object' || Array.isArray(dati)) throw new ErroreComune(`I dati del comando ${nome} non sono un oggetto`, 'BS-0013')
  return { nome, comando: o.comando, dati: dati as Record<string, unknown> }
}

/** Scrive l'esito e sposta il comando fra i fatti. */
export function chiudi (ctx: Contesto, nome: string, esito: { ok: true; valore: unknown } | { ok: false; errore: string; codice?: string }, extra: Record<string, unknown> = {}) {
  const c = cartelle(ctx), quando = ora(ctx)
  scriviJson(join(c.uscita, `${nome}.esito.json`), { ...esito, ...extra, quando })
  const da = join(c.entrata, `${nome}.json`)
  if (existsSync(da)) { mkdirSync(c.fatti, { recursive: true }); renameSync(da, join(c.fatti, `${nome}.json`)) }
  registra(ctx, 'porta.comando', { nome, ok: esito.ok, ...(esito.ok ? {} : { codice: esito.codice }) })
}
export const filePng = (ctx: Contesto, nome: string) => join(cartelle(ctx).uscita, `${nome}.png`)
