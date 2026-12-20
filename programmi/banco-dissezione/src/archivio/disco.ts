// SCRITTURE SUL DISCO del Banco: sempre atomiche (file temporaneo + rinomina), così un'interruzione non lascia mai un
// file a metà. Le letture danno un errore col codice giusto invece di un JSON rotto.
import { appendFileSync, existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { ErroreBanco, type CodiceErrore } from './errori.ts'

export function scriviJson (file: string, x: unknown): void {
  mkdirSync(dirname(file), { recursive: true })
  const tmp = `${file}.${process.pid}.tmp`
  writeFileSync(tmp, JSON.stringify(x))
  renameSync(tmp, file)
}

export function leggiJson<T> (file: string, codice: CodiceErrore, cosa: string): T {
  let testo: string
  try { testo = readFileSync(file, 'utf8') } catch (e) { throw new ErroreBanco(`${cosa}: non si legge (${(e as Error).message})`, codice) }
  try { return JSON.parse(testo) as T } catch { throw new ErroreBanco(`${cosa}: il file è rotto`, codice) }
}

export const esiste = existsSync

/** Una riga in fondo al registro: solo aggiunte, mai riscritture. */
export function aggiungiRiga (file: string, x: unknown): void {
  mkdirSync(dirname(file), { recursive: true })
  appendFileSync(file, JSON.stringify(x) + '\n')
}
