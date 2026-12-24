// ERRORI del Banco della scena: la classe è quella della base comune (codici BC-); qui i codici propri (SC-).
// Il testo è per Nico, il codice per le prove e il registro. Mai un errore ingoiato.
export { ErroreComune } from '../../../comune/src/errori.ts'

export const CODICI_SCENA = {
  'SC-0001': 'Errore interno del programma, non previsto (finisce anche nella console)',
  'SC-0002': 'Ricetta, seme o cursore non validi',
  'SC-0003': 'Motore dei modelli non trovato, Python senza bpy o generazione fallita',
  'SC-0004': 'File della scena mancante o fuori dalla cartella del banco',
} as const

export type CodiceScena = keyof typeof CODICI_SCENA
export const INTERNO: CodiceScena = 'SC-0001'
