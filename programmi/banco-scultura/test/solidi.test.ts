// Prove delle ricette a solidi (manifold-3d): costruzione esatta, fori, controlli, .glb a pezzi, libreria e tavolo.
import assert from 'node:assert/strict'
import { existsSync, mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'
import { esegui } from '../src/laboratorio/azioni.ts'
import { costruisci, glb } from '../src/laboratorio/solidi.ts'
import type { Tavolo } from '../src/laboratorio/tavolo.ts'
import { nuovo } from './aiuto.ts'

const spada = () => JSON.parse(readFileSync(new URL('../esempi/spada.solidi.json', import.meta.url), 'utf8'))
const errore = async (p: Promise<unknown>) => { try { await p } catch (e) { return (e as { codice?: string }).codice } return 'nessun errore' }

test('la spada di prova: quattro pezzi chiusi, la guardia coi suoi due fori, misure giuste', async () => {
  const r = await costruisci(spada())
  assert.deepEqual(r.pezzi.map((p) => p.nome), ['Lama', 'Guardia', 'Impugnatura', 'Pomolo'])
  const g = r.pezzi[1]; assert.equal(g.fori, 2, 'due fori passanti nella guardia')
  assert.ok(r.pezzi.every((p) => p.triangoli > 0 && p.volume > 0))
  const pomolo = r.pezzi[3].volume, sfera = 4 / 3 * Math.PI * 0.022 ** 3
  assert.ok(pomolo > sfera * 0.95 && pomolo < sfera * 1.2, 'il pomolo è una sfera più un collare')
  const lama = r.pezzi[0], piena = (0.04 * 0.006 / 2) * 0.7 * (1 + 0.05 + 0.0025) / 3   // tronco di piramide a rombo
  assert.ok(lama.volume < piena, 'lo sguscio toglie materiale')
})

test('i profili in senso orario si girano da soli; le ricette rotte si fermano con BS-0018', async () => {
  const quadro = (p: number[][]) => ({ formato: 'solidi/1', nome: 'q', pezzi: [{ nome: 'q', forma: { estrusione: { profilo: p, h: 0.1 } } }] })
  const a = await costruisci(quadro([[0, 0], [0.1, 0], [0.1, 0.1], [0, 0.1]])), b = await costruisci(quadro([[0, 0], [0, 0.1], [0.1, 0.1], [0.1, 0]]))
  assert.ok(Math.abs(a.pezzi[0].volume - 0.001) < 1e-9); assert.ok(Math.abs(b.pezzi[0].volume - 0.001) < 1e-9)
  for (const rotta of [{}, { formato: 'solidi/1', nome: 'x', pezzi: [] }, { formato: 'solidi/1', nome: 'x', pezzi: [{ nome: 'a', forma: { cubo: [1, 1] } }] },
    { formato: 'solidi/1', nome: 'x', pezzi: [{ nome: 'a', forma: { cubo: [1, 1, 1], sfera: { r: 1 } } }] }, { formato: 'solidi/1', nome: 'x', pezzi: [{ nome: 'a', forma: { cubo: [1000, 1, 1] } }] }])
    assert.equal(await errore(costruisci(rotta)), 'BS-0018', JSON.stringify(rotta))
})

test('il .glb ha una maglia per pezzo col suo nome e l\'attributo _PEZZO', async () => {
  const r = await costruisci(spada()), b = Buffer.from(glb('Spada', r.pezzi))
  assert.equal(b.readUInt32LE(0), 0x46546c67); assert.equal(b.readUInt32LE(8), b.length)
  const j = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString())
  assert.deepEqual(j.meshes.map((m: { name: string }) => m.name), ['Lama', 'Guardia', 'Impugnatura', 'Pomolo'])
  assert.ok(j.meshes.every((m: { primitives: { attributes: Record<string, number> }[] }) => '_PEZZO' in m.primitives[0].attributes))
  assert.deepEqual(j.asset.extras.pezzi, { 1: 'Lama', 2: 'Guardia', 3: 'Impugnatura', 4: 'Pomolo' })
})

test('solidi.crea scrive nella libreria (glb, ricetta, misure) e mette il modello sul tavolo', async () => {
  const ctx = { ...nuovo(), libreria: mkdtempSync(join(tmpdir(), 'scultura-lib-')) }, t = esegui(ctx, 'tavolo.nuovo') as Tavolo
  const r = await esegui(ctx, 'solidi.crea', { ricetta: spada(), tipo: 'oggetti-e-armi', tavolo: t.codice }) as { cartella: string; pezzi: unknown[]; modello: { libreria: string } }
  assert.equal(r.cartella, 'originali/oggetti-e-armi/spada-di-prova'); assert.equal(r.pezzi.length, 4)
  for (const f of ['spada-di-prova.glb', 'spada-di-prova.solidi.json', 'misure.json']) assert.ok(existsSync(join(ctx.libreria, 'originali', 'oggetti-e-armi', 'spada-di-prova', f)), f)
  assert.equal(r.modello.libreria, r.cartella)
  assert.equal(await errore(esegui(ctx, 'solidi.crea', { ricetta: spada(), tipo: 'mappe' }) as Promise<unknown>), 'BS-0018')
})
