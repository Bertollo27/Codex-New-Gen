// LA BOZZA NELLA PAGINA: ogni modifica non salvata va sul disco entro un secondo e mezzo (bozza.json della scultura),
// con lo storico delle ultime 20 situazioni per «Annulla». Se il banco si chiude di colpo, alla riapertura il lavoro
// riprende da dov'era. Come il Banco di dissezione: copia a ogni modifica, annulla anche dopo un riavvio, avviso fisso.
import type { Ricetta, Tratto } from '../forme/ricetta.ts'
import type { Bozza, Passo } from '../laboratorio/archivio.ts'
import { azione } from './chiamate.ts'
import { dimenticaScultura } from './cronologia.ts'
import { $, S, copia } from './stato.ts'

const LIMITE = 20
const RAGGRUPPA = 700                      // ms: le modifiche fitte (una maniglia trascinata) sono un passo solo
let storico: Passo[] = []
let quandoPasso: () => void = () => {}
/** Chi scrive il passo nella cronologia (pagina.ts). */
export function collegaPassi (f: () => void) { quandoPasso = f }
let avanti: (Passo & { tratti: Tratto[] })[] = []   // i passi annullati, per «↷ Ripeti»; una modifica nuova li svuota
let ultimo: Passo | null = null
let tUltima = 0
let firmaSalvata = ''
let salvataAlle = ''
let inVolo = false

const firma = () => `${S.codice}|${S.att}|${S.tratti.length}|${S.tratti.at(-1)?.length ?? 0}|${JSON.stringify(S.ric).length}|${storico.length}`
const qui = (): Passo => ({ ricetta: copia(S.ric), nTratti: S.tratti.length })

/** Una versione appena aperta: storico vuoto, niente da salvare. */
export function azzera () { storico = []; avanti = []; dimenticaScultura(); ultimo = S.ric ? qui() : null; tUltima = 0; firmaSalvata = firma(); salvataAlle = ''; segnale() }

/** Dopo ogni modifica: la situazione di prima entra nello storico (le modifiche fitte si raggruppano). */
export function dopoModifica () {
  const ora = Date.now()
  if (ultimo && (ora - tUltima > RAGGRUPPA || ultimo.nTratti !== S.tratti.length)) { storico.push(ultimo); if (storico.length > LIMITE) storico.shift(); quandoPasso() }
  avanti = []
  ultimo = qui(); tUltima = ora; segnale()
}

/** «Annulla»: torna alla situazione prima dell'ultima modifica. false = lo storico è vuoto. */
export function annullaPasso (): boolean {
  const p = storico.pop(); if (!p) return false
  avanti.push({ ...qui(), tratti: S.tratti.slice(p.nTratti) })
  S.ric = copia(p.ricetta); S.tratti.length = Math.min(S.tratti.length, p.nTratti)
  ultimo = qui(); tUltima = 0
  const v = S.versioni[S.att]
  if (!storico.length && v && S.tratti.length === v.tratti.length && JSON.stringify(S.ric) === JSON.stringify(v.ricetta)) { S.modificata = false; void scarta() }
  segnale(); return true
}
export const passiDaAnnullare = () => storico.length

/** «↷ Ripeti»: rimette la situazione tolta dall'ultimo «Annulla». false = niente da ripetere. */
export function ripetiPasso (): boolean {
  const a = avanti.pop(); if (!a) return false
  storico.push(qui()); S.ric = copia(a.ricetta); S.tratti.push(...a.tratti); S.modificata = true
  ultimo = qui(); tUltima = 0; segnale(); return true
}

/** Alla riapertura di una scultura: se c'è una bozza partita da questa versione, il lavoro riprende da lì. */
export async function riprendi (): Promise<Bozza | null> {
  const b = await azione<Bozza | null>('scultura.bozza', { codice: S.codice })
  const v = S.versioni[S.att]
  if (!b || !v || b.base !== v.n) return null
  S.ric = b.ricetta as Ricetta; S.tratti = b.tratti as Tratto[]; storico = b.storico ?? []; ultimo = qui(); S.modificata = true
  firmaSalvata = firma(); salvataAlle = b.quando; segnale()
  return b
}
/** Nico lascia le modifiche: la bozza si mette da parte (resta come bozza.scartata.json). */
export async function scarta () { if (S.codice) await azione('scultura.scartaBozza', { codice: S.codice }); storico = []; firmaSalvata = firma(); salvataAlle = ''; segnale() }

/** La bozza ha modifiche non ancora copiate sul disco? (per l'avviso di chiusura della base comune) */
export const bozzaDaScrivere = () => !!S.codice && S.modificata && firma() !== firmaSalvata
/** Copia subito la bozza sul disco. */
export async function salvaBozzaOra () { await salva() }

async function salva () {
  if (inVolo || !S.codice || !S.modificata || !S.ric) return
  const f = firma(); if (f === firmaSalvata) return
  const v = S.versioni[S.att]; if (!v) return
  inVolo = true
  try {
    const q = await azione<string>('scultura.salvaBozza', { codice: S.codice, base: v.n, ricetta: S.ric, tratti: S.tratti, storico })
    if (q) { firmaSalvata = f; salvataAlle = q }
  } finally { inVolo = false; segnale() }
}
setInterval(() => void salva(), 1500)

/** L'avviso fisso in alto: «⚠ Non salvato» finché ci sono modifiche, con l'ora della copia sul disco. */
function segnale () {
  const el = $('#nonSalvato'); if (!el) return
  el.hidden = !S.modificata
  const t = salvataAlle ? new Date(salvataAlle).toLocaleTimeString('it-IT') : ''
  const pendente = S.modificata && firma() !== firmaSalvata
  el.textContent = `⚠ Non salvato${t ? ` · copia sul disco ${t}` : ''}${pendente ? ' · sto copiando…' : ''}`
  el.title = 'Le modifiche sono copiate sul disco da sole: se il banco si chiude, riprendono alla riapertura. «Salva versione» le fa diventare una versione.'
}
