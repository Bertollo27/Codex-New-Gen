// IL FASCICOLO DI UN OGGETTO: una cartella per oggetto, codice fisso dall'impronta del contenuto, analisi firmate,
// approvazioni, registro. Ogni programma dice il suo prefisso, il formato del file e la sua catena (Archivio).
// Sul disco: <dati>/fascicoli/<codice>/{fascicolo.json, analisi/<voce>.json, storico/<voce>/<n>.json, registro.jsonl,
// modello/}. Ogni salvataggio tiene la versione di prima nello storico (le ultime STORICO): si può annullare.
import { readdirSync, rmSync } from 'node:fs'
import { join } from 'node:path'
import type { Analisi, Fascicolo, RigaElenco, StatoCatena, VoceSalvata } from './forme.ts'
import { statoCatena, type DefCatena } from './catena.ts'
import { aggiungiRiga, esiste, leggiJson, scriviJson } from './disco.ts'
import { ErroreComune } from './errori.ts'
import { cartellaRipeti, nelloStorico, quanteDaRipetere, quanteVersioni, STORICO, ultimaVersione } from './storico.ts'
import { codiceDaImpronta, firmaVoce, formaCodice, improntaDati } from './firme.ts'

/** Ciò che distingue l'archivio di un programma: prefisso dei codici, formato del file, catena delle voci. */
export interface Archivio { prefisso: string; formato: string; catena: DefCatena }
export interface Contesto { dati: string; archivio: Archivio; adesso?: () => string }

export const ora = (ctx: Contesto) => (ctx.adesso ?? (() => new Date().toISOString().slice(0, 19)))()
const cat = (ctx: Contesto) => ctx.archivio.catena
export const cartella = (ctx: Contesto, codice: string) => join(ctx.dati, 'fascicoli', codice)
export const fileFascicolo = (ctx: Contesto, codice: string) => join(cartella(ctx, codice), 'fascicolo.json')
const fileVoce = (ctx: Contesto, codice: string, voce: string) => join(cartella(ctx, codice), 'analisi', `${voce}.json`)
const cartellaStorico = (ctx: Contesto, codice: string, voce: string) => join(cartella(ctx, codice), 'storico', voce)
/** Quante versioni precedenti di ogni voce si tengono (Nico 21/12: «una copia a ogni modifica, e l'annulla»). */
export { STORICO }

/** La versione attuale della voce va nello storico (prima di essere sostituita); le più vecchie oltre STORICO si tolgono. */
const nelloStoricoVoce = (ctx: Contesto, codice: string, voce: string) => nelloStorico(fileVoce(ctx, codice, voce), cartellaStorico(ctx, codice, voce))

/** Quante versioni precedenti della voce si possono ancora riprendere. */
export function quanteNelloStorico (ctx: Contesto, d: { codice: string; voce: string }): number { leggi(ctx, d.codice); defVoce(ctx, d.voce); return quanteVersioni(cartellaStorico(ctx, d.codice, d.voce)) }

/**
 * ↶ ANNULLA: la voce torna alla versione salvata prima dell'ultima (dallo storico, che si accorcia di una). Vale anche dopo
 * una chiusura improvvisa, perché lo storico è sul disco. BC-0013 se non c'è niente da riprendere.
 */
export function ripristina (ctx: Contesto, d: { codice: string; voce: string }): VoceSalvata {
  return riprendi(ctx, d, false)
}

/** ↷ RIPETI: la voce torna alla versione che l'ultimo «Annulla» aveva tolto (Nico 21/12: «oltre all'undo il redo»). */
export function ripeti (ctx: Contesto, d: { codice: string; voce: string }): VoceSalvata {
  return riprendi(ctx, d, true)
}

/** Quante versioni annullate della voce si possono ripetere. */
export function quanteDaRipetereVoce (ctx: Contesto, d: { codice: string; voce: string }): number { leggi(ctx, d.codice); defVoce(ctx, d.voce); return quanteDaRipetere(cartellaStorico(ctx, d.codice, d.voce)) }

