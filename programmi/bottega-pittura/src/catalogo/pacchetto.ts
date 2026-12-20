// IL PACCHETTO DI STILE (specifiche/001-catalogo.md): si controlla TUTTO prima che entri in bottega. Uno stile senza
// la decisione di Nico non entra; un file elencato che manca o sta fuori dalla cartella ferma tutto.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { isAbsolute, join, normalize, sep } from 'node:path'
import type { Blocco, Stile, Valori } from '../forme/stile.ts'
import { jsonStabile, sha256 } from './base.ts'
import { ErroreBottega, leggiJson } from './errori.ts'

export const CODICE_STILE = /^STL-\d{4}$/
const CODICE_VOCE = /^[a-z][a-z0-9_]*$/
export const BASE = 'Valori di base', SPENTO = 'Spento'

const no = (m: string): never => { throw new ErroreBottega(m, 'BP-0002') }
const testo = (x: unknown, cosa: string, max = 300): string => (typeof x === 'string' && x.trim() && x.length <= max ? x : no(`${cosa}: manca o non è un testo`))
const num = (x: unknown, cosa: string): number => (typeof x === 'number' && Number.isFinite(x) ? x : no(`${cosa}: non è un numero`))
const obj = (x: unknown, cosa: string): Record<string, unknown> => (x && typeof x === 'object' && !Array.isArray(x) ? x as Record<string, unknown> : no(`${cosa}: non è un oggetto`))

/** Un percorso del pacchetto: relativo, dentro la cartella, esistente. */
function fileDentro (cartella: string, rel: unknown, cosa: string): string {
  const r = testo(rel, cosa)
  const n = normalize(r)
  if (isAbsolute(r) || n.startsWith('..') || /^[a-z]+:/i.test(r)) throw new ErroreBottega(`${cosa}: «${r}» sta fuori dalla cartella del pacchetto`, 'BP-0004')
  if (!existsSync(join(cartella, n)) || statSync(join(cartella, n)).isDirectory()) throw new ErroreBottega(`${cosa}: «${r}» non c'è`, 'BP-0004')
  return n.split(sep).join('/')
}

function blocchi (x: unknown): Blocco[] {
  if (!Array.isArray(x) || !x.length) no('Lo stile non ha blocchi di impostazioni')
  const visti = new Set<string>()
  return (x as unknown[]).map((b, i) => {
    const o = obj(b, `blocco ${i + 1}`), codice = testo(o.codice, `blocco ${i + 1}: codice`)
    if (!CODICE_VOCE.test(codice) || visti.has(codice)) no(`blocco «${codice}»: codice non valido o ripetuto`)
    visti.add(codice)
    if (!Array.isArray(o.voci) || !o.voci.length) no(`blocco «${codice}»: nessuna voce`)
    const vv = new Set<string>()
    const voci = (o.voci as unknown[]).map((v, j) => {
      const p = obj(v, `${codice}, voce ${j + 1}`), c = testo(p.codice, `${codice}, voce ${j + 1}: codice`)
      if (!CODICE_VOCE.test(c) || vv.has(c)) no(`voce «${codice}.${c}»: codice non valido o ripetuto`)
      vv.add(c)
      const voce = { codice: c, nome: testo(p.nome, `voce ${c}: nome`), base: num(p.base, `${c}.base`), min: num(p.min, `${c}.min`), max: num(p.max, `${c}.max`), passo: num(p.passo, `${c}.passo`), ...(p.spento === undefined ? {} : { spento: num(p.spento, `${c}.spento`) }) }
      if (!(voce.min <= voce.base && voce.base <= voce.max) || voce.passo <= 0) no(`voce «${codice}.${c}»: limiti o passo incoerenti`)
      if (voce.spento !== undefined && (voce.spento < voce.min || voce.spento > voce.max)) no(`voce «${codice}.${c}»: «spento» fuori dai limiti`)
      return voce
    })
    return { codice, nome: testo(o.nome, `blocco ${codice}: nome`), voci }
  })
}

/** Controlla i valori di un profilo contro i blocchi: blocchi e voci noti, valori nei limiti. */
export function controllaValori (bb: Blocco[], v: unknown, cosa: string): Valori {
  const o = obj(v, cosa), fuori: Valori = {}
  for (const [b, vs] of Object.entries(o)) {
    const blocco = bb.find((x) => x.codice === b)
    if (!blocco) throw new ErroreBottega(`${cosa}: blocco «${b}» sconosciuto`, 'BP-0009')
    fuori[b] = {}
    for (const [c, val] of Object.entries(obj(vs, `${cosa}.${b}`))) {
      const voce = blocco.voci.find((x) => x.codice === c)
      if (!voce) throw new ErroreBottega(`${cosa}: voce «${b}.${c}» sconosciuta`, 'BP-0009')
      if (typeof val !== 'number' || !Number.isFinite(val) || val < voce.min || val > voce.max) throw new ErroreBottega(`${cosa}: «${b}.${c}» = ${String(val)} fuori da ${voce.min}…${voce.max}`, 'BP-0009')
      fuori[b][c] = val
    }
  }
  return fuori
}

