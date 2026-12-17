// IL REGISTRO DELLE LENTEZZE (Nico 16-17/12/2026): ogni attesa che supera la soglia d'avviso del suo tipo scrive una
// riga; il registro tiene gli ultimi 30 giorni ed è la lista di lavoro del giro di miglioramento (classifica dei pezzi
// più lenti). Le soglie le decide il server, le pagine le leggono (azione lentezza.soglie): mai un doppione.
// Forma di una riga: condiviso/schemi/lentezza.schema.json. Si scrive solo oltre soglia, quindi pesa pochissimo.
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { Errore } from '../../condiviso/errori.ts'
import type { Lentezza, TipoAttesa, VoceLentezze } from '../../condiviso/attesa.ts'

/** Oltre queste soglie un'attesa è lenta: sigillo ambra e una riga nel registro. Si tarano coi numeri veri. */
export const SOGLIE_AVVISO_MS: Readonly<Record<TipoAttesa, number>> = { azione: 2000, anteprima: 5000, grosso: 20000 }
export const GIORNI_TENUTI = 30
export const RIGHE_MASSIME = 5000
const DURATA_MASSIMA_MS = 3_600_000
const DISPOSITIVI = ['pc', 'telefono'] as const

const fileDi = (dati: string) => join(dati, 'registro', 'lentezze.jsonl')
const sbagliata = (perche: string) => new Errore(`Lentezza non valida: ${perche}`, 'NG-0004')

/** Controlla una lentezza in arrivo dalle pagine (forma dello schema); «quando» lo scrive il server. Pura. */
export function convalida(x: unknown, adesso: Date): Lentezza {
  if (!x || typeof x !== 'object') throw sbagliata('mancano i dati')
  const { cosa, tipo, durataMs, dispositivo, ...altro } = x as Record<string, unknown>
  if (Object.keys(altro).length) throw sbagliata(`campi in più (${Object.keys(altro).join(', ')})`)
  if (typeof cosa !== 'string' || !cosa.trim() || cosa.length > 120 || /[\r\n]/.test(cosa)) throw sbagliata('«cosa» deve essere un testo di una riga, fino a 120 caratteri')
  if (typeof tipo !== 'string' || !(tipo in SOGLIE_AVVISO_MS)) throw sbagliata(`«tipo» deve essere ${Object.keys(SOGLIE_AVVISO_MS).join(', ')}`)
  if (typeof durataMs !== 'number' || !Number.isInteger(durataMs) || durataMs < 0 || durataMs > DURATA_MASSIMA_MS) throw sbagliata('«durataMs» deve essere un intero fra 0 e 3 600 000')
  if (!DISPOSITIVI.includes(dispositivo as typeof DISPOSITIVI[number])) throw sbagliata('«dispositivo» deve essere pc o telefono')
  return { cosa: cosa.trim(), tipo: tipo as TipoAttesa, durataMs, dispositivo: dispositivo as Lentezza['dispositivo'], quando: adesso.toISOString() }
}

/** Le righe ancora da tenere: degli ultimi 30 giorni, al massimo RIGHE_MASSIME, le più recenti. Pura. */
export function daTenere(righe: Lentezza[], adesso: Date): Lentezza[] {
  const limite = adesso.getTime() - GIORNI_TENUTI * 86_400_000
  return righe.filter((r) => Date.parse(r.quando) >= limite).slice(-RIGHE_MASSIME)
}

/** La classifica dei pezzi più lenti: prima chi fa perdere più tempo (volte × mediana). Pura. */
export function classifica(righe: Lentezza[], quanti = 10): VoceLentezze[] {
  const gruppi = new Map<string, Lentezza[]>()
  for (const r of righe) { const k = `${r.tipo} ${r.cosa}`; gruppi.set(k, [...(gruppi.get(k) ?? []), r]) }
  return [...gruppi.values()].map((g) => {
    const d = g.map((r) => r.durataMs).sort((a, b) => a - b)
    return { cosa: g[0].cosa, tipo: g[0].tipo, volte: g.length, medianaMs: d[Math.floor((d.length - 1) / 2)], massimoMs: d[d.length - 1], ultima: g.map((r) => r.quando).sort().at(-1)! }
  }).sort((a, b) => b.volte * b.medianaMs - a.volte * a.medianaMs || a.cosa.localeCompare(b.cosa)).slice(0, quanti)
}

/** Le righe del registro, già potate. Una riga rovinata si salta (è un registro, non un dato del mondo). */
export function leggi(dati: string, adesso = new Date()): Lentezza[] {
  const f = fileDi(dati)
  if (!existsSync(f)) return []
  const righe = readFileSync(f, 'utf8').split('\n').filter(Boolean).flatMap((t) => {
    try {
      const { quando, ...resto } = JSON.parse(t) as Record<string, unknown>
      const d = new Date(String(quando))
      return Number.isNaN(d.getTime()) ? [] : [convalida(resto, d)]
    } catch { return [] /* riga rovinata (scrittura interrotta): si salta */ }
  })
  return daTenere(righe, adesso)
}

/** Segna un'attesa finita: la scrive solo se ha superato la soglia del suo tipo. */
export function segna(dati: string, x: unknown, adesso = new Date()): { segnata: boolean } {
  const l = convalida(x, adesso)
  if (l.durataMs < SOGLIE_AVVISO_MS[l.tipo]) return { segnata: false }
  const f = fileDi(dati)
  mkdirSync(join(dati, 'registro'), { recursive: true })
  appendFileSync(f, JSON.stringify(l) + '\n')
  const tenute = leggi(dati, adesso)
  if (tenute.length < readFileSync(f, 'utf8').split('\n').filter(Boolean).length) writeFileSync(f, tenute.map((r) => JSON.stringify(r) + '\n').join(''))
  return { segnata: true }
}
