// LE FORME DELL'INFLUENZA SULLE AREE (capannone, motore politico tappa 4): solo tipi. Entrano in condiviso/ quando il
// motore passa nel core (regola CA11).

/** L'influenza di una fazione su un'area, 0-100. «propria» = scritta sull'area; altrimenti ereditata dall'area madre. */
export interface Influenza {
  fazione: string
  area: string
  valore: number
  propria: boolean
}

/** Chi controlla un'area: una fazione sopra la soglia con margine sulla seconda; altrimenti contesa (o libera). */
export interface Controllo {
  area: string
  stato: 'controllata' | 'contesa' | 'libera'
  fazione: string | null
  valore: number
  /** Punti sopra la seconda fazione. */
  margine: number
}

/** Quello che vede un giocatore di un'area (Nico 17/12, domanda 7): chi la controlla se conosce la fazione, mai numeri. */
export interface ControlloPerGiocatori {
  area: string
  stato: 'controllata' | 'contesa' | 'libera'
  /** Il nome della fazione che controlla, solo se il giocatore la conosce. */
  fazione: string | null
}
