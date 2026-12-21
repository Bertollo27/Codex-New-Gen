// ERRORI del Banco di scultura: la classe è quella della base comune (../comune/src/errori.ts, codici BC- per la base,
// come «dato non valido» BC-0001 e «azione sconosciuta» BC-0009); qui solo i codici propri del Banco di scultura (BS-).
// Il testo è per Nico, il codice per le prove e il registro. Mai un errore ingoiato.
export { ErroreComune } from '../../../comune/src/errori.ts'

export const CODICI_SCULTURA = {
  'BS-0001': 'Ricetta illeggibile o di formato sconosciuto',
  'BS-0002': 'Griglia fuori misura o senza x = 0 al centro',
  'BS-0003': 'Massa non valida (tipo, misure o id ripetuto)',
  'BS-0004': 'Scultura sconosciuta: nessuna scultura con quel codice',
  'BS-0005': 'Versione sconosciuta per questa scultura',
  'BS-0006': 'Pennellata non valida (tipo o misure)',
  'BS-0007': 'Messaggio sconosciuto o non valido',
  'BS-0008': 'Archivio delle sculture illeggibile sul disco',
  'BS-0009': 'Errore interno del programma, non previsto (finisce anche nel registro della console)',
  'BS-0010': 'Modello da importare illeggibile, troppo grande o di un formato che il banco non apre',
  'BS-0011': 'Modello sul tavolo sconosciuto o tavolo non valido',
  'BS-0012': 'Cartella dei modelli studio sconosciuta o non raggiungibile',
  'BS-0013': 'Comando della porta di Claude illeggibile o sconosciuto',
  'BS-0014': 'Script sconosciuto, descritto male o con argomenti non validi',
  'BS-0015': 'Manca il programma (Python o Blender) che serve allo script',
  'BS-0016': 'Argilla da modello importato (volume) mancante, non valida o non ancora usabile qui',
  'BS-0020': 'Ritocco di un modello del tavolo non valido (serve un .glb intero)',
  'BS-0019': 'File 3D che non si converte nel nostro formato (.glb): manca Blender o il file è rotto',
  'BS-0018': 'Ricetta a solidi non valida o che non si costruisce (manifold)',
  'BS-0017': 'Libreria dei modelli: non impostata, cartella fuori dalla libreria, scheda o anteprima non valida',
} as const

export type CodiceScultura = keyof typeof CODICI_SCULTURA
export const INTERNO: CodiceScultura = 'BS-0009'
