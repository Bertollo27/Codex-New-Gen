// Il DATABASE DELLA CAMPAGNA: migrazioni numerate e consecutive, tutto o niente, mondo e stato di gioco separati.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { DatabaseSync } from 'node:sqlite'
import { campagna, chiudiCampagne, migra, MIGRAZIONI } from '../server/db/campagna.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-db-'))
after(() => { chiudiCampagne(); rmSync(radice, { recursive: true, force: true }) })

test('le migrazioni sono numerate da 001 senza buchi', () => {
  assert.ok(MIGRAZIONI.length > 0)
  assert.deepEqual(MIGRAZIONI.map((m) => m.numero), MIGRAZIONI.map((_, i) => i + 1))
})

test('ogni tabella è del mondo (mondo_) o dello stato di gioco (gioco_), e lo stato di gioco non ha un «oggi» unico', () => {
  for (const m of MIGRAZIONI) {
    for (const [, nome] of m.sql.matchAll(/CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([a-z_0-9]+)/gi)) assert.match(nome, /^(mondo|gioco)_/, `${m.numero}-${m.nome}: tabella ${nome}`)
    assert.doesNotMatch(m.sql, /\boggi\b/i, `${m.numero}-${m.nome}: niente «oggi» unico per campagna (l'orologio sarà per PG)`)
  }
})

test('una campagna nuova nasce con tutte le migrazioni; riaperta resta la stessa', () => {
  const db = campagna(radice, 'prova')
  assert.equal((db.prepare('PRAGMA user_version').get() as { user_version: number }).user_version, MIGRAZIONI.at(-1)!.numero)
  assert.equal(campagna(radice, 'prova'), db)
})

test('una campagna vecchia riceve solo le migrazioni mancanti; una migrazione rotta non lascia niente a metà', () => {
  const db = new DatabaseSync(':memory:')
  migra(db, [{ numero: 1, nome: 'a', sql: 'CREATE TABLE mondo_a (x);' }])
  migra(db, [{ numero: 1, nome: 'a', sql: 'CREATE TABLE mondo_a (x);' }, { numero: 2, nome: 'b', sql: 'CREATE TABLE mondo_b (x);' }])
  assert.equal((db.prepare('PRAGMA user_version').get() as { user_version: number }).user_version, 2)
  assert.throws(() => migra(db, [{ numero: 1, nome: 'a', sql: '' }, { numero: 2, nome: 'b', sql: '' }, { numero: 3, nome: 'rotta', sql: 'CREATE TABLE mondo_c (x); SELECT * FROM non_esiste;' }]), /003-rotta non riuscita/)
  assert.equal((db.prepare('PRAGMA user_version').get() as { user_version: number }).user_version, 2)
  assert.equal(db.prepare("SELECT count(*) n FROM sqlite_master WHERE name = 'mondo_c'").get()!.n, 0)
  assert.throws(() => migra(db, [{ numero: 1, nome: 'a', sql: '' }]), /programma più nuovo/)
})

test('identificativi di campagna strani si rifiutano', () => {
  for (const id of ['../fuori', 'A', '', 'con spazio', 'x'.repeat(41), 7]) assert.throws(() => campagna(radice, id), /Campagna non valida/)
})
