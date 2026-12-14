// Le icone della LEGENDA (approvata da Nico il 14/12/2026): un dato unico nel server (azione legenda.leggi), letto
// una volta all'avvio. Un'icona c'è solo se la stessa cosa compare in più editor e va riconosciuta al volo; il resto
// è testo. Formato: sfondo bianco, disegno scuro, perimetro circolare neutro; il perimetro prende il colore della
// matrioska solo per le icone che rappresentano un valore (matrioska = true). Crediti: docs/crediti-icone.md.

import { azione } from './server.ts'
import type { IconaLegenda } from '../../condiviso/tipi.ts'

const ICONE = new Map<string, IconaLegenda>()

/** Legge la legenda dal server (una volta sola, prima di mostrare il programma). */
export async function caricaLegenda() {
  if (ICONE.size) return
  for (const i of await azione<IconaLegenda[]>('legenda.leggi')) ICONE.set(i.codice, i)
}

export const icona = (codice: string | undefined) => (codice ? ICONE.get(codice) : undefined)

/** Il disegno come SVG in testo (per le pagine disegnate a mano), o null se il codice non è nella legenda. */
export const svgIcona = (codice: string | undefined) => {
  const i = icona(codice)
  return i ? `<svg class="ng-disegno" viewBox="0 0 512 512" fill="currentColor" aria-hidden="true">${i.svg}</svg>` : null
}
