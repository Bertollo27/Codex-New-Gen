// DOVE STANNO DATI E MOTORE, come negli altri banchi: la variabile d'ambiente (prove), poi impostazioni.json nella
// cartella del programma per l'utente (%APPDATA%\banco-scena), poi i posti di partenza. Un percorso non assoluto o
// un file rotto non fermano il banco: si usa il passo dopo.
//   impostazioni.json = { "dati": "D:\\NG-3D\\banco-scena",
//                         "python": "C:\\NG-3D\\motore-modelli\\python\\Scripts\\python.exe",
//                         "motore": "C:\\Users\\nicob\\codex-new-gen\\programmi\\motore-modelli\\codice" }
// Il motore sta nel repository (programmi/motore-modelli, del thread della libreria di regole): se l'impostazione
// manca, il banco lo cerca accanto a sé nella copia del repository da cui si aggiorna (aggiornamento.json).
import { existsSync, readFileSync } from 'node:fs'
import { isAbsolute, join } from 'node:path'
import type { Motore } from '../laboratorio/motore.ts'

function leggi (cartellaUtente: string, nome = 'impostazioni.json'): Record<string, unknown> {
  const f = join(cartellaUtente, nome)
  if (!existsSync(f)) return {}
  try { const d = JSON.parse(readFileSync(f, 'utf8').replace(/^\uFEFF/, '')); return d && typeof d === 'object' ? d : {} } catch { return {} }
}
const assoluto = (x: unknown) => typeof x === 'string' && isAbsolute(x) ? x : undefined

export function cartellaDati (env: string | undefined, cartellaUtente: string, documenti: string): string {
  return env || assoluto(leggi(cartellaUtente).dati) || join(documenti, 'Banco della scena')
}

/** Il motore: Python (con bpy) e cartella del codice. Senza impostazioni: il python del sistema e il motore nella
 *  copia del repository da cui il banco si aggiorna. */
export function motore (env: { python?: string; motore?: string }, cartellaUtente: string): Motore {
  const imp = leggi(cartellaUtente), agg = leggi(cartellaUtente, 'aggiornamento.json')
  const repo = assoluto(agg.sorgente)
  const codice = env.motore || assoluto(imp.motore) || (repo ? join(repo, 'programmi', 'motore-modelli', 'codice') : '')
  const python = env.python || assoluto(imp.python) || (process.platform === 'win32' ? 'python' : 'python3')
  return { python, codice, script: 'catena.py' }
}

/** La cartella delle regole del motore (pannello.json): accanto a quella del codice. */
export const cartellaRegole = (m: Motore) => join(m.codice, '..', 'regole')
