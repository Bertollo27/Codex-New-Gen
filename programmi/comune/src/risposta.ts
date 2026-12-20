// RISPOSTE fra programma e pagina: o il risultato o l'errore col suo codice. Nessun errore si perde: quelli non
// previsti prendono il codice «interno» del programma e finiscono anche nella console.
import { ErroreComune } from './errori.ts'

export type Risposta<T> = { ok: true; valore: T } | { ok: false; codice: string; messaggio: string }

const sbagliato = (e: unknown, interno: string): Risposta<never> => {
  if (e instanceof ErroreComune) return { ok: false, codice: e.codice, messaggio: e.message }
  console.error(e)
  return { ok: false, codice: interno, messaggio: `Errore interno: ${(e as Error)?.message ?? String(e)}` }
}

export function rispondi<T> (f: () => T, interno: string): Risposta<T> {
  try { return { ok: true, valore: f() } } catch (e) { return sbagliato(e, interno) }
}

export async function rispondiAsync<T> (f: () => Promise<T>, interno: string): Promise<Risposta<T>> {
  try { return { ok: true, valore: await f() } } catch (e) { return sbagliato(e, interno) }
}
