// LA LIBRERIA: un file aperto nel programma viene INCAMERATO, cioè spostato dalla cartella d'origine dentro il suo
// fascicolo (<dati>/fascicoli/<codice>/modello/), insieme ai file che gli servono. Lo spostamento è sicuro: prima copia,
// poi controlla l'impronta della copia, solo allora toglie l'originale. «Restituisci» lo rimette dov'era (le analisi
// restano nel fascicolo). Cosa va col file (compagni, file accanto) lo dice il programma.
import { existsSync, readFileSync, rmSync, statSync } from 'node:fs'
import { basename, dirname, join, normalize, relative } from 'node:path'
import type { Fascicolo } from './forme.ts'
import { copiaControllata, scriviJson } from './disco.ts'
import { ErroreComune } from './errori.ts'
import { apri, cartella, fileFascicolo, leggi, ora, registra, type Contesto } from './fascicolo.ts'
import { sha256 } from './firme.ts'

export interface OpzioniLibreria {
  /** estensioni accettate, minuscole e senza punto */
  formati: string[]
  maxByte: number
  /** i file che vanno col file principale, relativi alla sua cartella (solo quelli che esistono e stanno sotto di lei) */
  compagni?: (percorso: string) => string[]
  /** altri file accanto da portare nel fascicolo, in una sua sottocartella (es. il .banco.json del cantiere in cantiere/) */
  accanto?: (percorso: string) => { file: string; sotto: string }[]
}

export interface Incamerato { fascicolo: Fascicolo; nuovo: boolean; giaDentro: boolean; accanto: string[] }

/** Porta il file nella libreria. Se c'era già (stesso contenuto), l'originale resta dov'è e lo si dice. */
export function incamera (ctx: Contesto, percorso: string, o: OpzioniLibreria): Incamerato {
  const est = percorso.toLowerCase().split('.').pop() ?? ''
  if (!o.formati.includes(est)) throw new ErroreComune(`Formato non letto: .${est}`, 'BC-0001')
  if (!existsSync(percorso)) throw new ErroreComune('Il file non esiste', 'BC-0010')
  const byte = statSync(percorso).size
  if (byte > o.maxByte) throw new ErroreComune(`Il file supera ${Math.round(o.maxByte / 1048576)} MB`, 'BC-0001')
  const compagni = o.compagni?.(percorso) ?? []
  const nome = basename(percorso), { fascicolo, nuovo } = apri(ctx, { nome, impronta: sha256(readFileSync(percorso)), byte })
  const codice = fascicolo.codice, dentro = join(cartella(ctx, codice), 'modello')
  if (fascicolo.modello && existsSync(join(dentro, fascicolo.modello.file))) {
    if (normalize(percorso) !== normalize(join(dentro, fascicolo.modello.file))) registra(ctx, codice, 'libreria.doppione', { percorso })
    return { fascicolo, nuovo, giaDentro: true, accanto: [] }
  }
  const dir = dirname(percorso)
  const extra = (o.accanto?.(percorso) ?? []).filter((x) => existsSync(x.file))
  // 1. copia tutto e controlla; 2. solo se tutto è andato, toglie gli originali
  const coppie: [string, string][] = [[percorso, join(dentro, nome)], ...compagni.map((c): [string, string] => [join(dir, c), join(dentro, c)])]
  const portati = extra.map((x) => join(cartella(ctx, codice), x.sotto, basename(x.file)))
  extra.forEach((x, i) => coppie.push([x.file, portati[i]]))
  try { for (const [da, a] of coppie) copiaControllata(da, a) } catch (e) { rmSync(dentro, { recursive: true, force: true }); for (const p of portati) rmSync(p, { force: true }); throw e }
  const x = leggi(ctx, codice)
  x.modello = { file: nome, compagni, origine: percorso, quando: ora(ctx) }
  scriviJson(fileFascicolo(ctx, codice), x)
  for (const [da] of coppie) rmSync(da)
  registra(ctx, codice, 'libreria.incamera', { origine: percorso, compagni, accanto: extra.map((e) => basename(e.file)) })
  return { fascicolo: x, nuovo, giaDentro: false, accanto: portati }
}

/** Il percorso del file dentro la libreria. */
export function fileModello (ctx: Contesto, codice: string): string {
  const x = leggi(ctx, codice)
  if (!x.modello) throw new ErroreComune('Questo file non è nella libreria: aprilo di nuovo dal suo posto', 'BC-0010')
  const f = join(cartella(ctx, codice), 'modello', x.modello.file)
  if (!existsSync(f)) throw new ErroreComune('Il file manca dalla libreria', 'BC-0010')
  return f
}

/** Rimette il file (e i compagni) dov'era. Le analisi restano: riaprendolo, il programma le ritrova dall'impronta. */
export function restituisci (ctx: Contesto, codice: string): { percorso: string } {
  const x = leggi(ctx, codice), m = x.modello
  if (!m) throw new ErroreComune('Questo file non è nella libreria', 'BC-0010')
  const dentro = join(cartella(ctx, codice), 'modello'), dir = dirname(m.origine)
  const coppie: [string, string][] = [[join(dentro, m.file), m.origine], ...m.compagni.map((c): [string, string] => [join(dentro, c), join(dir, c)])]
  for (const [, a] of coppie) if (existsSync(a)) throw new ErroreComune(`Al posto d'origine c'è già un file: ${relative(dir, a) || basename(a)}`, 'BC-0012')
  for (const [da, a] of coppie) copiaControllata(da, a)
  rmSync(dentro, { recursive: true, force: true })
  delete x.modello; scriviJson(fileFascicolo(ctx, codice), x)
  registra(ctx, codice, 'libreria.restituisci', { percorso: m.origine })
  return { percorso: m.origine }
}
