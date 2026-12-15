// LE SAGOME DEGLI OGGETTI (Nico 15/12/2026): la forma vera di un oggetto (tavolo, sedia, panca…) al posto del blocco
// grezzo, con la stessa filiera dei materiali. Una scheda per tipo (oggetti/<nome>/scheda.json, codice fisso sg-) con gli
// ASSI della forma (gambe, schienale, piano…) e i loro valori (codice fisso sf-, unico fra tutte le sagome): ogni valore
// dice cosa CAMBIA rispetto alla base e DOVE SÌ (ceto, ordine, condizione del luogo). Le combinazioni non si catalogano:
// sono il prodotto degli assi meno le ESCLUSIONI. La ricetta Blender (blender/oggetti/<ricetta>.py) costruisce i pezzi
// in metri dentro le misure della forma; ogni pezzo ha un RUOLO (principale = il materiale della forma, gli altri un
// materiale scritto nella scheda: stoffa per i cuscini, ferro per le borchie), e il materiale lo sceglie la libreria.
// Il catalogo di tutti i tipi (oggetti/catalogo.json, codici og-) viene dalla tabella delle misure approvata il 05/12.
// Prova del modulo: quando Nico la approva, la filiera delle sagome passa nel core accanto a quella dei materiali.

import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { Errore } from './catalogo.ts'

export type Luogo = Record<'ceto' | 'ordine' | 'condizione', string>
export interface ValoreSagoma { codice: string; nome: string; base?: boolean; cambia: string[]; dove?: Partial<Record<keyof Luogo, string[]>> }
export interface Sagoma {
  codice: string; nome: string; voce: string; tipo: string; ricetta: string
  /** ruolo dei pezzi → materiale (nome del vocabolario) o colore (#rrggbb, l'ombra dentro una botte aperta);
   *  «principale» è sempre il materiale della forma */
  parti: Record<string, string>
  assi: { nome: string; valori: ValoreSagoma[] }[]
  esclusioni: { se: Record<string, string>; non: Record<string, string[]> }[]
  /** i valori che vanno sulle forme tonde (cilindri) e solo su quelle: il piano rotondo, la seduta tonda */
  tondo?: Record<string, string>
}
export interface VoceCatalogo { codice: string; nome: string; gruppo: string; misura: [number, number, number]; taglie?: Record<string, [number, number]>; verificata?: boolean }

const CARTELLA = resolve(import.meta.dirname, '..', 'oggetti')
const RICETTE = resolve(import.meta.dirname, '..', 'blender', 'oggetti')
const CAMBIA = ['forma', 'misura', 'parti']
const DOVE = ['ceto', 'ordine', 'condizione']

let CATALOGO: VoceCatalogo[] | null = null
export const catalogo = () => CATALOGO ??= JSON.parse(readFileSync(join(CARTELLA, 'catalogo.json'), 'utf8')).voci as VoceCatalogo[]

/** Gli errori di catalogazione di una scheda (vuoto = in regola). */
export function controlla(s: Sagoma, tutte: Sagoma[] = []): string[] {
  const e: string[] = []
  if (!/^sg-\d{4}$/.test(s.codice)) e.push(`${s.nome}: codice della scheda sg-XXXX`)
  if (!catalogo().some((v) => v.codice === s.voce)) e.push(`${s.nome}: voce ${s.voce} non è nel catalogo`)
  if (!existsSync(join(RICETTE, `${s.ricetta}.py`))) e.push(`${s.nome}: manca la ricetta ${s.ricetta}.py`)
  const altri = new Set(tutte.filter((x) => x.codice !== s.codice).flatMap((x) => x.assi.flatMap((a) => a.valori.map((v) => v.codice))))
  const visti = new Set<string>()
  for (const a of s.assi) {
    if (a.valori.filter((v) => v.base).length !== 1) e.push(`${s.nome} › ${a.nome}: serve una sola base`)
    for (const v of a.valori) {
      const chi = `${s.nome} › ${a.nome} › ${v.nome}`
      if (!/^sf-\d{4}$/.test(v.codice) || visti.has(v.codice) || altri.has(v.codice)) e.push(`${chi}: codice sf- mancante o già usato`)
      visti.add(v.codice)
      if (!v.base && !v.cambia.length) e.push(`${chi}: non dice cosa cambia rispetto alla base`)
      for (const c of v.cambia) if (!CAMBIA.includes(c)) e.push(`${chi}: «${c}» non è una voce di cosa cambia`)
      for (const k of Object.keys(v.dove ?? {})) if (!DOVE.includes(k)) e.push(`${chi}: dove «${k}» sconosciuto`)
    }
  }
  const esiste = (asse: string, nome: string) => s.assi.find((a) => a.nome === asse)?.valori.some((v) => v.nome === nome)
  for (const [asse, n] of Object.entries(s.tondo ?? {})) if (!esiste(asse, n)) e.push(`${s.nome}: il valore tondo «${asse} ${n}» non c'è`)
  for (const x of s.esclusioni) for (const [asse, nomi] of [...Object.entries(x.se).map(([a, n]) => [a, [n]] as const), ...Object.entries(x.non)])
    for (const n of nomi) if (!esiste(asse, n)) e.push(`${s.nome}: l'esclusione cita «${asse} ${n}», che non c'è`)
  return e
}

