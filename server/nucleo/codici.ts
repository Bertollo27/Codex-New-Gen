// CODICI FISSI (regola V1): per le cose che si rinominano il codice contiene solo tipo e àncora (es. cn-5H2D).
// L'àncora è casuale, di 4 segni senza lettere che si confondono (niente I, L, O, U), e non si ripete.

import { randomInt } from 'node:crypto'
import type { TipoEntita } from '../../condiviso/tipi.ts'

const SEGNI = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'

export function nuovoCodice(tipo: string, presi: Iterable<string>): string {
  const usati = new Set(presi)
  for (;;) {
    let ancora = ''
    for (let i = 0; i < 4; i++) ancora += SEGNI[randomInt(SEGNI.length)]
    const codice = `${tipo}-${ancora}`
    if (!usati.has(codice)) return codice
  }
}

/** I tipi delle entità del mondo (le famiglie che le pagine già usano). */
export const TIPI_ENTITA: readonly TipoEntita[] = ['pg', 'png', 'quest', 'luogo', 'ogg']

/** Il tipo di un codice d'entità, o null se non è un codice d'entità valido. */
export function tipoDelCodice(codice: unknown): TipoEntita | null {
  const m = typeof codice === 'string' ? /^([a-z]+)-[0-9A-HJKMNP-TV-Z]{4}$/.exec(codice) : null
  return m && (TIPI_ENTITA as readonly string[]).includes(m[1]) ? m[1] as TipoEntita : null
}
