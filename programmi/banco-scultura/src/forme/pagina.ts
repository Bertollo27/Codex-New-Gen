// FORME fra pagina e programma: ogni risposta è un risultato o un errore col suo codice.
import type { Risposta } from '../../../comune/src/risposta.ts'
import type { Scultura } from './ricetta.ts'
import type { ModelloTavolo } from '../laboratorio/tavolo.ts'

export type { Risposta }

/** Ciò che il programma offre alla pagina (window.scultura). */
export interface PortaScultura {
  azione<T = unknown>(nome: string, dati?: unknown): Promise<Risposta<T>>
  /** sceglie un file di ricetta (.json) e ne fa una scultura nuova; null se Nico annulla */
  scegliRicetta(): Promise<Risposta<Scultura | null>>
  /** una scultura nuova dal busto d'esempio che viaggia col programma */
  esempio(): Promise<Risposta<Scultura>>
  /** sceglie uno o più file (.glb .gltf .obj .stl) e li mette sul tavolo come un modello; null se Nico annulla */
  importa(tavolo: string): Promise<Risposta<ModelloTavolo | null>>
  /** sceglie una cartella di modelli studio e la ricorda (dà tutte le cartelle); null se Nico annulla */
  cartellaStudio(): Promise<Risposta<string[] | null>>
  /** apre un'altra finestra del banco, col suo tavolo (come una scheda nuova del browser) */
  nuovaFinestra(): Promise<Risposta<string>>
  /** apre (o porta davanti) la finestra di un tavolo che c'è già */
  apriTavolo(tavolo: string): Promise<Risposta<string>>
  /** ciò che arriva dal programma senza che la pagina lo chieda (lavoro di Claude dalla porta) */
  suEvento(f: (x: EventoPagina) => void): void
}

/** Dal programma alla pagina: «aggiorna» = rileggi tavolo e scultura; «vista» = girati così (per una foto). */
export type EventoPagina = { tipo: 'aggiorna' } | { tipo: 'vista'; vista: string }
