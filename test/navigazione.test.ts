// Il pannello di navigazione a sigillo: albero e forma vengono dal server, si plasmano con versioni e Annulla,
// e l'albero decide quali schermate esistono.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { apriDatabase } from '../server/db/database.ts'
import { esegui, type Contesto } from '../server/azioni/catalogo.ts'
import { idSchermate, ALBERO_BASE } from '../server/azioni/navigazione.ts'
import '../server/azioni/plasma.ts'
import type { Disposizione, Navigazione, VoceNavigazione } from '../condiviso/tipi.ts'

const nuovo = (): Contesto => ({ db: apriDatabase(':memory:'), dati: ':memory:' })
const voce = (nome: string, figli: VoceNavigazione[] = [], id?: string): VoceNavigazione => ({ ...(id ? { id } : {}), nome, figli } as VoceNavigazione)

test('il primo giro è Storia, Officina, Tavolo, e le raggiere prevedono 5 giri', () => {
  const n = esegui(nuovo(), 'navigazione.leggi', null) as Navigazione
  assert.deepEqual(n.albero.map((v) => v.nome), ['Storia', 'Officina', 'Tavolo'])
  assert.equal(n.forma.spessori.length, 5)
  assert.equal(n.versione, 0)
})

test('gli id delle schermate di base sono unici', () => {
  const id = idSchermate(ALBERO_BASE)
  assert.equal(new Set(id).size, id.length)
})

test('Storia è una schermata vera, vuota per ora', () => {
  const c = nuovo()
  assert.equal((esegui(c, 'plasma.leggi', { schermata: 'storia' }) as Disposizione).tasselli.length, 0)
  assert.throws(() => esegui(c, 'plasma.leggi', { schermata: 'cantina' }), /Schermata/)
})

test('una sottovoce plasmata diventa una schermata; annulla la toglie', () => {
  const c = nuovo()
  const albero = ALBERO_BASE.map((v) => v.id === 'officina' ? { ...v, figli: [voce('Atlante', [], 'v-abc'), voce('Bestiàrio'), voce('Atlante')] } : v)
  const n = esegui(c, 'navigazione.salva', { albero }) as Navigazione
  const figli = n.albero.find((v) => v.id === 'officina')!.figli
  assert.deepEqual(figli.map((v) => v.id), ['v-abc', 'bestiario', 'atlante'])
  assert.equal((esegui(c, 'plasma.leggi', { schermata: 'bestiario' }) as Disposizione).versione, 0)
  esegui(c, 'navigazione.annulla', null)
  assert.throws(() => esegui(c, 'plasma.leggi', { schermata: 'bestiario' }), /Schermata/)
})

test('al massimo 5 giri, e Storia, Officina, Tavolo non si tolgono', () => {
  const c = nuovo()
  const profondo = (n: number): VoceNavigazione[] => n ? [voce(`G${n}`, profondo(n - 1))] : []
  const cinque = ALBERO_BASE.map((v) => v.id === 'tavolo' ? { ...v, figli: profondo(4) } : v)
  esegui(c, 'navigazione.salva', { albero: cinque })
  const sei = ALBERO_BASE.map((v) => v.id === 'tavolo' ? { ...v, figli: profondo(5) } : v)
  assert.throws(() => esegui(c, 'navigazione.salva', { albero: sei }), /5 giri/)
  assert.throws(() => esegui(c, 'navigazione.salva', { albero: ALBERO_BASE.slice(1) }), /restano/)
})

test('il sigillo può uscire dallo schermo, ma non sparire', () => {
  const n = esegui(nuovo(), 'navigazione.salva', { forma: { sigillo: { raggio: 200, x: -120, y: -500 } } }) as Navigazione
  assert.deepEqual(n.forma.sigillo, { raggio: 200, x: -120, y: -170, attivazione: 230 })
})

test("l'area di apertura del sigillo non è mai più piccola del sigillo e si plasma", () => {
  const c = nuovo()
  assert.equal((esegui(c, 'navigazione.salva', { forma: { sigillo: { raggio: 100, x: 40, y: 40, attivazione: 20 } } }) as Navigazione).forma.sigillo.attivazione, 100)
  assert.equal((esegui(c, 'navigazione.salva', { forma: { sigillo: { raggio: 100, x: 40, y: 40, attivazione: 260 } } }) as Navigazione).forma.sigillo.attivazione, 260)
  assert.equal((esegui(c, 'navigazione.salva', { forma: { sigillo: { raggio: 100, x: 40, y: 40, attivazione: 9999 } } }) as Navigazione).forma.sigillo.attivazione, 500)
})

test('la forma si tiene dentro i limiti', () => {
  const n = esegui(nuovo(), 'navigazione.salva', { forma: { spessori: [10, 500, 'x'], pesoAperta: 9, da: -90, a: 0, stacco: 3 } }) as Navigazione
  assert.deepEqual(n.forma, { sigillo: { raggio: 42, x: 46, y: 46, attivazione: 72 }, spessori: [28, 120, 46, 42, 40], pesoAperta: 5, da: -30, a: 0, stacco: 3 })
})
