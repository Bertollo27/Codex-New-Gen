// L'ANAGRAFE DELLE ENTITÀ: codice fisso che non cambia, matrioska senza cicli, indice in memoria che risponde subito.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { DatabaseSync } from 'node:sqlite'
import { esegui } from '../server/azioni/indice.ts'
import { chiudiCampagne, migra, MIGRAZIONI } from '../server/db/campagna.ts'
import * as anagrafe from '../server/nucleo/anagrafe.ts'
import type { Entita } from '../condiviso/tipi.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-anagrafe-'))
after(() => { chiudiCampagne(); rmSync(radice, { recursive: true, force: true }) })
const fai = async <T>(nome: string, dati: Record<string, unknown>, campagna = 'prova') => await esegui({ dati: radice }, nome, { campagna, ...dati }) as T

test('il codice è tipo-àncora e non cambia rinominando o spostando', async () => {
  const porto = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Porto' })
  const mercato = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Mercato' })
  const fabbro = await fai<Entita>('entita.crea', { tipo: 'png', nome: 'Fabbro', dentro: porto.codice })
  assert.match(fabbro.codice, /^png-[0-9A-HJKMNP-TV-Z]{4}$/)
  const spostato = await fai<Entita>('entita.cambia', { codice: fabbro.codice, nome: 'Bran il fabbro', dentro: mercato.codice })
  assert.equal(spostato.codice, fabbro.codice)
  assert.deepEqual(await fai<Entita>('entita.leggi', { codice: fabbro.codice }), spostato)
  assert.deepEqual((await fai<Entita[]>('entita.elenco', { dentro: porto.codice })).map((e) => e.nome), [])
  assert.deepEqual((await fai<Entita[]>('entita.elenco', { dentro: mercato.codice })).map((e) => e.nome), ['Bran il fabbro'])
  assert.deepEqual((await fai<Entita[]>('entita.elenco', { dentro: null })).map((e) => e.nome), ['Mercato', 'Porto'])
  assert.deepEqual((await fai<Entita[]>('entita.elenco', { tipo: 'png' })).map((e) => e.codice), [fabbro.codice])
})

test('niente cicli nella matrioska, niente orfani, niente dati sbagliati', async () => {
  const regno = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Regno' }, 'cicli')
  const citta = await fai<Entita>('entita.crea', { tipo: 'luogo', nome: 'Città', dentro: regno.codice }, 'cicli')
  await assert.rejects(fai('entita.cambia', { codice: regno.codice, dentro: citta.codice }, 'cicli'), /dentro sé stessa/)
  await assert.rejects(fai('entita.cambia', { codice: regno.codice, dentro: regno.codice }, 'cicli'), /dentro sé stessa/)
  await assert.rejects(fai('entita.togli', { codice: regno.codice }, 'cicli'), /contiene un'altra entità/)
  await assert.rejects(fai('entita.crea', { tipo: 'drago', nome: 'X' }, 'cicli'), /Tipo sconosciuto/)
  await assert.rejects(fai('entita.crea', { tipo: 'png', nome: '  ' }, 'cicli'), /Nome vuoto/)
  await assert.rejects(fai('entita.crea', { tipo: 'png', nome: 'X', dentro: 'luogo-0000' }, 'cicli'), /Entità sconosciuta/)
  await fai('entita.togli', { codice: citta.codice }, 'cicli')
  await fai('entita.togli', { codice: regno.codice }, 'cicli')
  assert.deepEqual(await fai('entita.elenco', {}, 'cicli'), [])
})

test('riaperta da zero, la campagna ricostruisce lo stesso indice in una lettura', async () => {
  const file = join(radice, 'campagne', 'riapri.codex')
  const a = await fai<Entita>('entita.crea', { tipo: 'quest', nome: 'La campana' }, 'riapri')
  chiudiCampagne()
  const db = new DatabaseSync(file)
  assert.deepEqual({ ...anagrafe.leggi(db, a.codice) }, a)
  db.close()
})

test("l'indice risponde senza toccare il database: 10.000 letture su 20.000 entità in meno di 50 ms", () => {
  const db = new DatabaseSync(':memory:')
  migra(db, MIGRAZIONI)
  const luoghi: Entita[] = []
  db.exec('BEGIN')
  for (let i = 0; i < 200; i++) luoghi.push(anagrafe.crea(db, { tipo: 'luogo', nome: `Luogo ${i}` }))
  for (let i = 0; i < 19_800; i++) anagrafe.crea(db, { tipo: 'png', nome: `Png ${i}`, dentro: luoghi[i % 200].codice })
  db.exec('COMMIT')
  const codici = [...anagrafe.indice(db).perCodice.keys()]
  // se una lettura passasse dal database, qui fallirebbe: il database è chiuso
  db.close()
  const inizio = performance.now()
  for (let i = 0; i < 10_000; i++) {
    anagrafe.leggi(db, codici[i])
    if (i % 100 === 0) anagrafe.elenco(db, { dentro: luoghi[i % 200].codice })
  }
  const ms = performance.now() - inizio
  assert.ok(ms < 50, `${ms.toFixed(1)} ms`)
  assert.equal(anagrafe.elenco(db, { dentro: luoghi[0].codice }).length, 99)
})
