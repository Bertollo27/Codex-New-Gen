// IL RAPPORTO DEL BANCO: confronta le misure con gli obiettivi, scrive il testo da leggere e una riga di esito in
// esiti/AAAA-MM-GG.jsonl (accordo col reparto Collaudo del 17/12: campi vicini a quelli del registro delle lentezze,
// ma file a parte, perché il registro è del core e tiene solo le attese oltre soglia).

import { appendFileSync, mkdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Rapporto } from './giro.ts'

interface Obiettivo { voce: 'scatto' | 'giorno' | 'mese'; abitanti: number; misura?: 'p95' | 'medio'; ms: number; cosa: string }
export interface Confronto { voce: string; cosa: string; ms: number; obiettivo: number; stimato: boolean; verde: boolean }

const SCATTI: Record<string, number> = { giorno: 96, mese: 2880 }

export function obiettivi(): Obiettivo[] {
  return JSON.parse(readFileSync(join(import.meta.dirname, 'obiettivi.json'), 'utf8')).obiettivi
}

/** La somma più alta di «quanti» giorni di fila. */
function peggiore(giorni: number[], quanti: number): number {
  let somma = giorni.slice(0, quanti).reduce((a, b) => a + b, 0), max = somma
  for (let i = quanti; i < giorni.length; i++) { somma += giorni[i] - giorni[i - quanti]; max = Math.max(max, somma) }
  return max
}

/** Gli obiettivi che valgono per questo giro (stessa taglia di villaggio), con la misura e se è verde. */
export function confronta(r: Rapporto, elenco = obiettivi()): Confronto[] {
  return elenco.filter((o) => o.abitanti === r.abitanti && r.scatti > 0 && r.minuti === 15).map((o) => {
    const n = SCATTI[o.voce]
    const stimato = !!n && r.scatti < n
    // Giorno e mese sono i PEGGIORI del giro (il costo può crescere con la storia); se il giro è più corto si stimano.
    const ms = o.voce === 'scatto' ? r.scatto[o.misura ?? 'p95'] : stimato ? r.scatto.medio * n : peggiore(r.giorni, n / 96)
    const v = Math.round(ms * 10) / 10
    return { voce: o.voce, cosa: o.cosa, ms: v, obiettivo: o.ms, stimato, verde: v <= o.ms }
  })
}

/** Il rapporto da leggere, in italiano semplice. */
export function testo(r: Rapporto, c: Confronto[]): string {
  const righe = [
    `Banco dei motori · ${r.scenario} · ${r.abitanti} PNG · seme ${r.codiceMondo} · ${r.scatti} scatti da ${r.minuti} minuti`,
    `Motori: ${r.motori.length ? r.motori.join(', ') : 'nessuno (solo tempo)'} · nascita del mondo ${r.nascitaMs} ms`,
    `Scatto: medio ${r.scatto.medio} ms · p95 ${r.scatto.p95} ms · massimo ${r.scatto.massimo} ms · totale ${r.scatto.totale} ms`,
    ...(r.giorni.length > 1 ? [`Giorni: 1° ${r.giorni[0]} ms · a metà ${r.giorni[Math.floor(r.giorni.length / 2)]} ms · ultimo ${r.giorni.at(-1)} ms · peggiore ${Math.max(...r.giorni)} ms (giorno ${r.giorni.indexOf(Math.max(...r.giorni)) + 1})`] : []),
    ...(r.walKB?.length ? [`WAL del giornale a fine giorno: massimo ${Math.max(...r.walKB)} KB · ultimo ${r.walKB.at(-1)} KB`] : []),
    ...(r.sondeMs ? [`Sonde (fuori dagli scatti, non negli obiettivi): totale ${Object.values(r.sondeMs).reduce((x, y) => x + y, 0)} ms · ${Object.entries(r.sondeMs).map(([id, ms]) => `${id} ${ms}`).join(' · ')}`] : []),
    ...Object.entries(r.perMotore).map(([id, t]) => {
      const g = r.giorniPerMotore?.[id] ?? []
      const crescita = g.length > 1 ? ` · giorno 1° ${g[0]} → ultimo ${g.at(-1)} ms` : ''
      return `  ${id}: medio ${t.medio} ms · p95 ${t.p95} ms · massimo ${t.massimo} ms · totale ${t.totale} ms${crescita}`
    }),
    `Memoria: ${r.memoriaMB.inizio} → ${r.memoriaMB.massima} MB (fine ${r.memoriaMB.fine}) · file su disco ${r.pesoKB} KB · impronta ${r.impronta}`,
    ...c.map((x) => `${x.verde ? 'VERDE' : 'ROSSO'} ${x.voce}: ${x.ms} ms su ${x.obiettivo} ms${x.stimato ? ' (stimato dallo scatto medio)' : ''} · ${x.cosa}`),
    r.problemi.length ? `Sonde: ${r.problemi.length} problemi` : 'Sonde: tutte verdi',
    ...r.problemi.slice(0, 20).map((p) => `  scatto ${p.scatto} · ${p.sonda} (${p.famiglia}): ${p.problema}`),
  ]
  for (const [motore, d] of Object.entries(r.distribuzioni)) {
    for (const [nome, fasce] of Object.entries(d)) righe.push(`  ${motore}.${nome}: ${Object.entries(fasce).map(([k, v]) => `${k} ${v}`).join(' · ')}`)
  }
  return righe.join('\n')
}

/** Aggiunge la riga di esito del giro al file del giorno. */
export function scriviEsito(r: Rapporto, c: Confronto[], cartella = join(import.meta.dirname, 'esiti'), adesso = new Date()): string {
  mkdirSync(cartella, { recursive: true })
  const file = join(cartella, `${adesso.toISOString().slice(0, 10)}.jsonl`)
  const riga = {
    cosa: `banco ${r.scenario} ${r.motori.join('+') || 'tempo'}`, durataMs: Math.round(r.scatto.totale), quando: adesso.toISOString(),
    png: r.abitanti, scatti: r.scatti, giorniMs: r.giorni, giorniPerMotore: r.giorniPerMotore, sondeMs: r.sondeMs, walKB: r.walKB, scattoMedioMs: r.scatto.medio, scattoP95Ms: r.scatto.p95, nascitaMs: r.nascitaMs,
    memoriaMB: r.memoriaMB.massima, pesoKB: r.pesoKB, seme: r.codiceMondo, impronta: r.impronta,
    sondeFallite: r.problemi.length, obiettivi: c.map((x) => ({ voce: x.voce, ms: x.ms, obiettivo: x.obiettivo, verde: x.verde, stimato: x.stimato })),
  }
  appendFileSync(file, `${JSON.stringify(riga)}\n`)
  return file
}
