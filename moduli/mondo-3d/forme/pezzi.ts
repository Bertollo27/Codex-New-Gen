// FORME DEI DATI della pagina «Pezzi» (Officina › Mondo 3D › Pezzi: libreria, revisione ed editor del pezzo).
// Demo approvata da Nico il 18/12/2026 (https://claude.ai/artifact/GdeE63hfJvj5jba3t3Le3Y). La pagina è in prova:
// queste forme restano nel distretto (CA11) ed entrano in condiviso/ solo quando i processi passano nel back.

/** Le quattro fasce del voto da 1 a 10 (Nico 17/12): 1-3 si toglie, 4-6 si tiene ma va rifatto, 7-9 va bene,
 *  10 va bene ed è un esempio del gusto. «davotare» = nessun voto ancora. */
export type Fascia = 'davotare' | 'togli' | 'rifare' | 'ok' | 'esempio'
export type Famiglia = 'legno' | 'pietra' | 'metallo'
export type Segno = '+' | '-'
/** Un punto del modello in percentuale della foto (0-100), in attesa del visore 3D comune che darà il punto in metri. */
export interface Punto { x: number; y: number }

export interface Nota { segno: Segno; testo: string; punto: Punto | null; parte: string | null; numero: number }
export interface TagVariante { tag: string; da: 'mano' | 'IA'; sicurezza?: number }

export interface Variante {
  codice: string // sg-XXXX-NN, fisso anche se la rinomini o la sposti
  pezzo: string
  nome: string
  famiglia: Famiglia
  finitura: string
  metallo?: string // la finitura delle parti di metallo (cerchi, ferramenta, rinforzi)
  forma: string
  condizione: string
  ceto: string
  voto: number | null
  fascia: Fascia
  usi: number // in quanti posti è usata (luoghi, scene, progetti)
  tag: TagVariante[]
  note: Nota[]
  colore: string // tinta della finitura, per la foto
  coloreMetallo: string
}

export interface PezzoVista {
  id: string
  nome: string
  tipo: string // tavolo, sedia, botte…: dice alla foto come disegnarlo
  sg: string
  og: string
  parti: string[]
  misure: { nome: string; catalogo: number; valore: number; fuori: boolean }[]
  varianti: Variante[]
}

export interface Ramo { nome: string; pezzi: string[]; totale: number; davotare: number; livello: number }

export interface FiltroPezzi { ramo?: string[] | null; fascia?: Fascia | 'tutti' | 'ok-esempio'; tag?: string[]; cerca?: string }
export interface ElencoPezzi {
  gruppi: { pezzo: string; nome: string; sg: string; media: number | null; davotare: number; totale: number; varianti: Variante[] }[]
  tag: { tag: string; quante: number }[]
  totale: number
}

export type Asse = 'materiale' | 'forma' | 'condizione' | 'ceto'
export interface GrigliaPezzo {
  righe: string[]; colonne: string[]
  celle: { riga: string; colonna: string; varianti: Variante[]; esclusa: string | null }[]
}

export interface RigaRifare { variante: Variante; nomePezzo: string; priorita: 'alta' | 'media' | 'bassa'; punti: number; perche: string }
export interface Gusto { asse: Asse; valore: string; media: number; voti: number; fascia: Fascia }
export interface Esiti {
  rifare: RigaRifare[]
  togliere: { variante: Variante; nomePezzo: string }[]
  gusti: Gusto[]
  piace: string[]
  nonPiace: string[]
}

/** Uno strumento dell'editor: quando è acceso dice per iscritto cosa fa (Nico 17/12). */
export interface Strumento {
  id: string; gruppo: string; segno: string; nome: string; cosa: string; consigli: string[]
  opzioni?: 'pennello' | 'piastra' | 'tocco'
}
/** Un tocco correttivo (Nico 17/12, metodo PixelAll cap. 07-08): grado 0-1 su una zona, salvato col pezzo e
 *  riapplicato a ogni ridipintura. */
export interface Tocco { strumento: string; grado: number; zona: string }

export interface ParteVariante { parte: string; famiglia: Famiglia; finitura: string; trama: string; forma: string; finiture: string[]; trame: string[]; forme: string[] }
export interface EditorPezzo {
  variante: Variante
  pezzo: PezzoVista
  parti: ParteVariante[]
  tocchi: Tocco[]
  fasi: { nome: string; stato: 'fatta' | 'ora' | 'dopo' }[]
  minimo: string
  combinazioni: { tutte: number; escluse: number; fatte: number; mancanti: number }
  versioni: string[]
  ia: { fase: number; fasi: string[]; lavoro: string }
  noteIA: { numero: number; testo: string; stato: 'aperta' | 'in corso' | 'fatta'; risposta: string }[]
  superficie: Record<string, number>
}
