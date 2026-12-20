// FORME fra pagina e programma: ogni risposta è un risultato o un errore col suo codice.
import type { CodiceErrore } from '../archivio/errori.ts'
import type { Fascicolo, StatoCatena } from './fascicolo.ts'

export type Risposta<T> = { ok: true; valore: T } | { ok: false; codice: CodiceErrore; messaggio: string }

export interface ModelloAperto {
  fascicolo: Fascicolo; catena: StatoCatena[]; nome: string; contenuto: Uint8Array
  /** fascicolo appena creato */
  nuovo: boolean
  /** il modello era già nella libreria: il file scelto è rimasto dov'era */
  giaDentro: boolean
  /** voci arrivate dal .banco.json del cantiere che stava accanto al modello */
  importate: string[]
}

/** Ciò che il programma offre alla pagina (window.banco). */
export interface PortaBanco {
  azione<T = unknown>(nome: string, dati?: unknown): Promise<Risposta<T>>
  scegliModello(): Promise<Risposta<ModelloAperto | null>>
  riapri(codice: string): Promise<Risposta<ModelloAperto>>
  scegliAnalisi(codice: string): Promise<Risposta<{ importate: string[]; saltate: string[] } | null>>
}
