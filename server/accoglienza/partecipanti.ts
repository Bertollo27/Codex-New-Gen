// CHI GIOCA nella campagna (specs/004-telefoni-al-tavolo): il legame profilo del giocatore → PG, stato di gioco.
// Nasce una volta (invito o master) e resta: il dispositivo di quel profilo entra al tavolo come quel PG, sempre.

import type { DatabaseSync } from 'node:sqlite'
import { Errore } from '../azioni/catalogo.ts'
import * as anagrafe from '../nucleo/anagrafe.ts'
import { campagna } from '../db/campagna.ts'
import * as rubrica from './rubrica.ts'
import type { Entita, Partecipante } from '../../condiviso/tipi.ts'

function pgValido(db: DatabaseSync, pg: unknown): string | null {
  if (pg === null || pg === undefined || pg === '') return null
  const e = anagrafe.leggi(db, pg)
  if (e.tipo !== 'pg') throw new Errore(`${e.nome} non è un PG`)
  return e.codice
}

export const elenco = (db: DatabaseSync): Partecipante[] => db.prepare('SELECT profilo, pg, creato FROM gioco_partecipanti ORDER BY creato, profilo').all() as unknown as Partecipante[]

/** Lega un profilo a un PG (o alla campagna, PG ancora da fare). Un PG ha un solo profilo; il legame «senza PG» lascia il posto al PG. */
export function lega(l: rubrica.LuogoRubrica, id: string, profilo: string, pg: unknown): Partecipante[] {
  const db = campagna(l.dati, id)
  const codice = pgValido(db, pg)
  const di = db.prepare('SELECT profilo FROM gioco_partecipanti WHERE pg = ?').get(codice) as { profilo: string } | undefined
  if (codice && di && di.profilo !== profilo) throw new Errore('Questo PG è già di un altro giocatore')
  db.exec('BEGIN')
  try {
    if (codice) db.prepare('DELETE FROM gioco_partecipanti WHERE profilo = ? AND pg IS NULL').run(profilo)
    else if ((db.prepare('SELECT 1 FROM gioco_partecipanti WHERE profilo = ?').get(profilo))) { db.exec('COMMIT'); return elenco(db) }
    const nuovo = db.prepare('INSERT OR IGNORE INTO gioco_partecipanti (profilo, pg, creato) VALUES (?, ?, ?)').run(profilo, codice, new Date().toISOString()).changes
    db.exec('COMMIT')
    rubrica.segnaPartita(l, profilo, id, true)
    if (nuovo) rubrica.annota(l, profilo, codice ? `Nella campagna ${id} come ${anagrafe.leggi(db, codice).nome}` : `Nella campagna ${id}`)
  } catch (e) { if (db.isTransaction) db.exec('ROLLBACK'); throw e }
  return elenco(db)
}

/** Toglie un legame (pg null = il legame «senza PG»). */
export function slega(l: rubrica.LuogoRubrica, id: string, profilo: unknown, pg: unknown): Partecipante[] {
  const db = campagna(l.dati, id)
  const r = pg ? db.prepare('DELETE FROM gioco_partecipanti WHERE profilo = ? AND pg = ?').run(String(profilo), String(pg)) : db.prepare('DELETE FROM gioco_partecipanti WHERE profilo = ? AND pg IS NULL').run(String(profilo))
  if (!r.changes) throw new Errore('Questo legame non c\'è')
  if (!partecipa(db, String(profilo))) rubrica.segnaPartita(l, String(profilo), id, false)
  rubrica.annota(l, String(profilo), `Tolto dalla campagna ${id}${pg ? ' (un PG)' : ''}`)
  return elenco(db)
}

/** I PG di un profilo nella campagna. */
export function pgDi(db: DatabaseSync, profilo: string): Entita[] {
  return (db.prepare('SELECT pg FROM gioco_partecipanti WHERE profilo = ? AND pg IS NOT NULL').all(profilo) as { pg: string }[]).map((r) => anagrafe.leggi(db, r.pg))
}
/** Il profilo è nella campagna (con o senza PG)? */
export const partecipa = (db: DatabaseSync, profilo: string) => !!db.prepare('SELECT 1 FROM gioco_partecipanti WHERE profilo = ?').get(profilo)
