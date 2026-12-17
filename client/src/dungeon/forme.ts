// Le forme della sezione Dungeon dell'editor delle BM unificate (distretto Mappe, cantiere Zona; demo approvata da Nico
// il 17/12/2026): quello che la pagina riceve dalle azioni mappe.dungeon.*. IN PROVA, fuori dal core: Nico 17/12 05:19
// «non è matura per il core, resta in revisione e sviluppo». Quando sarà matura passa in condiviso/ con la sua card.
// Una casella = 1,5 m; coordinate in caselle dall'angolo in alto a sinistra del livello.
import type { PuntoM } from '../../../condiviso/tipi.ts'

export type FormaStanzaD = 'rett' | 'tonda' | 'ott' | 'grotta'
export type PortaD = 'varco' | 'arco' | 'porta' | 'chiusa' | 'cancello' | 'segreta' | 'crollo' | 'strozzatura'
/** Un pezzo d'arredo: `k` è il tipo (altare, sarcofagi, casse, ossa, torcia…), `r` il raggio delle pozze. */
interface OggettoD { k: string; x: number; y: number; r?: number }
/** Una stanza del livello. `tua` = toccata dal master (Rigenera la tiene ferma); `contorno` per le forme non squadrate. */
export interface StanzaD {
  id: number; num: number; fun: string; nome: string; nomeFun: string; x: number; y: number; w: number; h: number
  forma: FormaStanzaD; contorno: PuntoM[] | null; tua: boolean; radice: boolean; importante: boolean; segreta: boolean
  luce: boolean; acqua: boolean; crollo: boolean; nota: string; richiesta: string | null; scala: 'su' | 'giu' | null
  profondita: number; arredo: OggettoD[]
}
/** Un passaggio fra due stanze, col percorso già calcolato e il punto dove sta la porta. */
export interface PassaggioD {
  a: number; b: number; porta: PortaD; percorso: PuntoM[]; uscita: { x: number; y: number; angolo: number }
  largo: number; giro: boolean; tuo: boolean; canale: boolean; trappola: string | null; trappolaIn: PuntoM | null
}
interface VoceD { k: string; nome: string; min: number; max: number; passo: number; suffisso: string; valore: number; qui: boolean }
interface RichiestaD { id: string; nome: string; testo: string; dove: string; obbligata: boolean; stanza: number | null; ok: boolean; inFondo: boolean }
export interface DungeonBM {
  nome: string; tipo: string; profilo: string; larghezza: number; altezza: number; metriCasella: number
  livelli: { nome: string; tipo: string; stanze: number; profondita: number }[]; livello: number
  stanze: StanzaD[]; passaggi: PassaggioD[]; voci: VoceD[]
  ingresso: string; ingressi: { id: string; nome: string; da: string }[]
  quest: { nome: string; attiva: boolean; livello: string; richieste: RichiestaD[] }
  grafo: { ciechi: number; giri: number; massima: number }
  vocabolario: { tipi: { id: string; nome: string; daVerificare: boolean }[]; profili: string[]; funzioni: { id: string; nome: string }[]; porte: { id: PortaD; nome: string }[]; forme: { id: FormaStanzaD; nome: string }[] }
  annullabili: number
}
