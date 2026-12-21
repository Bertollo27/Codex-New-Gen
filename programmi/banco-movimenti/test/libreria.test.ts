import assert from 'node:assert/strict'
import { mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { test } from 'node:test'
import { ErroreComune } from '../src/laboratorio/errori.ts'
import * as L from '../src/laboratorio/libreria.ts'
import { contesto, glbMinimo } from './aiuto.ts'

function libreria (radice: string) {
  glbMinimo(join(radice, 'originali', 'corpi-e-anatomia', 'base-0', 'animabili', 'uomo-normale.glb'))
  glbMinimo(join(radice, 'originali', 'corpi-e-anatomia', 'base-0', 'animabili', 'donna-normale.glb'))
  writeFileSync(join(radice, 'originali', 'corpi-e-anatomia', 'base-0', 'animabili', '_anteprima.webp'), 'webp')
  glbMinimo(join(radice, 'studio', 'creature', 'drago', 'v1', 'drago.glb'))
  writeFileSync(join(radice, 'studio', 'creature', 'drago', 'note.txt'), 'non è un modello')
  mkdirSync(join(radice, '_nascosta'), { recursive: true }); glbMinimo(join(radice, '_nascosta', 'x.glb'))
}

test('sfoglia: cartelle con modelli ed effetti, radice che non c\'è, anteprima già fatta', () => {
  const ctx = contesto(); const r = join(ctx.dati, '..', 'libreria'); libreria(r)
  ctx.radici = [{ nome: 'Libreria', cartella: r }, { nome: 'Manca', cartella: join(r, 'non-c-e') }, { nome: 'Esempi', cartella: join(import.meta.dirname, '..', 'esempi', 'effetti') }]
  const s = L.sfoglia(ctx)
  assert.deepEqual(s.radici.map((x) => x.esiste), [true, false, true])
  const nomi = s.voci.map((v) => `${v.radice}:${v.cartella}`)
  assert.deepEqual(nomi.slice(0, 2), ['0:originali/corpi-e-anatomia/base-0/animabili', '0:studio/creature/drago/v1'])
  assert.equal(s.voci[0].file.length, 2); assert.equal(s.voci[0].anteprima, true)
  assert.equal(s.voci[0].nome, 'originali · corpi-e-anatomia · base-0 · animabili')
  assert.ok(s.voci.some((v) => v.radice === 2 && v.file.every((f) => f.tipo === 'effetto')))
  assert.ok(!nomi.some((n) => n.includes('_nascosta')))
  assert.equal(new TextDecoder().decode(L.anteprima(ctx, 0, 'originali/corpi-e-anatomia/base-0/animabili')!), 'webp')
  assert.equal(L.anteprima(ctx, 0, 'studio/creature/drago/v1'), null)
  assert.ok(L.fileVero(ctx, 0, 'studio/creature/drago/v1', 'drago.glb').endsWith('drago.glb'))
})

test('errori: radice sconosciuta, cartella fuori dalla radice, file che non è un modello', () => {
  const ctx = contesto(); const r = join(ctx.dati, '..', 'libreria'); libreria(r); ctx.radici = [{ nome: 'L', cartella: r }]
  const mv = (e: ErroreComune) => e.codice === 'MV-0005'
  assert.throws(() => L.cartellaVera(ctx, 3, ''), mv)
  assert.throws(() => L.cartellaVera(ctx, 0, '../..'), mv)
  assert.throws(() => L.cartellaVera(ctx, 0, 'originali/../../x'), mv)
  assert.throws(() => L.fileVero(ctx, 0, 'studio/creature/drago', 'note.txt'), mv)
  assert.throws(() => L.fileVero(ctx, 0, 'studio/creature/drago/v1', '../drago.glb'), mv)
})
