// LE FORME DEL MOTORE DELLA CRESCITA DEI PNG (capannone, filone B del piano approvato da Nico il 17/12/2026): solo
// tipi. Entrano in condiviso/ quando il motore passa nel core (regola CA11). Regole in motori/crescita/SCHEDA.md.

/** Il grado primario: l'unico tag obbligatorio, uno e uno solo per PNG (Nico 11/12). */
export type Grado = 'dormiente' | 'comprimario' | 'importante' | 'principale'

/** Come vive un tag (Nico 11/12): acceso/spento, a scadenza, a contatore. */
export type ModoTag = 'acceso' | 'scadenza' | 'contatore'

/** Da dove viene un valore: assegnato dal Codex o messo dal master. «a mano» non blocca gli automatismi (Nico 11/12 14:43). */
export type Provenienza = 'automatico' | 'mano'

/** Quanto conta un PNG nelle quest: decide il grado di partenza (Principale chi guida una quest maggiore…). */
export type Importanza = 'maggiore' | 'ruolo' | 'contorno'

/** Il ceto: cambia il ritmo di base (più occasioni ai ricchi, meno ai poveri). */
export type Ceto = 'ricco' | 'medio' | 'povero'

/** Un PNG che nasce nel motore (creato a mano, generato con un luogo, scritto dall'IA o importato). */
export interface NascitaPng {
  /** Il codice fisso del PNG: da qui viene anche il suo seme. */
  codice: string
  /** L'età in anni adesso. */
  eta: number
  /** Il livello di classe di partenza (di base 1). */
  livello?: number
  /** I PE esatti, se il master li ha scritti: allora sono «a mano». */
  pe?: number
  /** Il grado scelto dal master: vince sulla partenza automatica. */
  grado?: Grado
  importanza?: Importanza
  ceto?: Ceto
  /** Portato per la sua classe (dà Talento naturale; da giovane anche Prodigio). */
  talento?: boolean
  /** Tag di carattere già decisi dalla scheda (ambizioso, appagato…). */
  tratti?: string[]
  /** La mezza età della sua razza, dal pacchetto del gioco; senza, quella delle regole del motore. */
  mezzaEta?: number
  /** Gli abitanti del luogo dove vive: senza importanza, il grado si pesca dalla tabella del popolamento. */
  abitantiLuogo?: number
}

/** Cosa dà uno scatto di crescita. Le tre unità sono quelle della proposta dell'11/12 (PE fissi, pezzo di fascia, livelli). */
export interface CosaScatto {
  /** PE fissi. */
  pe?: number
  /** Un pezzo di livello: percento della fascia del PNG stesso. */
  fascia?: number
  /** Livelli diretti. */
  livelli?: number
  /** Cambia il grado primario (anche all'ingiù: un PNG che si ritira torna Dormiente). */
  grado?: Grado
  /** Mette tag; «su» per i tag legati a qualcuno (Nemesi di un PG). */
  mettiTag?: { tag: string; su?: string; giorni?: number }[]
  togliTag?: { tag: string; su?: string }[]
}

/** Condizioni di uno scatto: tutte devono essere vere (Nico 11/12). */
export interface QuandoScatto {
  /** Scatta quando il giornale riceve un fatto di questo genere (con questi dettagli, se scritti): «nodo accaduto». */
  fatto?: { genere: string; dati?: Record<string, string | number | boolean> }
  /** A cadenza: ogni N giorni di gioco. */
  ogniGiorni?: number
  /** Dal minuto, fino al minuto (escluso). */
  dal?: number
  al?: number
  /** Livello dei PG del gruppo: medio, minimo o massimo almeno N. */
  livelloGruppo?: { misura: 'medio' | 'minimo' | 'massimo'; almeno: number }
  /** Stima verso almeno un PG presente (o un PG preciso), per gradino e non per numero (accordo con le relazioni, 11/12). */
  stima?: CondizioneStima
}

export interface CondizioneStima {
  verso: 'pg-presenti' | string
  /** Fino a un gradino compreso (Nemesi: fino a Ostile) oppure da un gradino in su (Protetto: da Fidato). */
  fino?: string
  da?: string
}

/** Uno scatto di crescita: chi, cosa, quanto (con il tetto), quando. È contenuto: lo scrivono master o IA. */
export interface ScattoNuovo {
  chi: string[]
  cosa: CosaScatto
  /** Il tetto dello scatto (livello): non porta mai oltre, anche se il numero darebbe di più. */
  tetto?: number
  quando: QuandoScatto
  /** Una volta sola (di base) oppure finché le condizioni sono vere (con ogniGiorni). */
  unaVolta?: boolean
  nome?: string
}

export interface Scatto extends ScattoNuovo { codice: string; volte: number; chiuso: boolean }

/** Un tag sulla scheda di un PNG. */
export interface TagPng {
  tag: string
  su: string
  modo: ModoTag
  /** Il contatore (Volto noto), 0 per gli altri. */
  valore: number
  /** Il minuto in cui scade (solo «scadenza»). */
  scade: number | null
  provenienza: Provenienza
  /** Il tag vale adesso (le sue condizioni di stima sono vere). */
  vale: boolean
}

/** Un PNG com'è adesso, letto dal motore. */
export interface StatoPng {
  codice: string
  grado: Grado
  provenienzaGrado: Provenienza
  pe: number
  livello: number
  eta: number
  mezzaEta: number
  tag: TagPng[]
  /** Il risultato finale dei tag (Nico 11/12: tetti sommati, moltiplicatori moltiplicati, il blocco vince). */
  tetto: number
  moltiplicatore: number
  bloccato: boolean
  /** Livelli dati oltre il tetto (megaboost): il PNG li tiene. */
  oltre: number
  sopraTetto: boolean
}

/** Da dove nasce un aggiornamento pronto: il ritmo di base, l'ambizione, uno scatto a cadenza o di condizione, una scena,
 *  un megaboost. */
export type TipoPronto = 'ritmo' | 'ambizione' | 'scatto' | 'scena' | 'megaboost'

/** Uno scatto PRONTO (Nico 17/12): la crescita che nasce dalla simulazione non parte da sola. Sul PNG un'icona dice
 *  quanti ne ha pronti; aprendola, una card di conferma li mostra tutti col loro perché. Gli scatti legati a condizioni
 *  programmate nella storia (nodi, eventi) sono invece aggiornamenti di stato e partono da soli. */
export interface Pronto {
  numero: number
  png: string
  tipo: TipoPronto
  /** Il perché, in parole: «ritmo di base (Importante) 3 volte», «Volto noto arrivato a 8», «fuga dal fatto FT-12». */
  perche: string[]
  /** Cosa farebbe se confermato. */
  cosa: CosaScatto & { oltreTetto?: boolean; tetto?: number; molt?: number; soloSu?: boolean }
  /** Dal minuto in cui è nato (il primo, se si è sommato). */
  quando: number
  fatto: string | null
  /** I PE che darebbe adesso, dentro i tetti di oggi (anteprima per la card). */
  anteprimaPe: number
}

/** Una riga del registro della crescita: un'azione sola, che si annulla con un clic. */
export interface RigaCrescita {
  numero: number
  quando: number
  chi: string[]
  descrizione: string
  /** Il fatto del giornale che l'ha fatta scattare, se c'è. */
  fatto: string | null
  /** Gli scatti pronti che questa azione ha confermato (annullandola tornano pronti). */
  pronti: number[]
  annullata: boolean
  /** I PE aggiunti in totale da questa azione (per la sonda di conservazione e la velocità di crescita). */
  pe: number
}
