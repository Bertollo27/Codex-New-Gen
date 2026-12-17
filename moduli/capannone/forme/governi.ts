// LE FORME DEI GOVERNI (capannone, motore politico, tappa 2; Nico 17/12/2026): solo tipi. Entrano in condiviso/ quando
// il motore passa nel core (regola CA11).

/** Come si sceglie chi succede in una carica. La forma di governo (parola del pacchetto) porta con sé una di queste. */
export type Successione = 'ereditaria' | 'elettiva' | 'nomina' | 'acclamazione'

/** Da dove viene la forma di governo (Nico 17/12): ambiente di lore se impostato, poi campagna, altrimenti libera. */
export type OrigineForma = 'lore' | 'campagna' | 'libera'

/** Una carica di un governo: il reggente è la carica di testa (quella la cui morte chiede conferma). */
export interface Carica {
  id: string
  nome: string
  reggente?: boolean
  /** Per la successione «nomina»: la carica che sceglie il successore. */
  nominataDa?: string
  /** Il rango sociale che la carica dà finché la si tiene (Nico 17/12 domanda 8); di base nessuno. */
  rango?: number
}

/** Un governo da istituire su un'area politica. */
export interface GovernoNuovo {
  area: string
  forma: string
  origineForma: OrigineForma
  successione: Successione
  /** La fazione che governa. */
  fazione: string
  cariche: Carica[]
}

/** Un governo com'è adesso, dal giornale. */
export interface Governo extends GovernoNuovo {
  /** Il fatto che l'ha istituito o che ha cambiato l'ultima cosa. */
  fatto: string
  dal: number
}

/** Chi tiene una carica adesso. */
export interface Titolare { area: string; carica: string; persona: string | null; fatto: string | null; dal: number }

/** Una proposta in attesa della card del master (cambi grossi, Nico 17/12). */
export interface Proposta {
  codice: string
  tipo: 'successione'
  area: string
  carica: string
  defunto: string
  successore: string | null
  /** Perché proprio lui, in una riga. */
  perche: string
  /** I collegamenti di trama del defunto da sistemare o aggiornare (nodi, eventi). */
  trama: string[]
  quando: number
}

/** Un PNG legato alla storia che «muore» troppo spesso: va all'attenzione del master. */
export interface Segnalazione { persona: string; volte: number; ultima: number }
