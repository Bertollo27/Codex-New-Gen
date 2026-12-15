// I tipi che il back del modulo Mondo 3D e le sue pagine si scambiano. Le pagine li importano solo come «import type».
// Misure in metri, assi come in Blender e sull'Atlante: x verso est, y verso nord, z verso l'alto.
// Rotazioni in gradi, nell'ordine di Blender (prima x, poi y, poi z).

export type Livello = 'luogo' | 'zona' | 'atlante'
export type Primitiva = 'blocco' | 'cilindro' | 'piano' | 'sfera' | 'cono'
export type Terna = [number, number, number]

/** Una proprietà che il motore sa leggere sulle forme. Le chiavi sono fisse; i valori stanno nel vocabolario. */
export interface Proprieta { chiave: string; nome: string; spiegazione: string; tipo: 'valori' | 'numero'; min?: number; max?: number; colore?: boolean }
/** Un valore del vocabolario: codice fisso (non cambia se si rinomina), nome, colore per le proprietà che tingono. */
export interface Valore { codice: string; proprieta: string; nome: string; colore?: string }
export interface Vocabolario { proprieta: Proprieta[]; valori: Valore[] }

/** Sulla forma una proprietà tiene il codice di un valore (pv-…) o un numero. */
export type ValoriForma = Record<string, string | number>

export interface Forma { codice: string; nome: string; primitiva: Primitiva; pos: Terna; rot: Terna; dim: Terna; proprieta: ValoriForma }
export interface Progetto { codice: string; nome: string; livello: Livello; versione: number; prossima: number; forme: Forma[] }

/** Quello che le pagine ricevono: la forma col colore già deciso dal back (tinta, se no materiale, se no grigio). */
export interface FormaVista extends Forma { colore: string }
export interface ProgettoVista extends Omit<Progetto, 'forme' | 'prossima'> { forme: FormaVista[]; annullabile: boolean }
export interface VoceElenco { codice: string; nome: string; livello: Livello; forme: number }

/** La camera di un livello: ortografica, rivolta verso nord, inclinata di «inclinazione» gradi sul piano (90 = dall'alto). */
export interface CameraLivello { livello: Livello; inclinazione: number; base: number }
export interface Camera { livelli: CameraLivello[]; fissata: string | null; min: number; max: number; passo: number; prove: Partial<Record<Livello, string>> }

/** La cottura di un progetto, come la vede la pagina. */
export interface Cottura {
  progetto: string
  /** dove sta Blender, o null se non si trova */
  blender: string | null
  stato: 'mai' | 'in corso' | 'fatta' | 'errore'
  inizio?: string
  fine?: string
  errore?: string
  /** le ultime righe di Blender */
  registro?: string[]
  /** l'ultima cottura riuscita; vecchia se il progetto o la camera sono cambiati dopo */
  ultima: { strati: string[]; larghezza: number; altezza: number; secondi: number; dispositivo: string; inclinazione: number; versione: number; vecchia: boolean } | null
}
