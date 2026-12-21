// Prove della cronologia delle azioni (pagina/cronologia.ts) senza browser: ordine, torna a, rifai, togli con avviso.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Cronologia, conflitti } from '../src/pagina/cronologia.ts'

const scatola = () => ({ innerHTML: '', classList: { add () {} }, addEventListener () {} }) as unknown as HTMLElement

test('cronologia: torna a subito dopo una voce, rifà le annullate, una nuova azione svuota le annullate', () => {
  const pila: string[] = [], rifare: string[] = []
  let c: Cronologia
  const fai = (n: string) => { pila.push(n); rifare.length = 0; c.nuova('clic', n) }
  c = new Cronologia(scatola(), {
    annulla: () => { const v = pila.pop(); if (!v) return false; rifare.push(v); c.annullata(); return true },
    ripeti: () => { const v = rifare.pop(); if (!v) return false; pila.push(v); c.rifatta(); return true },
  }, { chiave: 'x' })
  for (const n of ['a', 'b', 'c', 'd']) fai(n)
  c.tornaA(1); assert.deepEqual(pila, ['a', 'b']); assert.deepEqual(c.fatti.map((v) => v.nome), ['a', 'b']); assert.deepEqual(c.disfatti.map((v) => v.nome), ['d', 'c'])
  c.rifaiFinoA(0); assert.deepEqual(pila, ['a', 'b', 'c'])
  fai('e'); assert.equal(c.disfatti.length, 0); assert.deepEqual(c.fatti.map((v) => v.nome), ['a', 'b', 'c', 'e'])
})

test('cronologia: togli solo una voce; se le dopo toccano le stesse cose prima avvisa, al secondo clic toglie', () => {
  const tolti: number[] = []
  const c = new Cronologia(scatola(), { annulla: () => false, ripeti: () => false, togli: (i) => { tolti.push(i); return true } }, { chiave: 'x' })
  c.nuova('clic', 'polso_S spostato', { tocca: ['polso_S'], togliibile: true })
  c.nuova('clic', 'gomito_S spostato', { tocca: ['gomito_S'], togliibile: true })
  c.nuova('trascina', 'polso_S trascinato', { tocca: ['polso_S'], togliibile: true })
  assert.deepEqual(conflitti(c.fatti, 0), [2]); assert.deepEqual(conflitti(c.fatti, 1), [])
  assert.equal(c.togli(1), true); assert.deepEqual(tolti, [1]); assert.deepEqual(c.fatti.map((v) => v.nome), ['polso_S spostato', 'polso_S trascinato'])
  assert.equal(c.togli(0), false, 'primo clic: avviso giallo'); assert.deepEqual(tolti, [1])
  assert.equal(c.togli(0, true), true); assert.deepEqual(tolti, [1, 0]); assert.deepEqual(c.fatti.map((v) => v.nome), ['polso_S trascinato'])
})
