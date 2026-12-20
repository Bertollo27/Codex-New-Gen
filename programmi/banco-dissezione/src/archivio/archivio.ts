// L'ARCHIVIO DEL BANCO sulla base comune: codici «bd-», file «banco-fascicolo/1», la catena del Banco (catena.json).
import catenaJson from './catena.json' with { type: 'json' }
import type { DefCatena } from '../../../comune/src/catena.ts'
import type { Archivio, Contesto } from '../../../comune/src/fascicolo.ts'

export const CATENA: DefCatena = catenaJson as DefCatena
export const ARCHIVIO: Archivio = { prefisso: 'bd', formato: 'banco-fascicolo/1', catena: CATENA }

/** Il contesto del Banco: la cartella dei dati e, solo nelle prove, un'altra catena o un altro orologio. */
export const contesto = (dati: string, o: { catena?: DefCatena; adesso?: () => string } = {}): Contesto =>
  ({ dati, archivio: { ...ARCHIVIO, catena: o.catena ?? CATENA }, adesso: o.adesso })
