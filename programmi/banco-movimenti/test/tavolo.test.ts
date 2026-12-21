import assert from 'node:assert/strict'
import { join } from 'node:path'
import { test } from 'node:test'
import { ErroreComune } from '../src/laboratorio/errori.ts'
import * as T from '../src/laboratorio/tavolo.ts'
import { contesto, glbMinimo } from './aiuto.ts'

const EFFETTO = join(import.meta.dirname, '..', 'esempi', 'effetti', 'fuoco.effetto.json')
const codice = (e: ErroreComune) => e.codice

test('un set: tavolo col nome e il cartellino, un modello con la sua animazione e un effetto', () => {
  const ctx = contesto(), glb = glbMinimo(join(ctx.dati, '..', 'modelli', 'uomo-normale.glb'))
  const t = T.nuovo(ctx, 'Camminate', { guarda: 'Le ginocchia', domanda: 'Si piegano nel verso giusto?' })
  assert.equal(t.codice, 'TAV-0001')
  const m = T.metti(ctx, t.codice, glb, { clip: 'camminata', nota: 'guarda il ginocchio destro' })
  const e = T.metti(ctx, t.codice, EFFETTO)
  assert.deepEqual([m.codice, m.tipo, m.nome, m.clip], ['ELM-0001', 'modello', 'uomo normale', 'camminata'])
  assert.deepEqual([e.codice, e.tipo, e.nome], ['ELM-0002', 'effetto', 'fuoco'])
  const l = T.leggi(ctx, t.codice)
  assert.equal(l.nome, 'Camminate'); assert.deepEqual(l.cartellino, { guarda: 'Le ginocchia', domanda: 'Si piegano nel verso giusto?' }); assert.equal(l.elementi.length, 2)
  assert.equal(T.file(ctx, t.codice, 'ELM-0001').byte!.length > 0, true)
  assert.equal(T.file(ctx, t.codice, 'ELM-0002').effetto!.nome, 'Fuoco da campo')
})

test('cambia, togli, velocità, nome e schede aperte', () => {
  const ctx = contesto(), glb = glbMinimo(join(ctx.dati, '..', 'm.glb'))
  const t = T.nuovo(ctx), m = T.metti(ctx, t.codice, glb)
  assert.equal(T.cambia(ctx, t.codice, m.codice, { visibile: false, clip: 'corsa', espressione: 'jawOpen' }).visibile, false)
  assert.equal(T.cambia(ctx, t.codice, m.codice, { clip: '' }).clip, undefined)
  assert.equal(T.velocita(ctx, t.codice, 0.25).velocita, 0.25)
  assert.throws(() => T.velocita(ctx, t.codice, 9), (e: ErroreComune) => e.codice === 'BC-0001')
  assert.equal(T.nomina(ctx, t.codice, '  Set 1 ').nome, 'Set 1')
  assert.equal(T.nomina(ctx, t.codice, '').nome, undefined)
  assert.equal(T.cartellino(ctx, t.codice, {}).cartellino, undefined)
  assert.equal(T.togli(ctx, t.codice, m.codice).elementi.length, 0)
  const t2 = T.nuovo(ctx)
  assert.deepEqual(T.aperti(ctx), { aperti: ['TAV-0002'], davanti: 'TAV-0002' })
  T.ricordaAperti(ctx, ['TAV-0001', 'TAV-0002'], 'TAV-0001')
  assert.deepEqual(T.aperti(ctx), { aperti: ['TAV-0001', 'TAV-0002'], davanti: 'TAV-0001' })
  assert.equal(t2.codice, 'TAV-0002')
})

test('errori: tavolo sconosciuto, file relativo, formato, file che manca, elemento sconosciuto', () => {
  const ctx = contesto(), t = T.nuovo(ctx)
  assert.throws(() => T.leggi(ctx, 'TAV-0099'), (e: ErroreComune) => codice(e) === 'MV-0002')
  assert.throws(() => T.leggi(ctx, '../x'), (e: ErroreComune) => codice(e) === 'MV-0002')
  assert.throws(() => T.metti(ctx, t.codice, 'm.glb'), (e: ErroreComune) => codice(e) === 'MV-0003')
  assert.throws(() => T.metti(ctx, t.codice, join(ctx.dati, 'x.fbx')), (e: ErroreComune) => codice(e) === 'MV-0003')
  assert.throws(() => T.metti(ctx, t.codice, join(ctx.dati, 'non-c-e.glb')), (e: ErroreComune) => codice(e) === 'MV-0003')
  assert.throws(() => T.cambia(ctx, t.codice, 'ELM-0009', {}), (e: ErroreComune) => codice(e) === 'MV-0003')
})

test('un .gltf col suo .bin accanto arriva intero alla pagina; un riferimento fuori cartella no', async () => {
  const { writeFileSync, mkdirSync } = await import('node:fs')
  const ctx = contesto(), d = join(ctx.dati, '..', 'g'); mkdirSync(d, { recursive: true })
  writeFileSync(join(d, 'c.bin'), Buffer.from([1, 2, 3, 4]))
  writeFileSync(join(d, 'c.gltf'), JSON.stringify({ asset: { version: '2.0' }, buffers: [{ uri: 'c.bin', byteLength: 4 }] }))
  writeFileSync(join(d, 'fuori.gltf'), JSON.stringify({ asset: { version: '2.0' }, buffers: [{ uri: '../segreto.bin', byteLength: 4 }] }))
  const g = JSON.parse(T.gltfIntero(join(d, 'c.gltf')))
  assert.equal(g.buffers[0].uri, 'data:application/octet-stream;base64,AQIDBA==')
  assert.throws(() => T.gltfIntero(join(d, 'fuori.gltf')), (e: ErroreComune) => e.codice === 'MV-0003')
})
