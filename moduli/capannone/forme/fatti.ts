// LE FORME DEL GIORNALE DEI FATTI (capannone, Nico 17/12/2026): solo tipi. Entrano in condiviso/ quando il giornale
// passa nel core (regola CA11).

/** Quanto pesa un fatto (motore delle relazioni, Nico 11/12: lieve ±5, serio ±15, enorme ±40). */
export type Gravita = 'lieve' | 'serio' | 'enorme'

/** Chi ha scritto il fatto: un motore, il master (Mano del master), il gioco al tavolo o il banco di prova. */
export type Origine = 'motore' | 'master' | 'gioco' | 'banco'

/** Un fatto da scrivere sul giornale. Le persone si nominano col loro codice fisso. */
export interface FattoNuovo {
  /** Il genere dal catalogo dei fatti del pacchetto (es. «offesa», «lavoro», «furto»). */
  genere: string
  /** Chi ha fatto la cosa: almeno uno. */
  chi: string[]
  /** A chi l'ha fatta (può mancare). */
  a?: string[]
  /** Chi l'ha vista: lo sa subito. */
  testimoni?: string[]
  /** Il codice del luogo. */
  dove?: string
  /** Minuti dall'inizio della campagna (orologio del motore del tempo). */
  quando: number
  gravita?: Gravita
  /** Segreto: lo sa solo chi l'ha fatto e chi l'ha visto, non chi l'ha subito. */
  segreto?: boolean
  origine: Origine
  /** L'id del motore o del pezzo che l'ha scritto. */
  da: string
  /** I dettagli propri del genere (qualità del lavoro, merce, prezzo…), valori semplici. */
  dati?: Record<string, string | number | boolean>
}

/** Un fatto scritto: ha il suo codice fisso (FT-1, FT-2…, in ordine di scrittura). */
export interface Fatto extends Required<Omit<FattoNuovo, 'dove' | 'gravita' | 'dati'>> {
  codice: string
  dove: string | null
  gravita: Gravita | null
  dati: Record<string, string | number | boolean>
  annullato: boolean
}

/** Cosa cercare sul giornale. Tutti i campi sono facoltativi e si sommano. */
export interface FiltroFatti {
  generi?: string[]
  /** Una persona, in qualunque ruolo (chi, a, testimone) o solo in quello indicato. */
  persona?: string
  ruolo?: 'chi' | 'a' | 'testimone'
  /** Dal minuto (compreso) al minuto (escluso). */
  dal?: number
  al?: number
  /** Anche gli annullati (di base no). */
  annullati?: boolean
  /** Al massimo quanti, i più recenti per primi (di base 1000). */
  limite?: number
}

/** Un fatto in forma leggera, senza dati né luogo: per scorrere tanti fatti di una persona e poi prendere interi solo
 * quelli che servono con Giornale.fatti(codici). */
export interface FattoLeggero {
  codice: string
  genere: string
  quando: number
  gravita: Gravita | null
  segreto: boolean
  da: string
  chi: string[]
  a: string[]
  testimoni: string[]
}

/** Perché qualcuno conosce un fatto: «fatto», «visto», «subito», oppure il motore che gliel'ha fatto sapere (es. «voci»). */
export type Fonte = string
