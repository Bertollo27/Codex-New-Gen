// ERRORI del Banco dei movimenti: la classe è quella della base comune (codici BC- per la base, come «dato non
// valido» BC-0001 e «azione sconosciuta» BC-0009); qui solo i codici propri del banco (MV-).
// Il testo è per Nico, il codice per le prove e il registro. Mai un errore ingoiato.
export { ErroreComune } from '../../../comune/src/errori.ts'

export const CODICI_MOVIMENTI = {
  'MV-0001': 'Errore interno del programma, non previsto (finisce anche nella console)',
  'MV-0002': 'Tavolo sconosciuto o non valido',
  'MV-0003': 'Elemento del tavolo sconosciuto, file mancante, troppo grande o di un formato che il banco non apre',
  'MV-0004': 'Effetto grafico illeggibile o di formato sconosciuto (effetto-ng/1)',
  'MV-0005': 'Libreria o cartella da sfogliare non impostata, non raggiungibile o fuori dalle cartelle note',
  'MV-0006': 'Comando della porta di Claude illeggibile o sconosciuto',
} as const

export type CodiceMovimenti = keyof typeof CODICI_MOVIMENTI
export const INTERNO: CodiceMovimenti = 'MV-0001'
