// Forme PROVVISORIE del suono «adesso» (regola CA11): la schermata Musica della pulsantiera del telecomando
// (specs/013-suono-telecomando). Entrano in condiviso/ solo quando il processo passa nel back.

/** Gli strati del mixer che il master tocca al volo (gli stessi dell'editor del suono). */
export type StratoAdesso = 'orchestra' | 'effetti' | 'momenti'
/** Quanto dura un ritocco della Mano: solo ora (finché non cambia la scena), fino a fine scena, o «tienilo» = diventa programma. */
export type DurataMano = 'solo-ora' | 'fine-scena'
/** Cosa fare col momento clou pronto. */
export type SceltaMomento = 'fine-frase' | 'subito' | 'non-ora' | 'rientra'

export interface ClimaAdesso { umore: number; tensione: number }

export interface SuonoAdesso {
  /** Quello che si sente: lo spartito dell'orchestra, il brano del momento o niente. */
  suona: { nome: string; strato: 'orchestra' | 'momento' | 'silenzio' }
  /** Il clima che il direttore segue adesso, e quello del programma a cui si torna. */
  clima: ClimaAdesso
  programma: ClimaAdesso
  /** programma = automatico; mano = ritoccato dal master, con la sua durata. */
  origine: 'programma' | 'mano'
  mano: { durata: DurataMano } | null
  silenzio: boolean
  momento: { codice: string; nome: string; stato: 'pronto' | 'suona' } | null
  strati: Record<StratoAdesso, number>
}

// ---------- Officina: i tool rapidi del suono (Nico 17/12 11:35: «in officina porti tool rapidi») ----------
export type ParolaMood = 'mo_allegro' | 'mo_sereno' | 'mo_nostalgico' | 'mo_teso' | 'mo_minaccioso' | 'mo_solenne' | 'mo_misterioso' | 'mo_festoso' | 'mo_triste' | 'mo_eroico'
export type ColoreSuono = 'rustico' | 'naturale' | 'sacro' | 'arcano' | 'marziale' | 'nobile' | 'cupo'
export type DoveRapido = 'scheda' | 'tipo'
export type QuandoRapido = 'sempre' | 'evento' | 'intervalli'
/** Un gesto fatto con un tool rapido: si vede nell'elenco e si annulla con un clic. */
export interface FattoRapido { id: string; tool: 'abbina' | 'mood' | 'nonva'; testo: string; prima?: { parole: ParolaMood[]; colore: ColoreSuono | null } }
export interface SuonoRapido {
  /** L'entità in fuoco (la stessa della Bacheca): i tool lavorano su di lei. */
  fuoco: { codice: string; nome: string; tipo: string }
  /** Gli effetti usati di recente, per abbinare in due tocchi (gli altri da «Cerca»). */
  recenti: { codice: string; nome: string }[]
  mood: { parole: ParolaMood[]; colore: ColoreSuono | null }
  /** La prova d'ascolto: il clima che sentirebbe il direttore in quella situazione. */
  prova: { ora: 'alba' | 'giorno' | 'sera' | 'notte'; meteo: 'sereno' | 'pioggia' | 'temporale'; pericolo: number; umore: number; tensione: number }
  fatti: FattoRapido[]
}
