// LE FORME DEL MOTORE DEL MERCATO (capannone, filone D): solo tipi. Entrano in condiviso/ quando il motore passa nel
// core (regola CA11).

/** Una merce del listino. Il listino lo dà il pacchetto del gioco: il motore non conosce nessun gioco. */
export interface Merce {
  /** Il codice fisso della merce nel pacchetto o nella campagna. */
  codice: string
  nome: string
  /** Il prezzo del manuale nella moneta di conto del pacchetto (null = non si compra). */
  prezzo: number | null
  /** La rarità come posizione nella scala del pacchetto: 0 = la più comune. */
  grado: number
  /** La categoria del pacchetto (es. «arma», «attrezzo»), serve ai segni di lore. */
  categoria?: string
}

/** Cosa sa il mercato di un luogo: quanti abitanti e cosa abbonda o scarseggia (segni di lore). Si eredita dai luoghi sopra. */
export interface Piazza {
  abitanti?: number
  abbonda?: string[]
  scarseggia?: string[]
}

export type Disponibile = 'si' | 'su richiesta' | 'no'

/** Le scorte di una merce in un luogo (solo con le scorte accese). */
export interface StatoScorta { classe: number; normale: number; scorta: number; rapporto: number; fattore: number }

/** La risposta di sempre: cosa si trova qui e a che prezzo, con il perché in parole semplici. */
export interface Offerta {
  merce: string
  nome: string
  disponibile: Disponibile
  /** Nella moneta di conto, arrotondato al centesimo; null = non ha prezzo. */
  prezzo: number | null
  perche: string[]
  scorta?: StatoScorta
}

/** Uno scambio: quantità positiva = i PG (o chiunque) comprano, negativa = vendono al mercato. */
export interface Scambio {
  luogo: string
  merce: string
  quantita: number
  /** Chi compra o vende (codici fissi), almeno uno. */
  chi: string[]
  /** Il mercante o la bottega dall'altra parte, se c'è. */
  con?: string[]
  /** Minuti dall'inizio della campagna. */
  quando: number
  origine: 'gioco' | 'master' | 'banco' | 'motore'
  /** La Mano del master: compra anche ciò che qui non c'è o è finito (il master non è mai bloccato). */
  forza?: boolean
}

export interface EsitoScambio {
  fatto: string; merce: string; quantita: number; totale: number; prezzoMedio: number; scortaPrima: number | null; scortaDopo: number | null
  /** Il prezzo dell'offerta prima e dopo lo scambio (con le scorte cambia). */
  prezzoPrima: number | null; prezzoDopo: number | null
  /** Il grado di mercante usato, lo sconto avuto comprando e la parte del prezzo presa vendendo (1 = comprando). */
  grado: number; sconto: number; quota: number
}
