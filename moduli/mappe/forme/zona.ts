// FORME PROVVISORIE del distretto Mappe, cantiere Zona (regola CA11, Nico 17/12/2026): usate da pagine e simulazioni
// in prova. Entrano nel core (condiviso/) una volta sola, rifinite, quando la pagina è approvata e il processo passa
// nel back. Qui solo tipi: niente codice che gira.
import type { PuntoM } from '../../../condiviso/tipi.ts'

// ---------- editor delle zone delle BM unificate (distretto Mappe, cantiere Zona; Nico 16/12/2026) ----------
// Il progetto di una macrozona presa dall'Atlante: zone a maniglie per tipo (una dentro l'altra = sotto-zona) che
// generano da sole natura, strade ed edifici; acque dipingibili; mura con torri e porte; isole delle quest.
/** Chi ha fatto una cosa: l'Atlante, il Codex (proposta, si rifà), il master (sua, resta), un'isola di quest. */
export type OrigineBM = 'atlante' | 'auto' | 'tuo' | 'isola'
export interface TipoZonaBM { id: string; nome: string; colore: string; abitata: boolean; natura: string | null; sotto: string[]; funzioni: string[] }
/** Una voce delle impostazioni a matrioska di una zona; fonte = 'qui', 'tipo' o il nome della zona madre da cui eredita. */
export interface VoceZonaBM { voce: string; nome: string; valore: number; fonte: string; da: string; a: string }
export interface ZonaBM {
  id: string; nome: string; tipo: string; punti: PuntoM[]; padre: string | null; ceto: string | null; fonteCeto: string
  voci: VoceZonaBM[]; profilo: string; edifici: number; tuoi: number; strade: number; area: number; trama: number | null
}
export interface StradaBM {
  id: string; nome: string | null; tipo: 'maestra' | 'via' | 'vicolo' | 'sentiero' | 'raccordo'; larghezza: number; punti: PuntoM[]
  maniglie: PuntoM[] | null; origine: OrigineBM; zona: string | null; isola: string | null; ponti: PuntoM[][]
}
/** Fiumi, ruscelli e canali sono linee con una larghezza; laghi e stagni sono aree. */
export interface AcquaBM { id: string; nome: string; tipo: 'fiume' | 'ruscello' | 'canale' | 'lago' | 'stagno'; area: boolean; punti: PuntoM[]; maniglie: PuntoM[]; larghezza: number; origine: OrigineBM }
export interface EdificioBM {
  id: string; funzione: string; x: number; y: number; angolo: number; fronte: number; profondita: number; piani: number
  cantina: boolean; sotterranei: number; tetto: string; ceto: string; condizione: string; origine: OrigineBM; zona: string | null; isola: string | null
}
export interface NaturaBM { x: number; y: number; r: number; tipo: string }
export interface TorreBM { x: number; y: number; tipo: string; r: number }
export interface PortaBM { x: number; y: number; angolo: number; larghezza: number; tipo: string; strada: string | null; origine: OrigineBM }
export interface MuroBM {
  id: string; nome: string; materiale: string; punti: PuntoM[]; maniglie: PuntoM[]; chiuso: boolean; spessore: number; altezza: number
  torri: TorreBM[]; porte: PortaBM[]; fossato: PuntoM[] | null; tipoTorri: string; passoTorri: number; origine: OrigineBM; zona: string | null
}
export interface IsolaBM { id: string; preset: string; nome: string; quest: string; x: number; y: number; angolo: number; larghezza: number; profondita: number; innesti: PuntoM[]; nota: string; posata: boolean }
export interface PresetBM { id: string; tipo: 'zona' | 'edificio'; nome: string; riassunto: string }
export interface ProgettoBM {
  macro: { nome: string; larghezza: number; altezza: number }
  tipi: TipoZonaBM[]; funzioni: { id: string; nome: string }[]; tetti: { id: string; colore: string }[]; ceti: string[]; profili: string[]
  materiali: { id: string; nome: string; colore: string }[]; torri: string[]; porte: string[]
  zone: ZonaBM[]; acque: AcquaBM[]; strade: StradaBM[]; edifici: EdificioBM[]; natura: NaturaBM[]; muri: MuroBM[]; isole: IsolaBM[]
  preset: PresetBM[]; annullabili: number
}
/** Una stanza della piantina, in metri dall'angolo in alto a sinistra; «celle» per i corridoi scavati dei sotterranei. */
export interface StanzaBM { indice: number; nome: string; tipo: string; pavimento: string; finestre: boolean; tua: boolean; x: number; y: number; w: number; h: number; celle: PuntoM[] }
/** Un'apertura su un tratto di muro: porta, finestra, varco (passaggio senza porta o muro crollato) o l'ingresso dalla strada. */
export interface AperturaBM { tipo: 'porta' | 'finestra' | 'varco' | 'ingresso'; da: PuntoM; a: PuntoM }
/** Un livello della piantina di un edificio (pianta casuale ripresa dal randomizzatore di ottobre, personalizzabile stanza per stanza).
 *  In metri dall'angolo in alto a sinistra; la strada è in basso. */
export interface PiantaBM {
  edificio: string; livello: string; livelli: string[]; larghezza: number; profondita: number; impronta: { x: number; y: number; w: number; h: number } | null
  stanze: StanzaBM[]; muri: PuntoM[][]; aperture: AperturaBM[]; buchi: PuntoM[]; scala: { x: number; y: number; w: number; h: number } | null; sotto: boolean
  condizione: string; condizioni: string[]; tipiStanza: string[]; pavimenti: { id: string; nome: string; colore: string }[]; riassunto: string
}
