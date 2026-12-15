// La MATRIOSKA DELLE REGOLE, parte pura (sostanza ripresa da condiviso/nucleo.ts del Codex di prima, PR 475; regola A29:
// i calcoli sono funzioni pure). Le regole di un motore sono un albero: i blocchi sono oggetti, i valori le foglie
// (es. crescita › ritmo › giorni). A ogni blocco un selettore sceglie un PROFILO, che dà tutti i valori sotto di lui;
// sotto si rifinisce voce per voce. Il valore che vale: base → profili scelti, dal blocco più grande al più piccolo → ritocchi.

import type { OrigineRegola as Origine, ProfiloRegole as Profilo } from '../../condiviso/tipi.ts'

const eOggetto = (x: unknown): x is Record<string, unknown> => !!x && typeof x === 'object' && !Array.isArray(x)

/** L'albero spianato: { 'crescita.ritmo.giorni': 60 }. Le chiavi che iniziano con _ sono etichette, non valori. */
export function spiana(o: unknown, pre = ''): Record<string, unknown> {
  const out: Record<string, unknown> = {}
  if (!eOggetto(o)) return out
  for (const [k, v] of Object.entries(o)) {
    if (k.startsWith('_')) continue
    const p = pre ? `${pre}.${k}` : k
    if (eOggetto(v)) Object.assign(out, spiana(v, p))
    else out[p] = v
  }
  return out
}

export function annida(f: Record<string, unknown>): Record<string, unknown> {
  const out: Record<string, unknown> = {}
  for (const [p, v] of Object.entries(f)) {
    const parti = p.split('.')
    let o = out
    for (const k of parti.slice(0, -1)) o = (eOggetto(o[k]) ? o[k] : (o[k] = {})) as Record<string, unknown>
    o[parti.at(-1)!] = v
  }
  return out
}

/** Il percorso sta dentro il blocco? (blocco '' = tutto il motore) */
export const dentro = (percorso: string, blocco: string) => !blocco || percorso === blocco || percorso.startsWith(`${blocco}.`)
const profondita = (b: string) => b ? b.split('.').length : 0

/** I nomi dei blocchi (chiavi «_nome» dell'albero): { '': 'Tempo', 'scatti': 'Scatti del master' }. */
export function etichette(o: unknown, pre = '', out: Record<string, string> = {}): Record<string, string> {
  if (!eOggetto(o)) return out
  for (const [k, v] of Object.entries(o)) {
    if (k === '_nome' && typeof v === 'string') out[pre] = v
    else if (eOggetto(v)) etichette(v, pre ? `${pre}.${k}` : k, out)
  }
  return out
}

/** I valori che valgono per la campagna, spianati, con la loro origine. Un valore che la base non conosce si scarta. */
export function risolvi(base: Record<string, unknown>, profili: Profilo[], scelte: Record<string, string>, ritocchi: Record<string, unknown>) {
  const valori: Record<string, unknown> = { ...base }
  const origine: Record<string, Origine> = Object.fromEntries(Object.keys(base).map((k) => [k, 'base' as Origine]))
  for (const [blocco, codice] of Object.entries(scelte).sort((a, b) => profondita(a[0]) - profondita(b[0]))) {
    const p = profili.find((x) => x.codice === codice)
    if (!p) continue
    for (const [k, v] of Object.entries(p.valori)) if (k in base && dentro(k, blocco)) { valori[k] = v; origine[k] = `profilo:${p.codice}` }
  }
  for (const [k, v] of Object.entries(ritocchi)) if (k in base) { valori[k] = v; origine[k] = 'campagna' }
  return { valori, origine }
}

/** Un valore nuovo deve essere dello stesso tipo di quello della base (niente regole inventate). Restituisce l'errore o null. */
export function erroreValore(base: Record<string, unknown>, percorso: string, valore: unknown): string | null {
  if (!(percorso in base)) return `Regola sconosciuta: ${percorso}`
  if (base[percorso] !== null && typeof base[percorso] !== typeof valore) return `«${percorso}» vuole un valore di tipo ${typeof base[percorso]}`
  return null
}
