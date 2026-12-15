// I tipi che il back del modulo Mondo 3D e le sue pagine si scambiano. Le pagine li importano solo come «import type».
// Misure in metri, assi come in Blender e sull'Atlante: x verso est, y verso nord, z verso l'alto.
// Rotazioni in gradi, nell'ordine di Blender (prima x, poi y, poi z).

export type Livello = 'luogo' | 'zona' | 'atlante'
export type Primitiva = 'blocco' | 'cilindro' | 'piano' | 'sfera' | 'cono' | 'curvo'
export type Terna = [number, number, number]

/** Una proprietà che il motore sa leggere sulle forme. Le chiavi sono fisse; i valori stanno nel vocabolario. */
export interface Proprieta { chiave: string; nome: string; spiegazione: string; tipo: 'valori' | 'numero'; min?: number; max?: number; colore?: boolean }
/** Un valore del vocabolario: codice fisso (non cambia se si rinomina), nome, colore per le proprietà che tingono. */
export interface Valore { codice: string; proprieta: string; nome: string; colore?: string }
export interface Vocabolario { proprieta: Proprieta[]; valori: Valore[] }

/** Sulla forma una proprietà tiene il codice di un valore (pv-…) o un numero. */
export type ValoriForma = Record<string, string | number>

/** Il muro curvo: un tratto di anello attorno al centro (pos). dim = diametro esterno in x e y, altezza in z;
 *  angolo in gradi (360 = torre), da est verso nord prima della rotazione; spessore in metri. */
export interface Curva { angolo: number; spessore: number }
export interface Forma { codice: string; nome: string; primitiva: Primitiva; pos: Terna; rot: Terna; dim: Terna; curva?: Curva; proprieta: ValoriForma }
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

// ---------- la libreria dei materiali (filiera nuova, Nico 15/12/2026) ----------

/** Cosa cambia un valore rispetto alla base del suo asse (livello 1 del riconoscimento automatico). */
export type Cambia = 'colore' | 'rilievo leggero' | 'rilievo suo' | 'ruvidezza' | 'lucido' | 'strato sopra' | 'misura'
/** I campi del «dove»: le proprietà della forma e del luogo che decidono se una combinazione si può usare. */
export type CampoDove = 'tipo' | 'materiale' | 'tinta' | 'ordine' | 'condizione' | 'ceto' | 'ambiente'
export type Dove = Partial<Record<CampoDove, string[]>>
export interface ValoreMateriale { codice: string; nome: string; base?: boolean; cambia: Cambia[]; dove: Dove }
export interface AsseMateriale { nome: string; valori: ValoreMateriale[] }
export interface Esclusione { se: Record<string, string[]>; con: Record<string, string[]>; perche: string }
/** La scheda di un materiale: com'è (assi e valori), dove si usa, cosa non va insieme, cosa sa fare la ricetta. */
export interface SchedaMateriale {
  codice: string; nome: string; ricetta: string; origine: string
  stile: { mondo: string[]; resa: string[] }
  misura: { verso: string; venatura: string; ripetibile: boolean; note: string }
  dove: Dove; assi: AsseMateriale[]; esclusioni: Esclusione[]
  /** per asse, i valori che la ricetta sa già fare con un rilievo suo */
  sa_fare: Record<string, string[]>
}
/** Una combinazione: un valore per asse. Codice fisso fatto dai codici dei valori; il campo d'uso è calcolato. */
export interface Combinazione { codice: string; nome: string; valori: Record<string, string>; campo: Dove }
export type EsitoRevisione = 'approvato' | 'rilievo suo' | 'fuori' | 'da rivedere'
export interface Decisione { esito: EsitoRevisione; nota: string; quando: string }
/** Il campione di un valore: la base con solo quel valore cambiato, e cosa ha misurato l'analisi. */
export interface Campione { valore: string; asse: string; combinazione: string; file: string; rilievo?: number; colore?: number }
export interface ProvaLibreria { errori: string[]; dafare: string[]; avvisi: string[] }
export interface Libreria {
  scheda: SchedaMateriale
  combinazioni: { tutte: number; escluse: { nome: string; perche: string }[]; senza_uso: number; valide: number }
  prova: ProvaLibreria
  decisioni: Record<string, Decisione>
  campioni: { stato: 'mai' | 'in corso' | 'fatti' | 'errore'; errore?: string; elenco: Campione[]; fine?: string }
}
export interface Copertura { righe: string; colonne: string; valori_righe: string[]; valori_colonne: string[]; conta: number[][]; celle: number; buchi: number }
export interface Scelta { combinazione: Combinazione; versione: 'A' | 'B' | 'C'; seme: number; tra: number }
