// Il database del programma (SQLite di Node). Le MIGRAZIONI sono numerate e consecutive: la 1 crea la prima tabella,
// ogni cambio di forma è una migrazione nuova in fondo all'elenco, mai una modifica a una vecchia.

import { DatabaseSync } from 'node:sqlite'
import { mkdirSync } from 'node:fs'
import { dirname } from 'node:path'

const MIGRAZIONI: string[] = [
  // 1: le disposizioni delle schermate (modo Plasma), una riga per versione
  `CREATE TABLE disposizioni (schermata TEXT NOT NULL, versione INTEGER NOT NULL, tasselli TEXT NOT NULL, quando TEXT NOT NULL, PRIMARY KEY (schermata, versione))`,
  // 2: note e chat sui tasselli
  `CREATE TABLE note (id INTEGER PRIMARY KEY AUTOINCREMENT, schermata TEXT NOT NULL, tassello TEXT, testo TEXT NOT NULL, tipo TEXT NOT NULL, da TEXT NOT NULL, quando TEXT NOT NULL, fatta INTEGER NOT NULL DEFAULT 0)`,
  // 3: il pannello di navigazione a sigillo (albero delle schermate e forma delle raggiere), una riga per versione
  `CREATE TABLE navigazione (versione INTEGER PRIMARY KEY, albero TEXT NOT NULL, forma TEXT NOT NULL, quando TEXT NOT NULL)`,
]

export function apriDatabase(file: string): DatabaseSync {
  if (file !== ':memory:') mkdirSync(dirname(file), { recursive: true })
  const db = new DatabaseSync(file)
  db.exec('PRAGMA journal_mode = WAL')
  const fatta = Number((db.prepare('PRAGMA user_version').get() as { user_version: number }).user_version)
  for (let i = fatta; i < MIGRAZIONI.length; i++) {
    db.exec('BEGIN')
    try { db.exec(MIGRAZIONI[i]); db.exec(`PRAGMA user_version = ${i + 1}`); db.exec('COMMIT') } catch (e) { db.exec('ROLLBACK'); throw e }
  }
  return db
}
