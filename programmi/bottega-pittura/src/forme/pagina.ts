// FORME fra pagina e programma: ogni risposta è un risultato o un errore col suo codice.
import type { CodiceErrore } from '../catalogo/errori.ts'
import type { RigaCatalogo } from './stile.ts'

export type Risposta<T> = { ok: true; valore: T } | { ok: false; codice: CodiceErrore; messaggio: string }

/** Ciò che il programma offre alla pagina (window.bottega). */
export interface PortaBottega {
  azione<T = unknown>(nome: string, dati?: unknown): Promise<Risposta<T>>
  /** sceglie una cartella-pacchetto e la fa entrare dalla porta */
  scegliPacchetto(): Promise<Risposta<{ riga: RigaCatalogo; giaDentro: boolean } | null>>
  /** i byte di un esempio dello stile in uso */
  esempio(codice: string, n: number): Promise<Risposta<Uint8Array>>
  /** apre in Esplora risorse la cartella dove i laboratori lasciano gli stili in arrivo */
  apriInArrivo(): Promise<Risposta<string>>
}
