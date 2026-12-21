// LO SPEZZATO nel fascicolo (Node): lo calcola il programma dallo scheletro ritoccato e dalla bambola del modello (serve lo
// scheletro ufficiale: cancello della catena), con la grossezza tarata se la pagina l'ha misurata. Voce «spezzato».
import { leggiVoce, salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import type { Scheletro } from '../scheletro/forme.ts'
import { leggiRif, puntiBambola, type Xyz } from './rif.ts'
import { leggiRiferimento } from './riferimenti.ts'
import { catenaTarata, type Grossezza, type Spezzato } from './spezzato.ts'

export const VERSIONE_SPEZZATO = '1'

const numero = (x: unknown, a: number, b: number) => typeof x === 'number' && Number.isFinite(x) && x >= a && x <= b
/** La grossezza che arriva dalla pagina: per gruppo un fattore 0,5-1,6 e uno spostamento di al più 10 cm. */
export function grossezzaValida (x: unknown, gruppi: string[]): Record<string, Grossezza> {
  if (x == null) return {}
  if (typeof x !== 'object' || Array.isArray(x)) throw new ErroreComune('Grossezza: serve un oggetto', 'BC-0001')
  const out: Record<string, Grossezza> = {}
  for (const [g, v] of Object.entries(x as Record<string, Grossezza>)) {
    if (!gruppi.includes(g) || !v || !numero(v.f, 0.5, 1.6)) throw new ErroreComune(`Grossezza: «${g}» non valida`, 'BC-0001')
    const sp = v.sposta
    if (sp != null && !(Array.isArray(sp) && sp.length === 3 && sp.every((n) => numero(n, -0.1, 0.1)))) throw new ErroreComune(`Grossezza: spostamento di «${g}» non valido`, 'BC-0001')
    out[g] = { f: +v.f.toFixed(3), sposta: sp ? sp.map((n) => +n.toFixed(4)) as Xyz : null }
  }
  return out
}

export function salvaSpezzato (ctx: Contesto, d: { codice: string; grossezza?: unknown }): { voce: VoceSalvata; spezzato: Spezzato } {
  const sk = leggiVoce(ctx, { codice: d.codice, voce: 'scheletro' }).dati as Scheletro
  const b = leggiVoce(ctx, { codice: d.codice, voce: 'bambola' }).dati as { rif: string }
  const r = leggiRif(JSON.parse(leggiRiferimento(ctx, b.rif).testo)), R = puntiBambola(r)
  const M = Object.fromEntries(Object.entries(sk.punti).map(([k, p]) => [k, p.xyz])) as Record<string, Xyz>
  const grossezza = grossezzaValida(d.grossezza, Object.keys(r.gruppi))
  let spezzato: Spezzato
  try { spezzato = catenaTarata(r, R, M, grossezza) } catch (e) { throw new ErroreComune((e as Error).message, 'BD-0023') }
  const voce = salva(ctx, { codice: d.codice, voce: 'spezzato', versione: VERSIONE_SPEZZATO, parametri: { grossezza: Object.keys(grossezza).length ? grossezza : null }, dati: { ...spezzato, grossezza } })
  return { voce, spezzato }
}
