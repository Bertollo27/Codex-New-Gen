// GLI SCENARI DEL BANCO: una ricetta più un seme danno sempre lo stesso villaggio. Le persone nascono nell'anagrafe del
// core (entita.crea, dalla porta) e il banco tiene accanto la sua chiave fissa (P-0001…), perché i codici dell'anagrafe
// sono casuali: impronte e semi del banco usano solo le chiavi fisse. Quando il Dado del Codex darà la popolazione con
// le relazioni di partenza, questa ricetta provvisoria lascia il posto alla sua.

import { chiama, type Contesto } from '../../../server/porta.ts'
import type { Giornale } from '../motori/giornale/giornale.ts'
import { dado, figlio } from './seme.ts'

export interface Ricetta {
  nome: string
  abitanti: number
  /** Quote dei mestieri (pesi, non percentuali). */
  mestieri: Record<string, number>
  /** Persone per famiglia, da e a. */
  famiglia: [number, number]
}

export interface Persona { chiave: string; codice: string; famiglia: string; mestiere: string; eta: number }
export interface Mondo {
  campagna: string; seme: number; ricetta: Ricetta; luogo: string; persone: Persona[]
  /** Il giornale dei fatti condiviso del giro: lo apre gira(), i motori lo leggono e ci scrivono, nessuno lo chiude. */
  giornale?: Giornale
}

const MESTIERI = { contadino: 40, artigiano: 15, mercante: 8, servo: 12, guardia: 6, oste: 3, sacerdote: 2, pescatore: 10, bracciante: 14 }

/** Le quattro taglie dello stesso scenario (proposta del 17/12). */
export const SCALE: Record<string, Ricetta> = Object.fromEntries([50, 500, 5000, 50000].map((n) => [String(n), {
  nome: `villaggio-${n}`, abitanti: n, mestieri: MESTIERI, famiglia: [1, 6] as [number, number],
}]))

/** Fa nascere il mondo della ricetta nella campagna indicata. Stesso seme = stesse persone, famiglie e mestieri. */
export function nasce(ctx: Contesto, campagna: string, ricetta: Ricetta, seme: number): Mondo {
  if (!Number.isInteger(ricetta.abitanti) || ricetta.abitanti < 1) throw new Error('La ricetta vuole almeno un abitante')
  const luogo = chiama<{ codice: string }>(ctx, 'entita.crea', { campagna, tipo: 'luogo', nome: ricetta.nome }).codice
  const nomi = Object.keys(ricetta.mestieri).sort()
  const pesi = nomi.map((m) => ricetta.mestieri[m])
  const persone: Persona[] = []
  let f = 0
  while (persone.length < ricetta.abitanti) {
    const fam = `F-${String(++f).padStart(5, '0')}`
    const d = dado(figlio(seme, fam))
    const quanti = Math.min(d.intero(ricetta.famiglia[0], ricetta.famiglia[1]), ricetta.abitanti - persone.length)
    for (let i = 0; i < quanti; i++) {
      const chiave = `P-${String(persone.length + 1).padStart(5, '0')}`
      const p = dado(figlio(seme, chiave))
      const codice = chiama<{ codice: string }>(ctx, 'entita.crea', { campagna, tipo: 'png', nome: chiave, dentro: luogo }).codice
      persone.push({ chiave, codice, famiglia: fam, mestiere: p.scegli(nomi, pesi), eta: p.intero(1, 80) })
    }
  }
  return { campagna, seme, ricetta, luogo, persone }
}
