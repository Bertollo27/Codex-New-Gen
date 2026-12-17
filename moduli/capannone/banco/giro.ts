// IL GIRO DEL MONDO del banco: fa nascere lo scenario, poi a ogni scatto fa passare il tempo dal core (tempo.scorri,
// dalla porta) e fa agire i motori in ordine fisso, misurando ognuno; dopo ogni scatto legge le sonde. Non scrive
// niente oltre alla campagna di prova: il rapporto lo scrive rapporto.ts.

import { statSync } from 'node:fs'
import { join } from 'node:path'
import { chiama, type Contesto } from '../../../server/porta.ts'
import { Giornale, fileDelGiornale, type OpzioniGiornale } from '../motori/giornale/giornale.ts'
import type { MotoreBanco } from './motore.ts'
import { nasce, type Ricetta } from './scenario.ts'
import { codiceDelMondo, figlio, impronta } from './seme.ts'

export interface Opzioni { dati: string; campagna: string; ricetta: Ricetta; seme: number; scatti: number; minuti?: number; motori: MotoreBanco[]; giornale?: OpzioniGiornale }
export interface Tempi { totale: number; medio: number; p95: number; massimo: number }
export interface Problema { sonda: string; famiglia: string; scatto: number; problema: string }
export interface Rapporto {
  scenario: string; abitanti: number; seme: number; codiceMondo: string; scatti: number; minuti: number; motori: string[]
  nascitaMs: number; scatto: Tempi; perMotore: Record<string, Tempi>
  /** Millisecondi di ogni motore giorno per giorno: dice chi cresce con la storia. */
  giorniPerMotore: Record<string, number[]>
  /** Millisecondi spesi dalle sonde di ogni motore (fuori dagli scatti: non contano negli obiettivi, ma allungano il giro). */
  sondeMs: Record<string, number>
  /** Il tempo di ogni giorno intero di gioco (96 scatti da 15 minuti), in ms: mostra se il costo cresce con la storia. */
  giorni: number[]
  /** Il file -wal del giornale a fine di ogni giorno, in KB: dice se i picchi sul disco vengono dal suo scarico. */
  walKB: number[]
  memoriaMB: { inizio: number; massima: number; fine: number }; pesoKB: number
  problemi: Problema[]; impronta: string; distribuzioni: Record<string, Record<string, Record<string, number>>>
}

const MB = (b: number) => Math.round((b / 1_048_576) * 10) / 10
const tempi = (v: number[]): Tempi => {
  if (!v.length) return { totale: 0, medio: 0, p95: 0, massimo: 0 }
  const o = [...v].sort((a, b) => a - b)
  const r = (x: number) => Math.round(x * 100) / 100
  const totale = v.reduce((a, b) => a + b, 0)
  return { totale: r(totale), medio: r(totale / v.length), p95: r(o[Math.min(o.length - 1, Math.floor(o.length * 0.95))]), massimo: r(o.at(-1)!) }
}
/** Il peso su disco della prova: file della campagna e file del capannone (giornale e motori in prova), WAL compreso. */
function peso(dati: string, campagna: string): number {
  let b = 0
  for (const f of [join(dati, 'campagne', `${campagna}.codex`), join(dati, 'capannone', `${campagna}.db`)]) {
    for (const x of [f, `${f}-wal`]) { try { b += statSync(x).size } catch { /* il file -wal (o del capannone) c'è solo a volte */ } }
  }
  return Math.round(b / 1024)
}

function perGiorno(scatti: number[], quanti: number): number[] {
  const g: number[] = []
  for (let i = 0; i + quanti <= scatti.length; i += quanti) g.push(Math.round(scatti.slice(i, i + quanti).reduce((a, b) => a + b, 0)))
  return g
}

