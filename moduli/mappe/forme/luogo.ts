// FORME PROVVISORIE (regola CA11, Nico 17/12/2026: restano nel distretto finché il processo non passa nel back).
// Le forme dell'editor del Luogo (battle map dettagliata; distretto Mappe, cantiere Luogo, passi F10-F13; demo approvata
// da Nico il 17/12/2026): quello che la pagina riceve dalle azioni mappe.luogo.* e quello che manda.
import type { LivelloMatrioska, PuntoM } from '../../../condiviso/tipi.ts'

/** Che cosa è un elemento della pianta di un luogo. Una casella = 1,5 m; coordinate in caselle dall'angolo in alto a sinistra. */
export type CosaLuogo = 'terreno' | 'stanza' | 'muro' | 'porta' | 'passaggio' | 'oggetto' | 'luce' | 'nota'
/** Un elemento della pianta. `auto` = proposto dal programma (il 🎲 lo rifà), `mano` = toccato dal master (è suo). */
export interface ElementoLuogo {
  id: string; cosa: CosaLuogo; piano: string
  punti?: PuntoM[]; x?: number; y?: number; w?: number; h?: number; rot?: number; ang?: number
  tipo?: string; nome?: string; materiale?: string; pavimento?: string; spessore?: number
  grado?: 'fuso' | 'stati' | 'libero'; stati?: string; nascosto?: boolean; cd?: number; taglia?: string; tondo?: boolean
  raggio?: number; verso?: 'su' | 'giu'; testo?: string; num?: number
  legame?: string; auto?: boolean; mano?: boolean; origine?: 'arredo'; stanza?: string; fissa?: boolean; gruppo?: string
  /** Riquadro [x0, y0, x1, y1] e colore di riempimento, calcolati dal programma per la pagina. */
  box?: [number, number, number, number]; colore?: string
}
interface ControlloLuogo { grado: 'errore' | 'avviso'; testo: string; id?: string; arredo?: boolean }
export interface RichiestaLuogo {
  id: string; cosa: string; dove: string; proprieta: string; passo: string
  stato: 'posare' | 'incongrua' | 'dubbio' | 'posata'; perche?: string; elemento?: string; correggibile: boolean; posabile: boolean
}
interface BloccoLuogo { id: 'pianta' | 'arredo' | 'resa' | 'aggancio'; nome: string; stato: 'ok' | 'manca' | ''; testo: string }
export interface LuogoBM {
  nome: string; larghezza: number; altezza: number; metriCasella: number
  piani: { id: string; nome: string }[]; elementi: ElementoLuogo[]
  controlli: ControlloLuogo[]; richieste: RichiestaLuogo[]; blocchi: BloccoLuogo[]
  impostazioni: { stile: string; arredo: number; controlli: 'leggero' | 'severo'; livelli: Record<'stile' | 'arredo' | 'controlli', LivelloMatrioska> }
  composta: boolean
  aggancio: { lotto: string | null; rot: number; zona: string; lotti: { id: string; x: number; y: number; w: number; h: number; inProgetto: boolean }[]
    ingressi: { id: string; nome: string; innesto: boolean }[]; usi: { tipo: 'scena' | 'scontro'; testo: string }[] }
  vocabolario: { tipiStanza: string[]; conArredo: string[]; porte: { id: string; nome: string }[]; pezzi: string[]; luci: string[]; materiali: string[]; pavimenti: string[]; stili: string[]; modelli: string[] }
  annullabili: number
  /** Gli elementi appena creati o duplicati, da scegliere. */
  nuovi?: string[]
}
