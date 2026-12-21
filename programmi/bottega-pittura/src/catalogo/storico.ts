// LO STORICO DELLA BOTTEGA (Nico 21/12: «lo stesso sistema di salvataggi e annulla anche sugli altri banchi», poi il
// «ripeti»): ogni
// modifica di catalogo.json o di profili/STL-nnnn.json passa da qui. La versione di prima va nello storico (le ultime 20,
// base comune storico.ts) e il nome del file in ordine.json, così «↶ Annulla» rimette l'ultima modifica, qualunque file
// sia, anche dopo una chiusura improvvisa (è tutto sul disco).
import { join } from 'node:path'
import { esiste, leggiJson, scriviJson } from '../../../comune/src/disco.ts'
import { annullaFile, quanteDaRipetere, quanteVersioni, ripetiFile, scriviConStorico, STORICO, svuotaRipeti } from '../../../comune/src/storico.ts'
import { ErroreComune } from './errori.ts'

interface Ctx { dati: string }
/** Chiave del file (relativa alla cartella dati): «catalogo» oppure «profili/STL-nnnn». */
export type Chiave = string
const CHIAVE = /^(catalogo|profili\/STL-\d{4})$/
const fileDi = (ctx: Ctx, k: Chiave) => join(ctx.dati, `${k}.json`)
const dirDi = (ctx: Ctx, k: Chiave) => join(ctx.dati, 'storico', k)
const fileOrdine = (ctx: Ctx) => join(ctx.dati, 'storico', 'ordine.json')
/** i file annullati, dal primo all'ultimo: «↷ Ripeti» li rimette al contrario (Nico 21/12: «oltre all'undo il redo») */
const fileRipeti = (ctx: Ctx) => join(ctx.dati, 'storico', 'ripeti.json')
const ORDINE_MAX = 200

function ordine (ctx: Ctx, f = fileOrdine(ctx)): Chiave[] {
  if (!esiste(f)) return []
  const o = leggiJson<unknown>(f, 'BP-0012', 'Ordine dello storico')
  return Array.isArray(o) ? o.filter((k): k is string => typeof k === 'string' && CHIAVE.test(k)) : []
}

/** Scrive il file tenendo la versione di prima; se è cambiato, ricorda quale file è stato toccato per ultimo. */
export function salva (ctx: Ctx, k: Chiave, dati: unknown): void {
  if (!CHIAVE.test(k)) throw new ErroreComune(`File della bottega sconosciuto: ${k}`, 'BC-0001')
  // il file non c'è ancora: si scrive prima vuoto, così anche la prima modifica si può annullare
  if (!esiste(fileDi(ctx, k))) scriviJson(fileDi(ctx, k), k === 'catalogo' ? { formato: 'bottega-catalogo/1', stili: {} } : { formato: 'bottega-profili/1', profili: {} })
  const { cambiato } = scriviConStorico(fileDi(ctx, k), dati, dirDi(ctx, k), STORICO)
  if (!cambiato) return
  scriviJson(fileOrdine(ctx), [...ordine(ctx), k].slice(-ORDINE_MAX))
  // una modifica nuova: quello che era stato annullato non si ripete più, in nessun file
  for (const r of new Set(ordine(ctx, fileRipeti(ctx)))) svuotaRipeti(dirDi(ctx, r))
  if (esiste(fileRipeti(ctx))) scriviJson(fileRipeti(ctx), [])
}

/** Quante modifiche si possono ancora annullare (quelle che hanno davvero una versione di prima sul disco). */
export function annullabili (ctx: Ctx): number {
  const resta = new Map<string, number>(); let n = 0
  for (const k of ordine(ctx).reverse()) {
    const v = resta.get(k) ?? quanteVersioni(dirDi(ctx, k))
    if (v > 0) { n++; resta.set(k, v - 1) } else resta.set(k, 0)
  }
  return n
}

/** ↶ ANNULLA l'ultima modifica salvata. Dà quale file è tornato indietro. BC-0013 se non c'è niente da annullare. */
export function annulla (ctx: Ctx): { chiave: Chiave } {
  const o = ordine(ctx)
  while (o.length) {
    const k = o.pop() as Chiave
    if (quanteVersioni(dirDi(ctx, k)) > 0) {
      annullaFile(fileDi(ctx, k), dirDi(ctx, k), cosa(k))
      scriviJson(fileOrdine(ctx), o)
      scriviJson(fileRipeti(ctx), [...ordine(ctx, fileRipeti(ctx)), k].slice(-ORDINE_MAX))
      return { chiave: k }
    }
  }
  scriviJson(fileOrdine(ctx), o)
  throw new ErroreComune('Niente da annullare', 'BC-0013')
}

const cosa = (k: Chiave) => k === 'catalogo' ? 'Catalogo' : `Profili di ${k.slice(8)}`

/** Quante modifiche annullate si possono ripetere. */
export function ripetibili (ctx: Ctx): number {
  const resta = new Map<string, number>(); let n = 0
  for (const k of ordine(ctx, fileRipeti(ctx)).reverse()) {
    const v = resta.get(k) ?? quanteDaRipetere(dirDi(ctx, k))
    if (v > 0) { n++; resta.set(k, v - 1) } else resta.set(k, 0)
  }
  return n
}

/** ↷ RIPETI l'ultima modifica annullata (si può di nuovo annullare). BC-0013 se non c'è niente da ripetere. */
export function ripeti (ctx: Ctx): { chiave: Chiave } {
  const r = ordine(ctx, fileRipeti(ctx))
  while (r.length) {
    const k = r.pop() as Chiave
    if (quanteDaRipetere(dirDi(ctx, k)) > 0) {
      ripetiFile(fileDi(ctx, k), dirDi(ctx, k), cosa(k))
      scriviJson(fileRipeti(ctx), r)
      scriviJson(fileOrdine(ctx), [...ordine(ctx), k].slice(-ORDINE_MAX))
      return { chiave: k }
    }
  }
  scriviJson(fileRipeti(ctx), r)
  throw new ErroreComune('Niente da ripetere', 'BC-0013')
}
