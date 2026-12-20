// I PROFILI A MATRIOSKA (istruzioni del progetto): lo stile ha un selettore di profilo che cambia tutto sotto; ogni
// blocco ha il suo selettore; ogni voce si rifinisce a mano; i valori si salvano con un nome. «Valori di base» e
// «Spento» ci sono sempre; gli altri predefiniti vengono dal pacchetto; quelli salvati da Nico stanno in profili/.
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Profili, Risolto, Scelta, Stile, Valori } from '../forme/stile.ts'
import { scriviJson } from './base.ts'
import { ErroreBottega, leggiJson } from './errori.ts'
import { BASE, controllaValori, SPENTO } from './pacchetto.ts'

interface Ctx { dati: string }
const fileProfili = (ctx: Ctx, codice: string) => join(ctx.dati, 'profili', `${codice}.json`)

export function salvati (ctx: Ctx, codice: string): Profili {
  const f = fileProfili(ctx, codice)
  if (!existsSync(f)) return { formato: 'bottega-profili/1', profili: {} }
  const p = leggiJson<Profili>(() => readFileSync(f, 'utf8'), 'BP-0012', `Profili di ${codice}`)
  if (p?.formato !== 'bottega-profili/1') throw new ErroreBottega(`Profili di ${codice}: formato sconosciuto`, 'BP-0012')
  return p
}

/** I valori pieni di un profilo per ogni blocco: ciò che il profilo non dice resta al valore di base. */
function valoriDi (ctx: Ctx, s: Stile, nome: string): Valori {
  const parz = nome === BASE ? {} : nome === SPENTO ? null : s.profili?.[nome] ?? salvati(ctx, s.codice).profili[nome]
  if (parz === undefined) throw new ErroreBottega(`${s.codice}: nessun profilo «${nome}»`, 'BP-0008')
  return Object.fromEntries(s.blocchi.map((b) => [b.codice, Object.fromEntries(b.voci.map((v) => [v.codice,
    parz === null ? (v.spento ?? v.min) : (parz[b.codice]?.[v.codice] ?? v.base)]))]))
}

export const profiloIniziale = (s: Stile) => s.profilo_iniziale ?? BASE

/** Tutti i profili di uno stile, nell'ordine del menu: base, spento, predefiniti, salvati. */
export function nomiProfili (ctx: Ctx, s: Stile): string[] {
  return [BASE, SPENTO, ...Object.keys(s.profili ?? {}), ...Object.keys(salvati(ctx, s.codice).profili)]
}

/** Dalla scelta della pagina ai valori finali, controllati voce per voce. */
export function risolvi (ctx: Ctx, s: Stile, scelta: Scelta = {}): Risolto {
  const sopra = scelta.profilo ?? profiloIniziale(s)
  for (const b of Object.keys(scelta.blocchi ?? {})) if (!s.blocchi.some((x) => x.codice === b)) throw new ErroreBottega(`Blocco «${b}» sconosciuto`, 'BP-0009')
  const ritocchi = controllaValori(s.blocchi, scelta.voci ?? {}, 'ritocchi')
  const cache = new Map<string, Valori>(), di = (n: string) => { if (!cache.has(n)) cache.set(n, valoriDi(ctx, s, n)); return cache.get(n)! }
  const valori: Valori = {}, profili: Record<string, string> = {}, ritoccate: string[] = []
  for (const b of s.blocchi) {
    const p = scelta.blocchi?.[b.codice] ?? sopra
    profili[b.codice] = p
    valori[b.codice] = { ...di(p)[b.codice] }
    for (const [v, x] of Object.entries(ritocchi[b.codice] ?? {})) {
      if (valori[b.codice][v] !== x) ritoccate.push(`${b.codice}.${v}`)
      valori[b.codice][v] = x
    }
  }
  return { valori, profili, ritoccate }
}

/** Salva i valori risolti con un nome: un profilo salvato è sempre pieno, non dipende da altri profili. */
export function salvaProfilo (ctx: Ctx, s: Stile, nome: string, scelta: Scelta, sovrascrivi = false): { nome: string; valori: Valori } {
  const n = nome.trim()
  if (!n || n.length > 60) throw new ErroreBottega('Il nome del profilo deve avere da 1 a 60 caratteri', 'BP-0010')
  if (n === BASE || n === SPENTO || s.profili?.[n]) throw new ErroreBottega(`«${n}» è un profilo predefinito: scegli un altro nome`, 'BP-0010')
  const p = salvati(ctx, s.codice)
  if (p.profili[n] && !sovrascrivi) throw new ErroreBottega(`Hai già un profilo «${n}»`, 'BP-0010')
  const { valori } = risolvi(ctx, s, scelta)
  p.profili[n] = valori
  scriviJson(fileProfili(ctx, s.codice), p)
  return { nome: n, valori }
}

/** Toglie un profilo salvato. I valori restano scritti nel registro, così si può rifare. */
export function cancellaProfilo (ctx: Ctx, s: Stile, nome: string): Valori {
  const p = salvati(ctx, s.codice), v = p.profili[nome]
  if (!v) throw new ErroreBottega(`${s.codice}: nessun profilo salvato «${nome}»`, 'BP-0008')
  delete p.profili[nome]
  scriviJson(fileProfili(ctx, s.codice), p)
  return v
}
