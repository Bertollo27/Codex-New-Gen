// IL MODELLO A LIVELLI PER LA LIBRERIA (Nico 21/12: «in libreria quando un pezzo viene diviso dal dissettore il modello
// viene sempre caricato nella versione a livelli»). Quando la divisione è confermata, la pagina costruisce un .glb con un
// nodo per gruppo e una maglia per pezzo (nome, zona, materiale e tag negli extras) e il Banco lo scrive ACCANTO al posto
// d'origine del modello, col nome <nome>.livelli.glb. Formato concordato col banco dello scultore il 21/12: la libreria
// apre questo file al posto dell'originale (che intanto è incamerato nel fascicolo). Scrittura atomica.
import { mkdirSync, renameSync, writeFileSync } from 'node:fs'
import { basename, dirname, extname, join } from 'node:path'
import { leggi, registra, type Contesto } from '../../../comune/src/fascicolo.ts'
import { ErroreComune } from './errori.ts'

export const MAX_LIVELLI = 1024 * 1024 * 1024

/** Dove va il file a livelli di un modello che stava in `origine`. */
export const fileLivelli = (origine: string) => join(dirname(origine), `${basename(origine, extname(origine))}.livelli.glb`)

export function salvaLivelli (ctx: Contesto, d: { codice: string; byte: unknown; pezzi: unknown }): { percorso: string; byte: number } {
  const x = leggi(ctx, d.codice)
  if (!x.modello) throw new ErroreComune('Livelli: il modello non è nella libreria', 'BC-0010')
  const b = d.byte
  if (!(b instanceof Uint8Array) || b.length < 20) throw new ErroreComune('Livelli: file non valido', 'BC-0001')
  if (b[0] !== 0x67 || b[1] !== 0x6c || b[2] !== 0x54 || b[3] !== 0x46) throw new ErroreComune('Livelli: non è un .glb', 'BC-0001')
  if (b.length > MAX_LIVELLI) throw new ErroreComune('Livelli: troppo grande', 'BC-0001')
  const pezzi = typeof d.pezzi === 'number' && Number.isInteger(d.pezzi) && d.pezzi >= 0 ? d.pezzi : 0
  const f = fileLivelli(x.modello.origine)
  mkdirSync(dirname(f), { recursive: true })
  const tmp = `${f}.${process.pid}.tmp`
  writeFileSync(tmp, b)
  renameSync(tmp, f)
  registra(ctx, d.codice, 'banco.livelli', { percorso: f, byte: b.length, pezzi })
  return { percorso: f, byte: b.length }
}
