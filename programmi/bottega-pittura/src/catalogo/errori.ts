// ERRORI della Bottega: la classe è quella della base comune (../comune/src/errori.ts, codici BC- per la base, come
// «dato non valido» BC-0001, «azione sconosciuta» BC-0009, «copia non riuscita» BC-0011); qui solo i codici propri
// della Bottega (BP-). Il testo è per Nico, il codice per le prove e il registro. Mai un errore ingoiato.
// BP-0001, BP-0011 e BP-0013 sono passati alla base comune (BC-) il 20/12/2026 e non si riusano.
export { ErroreComune } from '../../../comune/src/errori.ts'

export const CODICI_BOTTEGA = {
  'BP-0002': 'Pacchetto di stile illeggibile o di formato sconosciuto',
  'BP-0003': 'Pacchetto senza la decisione di Nico: uno stile entra in bottega solo dopo il suo sì',
  'BP-0004': 'Un file del pacchetto manca o sta fuori dalla sua cartella',
  'BP-0005': 'Stesso codice e stessa versione di uno stile già in bottega, ma contenuto diverso',
  'BP-0006': 'Versione più vecchia di quella già in bottega',
  'BP-0007': 'Stile sconosciuto: non è in bottega',
  'BP-0008': 'Profilo sconosciuto per questo stile',
  'BP-0009': 'Blocco o voce sconosciuti, o valore fuori dai limiti della voce',
  'BP-0010': 'Nome di profilo già usato da un profilo predefinito, oppure non valido',
  'BP-0012': 'Catalogo o profili illeggibili sul disco',
  'BP-0014': 'Errore interno del programma, non previsto (finisce anche nel registro della console)',
} as const

export type CodiceBottega = keyof typeof CODICI_BOTTEGA
export const INTERNO: CodiceBottega = 'BP-0014'
