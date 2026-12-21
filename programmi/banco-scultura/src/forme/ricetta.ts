// FORME DEI DATI del Banco di scultura: la ricetta dello scultore, le pennellate di chi ritocca, le versioni e la chat.
// Metri; z su, davanti = −y, +x = sinistra del personaggio. Di base la ricetta è simmetrica: le masse si scrivono solo
// per il lato sinistro (x ≥ 0) e il destro è lo specchio; con «simmetrica: false» (oggetti, pezzi da una parte sola)
// ogni massa sta dove è scritta. I ritocchi possono essere specchiati o no.

export type V3 = [number, number, number]

/** Una massa: ellissoide (centro e semiassi), fuso fra due attacchi, o capsula. */
export interface Massa {
  id: string
  nome: string
  tipo: 'ell' | 'fuso' | 'caps'
  C?: V3; R?: V3               // ell
  A?: V3; B?: V3               // fuso, caps
  fronte?: V3                  // fuso: verso dove guarda la faccia larga (di base −y)
  rw?: number; rd?: number     // fuso: mezza larghezza e mezzo spessore
  r?: number                   // caps
  n?: number                   // rotondità (2 = ellissoide, 3-4 più squadrato)
  k?: number                   // raccordo con le masse già messe
  gruppo?: string
  famiglia?: string            // una mossa su una massa vale per tutta la famiglia (es. gli addominali)
  parole?: string[]            // come la chiama chi scrive in chat (radici: «pettoral», «ascell»)
  netta?: boolean              // la passata d'amalgama non la tocca
  spenta?: boolean
}

/** Un taglio piano del campo: «sotto» toglie ciò che sta sotto z, «sopra» ciò che sta sopra; oltreX lo limita a x > oltreX. */
export interface Taglio { tipo: 'sotto' | 'sopra'; z: number; oltreX?: number }

export interface Griglia { lo: V3; n: V3; passo: number }

export interface Ricetta {
  formato: 'scultura-ricetta/1'
  nome: string
  griglia: Griglia
  simmetrica?: boolean                             // di base sì: le masse si scrivono a sinistra e il destro è lo specchio
  volume?: { file: string; da?: string }           // argilla da un modello importato: campo sulla stessa griglia (volume.bin)
  raccordo?: number                                // raccordo fra le masse e i volumi di base
  argilla?: { passate: number; forza: number }     // passata d'amalgama dello scultore (regola di Nico 21/12)
  tagli?: Taglio[]
  gruppi?: Record<string, string>                  // nome del gruppo → colore
  base: Massa[]
  masse: Massa[]
}

/** Una pennellata sullo strato dei ritocchi: tipo, centro, raggio (m), forza 0..1 e i dati del suo strumento. */
export interface Pennellata {
  t: TipoPennellata
  p: V3
  r: number
  f: number
  n?: V3; v?: V3; dir?: V3; q?: V3
  zona?: V3[]
  pr?: 'morbido' | 'netto' | 'lineare'
  s?: number; prof?: number; pz?: number; l?: number; passo?: number; sf?: number; rp?: number; k?: number
  modo?: 'metti' | 'togli' | 'svuota' | 'inverti'
  inizio?: boolean
}
export const TIPI_PENNELLATA = ['gonfia', 'sgonfia', 'argilla', 'stendi', 'amalgama', 'strato', 'appiattisci', 'taglio', 'spigolo', 'solco', 'liscia', 'tira', 'maniglia', 'proboscide', 'maschera', 'maschera-tutta'] as const
export type TipoPennellata = typeof TIPI_PENNELLATA[number]
/** Le pennellate che spostano il campo «com'era all'inizio del gesto»: si fotografa una volta per tratto. */
export const DA_FOTO: ReadonlySet<TipoPennellata> = new Set(['tira', 'maniglia', 'proboscide'])

/** Un tratto = un gesto (una o più pennellate, con lo specchio). */
export type Tratto = Pennellata[]

export type Autore = 'scultore' | 'regole' | 'claude' | 'nico' | 'tradotta'

export interface Versione {
  n: number
  da: Autore
  nota: string
  quando: string
  ricetta: Ricetta
  tratti: Tratto[]
  annullata?: boolean          // proposta annullata: resta sul disco ma non si apre da sola
}

export interface Messaggio {
  id: string
  chi: 'nico' | 'regole' | 'claude'
  testo: string
  quando: string
  versione?: number
  punto?: V3; normale?: V3; freccia?: [V3, V3]
  masse?: string[]
  famiglia?: boolean
  lista?: string[]
  proposta?: number            // versione proposta dalle regole, da tenere o annullare
  risponde?: string
  perClaude?: boolean          // le regole non hanno capito: lo legge Claude
  esito?: 'Tenuta' | 'Annullata' | 'Passata a Claude'
  pin?: number
}

export interface Scultura {
  codice: string               // SCU-nnnn, fisso
  nome: string
  creata: string
  versioni: number             // quante versioni ci sono
  archiviata?: boolean         // non compare più nel banco; resta sul disco (Nico 21/12)
}
