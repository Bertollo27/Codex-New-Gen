// FIRME E IMPRONTE: funzioni pure. Una firma dice da cosa dipende un dato (voce, versione del calcolo, parametri, firme
// degli ingressi, impronta del risultato): se una di queste cose cambia, cambia la firma e il dato è «da rifare».
import { createHash } from 'node:crypto'

/** JSON con le chiavi in ordine: lo stesso oggetto dà sempre lo stesso testo. */
export function jsonStabile (x: unknown): string {
  if (x === null || typeof x !== 'object') return JSON.stringify(x) ?? 'null'
  if (Array.isArray(x)) return '[' + x.map(jsonStabile).join(',') + ']'
  const o = x as Record<string, unknown>
  return '{' + Object.keys(o).filter((k) => o[k] !== undefined).sort().map((k) => JSON.stringify(k) + ':' + jsonStabile(o[k])).join(',') + '}'
}

export const sha256 = (x: string | Uint8Array) => createHash('sha256').update(x).digest('hex')

export interface Firmabile { voce: string; versione: string; parametri: Record<string, unknown>; ingressi: Record<string, string>; contenuto: string }

/** L'impronta del risultato (16 cifre): un ritocco a mano cambia i dati, quindi la firma, quindi tutto ciò che sta a valle. */
export const improntaDati = (dati: unknown) => sha256(jsonStabile(dati)).slice(0, 16)

/** La firma di una voce: 16 cifre esadecimali (64 bit), abbastanza per distinguere i calcoli di un oggetto. */
export function firmaVoce (f: Firmabile): string {
  return sha256(jsonStabile({ voce: f.voce, versione: f.versione, parametri: f.parametri, ingressi: f.ingressi, contenuto: f.contenuto })).slice(0, 16)
}

/**
 * Il codice fisso di un file dalla sua impronta (SHA-256 dei byte): rinominarlo non lo cambia. Col prefisso «bd» è il
 * codice del modello nel Banco: un altro programma che usa lo stesso prefisso per lo stesso file trova lo stesso codice.
 */
export const codiceDaImpronta = (impronta: string, prefisso = 'bd') => `${prefisso}-${impronta.slice(0, 12)}`

/** La forma di un codice fisso col suo prefisso. */
export const formaCodice = (prefisso: string) => new RegExp(`^${prefisso}-[0-9a-f]{12}$`)
