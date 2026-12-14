// I TIPI che server e interfaccia si scambiano. Qui solo forme di dati, mai logica: il front li importa con
// `import type` (lo controlla test/front-senza-logica.test.ts).

/** Una schermata del programma: l'id di una voce dell'albero di navigazione (lo decide il server). */
export type Schermata = string

/** Una voce del pannello di navigazione a sigillo: una schermata con il suo sottogruppo (il giro dopo). */
export interface VoceNavigazione {
  id: Schermata
  nome: string
  icona?: string
  figli: VoceNavigazione[]
}

/** Il sigillo di cera: raggio e posizione del centro in pixel dall'angolo in alto a sinistra della finestra
 *  (il centro può stare fuori schermo: si vede solo la parte di cera che resta dentro). */
export interface FormaSigillo { raggio: number; x: number; y: number; attivazione: number } // attivazione: raggio dell'area che apre il sigillo al passaggio del mouse

/** La forma delle raggiere del sigillo, plasmabile: il sigillo stesso, lo spessore di ogni giro (in pixel, uno per giro: tanti giri
 *  quanti sono gli spessori), quanto spazio in più prende la sezione aperta, l'arco coperto (gradi, 0 = verso destra,
 *  90 = verso il basso) e lo stacco fra due giri. */
export interface FormaRaggiere { sigillo: FormaSigillo; spessori: number[]; pesoAperta: number; da: number; a: number; stacco: number }

/** Il pannello di navigazione com'è salvato: albero delle schermate e forma delle raggiere, con la versione. */
export interface Navigazione { versione: number; albero: VoceNavigazione[]; forma: FormaRaggiere }

/** Cosa mostra una schermata: il suo nome e la strada dal primo giro, l'ambiente (storia, officina, tavolo: dà l'aspetto),
 *  il nodo della mappa di progetto a cui rimanda e se è ancora da progettare. */
export interface Pagina { schermata: Schermata; nome: string; percorso: string[]; ambiente: string; stato: 'da-progettare' | 'in-prova'; cosa: string; nodo?: string; tool?: Tool; tab?: Schermata } // tab: dove porta il tasto Tab (l'altra vista dello stesso tool)
/** I tool che una pagina può mostrare (il resto della pagina sono i tasselli di Plasma). */
export type Tool = 'bolle-mappa' | 'bolle-glifo'

// ---------- tool a bolle (Mappa, Glifo, Bacheca) ----------
export type FamigliaBolla = 'pg' | 'png' | 'quest' | 'luogo' | 'ogg'
/** Una bolla: sulla Mappa un punto (o l'area, se è un luogo) in metri, oppure null se non ha un posto (una quest);
 *  nel Glifo il suo posto nella tela delle bolle (un luogo è un cerchio che contiene). */
export interface Bolla {
  id: string; nome: string; f: FamigliaBolla; dentro: string | null; stato?: string
  mappa: { x: number; y: number; w?: number; h?: number } | null
  glifo: { x: number; y: number; r?: number }
}
export interface LegameBolle { a: string; b: string; grado: 1 | 2 | 3; tipo: string }
export interface MondoBolle {
  bolle: Bolla[]; legami: LegameBolle[]
  tipiLegame: { id: string; nome: string; colore: string }[]
  categorie: { id: FamigliaBolla; nome: string; colore: string }[]
  percorsi: Record<string, string[]> // le tappe di una quest, in ordine
  carattere: Record<FamigliaBolla, string>
}
/** Il contesto che decide quali petali nascono. */
export interface ContestoPetali { ambiente: 'officina' | 'tavolo'; momento: 'esplorazione' | 'combattimento'; schermata: 'mappa' | 'glifo' | 'bacheca' }
export type StatoVoce = 'attiva' | 'vicina' | 'riserva'
/** Una voce di una foglia (un dialogo, una descrizione per ambito): lo stato lo decide la situazione. */
export interface VocePetalo { id: string; nome: string; testo: string; stato: StatoVoce; ambito: string; colore?: string; fondamentale?: boolean }
/** Un petalo: un campo della scheda che nasce dalla ricetta del tipo. icona = il nome della sua icona. */
export interface Petalo {
  id: string; nome: string; k: string; icona: string; colore: string; testo: string; figli: Petalo[]
  voci?: VocePetalo[]; conta?: Record<StatoVoce, number>; stato?: StatoVoce
}
/** Il fuoco comune: la bolla in focus, la catena dei petali aperti, chi le è vicino e il carattere del suo tipo. */
export interface Fuoco { id: string | null; aperti: string[]; vicini: string[]; carattere?: string }

/** Una campagna nell'ingresso «Le mie campagne»: il gioco su cui poggia e il ruolo di chi la apre. */
export interface Campagna { id: string; nome: string; gioco: string; ruolo: 'master' | 'giocatore'; descrizione: string }

/** I tipi di tassello che l'interfaccia sa disegnare. Il resto (posto, misura, testo, azione) è un dato. */
export type TipoTassello = 'bottone' | 'icona' | 'testo' | 'pannello' | 'figura' | 'francobollo'

/** Un tassello della disposizione: posto e misura in percentuale della tela, così vale su PC e telefono. */
export interface Tassello {
  id: string
  tipo: TipoTassello
  x: number; y: number; w: number; h: number // 0-100
  testo?: string
  icona?: string // un carattere o un emoji, per ora
  azione?: string // il nome di un'azione del catalogo; senza = «da collegare»
  francobollo?: string // solo per il tipo francobollo: l'id del pezzo del Codex di prima che rappresenta
}

/** Un pezzo del Codex di prima (editor, pagina, demo) con la sua anteprima, da piazzare in Plasma. */
export interface Francobollo { id: string; nome: string; area: string; cosa: string; link: string; immagine?: string }

/** I francobolli raggruppati per area, come li dà il server. */
export interface GruppoFrancobolli { area: string; francobolli: Francobollo[] }

/** La disposizione di una schermata, con la sua versione (ogni salvataggio ne fa una nuova, si torna indietro). */
export interface Disposizione { schermata: Schermata; versione: number; tasselli: Tassello[] }

/** Un'azione del catalogo, come la vede l'interfaccia. */
export interface VoceCatalogo { nome: string; descrizione: string; area: string; simulata?: boolean }

/** Una nota o un messaggio di chat lasciato su un tassello. */
export interface Nota {
  id: number
  schermata: Schermata
  tassello: string | null
  testo: string
  tipo: 'nota' | 'chat' | 'richiesta' // richiesta = premuto un tassello «da collegare»
  da: 'nico' | 'claude'
  quando: string
  fatta: boolean
}

/** Cosa si manda al server per eseguire un'azione, e cosa torna. */
export interface Richiesta { nome: string; dati?: unknown }
export type Risposta = { ok: true; esito: unknown } | { ok: false; errore: string }
