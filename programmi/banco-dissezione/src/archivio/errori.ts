// ERRORI del Banco: la classe è quella comune (../comune/src/errori.ts, codici BC- per la base); qui solo i codici
// propri del Banco (BD-). Il testo è per Nico, il codice per le prove e il registro. Mai un errore ingoiato.
// I codici BD-0001..0008, 0010, 0012, 0014, 0015 sono passati alla base comune (BC-) il 20/12/2026 e non si riusano.
export { ErroreComune } from '../../../comune/src/errori.ts'

export const CODICI_BANCO = {
  'BD-0009': 'File del Banco nel browser non riconosciuto (formato diverso da banco-analisi/1)',
  'BD-0011': 'Errore interno del programma, non previsto (finisce anche nel registro della console)',
  'BD-0013': 'File del modello illeggibile',
  'BD-0016': "L'officina (foto e riconoscitore delle pose) non si apre, si è fermata o non ha finito in tempo",
  'BD-0017': 'Nelle foto non si trova una figura umana in piedi',
  'BD-0018': 'Il riconoscitore a zone (programma residente) non risponde: spento o non installato',
  'BD-0019': 'Risposta del riconoscitore a zone in una forma sconosciuta o per un altro modello',
  'BD-0020': 'Il riconoscitore a zone non è riuscito a completare la cosa dal campione',
  'BD-0021': 'Bambola di riferimento illeggibile, incompleta o non ancora portata nel Banco',
  'BD-0023': 'Spezzato impossibile: nello scheletro mancano anche o spalle',
  'BD-0022': 'Scheletro segnato a mano senza i punti che lo reggono (sommità della testa e anche)',
} as const

export type CodiceBanco = keyof typeof CODICI_BANCO
export const INTERNO: CodiceBanco = 'BD-0011'
