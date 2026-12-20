// ERRORI della Bottega: codici fissi BP-nnnn, che non cambiano se cambia il testo. Il testo è per Nico, il codice
// per le prove e il registro. Mai un errore ingoiato: chi lo prende lo mostra o lo scrive nel registro.
export const CODICI_ERRORE = {
  'BP-0001': 'Dato in ingresso non valido (manca, tipo sbagliato o fuori misura)',
  'BP-0002': 'Pacchetto di stile illeggibile o di formato sconosciuto',
  'BP-0003': 'Pacchetto senza la decisione di Nico: uno stile entra in bottega solo dopo il suo sì',
  'BP-0004': 'Un file del pacchetto manca o sta fuori dalla sua cartella',
  'BP-0005': 'Stesso codice e stessa versione di uno stile già in bottega, ma contenuto diverso',
  'BP-0006': 'Versione più vecchia di quella già in bottega',
  'BP-0007': 'Stile sconosciuto: non è in bottega',
  'BP-0008': 'Profilo sconosciuto per questo stile',
  'BP-0009': 'Blocco o voce sconosciuti, o valore fuori dai limiti della voce',
  'BP-0010': 'Nome di profilo già usato da un profilo predefinito, oppure non valido',
  'BP-0011': 'Azione sconosciuta',
  'BP-0012': 'Catalogo o profili illeggibili sul disco',
  'BP-0013': 'Copia del pacchetto non riuscita o diversa dall\'originale: niente è entrato',
  'BP-0014': 'Errore interno del programma, non previsto (finisce anche nel registro della console)',
} as const

export type CodiceErrore = keyof typeof CODICI_ERRORE

// Provvisoria: diventa la classe generica della base comune quando il thread del Banco la unisce.
export class ErroreBottega extends Error {
  readonly codice: CodiceErrore
  constructor (messaggio: string, codice: CodiceErrore) { super(messaggio); this.name = 'ErroreBottega'; this.codice = codice }
}

/** Lettura di un JSON con l'errore giusto invece di un'eccezione qualunque. */
export function leggiJson<T> (testo: () => string, codice: CodiceErrore, cosa: string): T {
  let t: string
  try { t = testo() } catch (e) { throw new ErroreBottega(`${cosa}: non si legge (${(e as Error).message})`, codice) }
  try { return JSON.parse(t) as T } catch { throw new ErroreBottega(`${cosa}: il file è rotto`, codice) }
}