function riprendi (ctx: Contesto, d: { codice: string; voce: string }, avanti: boolean): VoceSalvata {
  const x = leggi(ctx, d.codice), def = defVoce(ctx, d.voce), dir = cartellaStorico(ctx, d.codice, d.voce)
  const f = ultimaVersione(avanti ? cartellaRipeti(dir) : dir)
  if (!f) throw new ErroreComune(`${def.nome}: niente da ${avanti ? 'ripetere' : 'annullare'}`, 'BC-0013')
  const a = leggiJson<Analisi>(f, 'BC-0008', `Storico ${d.voce} di ${d.codice}`)
  if (a.voce !== d.voce || improntaDati(a.dati) !== a.contenuto) throw new ErroreComune(`Storico ${d.voce} di ${d.codice}: la copia è rotta`, 'BC-0008')
  // la versione di adesso va dall'altra parte: annullando si potrà ripetere, ripetendo si potrà di nuovo annullare
  nelloStorico(fileVoce(ctx, d.codice, d.voce), avanti ? dir : cartellaRipeti(dir), STORICO, true)
  scriviJson(fileVoce(ctx, d.codice, d.voce), a)
  const meta: VoceSalvata = { versione: a.versione, parametri: a.parametri, ingressi: a.ingressi, contenuto: a.contenuto, firma: a.firma, quando: a.quando }
  x.voci[d.voce] = meta; scriviJson(fileFascicolo(ctx, d.codice), x)
  rmSync(f, { force: true })
  registra(ctx, d.codice, avanti ? 'voce.ripeti' : 'voce.ripristina', { voce: d.voce, firma: meta.firma })
  return meta
}

export const registra = (ctx: Contesto, codice: string, azione: string, dati: Record<string, unknown>) =>
  aggiungiRiga(join(cartella(ctx, codice), 'registro.jsonl'), { quando: ora(ctx), azione, ...dati })

export function leggi (ctx: Contesto, codice: string): Fascicolo {
  if (!formaCodice(ctx.archivio.prefisso).test(codice)) throw new ErroreComune(`Codice di fascicolo non valido: ${codice}`, 'BC-0001')
  const f = fileFascicolo(ctx, codice)
  if (!esiste(f)) throw new ErroreComune(`Nessun fascicolo ${codice}`, 'BC-0002')
  const x = leggiJson<Fascicolo>(f, 'BC-0003', `Fascicolo ${codice}`)
  if (x?.formato !== ctx.archivio.formato || x.codice !== codice) throw new ErroreComune(`Fascicolo ${codice}: formato sconosciuto`, 'BC-0003')
  return x
}

/** Apre l'oggetto: lo ritrova dall'impronta anche se il nome è cambiato, o gli apre un fascicolo nuovo. */
export function apri (ctx: Contesto, d: { nome: string; impronta: string; byte: number }): { fascicolo: Fascicolo; catena: StatoCatena[]; nuovo: boolean } {
  const codice = codiceDaImpronta(d.impronta, ctx.archivio.prefisso), f = fileFascicolo(ctx, codice), quando = ora(ctx)
  let x: Fascicolo, nuovo = false
  if (esiste(f)) {
    x = leggi(ctx, codice)
    if (x.impronta !== d.impronta) throw new ErroreComune(`Il codice ${codice} è già di un altro file`, 'BC-0004')
    if (!x.nomi.includes(d.nome)) x.nomi.push(d.nome)
    x.aperto = quando
  } else {
    nuovo = true
    x = { formato: ctx.archivio.formato, codice, impronta: d.impronta, byte: d.byte, nomi: [d.nome], creato: quando, aperto: quando, voci: {}, approvazioni: {} }
  }
  scriviJson(f, x); registra(ctx, codice, nuovo ? 'fascicolo.nuovo' : 'fascicolo.apri', { nome: d.nome })
  return { fascicolo: x, catena: statoCatena(x, cat(ctx)), nuovo }
}

export function elenco (ctx: Contesto): RigaElenco[] {
  const radice = join(ctx.dati, 'fascicoli')
  if (!esiste(radice)) return []
  const forma = formaCodice(ctx.archivio.prefisso)
  return readdirSync(radice).filter((c) => forma.test(c)).map((c) => {
    const x = leggi(ctx, c)
    return { codice: c, nome: x.nomi[x.nomi.length - 1], aperto: x.aperto, fatte: statoCatena(x, cat(ctx)).filter((s) => s.stato === 'fatto').length }
  }).sort((a, b) => b.aperto.localeCompare(a.aperto))
}

const defVoce = (ctx: Contesto, voce: string) => {
  const d = cat(ctx).voci[voce]
  if (!d) throw new ErroreComune(`Voce sconosciuta: ${voce}`, 'BC-0005')
  return d
}

