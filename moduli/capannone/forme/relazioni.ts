// LE FORME DEL MOTORE DELLE RELAZIONI (capannone, filone sociale del piano del 17/12/2026): solo tipi. Entrano in
// condiviso/ quando il motore passa nel core (regola CA11).

/** Chi stima in un fatto: di base chi l'ha subito («a») verso chi l'ha fatto; con «chi» il contrario. */
export type ChiStima = 'a' | 'chi'

/** Un genere del catalogo dei fatti (dal pacchetto del gioco quando ci sarà; nel capannone il catalogo di base). */
export interface GenereFatto {
  id: string
  nome: string
  /** Punti verso chi lo fa, per chi lo subisce (−200..+200). */
  punti: number
  /** Gravità sul giornale (lieve, serio, enorme). */
  gravita: 'lieve' | 'serio' | 'enorme'
  /** Se sbiadisce col tempo (di base: i lievi e i medi sì, i seri e gli enormi no). */
  sbiadisce: boolean
  chiStima?: ChiStima
  /** Gli ideali toccati: +1 chi ci crede approva, −1 disapprova (anche da testimone). */
  ideali?: Record<string, 1 | -1>
  /** Le famiglie di sensibilità del genere (dono, pagamento, insulto, sconfitta…) che i tratti pesano. */
  temi?: string[]
  /** Il fatto cambia chi stima: gli dà un tratto per qualche giorno (0 = per sempre). */
  diventa?: { tratto: string; giorni: number }
}

/** Le quattro famiglie di tratti (Manuale del Giocatore 2014: tratto, ideale, legame, difetto); i legami sono a parte. */
export type FamigliaTratto = 'carattere' | 'ideale' | 'difetto'

/** Come un tratto cambia il peso dei fatti. Tutti i campi sono facoltativi. */
export interface EffettiTratto {
  /** Moltiplicatori sui punti: dei fatti positivi, negativi, di tutti. */
  positivi?: number
  negativi?: number
  tutti?: number
  /** Moltiplicatori per tema del fatto (es. { dono: 2 } per un avido). */
  temi?: Record<string, number>
  /** Giorni di memoria al posto di quelli delle regole; «mai» = i fatti di quel segno non sbiadiscono. */
  memoria?: { giorni?: number; negativi?: 'mai'; positivi?: 'mai' }
  /** Punti verso chiunque conosca, finché il tratto dura (es. diffidente −10). */
  versoTutti?: number
}

export interface Tratto {
  id: string
  nome: string
  famiglia: FamigliaTratto
  effetti?: EffettiTratto
  /** I tratti simili (affinità di partenza +) e opposti (−). L'ideale uguale è sempre simile. */
  simili?: string[]
  opposti?: string[]
}

export interface Catalogo { generi: GenereFatto[]; tratti: Tratto[] }

/** Un tratto addosso a una persona, dal giornale. */
export interface TrattoAddosso { tratto: string; fatto: string; dal: number; fino: number | null }

/** Un legame fra due persone, dal giornale (famiglia, alleanza, fazione, lavoro…). */
export interface Legame { con: string; tipo: string; fatto: string }

/** Perché la stima è quella: un motivo per fatto, legame o affinità. */
export interface MotivoStima {
  /** Il codice del fatto (FT-…) o «affinita» / «tratto:<id>». */
  fatto: string
  genere: string
  nome: string
  punti: number
  /** I punti pieni del fatto, prima di parte, tratti, memoria e ripetizione. */
  pieni: number
  perche: string
  quando: number
}

export interface Stima { punti: number; gradino: string; motivi: MotivoStima[]; spento?: true }

/** I valori delle regole del motore (chiavi della matrioska, «blocco.voce»). */
export type ValoriRelazioni = Record<string, unknown>
