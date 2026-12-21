// FORME fra pagina e programma: ogni risposta è un risultato o un errore col suo codice.
import type { Risposta } from '../../../comune/src/risposta.ts'
import type { RigaCatalogo } from './stile.ts'

export type { Risposta }

/** Ciò che il programma offre alla pagina (window.bottega). */
export interface PortaBottega {
  azione<T = unknown>(nome: string, dati?: unknown): Promise<Risposta<T>>
  /** sceglie una cartella-pacchetto e la fa entrare dalla porta */
  scegliPacchetto(): Promise<Risposta<{ riga: RigaCatalogo; giaDentro: boolean } | null>>
  /** i byte di un esempio dello stile in uso */
  esempio(codice: string, n: number): Promise<Risposta<Uint8Array>>
  /** apre in Esplora risorse la cartella dove i laboratori lasciano gli stili in arrivo */
  apriInArrivo(): Promise<Risposta<string>>
  /** apre uno stile in una scheda sua (o porta davanti quella che c'è già) */
  apriInScheda(codice: string): Promise<Risposta<boolean>>
  /** un'altra scheda ha cambiato catalogo o profili: si rilegge */
  suCambiato(f: () => void): void
}

/** La chiave di una scheda: «bottega» (il catalogo) o il codice di uno stile aperto da solo. */
export const CHIAVE_BOTTEGA = 'bottega'
export const CHIAVE_STILE = /^STL-\d{4}$/