/** Un giro completo: nascita, scatti, sonde, misure. Al primo problema di una sonda il giro continua e lo annota. */
export function gira(o: Opzioni): Rapporto {
  const ctx: Contesto = { dati: o.dati }
  const minuti = o.minuti ?? 15
  // il paese di prova (il carico) gira per primo, così ogni motore trova i fatti dello scatto
  o = { ...o, motori: [...o.motori.filter((m) => m.id === 'paese'), ...o.motori.filter((m) => m.id !== 'paese')] }
  const ids = o.motori.map((m) => m.id)
  if (new Set(ids).size !== ids.length) throw new Error('Due motori con lo stesso id nel banco')
  const mem0 = process.memoryUsage().heapUsed
  let memMax = mem0
  const t0 = performance.now()
  const mondo = nasce(ctx, o.campagna, o.ricetta, o.seme)
  // un giornale solo per tutto il giro: il paese ci scrive il carico, i motori lo leggono (passo 6, «tutto insieme»)
  mondo.giornale = new Giornale(fileDelGiornale(o.dati, o.campagna), o.giornale)
  const walKB: number[] = []
  const wal = () => { try { return Math.round(statSync(`${fileDelGiornale(o.dati, o.campagna)}-wal`).size / 1024) } catch { return 0 } }
  for (const m of o.motori) m.prepara(ctx, mondo, figlio(o.seme, `motore/${m.id}`))
  const nascitaMs = Math.round(performance.now() - t0)
  const perScatto: number[] = []
  const per: Record<string, number[]> = { tempo: [], ...Object.fromEntries(ids.map((id) => [id, []])) }
  // il tempo degli ascoltatori non è di chi scrive: si toglie al motore che scrive e va alla riga «ascolto <chi>»
  const g = mondo.giornale
  const ascoltato = () => Object.values(g.tempiAscolto()).reduce((x, y) => x + y, 0)
  const problemi: Problema[] = []
  const sondeMs: Record<string, number> = {}
  for (let n = 1; n <= o.scatti; n++) {
    const inizio = performance.now()
    const prima = g.tempiAscolto()
    const p = chiama<{ da: { minuti: number }; a: { minuti: number } }>(ctx, 'tempo.scorri', { campagna: o.campagna, minuti, genere: 'libero', motivo: 'banco' })
    per.tempo.push(performance.now() - inizio)
    for (const m of o.motori) {
      const t = performance.now(), a0 = ascoltato()
      m.scatto(ctx, { numero: n, da: p.da.minuti, a: p.a.minuti })
      per[m.id].push(performance.now() - t - (ascoltato() - a0))
    }
    for (const [chi, ms] of Object.entries(g.tempiAscolto())) (per[`ascolto ${chi}`] ??= Array(n - 1).fill(0)).push(ms - (prima[chi] ?? 0))
    perScatto.push(performance.now() - inizio)
    for (const m of o.motori) {
      const t = performance.now()
      for (const s of m.sonde()) {
        const esito = s.controlla()
        if (esito) problemi.push({ sonda: `${m.id}.${s.id}`, famiglia: s.famiglia, scatto: n, problema: esito })
      }
      sondeMs[m.id] = (sondeMs[m.id] ?? 0) + performance.now() - t
    }
    if (n % 96 === 0) walKB.push(wal())
    if (n % 96 === 0 || n === o.scatti) memMax = Math.max(memMax, process.memoryUsage().heapUsed)
  }
  const stato = o.motori.map((m) => `${m.id}\n${m.stato()}`).join('\n')
  const distribuzioni = Object.fromEntries(o.motori.filter((m) => m.distribuzioni).map((m) => [m.id, m.distribuzioni!()]))
  for (const m of o.motori) m.fine?.()
  mondo.giornale.chiudi()
  return {
    scenario: o.ricetta.nome, abitanti: mondo.persone.length, seme: o.seme, codiceMondo: codiceDelMondo(o.seme), scatti: o.scatti, minuti, motori: ids,
    nascitaMs, scatto: tempi(perScatto), giorni: perGiorno(perScatto, Math.round(1440 / minuti)), walKB, perMotore: Object.fromEntries(Object.entries(per).map(([k, v]) => [k, tempi(v)])),
    sondeMs: Object.fromEntries(Object.entries(sondeMs).map(([k, v]) => [k, Math.round(v)])),
    giorniPerMotore: Object.fromEntries(Object.entries(per).map(([k, v]) => [k, perGiorno(v, Math.round(1440 / minuti))])),
    memoriaMB: { inizio: MB(mem0), massima: MB(memMax), fine: MB(process.memoryUsage().heapUsed) }, pesoKB: peso(o.dati, o.campagna),
    problemi, impronta: impronta(`${mondo.persone.map((x) => `${x.chiave}:${x.famiglia}:${x.mestiere}:${x.eta}`).join('|')}\n${stato}`).toString(16).padStart(8, '0'),
    distribuzioni,
  }
}
