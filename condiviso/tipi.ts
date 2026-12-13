// I TIPI che server e interfaccia si scambiano. Qui solo forme di dati, mai logica: il front li importa con
// `import type` (lo controlla test/front-senza-logica.test.ts).

/** Le schermate del programma. */
export type Schermata = 'officina' | 'tavolo'

/** I tipi di tassello che l'interfaccia sa disegnare. Il resto (posto, misura, testo, azione) è un dato. */
export type TipoTassello = 'bottone' | 'icona' | 'testo' | 'pannello' | 'figura'

/** Un tassello della disposizione: posto e misura in percentuale della tela, così vale su PC e telefono. */
export interface Tassello {
  id: string
  tipo: TipoTassello
  x: number; y: number; w: number; h: number // 0-100
  testo?: string
  icona?: string // un carattere o un emoji, per ora
  azione?: string // il nome di un'azione del catalogo; senza = «da collegare»
}

/** La disposizione di una schermata, con la sua versione (ogni salvataggio ne fa una nuova, si torna indietro). */
export interface Disposizione { schermata: Schermata; versione: number; tasselli: Tassello[] }

/** Un'azione del catalogo, come la vede l'interfaccia. */
export interface VoceCatalogo { nome: string; descrizione: string; area: string }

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
