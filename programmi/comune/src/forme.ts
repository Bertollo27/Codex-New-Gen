// FORME DEI DATI della base comune: il fascicolo di un oggetto (un modello 3D nel Banco, un lavoro nella Bottega…) e le
// sue analisi firmate. Il formato del file lo sceglie ogni programma (es. «banco-fascicolo/1»), la forma è questa.

/** Una voce della catena (scheletro_foto, pattern…): l'elenco sta nel catena.json di ogni programma. */
export type Voce = string

/** Cosa il fascicolo ricorda di una voce salvata (i dati stanno a parte, in analisi/<voce>.json). */
export interface VoceSalvata {
  /** versione del calcolo che l'ha prodotta (nel Banco: «cantiere» se viene dal Banco nel browser) */
  versione: string
  parametri: Record<string, unknown>
  /** la firma di ogni voce da cui dipende, al momento del calcolo */
  ingressi: Record<Voce, string>
  /** impronta dei dati del risultato (16 cifre): cambia se cambiano i dati, anche per un ritocco a mano */
  contenuto: string
  firma: string
  quando: string
}

/** Il file dell'oggetto dentro la libreria (cartella modello/ del fascicolo) e da dove è venuto. */
export interface FileIncamerato {
  /** nome del file principale dentro modello/ */
  file: string
  /** i file che vanno con lui (buffer e trame di un .gltf…), percorsi relativi */
  compagni: string[]
  /** dove stava prima, per poterlo restituire */
  origine: string
  quando: string
}

export interface Approvazione { firma: string; quando: string }

export interface Fascicolo {
  /** formato scelto dal programma, es. «banco-fascicolo/1» */
  formato: string
  /** codice fisso <prefisso>-…: nasce dall'impronta, non dal nome del file */
  codice: string
  /** SHA-256 dei byte del file, 64 cifre esadecimali */
  impronta: string
  byte: number
  /** i nomi con cui il file è stato aperto, il primo è il nome di partenza */
  nomi: string[]
  /** il file incamerato nella libreria del programma; assente finché non è entrato (il nome resta «modello») */
  modello?: FileIncamerato
  creato: string
  aperto: string
  voci: Record<Voce, VoceSalvata>
  approvazioni: Record<string, Approvazione>
}

export interface Analisi extends VoceSalvata { voce: Voce; dati: unknown }

export type StatoVoce = 'fatto' | 'da rifare' | 'cancello' | 'manca'
export interface StatoCatena { voce: Voce; nome: string; stato: StatoVoce; nota: string }

export interface RigaElenco { codice: string; nome: string; aperto: string; fatte: number }
