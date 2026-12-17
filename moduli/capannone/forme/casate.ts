// LE FORME DELLE CASATE E DELLE GENEALOGIE (capannone, motore politico tappa 3; regole decise da Nico il 17/12/2026):
// solo tipi. Entrano in condiviso/ quando il motore passa nel core (regola CA11).

export type Sesso = 'm' | 'f'
/** Casate maggiori (3 generazioni di avi) e minori (1), Nico 17/12 domanda 4. */
export type Rilievo = 'maggiore' | 'minore'
/** Da dove viene una casata: prima storia e lore, il seme solo per ciò che manca (Nico 17/12). */
export type OrigineCasata = 'storia' | 'lore' | 'seme'
/** L'ordine dei figli nella linea: il più vecchio, i maschi prima, le femmine prima (la parola la dà il pacchetto). */
export type RegolaLinea = 'assoluta' | 'maschile' | 'femminile'

/** Una persona viva che la storia o la lore mette in una casata (codice dell'anagrafe). */
export interface PersonaNota {
  codice: string
  sesso?: Sesso
  /** Anno di nascita rispetto all'inizio della campagna (−40 = quarant'anni prima). */
  anno?: number
  nome?: string
  genitori?: string[]
  coniuge?: string
}

/** Un avo che la storia o la lore conosce già: il seme genera solo gli altri. */
export interface AvoNoto {
  nome: string
  /** Il figlio (vivo o avo) di cui è genitore: così si sa dove sta nell'albero. */
  figlio: string
  sesso?: Sesso
  nato?: number
  morto?: number
  titolo?: string
  impresa?: string
  macchia?: string
}

/** Una casata come la danno storia o lore: ogni voce che manca la mette il seme. */
export interface CasataNota {
  origine: 'storia' | 'lore'
  codice?: string
  nome?: string
  rilievo?: Rilievo
  titolo?: string
  feudo?: string
  motto?: string
  colori?: string
  linea?: RegolaLinea
  capo?: string
  persone?: PersonaNota[]
  avi?: AvoNoto[]
}

/** Una casata com'è adesso, dal giornale. Il titolo lo tiene il capo della fazione. */
export interface Casata {
  codice: string
  nome: string
  area: string
  rilievo: Rilievo
  titolo: string
  feudo: string | null
  motto: string
  colori: string
  linea: RegolaLinea
  origine: OrigineCasata
  /** Il fatto «casata»: annullarlo annulla tutta la generazione (fazione, membri, albero). */
  fatto: string
  dal: number
}

/** Una persona nell'albero: viva (dall'anagrafe) o storica (un avo, solo sul giornale). */
export interface Ramo {
  persona: string
  nome: string | null
  sesso: Sesso
  nato: number
  morto: number | null
  storico: boolean
  casata: string | null
  genitori: string[]
  figli: string[]
  coniugi: string[]
  titolo: string | null
  impresa: string | null
  macchia: string | null
}

/** Il rango sociale (Nico 17/12 domanda 8: i titoli stanno sopra i ranghi dei mestieri; vince il più alto). */
export interface RangoSociale {
  rango: number
  perche: string
}