/** Legge e controlla stile.json di una cartella. Non tocca nulla. */
export function leggiPacchetto (cartella: string): Stile {
  const f = join(cartella, 'stile.json')
  if (!existsSync(f)) throw new ErroreBottega('Nella cartella non c\'è stile.json', 'BP-0002')
  const o = obj(leggiJson<unknown>(() => readFileSync(f, 'utf8'), 'BP-0002', 'stile.json'), 'stile.json')
  if (o.formato !== 'bottega-stile/1') no(`Formato sconosciuto: ${String(o.formato)}`)
  const codice = testo(o.codice, 'codice')
  if (!CODICE_STILE.test(codice)) no(`Codice non valido: ${codice} (serve STL-nnnn)`)
  const versione = num(o.versione, 'versione')
  if (!Number.isInteger(versione) || versione < 1) no('La versione deve essere un intero da 1 in su')
  if (!o.decisione || typeof o.decisione !== 'object') throw new ErroreBottega(`${codice}: manca la decisione di Nico`, 'BP-0003')
  const d = o.decisione as Record<string, unknown>
  if (typeof d.chi !== 'string' || typeof d.quando !== 'string' || typeof d.frase !== 'string' || !d.chi.trim() || !d.quando.trim() || !d.frase.trim()) throw new ErroreBottega(`${codice}: la decisione deve dire chi, quando e con che frase`, 'BP-0003')
  if (o.produce !== 'disegno' && o.produce !== 'texture') no('«produce» deve essere disegno o texture')
  const r = obj(o.ricetta, 'ricetta')
  if (!Array.isArray(r.comando) || !r.comando.length || !r.comando.every((x) => typeof x === 'string')) no('ricetta.comando: serve un elenco di parole')
  if (!Array.isArray(r.file) || !r.file.length) no('ricetta.file: serve almeno uno script congelato')
  if (!Array.isArray(o.esempi) || !o.esempi.length) no('Servono gli esempi su cui Nico ha deciso')
  const bb = blocchi(o.blocchi)
  const profili: Record<string, Valori> = {}
  for (const [n, v] of Object.entries(o.profili === undefined ? {} : obj(o.profili, 'profili'))) {
    if (n === BASE || n === SPENTO || !n.trim() || n.length > 60) no(`Profilo «${n}»: nome riservato o non valido`)
    profili[n] = controllaValori(bb, v, `profilo «${n}»`)
  }
  const iniziale = o.profilo_iniziale === undefined ? undefined : testo(o.profilo_iniziale, 'profilo_iniziale')
  if (iniziale && iniziale !== BASE && iniziale !== SPENTO && !profili[iniziale]) no(`profilo_iniziale «${iniziale}» non esiste`)
  const req = obj(o.requisiti, 'requisiti')
  return {
    formato: 'bottega-stile/1', codice, nome: testo(o.nome, 'nome'), versione,
    decisione: { chi: d.chi, quando: d.quando, frase: d.frase, ...(typeof d.dove === 'string' ? { dove: d.dove } : {}) },
    produce: o.produce as Stile['produce'], ricetta: { comando: r.comando as string[], file: (r.file as unknown[]).map((x, i) => fileDentro(cartella, x, `ricetta.file ${i + 1}`)) },
    blocchi: bb, profili, ...(iniziale ? { profilo_iniziale: iniziale } : {}),
    esempi: (o.esempi as unknown[]).map((x, i) => fileDentro(cartella, x, `esempio ${i + 1}`)),
    requisiti: { testo: testo(req.testo, 'requisiti.testo', 600), ...(req.minuti === undefined ? {} : { minuti: num(req.minuti, 'requisiti.minuti') }) },
  }
}

/** Tutti i file di una cartella, relativi e in ordine. */
export function fileDi (cartella: string, sotto = ''): string[] {
  return readdirSync(join(cartella, sotto)).sort().flatMap((n) => {
    const rel = sotto ? `${sotto}/${n}` : n
    return statSync(join(cartella, rel)).isDirectory() ? fileDi(cartella, rel) : [rel]
  })
}

/** L'impronta del pacchetto: dipende dal contenuto di ogni file, non dai nomi delle cartelle sopra. */
export const improntaPacchetto = (cartella: string) =>
  sha256(jsonStabile(Object.fromEntries(fileDi(cartella).map((f) => [f, sha256(readFileSync(join(cartella, f)))])))).slice(0, 16)
