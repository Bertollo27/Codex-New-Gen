// FORME della Bottega. Un PACCHETTO DI STILE (formato bottega-stile/1) è una cartella con stile.json, la ricetta
// congelata (gli script com'erano quando Nico ha detto sì) e gli esempi su cui ha deciso.

export interface Voce {
  /** codice fisso della voce dentro il blocco: non cambia se cambia il nome */
  codice: string
  nome: string
  base: number; min: number; max: number; passo: number
  /** valore del profilo «Spento» (se manca: min) */
  spento?: number
}

export interface Blocco { codice: string; nome: string; voci: Voce[] }

/** Valori di un profilo: blocco → voce → valore. Un profilo può dire solo una parte: il resto è il valore di base. */
export type Valori = Record<string, Record<string, number>>

export interface Stile {
  formato: 'bottega-stile/1'
  /** codice fisso STL-nnnn: non cambia se lo stile si rinomina */
  codice: string
  nome: string
  /** sale a ogni nuova decisione di Nico; le versioni vecchie restano in archivio */
  versione: number
  /** il sì di Nico: senza, lo stile non entra */
  decisione: { chi: string; quando: string; frase: string; dove?: string }
  /** cosa esce: un disegno da un angolo, o texture + scena da girare */
  produce: 'disegno' | 'texture'
  ricetta: { comando: string[]; file: string[] }
  blocchi: Blocco[]
  /** profili predefiniti dello stile, oltre a «Valori di base» e «Spento» che ci sono sempre */
  profili?: Record<string, Valori>
  /** il profilo che si apre di partenza (se manca: «Valori di base») */
  profilo_iniziale?: string
  esempi: string[]
  requisiti: { testo: string; minuti?: number }
}

export interface RigaCatalogo {
  codice: string; nome: string
  stato: 'in_uso' | 'tolto'
  /** versione in uso */
  versione: number
  /** tutte le versioni in archivio */
  versioni: number[]
  quando: string
}

export interface Catalogo { formato: 'bottega-catalogo/1'; stili: Record<string, RigaCatalogo> }

export interface Profili { formato: 'bottega-profili/1'; profili: Record<string, Valori> }

/** Uno stile pronto per la pagina: il pacchetto della versione in uso più la sua riga di catalogo. */
export interface StileInBottega { riga: RigaCatalogo; stile: Stile; profili: string[] }

export interface InArrivo {
  cartella: string
  codice?: string; nome?: string; versione?: number
  stato: 'nuovo' | 'versione nuova' | 'già in bottega' | 'non valido'
  motivo?: string
}

/** Ciò che la pagina sceglie nella matrioska: profilo dello stile, profilo di qualche blocco, ritocchi voce per voce. */
export interface Scelta { profilo?: string; blocchi?: Record<string, string>; voci?: Valori }

export interface Risolto {
  valori: Valori
  /** il profilo usato da ogni blocco */
  profili: Record<string, string>
  /** voci ritoccate a mano rispetto al profilo del loro blocco, come «blocco.voce» */
  ritoccate: string[]
}
