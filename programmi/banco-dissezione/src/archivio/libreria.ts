// LA LIBRERIA DEI MODELLI (Nico 20/12/2026 21:24): un modello aperto nel Banco viene INCAMERATO, cioè spostato dalla
// cartella d'origine dentro il suo fascicolo (<dati>/fascicoli/bd-…/modello/), insieme ai file che gli servono e al
// suo .banco.json del cantiere. Lo spostamento è sicuro: prima copia, poi controlla l'impronta della copia, solo
// allora toglie l'originale. «Restituisci» lo rimette dov'era (le analisi restano nel fascicolo).
import { copyFileSync, existsSync, mkdirSync, readFileSync, rmSync, statSync } from 'node:fs'
import { basename, dirname, isAbsolute, join, normalize, relative, sep } from 'node:path'
import type { Fascicolo } from '../forme/fascicolo.ts'
import { scriviJson } from './disco.ts'
import { ErroreBanco } from './errori.ts'
import { apri, cartella, fileFascicolo, leggi, ora, registra, type Contesto } from './fascicolo.ts'
import { sha256 } from './firme.ts'
import { chiaveDi, importa } from './ponte.ts'

export const FORMATI = ['glb', 'gltf', 'fbx', 'obj', 'stl']
const MAX_BYTE = 1024 * 1024 * 1024

/** I file che vanno col modello, relativi alla sua cartella: solo quelli che esistono e stanno sotto di lei. */
export function compagniDi (percorso: string): string[] {
  const dir = dirname(percorso), est = percorso.toLowerCase().split('.').pop(), trovati = new Set<string>()
  const metti = (rel: string) => {
    if (!rel || /^[a-z]+:/i.test(rel) || isAbsolute(rel)) return   // data:, http:, percorsi assoluti: non sono file accanto
    const r = normalize(decodeURIComponent(rel))
    if (r.startsWith('..') || !existsSync(join(dir, r)) || statSync(join(dir, r)).isDirectory()) return
    trovati.add(r.split(sep).join('/'))
  }
  if (est === 'gltf') {
    let j: { buffers?: { uri?: string }[]; images?: { uri?: string }[] }
    try { j = JSON.parse(readFileSync(percorso, 'utf8')) } catch { throw new ErroreBanco('Il .gltf non è un JSON leggibile', 'BD-0013') }
    for (const x of [...(j.buffers ?? []), ...(j.images ?? [])]) if (x.uri) metti(x.uri)
  } else if (est === 'obj') {
    const mtl = [...readFileSync(percorso, 'utf8').matchAll(/^mtllib\s+(.+)$/gm)].map((m) => m[1].trim())
    for (const m of mtl) {
      metti(m)
      if (!existsSync(join(dir, m))) continue
      // la trama è l'ultima parola della riga (prima ci sono le opzioni come -s 1 1 1)
      for (const t of readFileSync(join(dir, m), 'utf8').matchAll(/^\s*(?:map_\w+|bump|disp|norm)\s+(.+)$/gm)) metti(t[1].trim().split(/\s+/).pop() ?? '')
    }
  }
  return [...trovati]
}

/** Copia un file e controlla che la copia sia identica. */
function copiaControllata (da: string, a: string) {
  mkdirSync(dirname(a), { recursive: true })
  copyFileSync(da, a)
  if (sha256(readFileSync(a)) !== sha256(readFileSync(da))) { rmSync(a, { force: true }); throw new ErroreBanco(`La copia di ${basename(da)} non è uguale all'originale: non sposto nulla`, 'BD-0014') }
}

export interface Incamerato { fascicolo: Fascicolo; nuovo: boolean; giaDentro: boolean; importate: string[] }

