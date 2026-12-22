// L'ARCHIVIO DELLE SCULTURE: ogni scultura ha un codice fisso SCU-nnnn e una cartella sua, con le versioni (una per
// file, mai riscritte: «annullata» è solo un segno) e la chat con lo scultore. Scritture atomiche della base comune.
//   <dati>/sculture/SCU-0001/{scultura.json, versioni/v1.json…, chat.json}   <dati>/registro.jsonl
import type { Avviso, Nota } from '../../../comune/src/avvisi.ts'
import { existsSync, readdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { aggiungiRiga, leggiJson, scriviJson } from '../../../comune/src/disco.ts'
import type { Autore, Messaggio, Ricetta, Scultura, Tratto, Versione } from '../forme/ricetta.ts'
import { ErroreComune } from './errori.ts'

export interface Contesto {
  dati: string; libreria?: string; adesso?: () => string
  /** Il convertitore verso il nostro .glb (Blender); senza, si aprono solo i formati che la pagina legge da sola. */
  converti?: (origine: string, destinazione: string) => Promise<void>
  /** Gli avvisi a Claude (base comune, comune/src/avvisi.ts): ogni nota del tavolo parte verso la casella. Senza, restano solo qui. */
  avvisi?: AvvisiBanco
}
export interface AvvisiBanco {
  metti (n: Omit<Nota, 'banco' | 'foto'>): Promise<unknown>
  elenco (): Promise<Avviso[]>
  acceso (): boolean
}
export const CODICE_SCULTURA = /^SCU-\d{4}$/
export const ora = (ctx: Contesto) => ctx.adesso?.() ?? new Date().toISOString()

const cartella = (ctx: Contesto, codice: string) => join(ctx.dati, 'sculture', codice)
const fileScultura = (ctx: Contesto, codice: string) => join(cartella(ctx, codice), 'scultura.json')
const fileVersione = (ctx: Contesto, codice: string, n: number) => join(cartella(ctx, codice), 'versioni', `v${n}.json`)
const fileChat = (ctx: Contesto, codice: string) => join(cartella(ctx, codice), 'chat.json')

export function registra (ctx: Contesto, cosa: string, dati: Record<string, unknown>) { aggiungiRiga(join(ctx.dati, 'registro.jsonl'), { quando: ora(ctx), cosa, ...dati }) }

export function scultura (ctx: Contesto, codice: string): Scultura {
  if (!CODICE_SCULTURA.test(codice) || !existsSync(fileScultura(ctx, codice))) throw new ErroreComune(`Scultura sconosciuta: ${codice}`, 'BS-0004')
  return leggiJson<Scultura>(fileScultura(ctx, codice), 'BS-0008', `Scultura ${codice}`)
}

/** Tutte le sculture, archiviate comprese (per i codici nuovi). */
function tutte (ctx: Contesto): Scultura[] {
  const d = join(ctx.dati, 'sculture')
  if (!existsSync(d)) return []
  return readdirSync(d).filter((n) => CODICE_SCULTURA.test(n)).sort().map((c) => scultura(ctx, c))
}
/** Le sculture del banco: le archiviate non compaiono più. */
export function elenco (ctx: Contesto): Scultura[] { return tutte(ctx).filter((s) => !s.archiviata) }
/** Archivia una scultura (o la riporta nel banco): non compare più, ma i suoi file restano. */
export function archivia (ctx: Contesto, codice: string, si = true): Scultura {
  const s = scultura(ctx, codice)
  if (si) s.archiviata = true; else delete s.archiviata
  scriviJson(fileScultura(ctx, codice), s); registra(ctx, si ? 'scultura.archivia' : 'scultura.ripristina', { codice })
  return s
}

/** Una scultura nuova dalla ricetta dello scultore: la v1 è la ricetta com'è, senza ritocchi. */
export function nuova (ctx: Contesto, ricetta: Ricetta, nome = ricetta.nome): Scultura {
  const ultimi = tutte(ctx).map((s) => Number(s.codice.slice(4))), codice = `SCU-${String(Math.max(0, ...ultimi) + 1).padStart(4, '0')}`
  const s: Scultura = { codice, nome, creata: ora(ctx), versioni: 1 }
  const v: Versione = { n: 1, da: 'scultore', nota: 'La ricetta dello scultore', quando: s.creata, ricetta, tratti: [] }
  scriviJson(fileVersione(ctx, codice, 1), v); scriviJson(fileChat(ctx, codice), []); scriviJson(fileScultura(ctx, codice), s)
  registra(ctx, 'scultura.nuova', { codice, nome })
  return s
}

export function versione (ctx: Contesto, codice: string, n: number): Versione {
  const s = scultura(ctx, codice)
  if (!Number.isInteger(n) || n < 1 || n > s.versioni) throw new ErroreComune(`La scultura ${codice} non ha la versione ${n}`, 'BS-0005')
  return leggiJson<Versione>(fileVersione(ctx, codice, n), 'BS-0008', `Versione ${n} di ${codice}`)
}

export function chat (ctx: Contesto, codice: string): Messaggio[] {
  scultura(ctx, codice)
  return existsSync(fileChat(ctx, codice)) ? leggiJson<Messaggio[]>(fileChat(ctx, codice), 'BS-0008', `Chat di ${codice}`) : []
}

/** L'argilla di una scultura nata da un modello importato: si scrive una volta, con la scultura, e non cambia più. */
export function scriviVolume (ctx: Contesto, codice: string, file: string, byte: Uint8Array) {
  scultura(ctx, codice)
  if (!/^[a-z0-9-]{1,40}\.bin$/.test(file)) throw new ErroreComune('Nome del volume non valido', 'BS-0001')
  const f = join(cartella(ctx, codice), file)
  if (existsSync(f)) throw new ErroreComune(`Il volume ${file} di ${codice} c'è già e non si riscrive`, 'BS-0016')
  writeFileSync(f + '.tmp', byte); renameSync(f + '.tmp', f)
}
export function leggiVolume (ctx: Contesto, codice: string, file: string): Uint8Array {
  scultura(ctx, codice)
  const f = join(cartella(ctx, codice), file)
  if (!/^[a-z0-9-]{1,40}\.bin$/.test(file) || !existsSync(f)) throw new ErroreComune(`Volume ${file} di ${codice} non trovato`, 'BS-0016')
  return new Uint8Array(readFileSync(f))
}

/** Tutto ciò che serve alla pagina per aprire una scultura. */
export function apri (ctx: Contesto, codice: string) {
  const s = scultura(ctx, codice), versioni: Versione[] = []
  for (let n = 1; n <= s.versioni; n++) versioni.push(versione(ctx, codice, n))
  return { scultura: s, versioni, chat: chat(ctx, codice) }
}

/** Una versione nuova in fondo: ricetta e ritocchi com'erano al salvataggio. */
export function salvaVersione (ctx: Contesto, codice: string, x: { da: Autore; nota: string; ricetta: Ricetta; tratti: Tratto[] }): Versione {
  const s = scultura(ctx, codice), n = s.versioni + 1
  const v: Versione = { n, da: x.da, nota: x.nota.slice(0, 300), quando: ora(ctx), ricetta: x.ricetta, tratti: x.tratti }
  scriviJson(fileVersione(ctx, codice, n), v); scriviJson(fileScultura(ctx, codice), { ...s, versioni: n })
  if (x.da === 'nico' && existsSync(fileBozza(ctx, codice))) renameSync(fileBozza(ctx, codice), join(cartella(ctx, codice), 'bozza.salvata.json'))
  registra(ctx, 'versione.salva', { codice, n, da: x.da })
  return v
}

/** Segna una versione come annullata (resta sul disco, si può riaprire). */
export function annullaVersione (ctx: Contesto, codice: string, n: number): Versione {
  const v = versione(ctx, codice, n)
  if (n === 1) throw new ErroreComune('La prima versione non si annulla', 'BS-0005')
  const a = { ...v, annullata: true }
  scriviJson(fileVersione(ctx, codice, n), a); registra(ctx, 'versione.annulla', { codice, n })
  return a
}

/** Un messaggio in chat: prende id, ora e (se ha un punto o una freccia) il numero della puntina. */
export function scrivi (ctx: Contesto, codice: string, m: Omit<Messaggio, 'id' | 'quando'>): Messaggio {
  const tutti = chat(ctx, codice), quando = ora(ctx)
  const nuovo: Messaggio = { ...m, id: `m${String(tutti.length + 1).padStart(4, '0')}`, quando }
  if ((m.punto || m.freccia) && !m.pin) nuovo.pin = Math.max(0, ...tutti.map((x) => x.pin ?? 0)) + 1
  tutti.push(nuovo); scriviJson(fileChat(ctx, codice), tutti)
  return nuovo
}

export function cambiaMessaggio (ctx: Contesto, codice: string, id: string, f: (m: Messaggio) => void): Messaggio {
  const tutti = chat(ctx, codice), m = tutti.find((x) => x.id === id)
  if (!m) throw new ErroreComune(`Messaggio sconosciuto: ${id}`, 'BS-0007')
  f(m); scriviJson(fileChat(ctx, codice), tutti)
  return m
}

// ---------- la BOZZA: il lavoro non ancora salvato come versione, copiato sul disco a ogni modifica (come il Banco di
// dissezione), così una chiusura improvvisa non perde niente. Una per scultura, accanto alle versioni:
//   sculture/SCU-0001/bozza.json = { base: n della versione da cui parte, quando, ricetta, tratti, storico }
// storico = le ultime 20 situazioni prima di ogni modifica (ricetta + quanti ritocchi), per «Annulla» anche dopo un riavvio.
export interface Passo { ricetta: Ricetta; nTratti: number }
export interface Bozza { base: number; quando: string; ricetta: Ricetta; tratti: Tratto[]; storico: Passo[] }
export const STORICO = 20
const fileBozza = (ctx: Contesto, codice: string) => join(cartella(ctx, codice), 'bozza.json')

export function bozza (ctx: Contesto, codice: string): Bozza | null {
  scultura(ctx, codice)
  const f = fileBozza(ctx, codice)
  return existsSync(f) ? leggiJson<Bozza>(f, 'BS-0008', `Bozza di ${codice}`) : null
}
export function salvaBozza (ctx: Contesto, codice: string, x: { base: number; ricetta: Ricetta; tratti: Tratto[]; storico: Passo[] }): string {
  const s = scultura(ctx, codice)
  if (x.base < 1 || x.base > s.versioni) throw new ErroreComune(`Versione di partenza sconosciuta: v${x.base}`, 'BS-0004')
  const quando = ora(ctx)
  scriviJson(fileBozza(ctx, codice), { base: x.base, quando, ricetta: x.ricetta, tratti: x.tratti, storico: x.storico.slice(-STORICO) })
  return quando
}
/** La bozza si toglie quando diventa una versione o quando Nico lascia le modifiche (resta una copia .scartata). */
export function scartaBozza (ctx: Contesto, codice: string): boolean {
  scultura(ctx, codice)
  const f = fileBozza(ctx, codice)
  if (!existsSync(f)) return false
  renameSync(f, join(cartella(ctx, codice), 'bozza.scartata.json'))
  return true
}
