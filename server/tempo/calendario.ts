// Il CALENDARIO del motore del tempo, parte pura (regola A29; sostanza da condiviso/tempo.ts e condiviso/ora.ts del Codex
// di prima). Il tempo è un numero di minuti dall'inizio dell'anno 1; il calendario (mesi, giorni, stagioni, fasce del giorno)
// sta nelle regole del motore, così un gioco lo cambia col suo profilo. Nessuna data scritta altrove: tutto si ricava di qui.

import type { DataGioco } from '../../condiviso/tipi.ts'

export interface Calendario { mesi: string[]; giorni: number[]; stagioni: string[]; fasce: Record<string, number> }
export const GIORNO = 1440

const giorniAnno = (c: Calendario) => c.giorni.reduce((a, b) => a + b, 0)

/** La fascia del giorno a un'ora (l'ultima già cominciata, girando la mezzanotte). */
export function fasciaDi(c: Calendario, minutoDelGiorno: number): string {
  const inizi = Object.entries(c.fasce).sort((a, b) => a[1] - b[1])
  if (!inizi.length) return ''
  return (inizi.filter(([, h]) => h * 60 <= minutoDelGiorno).at(-1) ?? inizi.at(-1)!)[0]
}

/** I minuti come data leggibile. */
export function data(c: Calendario, minuti: number): DataGioco {
  const m = Math.max(0, Math.floor(minuti))
  let giorni = Math.floor(m / GIORNO)
  const anno = Math.floor(giorni / giorniAnno(c)) + 1
  giorni %= giorniAnno(c)
  let mese = 0
  while (giorni >= c.giorni[mese]) { giorni -= c.giorni[mese]; mese++ }
  const delGiorno = m % GIORNO
  return { minuti: m, anno, mese: mese + 1, nomeMese: c.mesi[mese] ?? `Mese ${mese + 1}`, giorno: giorni + 1, ora: Math.floor(delGiorno / 60), minuto: delGiorno % 60, fascia: fasciaDi(c, delGiorno), stagione: c.stagioni[mese] ?? '' }
}

/** Una data come minuti; null se non esiste nel calendario. */
export function minutiDi(c: Calendario, d: { anno?: unknown; mese?: unknown; giorno?: unknown; ora?: unknown; minuto?: unknown }): number | null {
  const n = (x: unknown, base: number) => x === undefined || x === null || x === '' ? base : Number(x)
  const anno = n(d.anno, 1), mese = n(d.mese, 1), giorno = n(d.giorno, 1), ora = n(d.ora, 0), minuto = n(d.minuto, 0)
  if (![anno, mese, giorno, ora, minuto].every(Number.isInteger) || anno < 1 || mese < 1 || mese > c.giorni.length || giorno < 1 || giorno > c.giorni[mese - 1] || ora < 0 || ora > 23 || minuto < 0 || minuto > 59) return null
  const prima = c.giorni.slice(0, mese - 1).reduce((a, b) => a + b, 0)
  return ((anno - 1) * giorniAnno(c) + prima + giorno - 1) * GIORNO + ora * 60 + minuto
}

/** Il prossimo inizio di una fascia, dopo questo momento. */
export function prossimaFascia(c: Calendario, minuti: number, fascia: string): number | null {
  const h = c.fasce[fascia]
  if (h === undefined) return null
  const oggi = Math.floor(minuti / GIORNO) * GIORNO + h * 60
  return oggi > minuti ? oggi : oggi + GIORNO
}

/** Gli inizi di fascia attraversati in (da, a], in ordine (al massimo i primi `quanti`), e quanti sono in tutto. */
export function fasceAttraversate(c: Calendario, da: number, a: number, quanti = 20): { tutte: number; prime: { fascia: string; minuti: number }[] } {
  const inizi = Object.entries(c.fasce).sort((x, y) => x[1] - y[1])
  if (!inizi.length || a <= da) return { tutte: 0, prime: [] }
  const prime: { fascia: string; minuti: number }[] = []
  let tutte = 0
  for (let g = Math.floor(da / GIORNO); g <= Math.floor(a / GIORNO); g++) {
    if (g > Math.floor(da / GIORNO) + 2 && g < Math.floor(a / GIORNO) - 1) { tutte += inizi.length; continue } // in mezzo: tutte, senza elencarle
    for (const [f, h] of inizi) {
      const t = g * GIORNO + h * 60
      if (t > da && t <= a) { tutte++; if (prime.length < quanti) prime.push({ fascia: f, minuti: t }) }
    }
  }
  return { tutte, prime }
}

/** Una durata in parole: «2 g 3 h 15 min». */
export function scriviDurata(minuti: number): string {
  const m = Math.abs(Math.round(minuti))
  const parti = [[Math.floor(m / GIORNO), 'g'], [Math.floor((m % GIORNO) / 60), 'h'], [m % 60, 'min']].filter(([n]) => n).map(([n, u]) => `${n} ${u}`)
  return (minuti < 0 ? '−' : '') + (parti.join(' ') || '0 min')
}
