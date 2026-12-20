// SCRITTURE SUL DISCO: sempre atomiche (file temporaneo + rinomina), così un'interruzione non lascia mai un file a metà.
// Le letture danno un errore col codice giusto invece di un JSON rotto. Le copie si controllano con l'impronta.
import { appendFileSync, copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { basename, dirname, join } from 'node:path'
import { ErroreComune } from './errori.ts'
import { sha256 } from './firme.ts'

export const esiste = existsSync

export function scriviJson (file: string, x: unknown): void {
  mkdirSync(dirname(file), { recursive: true })
  const tmp = `${file}.${process.pid}.tmp`
  writeFileSync(tmp, JSON.stringify(x))
  renameSync(tmp, file)
}

export function leggiJson<T> (file: string, codice: string, cosa: string): T {
  let testo: string
  try { testo = readFileSync(file, 'utf8') } catch (e) { throw new ErroreComune(`${cosa}: non si legge (${(e as Error).message})`, codice) }
  try { return JSON.parse(testo) as T } catch { throw new ErroreComune(`${cosa}: il file è rotto`, codice) }
}

/** Una riga in fondo al registro: solo aggiunte, mai riscritture. */
export function aggiungiRiga (file: string, x: unknown): void {
  mkdirSync(dirname(file), { recursive: true })
  appendFileSync(file, JSON.stringify(x) + '\n')
}

/** L'impronta SHA-256 dei byte di un file (64 cifre). */
export const improntaFile = (file: string) => sha256(readFileSync(file))

/** Copia un file e controlla che la copia sia identica; se non lo è, la toglie e dà BC-0011. L'originale resta. */
export function copiaControllata (da: string, a: string): void {
  mkdirSync(dirname(a), { recursive: true })
  copyFileSync(da, a)
  if (improntaFile(a) !== improntaFile(da)) { rmSync(a, { force: true }); throw new ErroreComune(`La copia di ${basename(da)} non è uguale all'originale`, 'BC-0011') }
}

/** I file di una cartella, relativi a lei e con «/», in ordine. */
export function fileDi (cartella: string): string[] {
  const fuori: string[] = []
  const giro = (rel: string) => {
    for (const n of readdirSync(join(cartella, rel)).sort()) {
      const r = rel ? `${rel}/${n}` : n
      if (statSync(join(cartella, r)).isDirectory()) giro(r); else fuori.push(r)
    }
  }
  giro('')
  return fuori
}

/**
 * Copia una cartella intera dentro una cartella nuova, file per file con controllo, e lascia l'originale dov'è.
 * Se la destinazione esiste già si ferma (BC-0012); se una copia non torna toglie tutto ciò che ha scritto (BC-0011).
 */
export function copiaCartella (da: string, a: string): string[] {
  if (!existsSync(da) || !statSync(da).isDirectory()) throw new ErroreComune(`La cartella ${basename(da)} non si trova`, 'BC-0010')
  if (existsSync(a)) throw new ErroreComune(`La cartella di destinazione esiste già: ${basename(a)}`, 'BC-0012')
  const file = fileDi(da)
  try { mkdirSync(a, { recursive: true }); for (const f of file) copiaControllata(join(da, f), join(a, f)) } catch (e) { rmSync(a, { recursive: true, force: true }); throw e }
  return file
}
