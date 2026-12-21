// FORME fra pagina e programma: ogni risposta è un risultato o un errore col suo codice (forma comune).
import type { Risposta } from '../../../comune/src/risposta.ts'
import type { Fascicolo, StatoCatena, VoceSalvata } from './fascicolo.ts'
import type { ScheletroFoto } from '../scheletro/forme.ts'
import type { StatoRic, StatoScansione } from '../riconoscitore/lavoro.ts'
import type { RigaRiferimento } from '../bambola/riferimenti.ts'
import type { GruppoProposta } from '../colore/gruppo.ts'

export type { Risposta }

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
  /** foto del modello attorno al davanti (base = angolo della tua vista, o null per sceglierlo da sé) e scheletro salvato */
  scheletroFoto(codice: string, base?: number): Promise<Risposta<{ scheletro: ScheletroFoto; voce: VoceSalvata; catena: StatoCatena[] }>>
  /** pelle e vestito dal riconoscitore a zone: «avvia» fa le foto che mancano e chiede il lavoro; senza, guarda solo se ha risposto */
  pelleVestito(codice: string, avvia: boolean): Promise<Risposta<StatoRic>>
  /** 📥 sceglie un file RIF, lo controlla e lo copia fra le bambole del Banco (null se Nico annulla) */
  portaBambola(): Promise<Risposta<RigaRiferimento | null>>
  /** 🧠 Completa: il campione (un byte per triangolo, base64) al riconoscitore; poi l'esito, copertura null finché lavora */
  completa(codice: string, campione: string): Promise<Risposta<{ lavoro: string; campione: number }>>
  esitoCompleta(codice: string, lavoro: string): Promise<Risposta<{ copertura: string | null }>>
  /** 🔍 scansione a pezzi dal riconoscitore: «avvia» chiede il lavoro se non c'è; senza, guarda solo se ha risposto */
  scansione(codice: string, nfacce: number, avvia: boolean): Promise<Risposta<StatoScansione>>
  /** 🧩 proposte sul gruppo: i suoi triangoli (base64) al riconoscitore; poi l'esito, proposta null finché lavora */
  gruppo(codice: string, nome: string, gruppo: string, nfacce: number): Promise<Risposta<{ lavoro: string; nota?: string }>>
  esitoGruppo(codice: string, lavoro: string): Promise<Risposta<{ proposta: GruppoProposta | null }>>
}
