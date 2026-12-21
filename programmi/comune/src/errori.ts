// ERRORI COMUNI dei programmi a sé: una sola classe (ErroreComune) e un CODICE FISSO per ogni errore, che non cambia se
// cambia il testo. Prefisso per chi lo lancia: BC- la base comune, BD- il Banco di Dissezione, BP- la Bottega di pittura.
// Ogni programma tiene la sua tabella dei codici; qui stanno solo quelli della base. Mai un errore ingoiato.
export const CODICI_COMUNI = {
  'BC-0001': 'Dato in ingresso non valido (manca, tipo sbagliato o fuori misura)',
  'BC-0002': 'Fascicolo inesistente: nessun oggetto con quel codice',
  'BC-0003': 'Fascicolo illeggibile o rotto sul disco',
  'BC-0004': 'Impronta che non torna: due file diversi con lo stesso codice',
  'BC-0005': 'Voce sconosciuta: non è nella catena',
  'BC-0006': 'Manca una voce da cui questa dipende',
  'BC-0007': "Cancello chiuso: serve prima l'approvazione",
  'BC-0008': 'Analisi illeggibile o rotta sul disco',
  'BC-0009': 'Azione sconosciuta',
  'BC-0010': 'Il file non si trova (né al suo posto né nella libreria)',
  'BC-0011': "Copia non riuscita o diversa dall'originale: niente è stato spostato",
  'BC-0012': "Restituzione impossibile: al posto d'origine c'è già un file",
  'BC-0013': 'Niente da annullare: nello storico della voce non ci sono versioni precedenti',
} as const

export type CodiceComune = keyof typeof CODICI_COMUNI

/** Un codice d'errore: due lettere del programma, trattino, quattro cifre. */
export const FORMA_CODICE = /^[A-Z]{2}-\d{4}$/

export class ErroreComune extends Error {
  readonly codice: string
  constructor (messaggio: string, codice: string) {
    super(messaggio)
    if (!FORMA_CODICE.test(codice)) throw new Error(`Codice d'errore malformato: ${codice}`)
    this.name = 'ErroreComune'; this.codice = codice
  }
}
