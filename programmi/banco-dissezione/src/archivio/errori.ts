// ERRORI del Banco: una sola classe (ErroreBanco, distinta da quella di NG: il Banco è un programma a sé) e un CODICE
// FISSO per ognuno, che non cambia se cambia il testo. Il testo è per Nico, il codice per le prove e il registro. Mai un
// errore ingoiato: chi lo prende lo mostra o lo scrive nel registro.
export const CODICI_ERRORE = {
  'BD-0001': 'Dato in ingresso non valido (manca, tipo sbagliato o fuori misura)',
  'BD-0002': 'Fascicolo inesistente: nessun modello con quel codice',
  'BD-0003': 'Fascicolo illeggibile o rotto sul disco',
  'BD-0004': 'Impronta che non torna: due modelli diversi con lo stesso codice',
  'BD-0005': 'Voce sconosciuta: non è nella catena',
  'BD-0006': 'Manca una voce da cui questa dipende',
  'BD-0007': "Cancello chiuso: serve prima l'approvazione",
  'BD-0008': 'Analisi illeggibile o rotta sul disco',
  'BD-0009': 'File del Banco nel browser non riconosciuto (formato diverso da banco-analisi/1)',
  'BD-0010': 'Azione sconosciuta',
} as const

export type CodiceErrore = keyof typeof CODICI_ERRORE

export class ErroreBanco extends Error {
  readonly codice: CodiceErrore
  constructor (messaggio: string, codice: CodiceErrore) { super(messaggio); this.name = 'ErroreBanco'; this.codice = codice }
}
