// LE FORME DEL MOTORE POLITICO E DELLE FAZIONI (capannone, Nico 17/12/2026): solo tipi. Entrano in condiviso/ quando
// il motore passa nel core (regola CA11).

/** Il rango di una persona in una fazione, dal più alto. Il capo è uno solo. */
export type Rango = 'capo' | 'dignitario' | 'membro' | 'affiliato'

/** Quanto la fazione si mostra: pubblica (tutti sanno che c'è), discreta (la sa chi la incontra), segreta (solo i membri). */
export type Segretezza = 'pubblica' | 'discreta' | 'segreta'

/** Una fazione nuova: il codice fisso (FZ-…) lo dà chi la crea, da storia e lore o dal seme. */
export interface FazioneNuova {
  codice: string
  nome: string
  /** Parola del pacchetto gioco (casata, governo, gilda, culto, banda…): il motore non la interpreta. */
  tipo: string
  segretezza?: Segretezza
  /** Il codice del luogo della sede. */
  sede?: string
}

/** Una fazione com'è adesso, dal giornale. */
export interface Fazione {
  codice: string
  nome: string
  tipo: string
  segretezza: Segretezza
  sede: string | null
  /** Il fatto che l'ha fatta nascere (FT-…). */
  fatto: string
  dal: number
}

/** Una persona dentro una fazione. */
export interface Membro {
  persona: string
  fazione: string
  rango: Rango
  /** Il fatto «legame» che la tiene dentro: annullarlo la toglie. */
  fatto: string
  dal: number
}

/** Quello che i giocatori vedono di una fazione (Nico 17/12, domanda 7): solo ciò che conoscono. */
export interface FazionePerGiocatori {
  codice: string
  nome: string
  tipo: string
  /** La parola del gradino della fazione verso quella persona, mai i punti. */
  gradino: string
  /** Il rango, se la persona ne fa parte. */
  rango: Rango | null
}

/** I valori delle regole del motore (chiavi della matrioska, «blocco.voce»). */
export type ValoriPolitica = Record<string, unknown>
