// FORME fra pagina e programma: ogni risposta è un risultato o un errore col suo codice.
import type { Risposta } from '../../../comune/src/risposta.ts'
import type { Scultura } from './ricetta.ts'

export type { Risposta }

/** Ciò che il programma offre alla pagina (window.scultura). */
export interface PortaScultura {
  azione<T = unknown>(nome: string, dati?: unknown): Promise<Risposta<T>>
  /** sceglie un file di ricetta (.json) e ne fa una scultura nuova; null se Nico annulla */
  scegliRicetta(): Promise<Risposta<Scultura | null>>
  /** una scultura nuova dal busto d'esempio che viaggia col programma */
  esempio(): Promise<Risposta<Scultura>>
}