/** Salva una voce. La firma la calcola il programma: dagli ingressi come sono adesso nel fascicolo. */
export function salva (ctx: Contesto, d: { codice: string; voce: string; versione: string; parametri: Record<string, unknown>; dati: unknown; ingressi?: Record<string, string> }): VoceSalvata {
  const x = leggi(ctx, d.codice), def = defVoce(ctx, d.voce)
  const stati = new Map(statoCatena(x, cat(ctx)).map((s) => [s.voce, s]))
  if (stati.get(d.voce)?.stato === 'cancello') throw new ErroreComune(`${def.nome}: ${stati.get(d.voce)!.nota}`, 'BC-0007')
  const ingressi: Record<string, string> = {}
  for (const p of def.dopo) {
    const s = x.voci[p]
    // il lavoro a mano non si perde mai: una voce a monte «da rifare» non blocca il salvataggio (pc2 21/12: un'ora di
    // punti di Vulkaros rifiutata per lo scheletro dalle foto «da rifare»); la voce salvata resta «da rifare» anche lei
    if (!s || (stati.get(p)?.stato !== 'fatto' && stati.get(p)?.stato !== 'da rifare')) throw new ErroreComune(`${def.nome}: manca prima «${cat(ctx).voci[p].nome}»`, 'BC-0006')
    ingressi[p] = s.firma
  }
  // ingressi dati da fuori (import): valgono solo se sono quelli veri del fascicolo
  if (d.ingressi) for (const [p, f] of Object.entries(d.ingressi)) if (ingressi[p] !== f) throw new ErroreComune(`${def.nome}: l'ingresso ${p} non è quello del fascicolo`, 'BC-0006')
  const contenuto = improntaDati(d.dati)
  const meta: VoceSalvata = { versione: d.versione, parametri: d.parametri, ingressi, contenuto, firma: firmaVoce({ voce: d.voce, versione: d.versione, parametri: d.parametri, ingressi, contenuto }), quando: ora(ctx) }
  const analisi: Analisi = { voce: d.voce, ...meta, dati: d.dati }
  // nello storico solo se cambia qualcosa: un salvataggio identico non deve diventare un «annulla» che non fa niente
  if (x.voci[d.voce]?.firma !== meta.firma) nelloStoricoVoce(ctx, d.codice, d.voce)
  scriviJson(fileVoce(ctx, d.codice, d.voce), analisi)
  x.voci[d.voce] = meta; scriviJson(fileFascicolo(ctx, d.codice), x)
  registra(ctx, d.codice, 'voce.salva', { voce: d.voce, versione: d.versione, firma: meta.firma })
  return meta
}

export function leggiVoce (ctx: Contesto, d: { codice: string; voce: string }): Analisi & { stato: StatoCatena } {
  const x = leggi(ctx, d.codice); defVoce(ctx, d.voce)
  const stato = statoCatena(x, cat(ctx)).find((s) => s.voce === d.voce)!
  if (!x.voci[d.voce]) throw new ErroreComune(`${stato.nome}: non ancora calcolata`, 'BC-0006')
  const a = leggiJson<Analisi>(fileVoce(ctx, d.codice, d.voce), 'BC-0008', `Analisi ${d.voce} di ${d.codice}`)
  if (a.voce !== d.voce || a.firma !== x.voci[d.voce].firma || improntaDati(a.dati) !== a.contenuto) throw new ErroreComune(`Analisi ${d.voce} di ${d.codice}: non è quella del fascicolo`, 'BC-0008')
  return { ...a, stato }
}

export function catena (ctx: Contesto, codice: string): StatoCatena[] { return statoCatena(leggi(ctx, codice), cat(ctx)) }

/** Apre un cancello sulla firma attuale della voce che approva: se quella cambia, l'approvazione decade da sola. */
export function approva (ctx: Contesto, d: { codice: string; approvazione: string }): StatoCatena[] {
  const x = leggi(ctx, d.codice), def = cat(ctx).approvazioni[d.approvazione]
  if (!def) throw new ErroreComune(`Approvazione sconosciuta: ${d.approvazione}`, 'BC-0005')
  const s = statoCatena(x, cat(ctx)).find((v) => v.voce === def.approva)!
  if (s.stato !== 'fatto') throw new ErroreComune(`${def.nome}: prima serve «${s.nome}» fatta (ora: ${s.stato})`, 'BC-0006')
  x.approvazioni[d.approvazione] = { firma: x.voci[def.approva].firma, quando: ora(ctx) }
  scriviJson(fileFascicolo(ctx, d.codice), x)
  registra(ctx, d.codice, 'approva', { approvazione: d.approvazione, firma: x.voci[def.approva].firma })
  return statoCatena(x, cat(ctx))
}
