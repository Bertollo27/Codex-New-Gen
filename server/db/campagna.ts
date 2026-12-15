// Il DATABASE DELLA CAMPAGNA (specs/002-codici-indici-database): un file SQLite per campagna, dati/campagne/<id>.codex.
// La forma dei dati cresce solo per MIGRAZIONI numerate e consecutive (server/db/migrazioni/NNN-nome.sql), ognuna
// applicata tutta o niente; la versione raggiunta sta nel file (PRAGMA user_version). Le tabelle sono del mondo
// (mondo_*, il contenuto) o dello stato di gioco (gioco_*): mai mescolate. SQLite è quello di Node (node:sqlite).

import { DatabaseSync } from 'node:sqlite'
import { mkdirSync, readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'

export interface Migrazione { numero: number; nome: string; sql: string }

/** Le migrazioni di una cartella in ordine di numero. */
export const leggiMigrazioni = (cartella: URL): readonly Migrazione[] => readdirSync(cartella).filter((f) => /^\d{3}-[a-z0-9-]+\.sql$/.test(f)).sort().map((f) => ({
  numero: Number(f.slice(0, 3)), nome: f.slice(4, -4), sql: readFileSync(new URL(f, cartella), 'utf8'),
}))

/** Le migrazioni delle campagne, lette una volta. */
export const MIGRAZIONI = leggiMigrazioni(new URL('./migrazioni/', import.meta.url))

const APERTE = new Map<string, DatabaseSync>()

/** Il database di una campagna, aperto una volta e tenuto aperto; nasce o si aggiorna applicando le migrazioni mancanti. */
export function campagna(dati: string, id: unknown): DatabaseSync {
  if (typeof id !== 'string' || !/^[a-z0-9][a-z0-9-]{0,39}$/.test(id)) throw new Errore(`Campagna non valida: ${String(id)}`)
  const cartella = join(dati, 'campagne')
  const file = join(cartella, `${id}.codex`)
  const gia = APERTE.get(file)
  if (gia) return gia
  mkdirSync(cartella, { recursive: true })
  const db = new DatabaseSync(file)
  try {
    db.exec('PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;')
    migra(db, MIGRAZIONI)
  } catch (e) { db.close(); throw e }
  APERTE.set(file, db)
  return db
}

/** Applica a un database le migrazioni che gli mancano, in ordine, ognuna in una transazione. */
export function migra(db: DatabaseSync, elenco: readonly Migrazione[]) {
  const versione = (db.prepare('PRAGMA user_version').get() as { user_version: number }).user_version
  const ultima = elenco.at(-1)?.numero ?? 0
  if (versione > ultima) throw new Errore(`Questo file è di un programma più nuovo (versione ${versione}, qui ${ultima}): aggiorna il programma`)
  for (const m of elenco.filter((m) => m.numero > versione)) {
    db.exec('BEGIN')
    try {
      db.exec(m.sql)
      db.exec(`PRAGMA user_version = ${m.numero}`)
      db.exec('COMMIT')
    } catch (e) {
      db.exec('ROLLBACK')
      throw new Error(`Migrazione ${String(m.numero).padStart(3, '0')}-${m.nome} non riuscita: ${(e as Error).message}`)
    }
  }
}

/** Chiude tutte le campagne aperte (fine delle prove, spegnimento). */
export function chiudiCampagne() {
  for (const db of APERTE.values()) db.close()
  APERTE.clear()
}
