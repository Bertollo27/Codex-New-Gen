// Le azioni del modo Plasma e delle note, provate su un database in memoria.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { apriDatabase } from '../server/db/database.ts'
import { esegui, catalogo, type Contesto } from '../server/azioni/catalogo.ts'
import '../server/azioni/plasma.ts'
import type { Disposizione, Nota } from '../condiviso/tipi.ts'

const nuovo = (): Contesto => ({ db: apriDatabase(':memory:'), dati: ':memory:' })

test('una schermata nuova è vuota', () => {
  const d = esegui(nuovo(), 'plasma.leggi', { schermata: 'officina' }) as Disposizione
  assert.equal(d.versione, 0); assert.deepEqual(d.tasselli, [])
})

test('salvare fa una versione nuova, il server tiene i tasselli dentro la tela, annulla torna indietro', () => {
  const c = nuovo()
  esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'a', tipo: 'bottone', x: 10, y: 10, w: 10, h: 5, testo: 'Crea' }] })
  const d = esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'a', tipo: 'bottone', x: 98, y: -5, w: 10, h: 5, testo: 'Crea', di_troppo: 1 }] }) as Disposizione
  assert.equal(d.versione, 2)
  assert.deepEqual(d.tasselli[0], { id: 'a', tipo: 'bottone', x: 90, y: 0, w: 10, h: 5, testo: 'Crea' })
  const u = esegui(c, 'plasma.annulla', { schermata: 'officina' }) as Disposizione
  assert.equal(u.versione, 3); assert.equal(u.tasselli[0].x, 10)
  assert.equal((esegui(c, 'plasma.leggi', { schermata: 'tavolo' }) as Disposizione).versione, 0)
})

test('tasselli sbagliati e azioni sconosciute si rifiutano', () => {
  const c = nuovo()
  assert.throws(() => esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'a', tipo: 'bomba', x: 0, y: 0, w: 1, h: 1 }] }), /Tipo di tassello/)
  assert.throws(() => esegui(c, 'plasma.salva', { schermata: 'cantina', tasselli: [] }), /Schermata/)
  assert.throws(() => esegui(c, 'niente.qui', {}), /sconosciuta/)
})

test('note e richieste sui tasselli', () => {
  const c = nuovo()
  esegui(c, 'nota.lascia', { schermata: 'tavolo', tassello: 'a', testo: 'Più grande', tipo: 'nota' })
  const r = esegui(c, 'nota.lascia', { schermata: 'tavolo', tassello: 'b', testo: 'Premuto', tipo: 'richiesta' }) as Nota
  esegui(c, 'nota.fatta', { id: r.id })
  const tutte = esegui(c, 'nota.elenco', { schermata: 'tavolo' }) as Nota[]
  assert.equal(tutte.length, 2); assert.equal(tutte[1].fatta, true)
  assert.equal((esegui(c, 'nota.elenco', { schermata: 'tavolo', tassello: 'a' }) as Nota[]).length, 1)
  assert.throws(() => esegui(c, 'nota.lascia', { schermata: 'tavolo', testo: '  ' }), /vuota/)
})

test('il catalogo elenca le azioni con area e descrizione', () => {
  const nomi = catalogo().map((a) => a.nome)
  for (const n of ['plasma.leggi', 'plasma.salva', 'plasma.annulla', 'nota.lascia', 'nota.elenco', 'nota.fatta']) assert.ok(nomi.includes(n), n)
})

test('i francobolli: elenco per area e tassello che punta a un pezzo vero', async () => {
  await import('../server/azioni/francobolli.ts')
  const c = nuovo()
  const g = esegui(c, 'francobollo.elenco', {}) as { area: string; francobolli: { id: string; link: string }[] }[]
  assert.ok(g.length > 3 && g.every((x) => x.francobolli.length && x.francobolli.every((f) => f.link.startsWith('https://'))))
  const id = g[0].francobolli[0].id
  const d = esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'f1', tipo: 'francobollo', francobollo: id, x: 10, y: 10, w: 16, h: 20 }] }) as Disposizione
  assert.equal(d.tasselli[0].francobollo, id)
  assert.throws(() => esegui(c, 'plasma.salva', { schermata: 'officina', tasselli: [{ id: 'f2', tipo: 'francobollo', francobollo: 'non-esiste', x: 1, y: 1, w: 5, h: 5 }] }))
})
