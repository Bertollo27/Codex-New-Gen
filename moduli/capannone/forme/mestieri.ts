// LE FORME DEL MOTORE DEI MESTIERI (capannone, Nico 11/12 e 17/12/2026): solo tipi. Entrano in condiviso/ quando il
// motore passa nel core (regola CA11).

/** Una specialità di un mestiere: si sblocca arrivati al grado indicato (la «milestone», Nico 11/12). */
export interface Specialita { id: string; nome: string; daGrado: number }

/** Un mestiere del catalogo del pacchetto del gioco (il motore non conosce nessun gioco). */
export interface MestiereCatalogo {
  id: string
  nome: string
  specialita?: Specialita[]
  /** Fuori legge (contrabbando, borseggio, falsario): Nico 11/12, i mestieri illegali ci sono. */
  illegale?: boolean
  /** Solo da PNG (Nico 17/12): mestiere di sfondo, un PG non lo prende. Di base è anche da PG. */
  soloPng?: boolean
  /** Meccanica del minigioco dei mestieri anche da PG (tempismo, tensione, ricetta, ritmo, precisione, contrattazione, rompicapo). */
  minigioco?: string
  /** Spunti per incarichi ed eventi (Nico 17/12): il Codex li propone al grado della persona. */
  spunti?: Spunto[]
}

/** Uno spunto di un mestiere: un incarico che un PNG commissiona o un evento che capita, da un grado in su. */
export interface Spunto { tipo: 'incarico' | 'evento'; testo: string; daGrado?: number }

/** Chi è una persona per il motore: PG (impara sempre lavorando) o PNG (solo se reclutato, o con gli scatti). */
export interface PersonaMestieri {
  codice: string
  tipo: 'pg' | 'png'
  /** PNG reclutato dal gruppo: impara lavorando come un PG (Nico 11/12: «crescono se reclutati»). */
  reclutato?: boolean
  /** Tag di mestiere: id del tag, per un mestiere solo («talento:fabbro») o per tutti («prodigio»). */
  tag?: string[]
  /** Grado primario del PNG (dormiente, comprimario, importante, principale), se non lo dicono i fatti della crescita. */
  gradoPrimario?: string
  mestieri: PartenzaMestiere[]
}

/** La partenza di un mestiere sulla scheda (contenuto: Officina, popolamento o master). */
export interface PartenzaMestiere {
  mestiere: string
  /** 0 Apprendista, 1 Garzone, 2 Artigiano, 3 Maestro, 4 Gran Maestro (Nico 11/12: cinque gradi). */
  grado: number
  /** Esperienza in più sopra la soglia del grado. */
  xp?: number
  principale?: boolean
  bottega?: string
}

/** Un mestiere com'è adesso. */
export interface MestiereAdesso {
  mestiere: string
  nome: string
  grado: number
  nomeGrado: string
  xp: number
  /** Verso il grado dopo: da, a (null al grado massimo), percento. */
  fascia: { da: number; a: number | null; percento: number }
  principale: boolean
  bottega: string
  /** Le specialità già sbloccate dal grado. */
  specialita: string[]
  illegale: boolean
  /** L'esperienza è stata messa a mano dal master (la crescita continua da lì). */
  mano: boolean
}

/** I dettagli di un fatto «lavoro» (formato concordato con le relazioni l'11/12). */
export interface DatiLavoro {
  mestiere: string
  /** Ore di lavoro in tempo di gioco (o giorni: un giorno = 8 ore). */
  ore?: number
  giorni?: number
  /** Grado del lavoro 0-4 (di base il grado di chi lavora: alla pari). */
  difficolta?: number
  /** Qualità del lavoro 0-100. */
  qualita?: number
  /** Codice del mentore che lavora accanto. */
  mentore?: string
  /** Grado di rarità della merce venduta (mercante, Nico 17/12): bonus per grado. */
  rarita?: number
  /** Premio fisso di un evento, una quest o una commissione: fuori dalla formula (Nico 11/12 12:45). */
  xp?: number
}

/** Una crescita pronta: nasce dalla simulazione per un PNG, aspetta la conferma del master (Nico 17/12). */
export interface ProntoMestiere {
  id: number
  persona: string
  mestiere: string
  xp: number
  perche: string[]
  fatto: string
  quando: number
}

/** Il conto di un lavoro: quanta esperienza e perché, voce per voce. */
export interface ContoLavoro { xp: number; conti: string[] }

export type ValoriMestieri = Record<string, unknown>
