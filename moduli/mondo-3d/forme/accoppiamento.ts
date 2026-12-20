// FORME DEI DATI della pagina «Accoppiamento» (Officina › Mondo 3D › Creature › Accoppiamento): il manichino
// accoppiato a un modello 3D esterno. Nasce dalla schermata «0 · Punti» del Banco di Dissezione (demo approvata pezzo per
// pezzo da Nico il 19/12/2026). Pagina in prova: le forme restano nel distretto (CA11) ed entrano in condiviso/ solo
// quando i processi passano nel back. Coordinate del modello: metri, y in alto (come il file glTF), personaggio che
// guarda verso +z; «S» = sinistra del personaggio, «D» = destra.

export type Terna = [number, number, number]

/** Le fasi del processo, in ordine (filo rosso). */
export type IdFase = 'modello' | 'scheletro' | 'mani' | 'bambola' | 'pelle' | 'strati'

export interface PassoFase { testo: string; fatto: boolean }
export interface Fase {
  id: IdFase
  numero: number
  nome: string
  /** cosa fare adesso, in una riga */
  cosa: string
  /** i passaggi minimi della fase */
  passi: PassoFase[]
  stato: 'fatta' | 'in corso' | 'da fare' | 'chiusa'
  /** se chiusa: perché (manca una fase prima, o non è ancora nel programma) */
  perche?: string
}

export interface InfoModello {
  nome: string
  triangoli: number
  vertici: number
  /** misure del riquadro in metri */
  dimensioni: Terna
  /** statura in metri (lungo y) */
  statura: number
  /** se il file era in centimetri ed è stato riportato in metri */
  daCentimetri: boolean
  min: Terna
  max: Terna
}

/** La forma del modello per il visore: vertici (x,y,z) e triangoli (indici). Solo forma, niente texture. */
export interface GeometriaModello { pos: Float32Array; idx: Uint32Array }

export interface ModelloAperto { info: InfoModello; geometria: GeometriaModello }

/** Un punto dello scheletro del modello. */
export interface PuntoScheletro {
  xyz: Terna
  /** dove l'avevano messo le foto (o la stima): i cursori misurano da qui */
  orig: Terna
  /** le viste delle foto che l'hanno visto (gradi) */
  viste: number[]
  /** scarto fra le viste, in cm */
  scarto_cm: number
  ritoccato: boolean
  /** stimato da altri punti (centro testa, collo del piede), non visto nelle foto */
  stimato: boolean
  /** punto di superficie (naso, sommità, punte), non a metà spessore */
  superficie: boolean
}

export interface Scheletro {
  modello: string
  metodo: string
  stato: 'nuovo' | 'bozza' | 'ufficiale'
  /** quando è stato salvato l'ultima volta (ISO) */
  salvato: string | null
  punti: Record<string, PuntoScheletro>
  /** le ossa da disegnare: coppie di nomi di punti */
  ossa: [string, string][]
  /** i nomi da mostrare */
  nomi: Record<string, string>
  /** i punti che servono e non ci sono ancora */
  mancano: string[]
}

/** La sagoma della bambola usata per scegliere (selettore universale): coordinate in pixel su un foglio w × h. */
export interface Sagoma {
  w: number
  h: number
  /** ◆ i punti dello scheletro */
  punti: Record<string, [number, number]>
  /** ● i pezzi della bambola (baricentri) */
  pezzi: Record<string, [number, number]>
  /** le linee del disegno (coppie di punti) */
  linee: [string, string][]
  /** le due mani (fase 3), viste dal palmo con le dita in su: il pollice verso l'esterno */
  mani: SagomaMano[]
}

/** La sagoma di una mano: ◆ palmo, nocche, 2° e 3° giunto, punte delle dita (coordinate in pixel su un foglio w × h). */
export interface SagomaMano {
  lato: '_S' | '_D'
  nome: string
  w: number
  h: number
  punti: Record<string, [number, number]>
  linee: [string, string][]
}

/** Una fetta del modello attraverso il punto scelto, nel piano (u, v) con l'origine nel punto: metri. */
export interface Fetta {
  piano: 'tr' | 'sa' | 'fr'
  nome: string
  /** l'etichetta del verso (es. «davanti ↑») */
  su: string
  /** i contorni: liste di punti 2D [u, v, u, v, …] */
  contorni: { pts: number[]; chiuso: boolean }[]
  /** altri punti dello scheletro vicini al piano (entro 3 cm) */
  vicini: { nome: string; u: number; v: number }[]
  /** il centro del volume proposto, nel piano */
  centro: [number, number] | null
}

export interface Precisione {
  punto: string
  nome: string
  /** mezza larghezza del quadro, in metri */
  mezzo: number
  /** i tre zoom possibili per questo punto (mezze larghezze, m) */
  zoom: number[]
  fette: Fetta[]
  /** spostamento dal punto delle foto, in cm, lungo Sinistra/Su/Avanti */
  scostamento: Terna
  /** distanza in cm dal centro del volume proposto */
  dalCentro: number | null
  /** la direzione dell'osso del punto (per «Guarda lungo l'osso») */
  asse: Terna
  /** il nome del gesto ⊙ (Al centro del volume, Alla punta del naso…) */
  gestoCentro: string
}

/** Una nota attaccata a un punto del modello nella Verifica. */
export interface NotaPunto { codice: string; testo: string; xyz: Terna; vista: 'fronte' | 'lato' | 'alto'; puntoVicino: string | null; quando: string }

/** Cosa può annullare la pagina (il registro dell'accoppiamento). */
export interface Storia { annulla: string | null; ripeti: string | null }

export interface StatoAccoppiamento {
  modello: InfoModello | null
  scheletro: Scheletro | null
  fasi: Fase[]
  faseAttiva: IdFase
  storia: Storia
  note: NotaPunto[]
  /** la vista ritagliata sulla mano (fase 3): il resto del modello sparisce fuori dalla scatola */
  taglio: { lato: '_S' | '_D'; centro: Terna; mezzo: number } | null
}