/** Porta il modello nella libreria. Se c'era già (stesso contenuto), l'originale resta dov'è e lo si dice. */
export function incamera (ctx: Contesto, percorso: string): Incamerato {
  const est = percorso.toLowerCase().split('.').pop() ?? ''
  if (!FORMATI.includes(est)) throw new ErroreBanco(`Formato non letto: .${est}`, 'BD-0001')
  if (!existsSync(percorso)) throw new ErroreBanco('Il file non esiste', 'BD-0012')
  const byte = statSync(percorso).size
  if (byte > MAX_BYTE) throw new ErroreBanco('Il modello supera 1 GB', 'BD-0001')
  const nome = basename(percorso), { fascicolo, nuovo } = apri(ctx, { nome, impronta: sha256(readFileSync(percorso)), byte })
  const codice = fascicolo.codice, dentro = join(cartella(ctx, codice), 'modello')
  if (fascicolo.modello && existsSync(join(dentro, fascicolo.modello.file))) {
    if (normalize(percorso) === normalize(join(dentro, fascicolo.modello.file))) return { fascicolo, nuovo, giaDentro: true, importate: [] }
    registra(ctx, codice, 'libreria.doppione', { percorso })
    return { fascicolo, nuovo, giaDentro: true, importate: [] }
  }
  const dir = dirname(percorso), compagni = compagniDi(percorso)
  const analisi = join(dir, chiaveDi(nome) + '.banco.json')
  // 1. copia tutto e controlla; 2. solo se tutto è andato, toglie gli originali
  const coppie: [string, string][] = [[percorso, join(dentro, nome)], ...compagni.map((c): [string, string] => [join(dir, c), join(dentro, c)])]
  if (existsSync(analisi)) coppie.push([analisi, join(cartella(ctx, codice), 'cantiere', basename(analisi))])
  try { for (const [da, a] of coppie) copiaControllata(da, a) } catch (e) { rmSync(dentro, { recursive: true, force: true }); throw e }
  const x = leggi(ctx, codice)
  x.modello = { file: nome, compagni, origine: percorso, quando: ora(ctx) }
  scriviJson(fileFascicolo(ctx, codice), x)
  for (const [da] of coppie) rmSync(da)
  registra(ctx, codice, 'libreria.incamera', { origine: percorso, compagni, cantiere: existsSync(analisi) })
  let importate: string[] = []
  if (coppie.length && existsSync(join(cartella(ctx, codice), 'cantiere', basename(analisi)))) {
    let j: Record<string, unknown> | null = null
    try { j = JSON.parse(readFileSync(join(cartella(ctx, codice), 'cantiere', basename(analisi)), 'utf8')) } catch { registra(ctx, codice, 'libreria.cantiere_illeggibile', { file: basename(analisi) }) }
    if (j) importate = importa(ctx, { codice, json: j }).importate
  }
  return { fascicolo: leggi(ctx, codice), nuovo, giaDentro: false, importate }
}

/** Il percorso del file del modello dentro la libreria. */
export function fileModello (ctx: Contesto, codice: string): string {
  const x = leggi(ctx, codice)
  if (!x.modello) throw new ErroreBanco('Questo modello non è nella libreria: aprilo di nuovo dal suo file', 'BD-0012')
  const f = join(cartella(ctx, codice), 'modello', x.modello.file)
  if (!existsSync(f)) throw new ErroreBanco('Il file del modello manca dalla libreria', 'BD-0012')
  return f
}

/** Rimette il modello (e i compagni) dov'era. Le analisi restano: riaprendolo, il Banco le ritrova dall'impronta. */
export function restituisci (ctx: Contesto, codice: string): { percorso: string } {
  const x = leggi(ctx, codice), m = x.modello
  if (!m) throw new ErroreBanco('Questo modello non è nella libreria', 'BD-0012')
  const dentro = join(cartella(ctx, codice), 'modello'), dir = dirname(m.origine)
  const coppie: [string, string][] = [[join(dentro, m.file), m.origine], ...m.compagni.map((c): [string, string] => [join(dentro, c), join(dir, c)])]
  for (const [, a] of coppie) if (existsSync(a)) throw new ErroreBanco(`Al posto d'origine c'è già un file: ${relative(dir, a) || basename(a)}`, 'BD-0015')
  for (const [da, a] of coppie) copiaControllata(da, a)
  rmSync(dentro, { recursive: true, force: true })
  delete x.modello; scriviJson(fileFascicolo(ctx, codice), x)
  registra(ctx, codice, 'libreria.restituisci', { percorso: m.origine })
  return { percorso: m.origine }
}
