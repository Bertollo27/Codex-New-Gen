// Gli ERRORI DI NG (conversione a VibeRight, 16/12/2026): una sola classe per tutto il programma (server, moduli,
// simulazioni) e un CODICE FISSO per ogni errore, che non cambia se cambia il testo. Il testo è per il master, il
// codice per le prove, il registro e l'assistente. Un errore senza codice prende NG-0000: i codici si assegnano a
// mano a mano che i pezzi passano in rifinitura (mestiere «rifinisci»), e la prova test/errori.test.ts impedisce che
// gli errori senza codice aumentino.

/** L'elenco dei codici: il codice è la chiave, il valore dice in una riga cosa vuol dire. Si aggiunge, non si cambia. */
export const CODICI_ERRORE = {
  'NG-0000': 'Errore ancora senza codice proprio (da assegnare in rifinitura)',
  'NG-0001': "Azione sconosciuta: il nome non è nel catalogo",
  'NG-0002': 'Richiesta non leggibile: il corpo non è JSON valido',
  'NG-0003': 'Errore interno del programma, non previsto',
  'NG-0004': 'Lentezza non valida: dati mancanti o fuori misura (condiviso/schemi/lentezza.schema.json)',
  'NG-0005': 'Niente da annullare: nel registro della campagna non ci sono azioni ancora attive',
} as const

export type CodiceErrore = keyof typeof CODICI_ERRORE

/** Un errore previsto, da mostrare al master: testo chiaro più codice fisso. */
export class Errore extends Error {
  readonly codice: CodiceErrore
  constructor(messaggio: string, codice: CodiceErrore = 'NG-0000') {
    super(messaggio)
    this.name = 'Errore'
    this.codice = codice
  }
}

/** Il codice di qualunque cosa sia stata lanciata: Errore porta il suo, JSON rotto è NG-0002, il resto NG-0003. */
export function codiceDi(e: unknown): CodiceErrore {
  if (e instanceof Errore) return e.codice
  if (e instanceof SyntaxError) return 'NG-0002'
  return 'NG-0003'
}