let SCHEDE: Sagoma[] | null = null
/** Tutte le schede delle sagome, controllate: una scheda fuori regola ferma tutto (come un errore di catalogazione). */
export function sagome(): Sagoma[] {
  if (SCHEDE) return SCHEDE
  const s = readdirSync(CARTELLA, { withFileTypes: true }).filter((d) => d.isDirectory())
    .map((d) => JSON.parse(readFileSync(join(CARTELLA, d.name, 'scheda.json'), 'utf8')) as Sagoma)
  const errori = s.flatMap((x) => controlla(x, s))
  if (errori.length) throw new Errore(`Sagome fuori regola: ${errori.join('; ')}`)
  return SCHEDE = s.sort((a, b) => a.codice.localeCompare(b.codice))
}

/** Le combinazioni valide: il prodotto degli assi meno le esclusioni. */
export function combinazioni(s: Sagoma): Record<string, string>[] {
  let tutte: Record<string, string>[] = [{}]
  for (const a of s.assi) tutte = tutte.flatMap((c) => a.valori.map((v) => ({ ...c, [a.nome]: v.nome })))
  return tutte.filter((c) => !s.esclusioni.some((x) => Object.entries(x.se).every(([a, n]) => c[a] === n) && Object.entries(x.non).some(([a, nomi]) => nomi.includes(c[a]))))
}

const ammesso = (v: ValoreSagoma, l: Luogo) => Object.entries(v.dove ?? {}).every(([k, nomi]) => (nomi as string[]).includes(l[k as keyof Luogo]))
/** Un numero fisso da un testo: la stessa forma prende sempre la stessa variante. */
const seme = (t: string) => [...t].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0, 2166136261)

/** La variante per una forma: fra le combinazioni valide con tutti i valori ammessi nel suo luogo, una fissa per forma;
 *  se nel luogo non ne va bene nessuna, la prima valida (la base, quando la forma la permette). Una forma tonda prende
 *  i valori tondi, le altre mai. */
export function sagomaPer(tipo: string | undefined, luogo: Luogo, forma: string, tonda = false) {
  const s = sagome().find((x) => x.tipo === tipo)
  if (!s) return null
  const valore = (a: string, n: string) => s.assi.find((x) => x.nome === a)!.valori.find((v) => v.nome === n)!
  const valide = combinazioni(s).filter((c) => Object.entries(s.tondo ?? {}).every(([a, n]) => (c[a] === n) === tonda))
  const qui = valide.filter((c) => Object.entries(c).every(([a, n]) => ammesso(valore(a, n), luogo)))
  const base = Object.fromEntries(s.assi.map((a) => [a.nome, a.valori.find((v) => v.base)!.nome]))
  const h = seme(forma)
  return { sagoma: s.codice, ricetta: s.ricetta, valori: qui.length ? qui[h % qui.length] : valide[0] ?? base, seme: h % 1000, parti: s.parti }
}

/** Per la pagina e per le prove sul pc2: le schede con quante combinazioni valide hanno. */
export const elencoSagome = () => sagome().map((s) => ({ codice: s.codice, nome: s.nome, tipo: s.tipo, voce: s.voce, assi: s.assi.map((a) => ({ nome: a.nome, valori: a.valori.map((v) => v.nome) })), combinazioni: combinazioni(s).length }))
