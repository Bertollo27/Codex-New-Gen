// Il registro delle simulazioni del modulo Mondo 3D (vedi indice.ts).

export interface Simulazione { nome: string; area: string; descrizione: string; esegui: (dati: Record<string, unknown>) => unknown }

const SIMULATE = new Map<string, Simulazione>()

export function simula(s: Simulazione) { SIMULATE.set(s.nome, s) }
export const simulata = (nome: string) => SIMULATE.has(nome)
export function eseguiSimulata(nome: string, dati?: unknown): unknown {
  const s = SIMULATE.get(nome)
  if (!s) throw new Error(`Azione sconosciuta: ${nome}`)
  // una copia: la pagina non tiene in mano gli oggetti della simulazione (come col back, che manda JSON)
  return structuredClone(s.esegui(dati && typeof dati === 'object' ? dati as Record<string, unknown> : {}))
}
export const catalogoSimulato = () => [...SIMULATE.values()].map(({ nome, area, descrizione }) => ({ nome, area, descrizione, simulata: true }))
