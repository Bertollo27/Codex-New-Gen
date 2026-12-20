// IL FASCICOLO DEL MODELLO (specifiche/001-fascicolo.md): una cartella per modello, codice fisso dall'impronta
// del contenuto, analisi firmate, approvazioni, registro. Qui c'è solo il disco; lo stato della catena è in catena.ts.
import { readdirSync } from 'node:fs'
import { join } from 'node:path'
import type { Analisi, Fascicolo, RigaElenco, StatoCatena, VoceSalvata } from '../forme/fascicolo.ts'
import { CATENA, statoCatena, type DefCatena } from './catena.ts'
import { aggiungiRiga, esiste, leggiJson, scriviJson } from './disco.ts'
import { ErroreBanco } from './errori.ts'
import { codiceDaImpronta, firmaVoce, improntaDati } from './firme.ts'

export interface Contesto { dati: string; catena?: DefCatena; adesso?: () => string }

export const ora = (ctx: Contesto) => (ctx.adesso ?? (() => new Date().toISOString().slice(0, 19)))()
const cat = (ctx: Contesto) => ctx.catena ?? CATENA
export const cartella = (ctx: Contesto, codice: string) => join(ctx.dati, 'fascicoli', codice)
export const fileFascicolo = (ctx: Contesto, codice: string) => join(cartella(ctx, codice), 'fascicolo.json')
const fileVoce = (ctx: Contesto, codice: string, voce: string) => join(cartella(ctx, codice), 'analisi', `${voce}.json`)
export const registra = (ctx: Contesto, codice: string, azione: string, dati: Record<string, unknown>) =>
  aggiungiRiga(join(cartella(ctx, codice), 'registro.jsonl'), { quando: ora(ctx), azione, ...dati })

export function leggi (ctx: Contesto, codice: string): Fascicolo {
  if (!/^bd-[0-9a-f]{12}$/.test(codice)) throw new ErroreBanco(`Codice di fascicolo non valido: ${codice}`, 'BD-0001')
  const f = fileFascicolo(ctx, codice)
  if (!esiste(f)) throw new ErroreBanco(`Nessun fascicolo ${codice}`, 'BD-0002')
  const x = leggiJson<Fascicolo>(f, 'BD-0003', `Fascicolo ${codice}`)
  if (x?.formato !== 'banco-fascicolo/1' || x.codice !== codice) throw new ErroreBanco(`Fascicolo ${codice}: formato sconosciuto`, 'BD-0003')
  return x
}

/** Apre il modello: lo ritrova dall'impronta anche se il nome è cambiato, o gli apre un fascicolo nuovo. */
export function apri (ctx: Contesto, d: { nome: string; impronta: string; byte: number }): { fascicolo: Fascicolo; catena: StatoCatena[]; nuovo: boolean } {
  const codice = codiceDaImpronta(d.impronta), f = fileFascicolo(ctx, codice), quando = ora(ctx)
  let x: Fascicolo, nuovo = false
  if (esiste(f)) {
    x = leggi(ctx, codice)
    if (x.impronta !== d.impronta) throw new ErroreBanco(`Il codice ${codice} è già di un altro modello`, 'BD-0004')
    if (!x.nomi.includes(d.nome)) x.nomi.push(d.nome)
    x.aperto = quando
  } else {
    nuovo = true
    x = { formato: 'banco-fascicolo/1', codice, impronta: d.impronta, byte: d.byte, nomi: [d.nome], creato: quando, aperto: quando, voci: {}, approvazioni: {} }
  }
  scriviJson(f, x); registra(ctx, codice, nuovo ? 'fascicolo.nuovo' : 'fascicolo.apri', { nome: d.nome })
  return { fascicolo: x, catena: statoCatena(x, cat(ctx)), nuovo }
}

export function elenco (ctx: Contesto): RigaElenco[] {
  const radice = join(ctx.dati, 'fascicoli')
  if (!esiste(radice)) return []
  return readdirSync(radice).filter((c) => /^bd-[0-9a-f]{12}$/.test(c)).map((c) => {
    const x = leggi(ctx, c)
    return { codice: c, nome: x.nomi[x.nomi.length - 1], aperto: x.aperto, fatte: statoCatena(x, cat(ctx)).filter((s) => s.stato === 'fatto').length }
  }).sort((a, b) => b.aperto.localeCompare(a.aperto))
}

