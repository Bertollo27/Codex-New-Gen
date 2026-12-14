// CODICI FISSI (regola V1): per le cose che si rinominano il codice contiene solo tipo e àncora (es. cn-5H2D).
// L'àncora è casuale, di 4 segni senza lettere che si confondono (niente I, L, O, U), e non si ripete.

import { randomInt } from 'node:crypto'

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