const defVoce = (ctx: Contesto, voce: string) => {
  const d = cat(ctx).voci[voce]
  if (!d) throw new ErroreBanco(`Voce sconosciuta: ${voce}`, 'BD-0005')
  return d
}

/** Salva una voce. La firma la calcola il programma: dagli ingressi come sono adesso nel fascicolo. */
export function salva (ctx: Contesto, d: { codice: string; voce: string; versione: string; parametri: Record<string, unknown>; dati: unknown; ingressi?: Record<string, string> }): VoceSalvata {
  const x = leggi(ctx, d.codice), def = defVoce(ctx, d.voce)
  const stati = new Map(statoCatena(x, cat(ctx)).map((s) => [s.voce, s]))
  if (stati.get(d.voce)?.stato === 'cancello') throw new ErroreBanco(`${def.nome}: ${stati.get(d.voce)!.nota}`, 'BD-0007')
  const ingressi: Record<string, string> = {}
  for (const p of def.dopo) {
    const s = x.voci[p]
    if (!s || stati.get(p)?.stato !== 'fatto') throw new ErroreBanco(`${def.nome}: manca prima «${cat(ctx).voci[p].nome}»`, 'BD-0006')
    ingressi[p] = s.firma
  }
  // ingressi dati da fuori (import dal cantiere): valgono solo se sono quelli veri del fascicolo
  if (d.ingressi) for (const [p, f] of Object.entries(d.ingressi)) if (ingressi[p] !== f) throw new ErroreBanco(`${def.nome}: l'ingresso ${p} non è quello del fascicolo`, 'BD-0006')
  const contenuto = improntaDati(d.dati)
  const meta: VoceSalvata = { versione: d.versione, parametri: d.parametri, ingressi, contenuto, firma: firmaVoce({ voce: d.voce, versione: d.versione, parametri: d.parametri, ingressi, contenuto }), quando: ora(ctx) }
  const analisi: Analisi = { voce: d.voce, ...meta, dati: d.dati }
  scriviJson(fileVoce(ctx, d.codice, d.voce), analisi)
  x.voci[d.voce] = meta; scriviJson(fileFascicolo(ctx, d.codice), x)
  registra(ctx, d.codice, 'voce.salva', { voce: d.voce, versione: d.versione, firma: meta.firma })
  return meta
}

export function leggiVoce (ctx: Contesto, d: { codice: string; voce: string }): Analisi & { stato: StatoCatena } {
  const x = leggi(ctx, d.codice); defVoce(ctx, d.voce)
  const stato = statoCatena(x, cat(ctx)).find((s) => s.voce === d.voce)!
  if (!x.voci[d.voce]) throw new ErroreBanco(`${stato.nome}: non ancora calcolata`, 'BD-0006')
  const a = leggiJson<Analisi>(fileVoce(ctx, d.codice, d.voce), 'BD-0008', `Analisi ${d.voce} di ${d.codice}`)
  if (a.voce !== d.voce || a.firma !== x.voci[d.voce].firma || improntaDati(a.dati) !== a.contenuto) throw new ErroreBanco(`Analisi ${d.voce} di ${d.codice}: non è quella del fascicolo`, 'BD-0008')
  return { ...a, stato }
}

export function catena (ctx: Contesto, codice: string): StatoCatena[] { return statoCatena(leggi(ctx, codice), cat(ctx)) }

/** Apre un cancello sulla firma attuale della voce che approva: se quella cambia, l'approvazione decade da sola. */
export function approva (ctx: Contesto, d: { codice: string; approvazione: string }): StatoCatena[] {
  const x = leggi(ctx, d.codice), def = cat(ctx).approvazioni[d.approvazione]
  if (!def) throw new ErroreBanco(`Approvazione sconosciuta: ${d.approvazione}`, 'BD-0005')
  const s = statoCatena(x, cat(ctx)).find((v) => v.voce === def.approva)!
  if (s.stato !== 'fatto') throw new ErroreBanco(`${def.nome}: prima serve «${s.nome}» fatta (ora: ${s.stato})`, 'BD-0006')
  x.approvazioni[d.approvazione] = { firma: x.voci[def.approva].firma, quando: ora(ctx) }
  scriviJson(fileFascicolo(ctx, d.codice), x)
  registra(ctx, d.codice, 'approva', { approvazione: d.approvazione, firma: x.voci[def.approva].firma })
  return statoCatena(x, cat(ctx))
}
