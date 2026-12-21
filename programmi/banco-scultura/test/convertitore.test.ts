// Il convertitore (Nico 21/12): ogni file 3D entra nel banco come .glb nostro, accanto all'originale, una volta sola.
import test from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, utimesSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui } from '../src/laboratorio/azioni.ts'
import { REGISTRO, unoPerModello } from '../src/laboratorio/convertitore.ts'
import type { Libreria } from '../src/laboratorio/libreria.ts'
import type { ModelloTavolo } from '../src/laboratorio/tavolo.ts'
import { codiceErroreA, nuovo } from './aiuto.ts'

/** Un convertitore finto: scrive un «glb» che dice da dove viene, e conta le volte. */
const finto = () => {
  const volte: string[] = []
  return { volte, converti: async (o: string, d: string) => { volte.push(o); writeFileSync(d, 'glTF finto da ' + readFileSync(o, 'utf8')) } }
}
const cartella = () => mkdtempSync(join(tmpdir(), 'scultura-conv-'))

test('un .blend messo sul tavolo diventa il .glb accanto, una volta sola; se l\'originale cambia si riconverte', async () => {
  const ctx = nuovo(), f = finto(), c = cartella(); ctx.converti = f.converti
  writeFileSync(join(c, 'sedia.blend'), 'v1')
  const m = await esegui(ctx, 'tavolo.metti', { tavolo: 'TAV-0001', file: [join(c, 'sedia.blend')] }) as ModelloTavolo
  assert.deepEqual(m.file, [join(c, 'sedia.glb')]); assert.equal(m.nome, 'sedia')
  assert.equal(readFileSync(join(c, 'sedia.glb'), 'utf8'), 'glTF finto da v1')
  assert.ok(existsSync(join(c, 'sedia.blend')), 'l\'originale resta')
  assert.equal(JSON.parse(readFileSync(join(c, REGISTRO), 'utf8'))['sedia.blend'].glb, 'sedia.glb')
  await esegui(ctx, 'tavolo.metti', { tavolo: 'TAV-0001', file: [join(c, 'sedia.blend')] })
  assert.equal(f.volte.length, 1, 'la seconda volta usa il .glb già fatto')
  writeFileSync(join(c, 'sedia.blend'), 'v2 più lunga'); utimesSync(join(c, 'sedia.blend'), new Date(), new Date(Date.now() + 5000))
  await esegui(ctx, 'tavolo.metti', { tavolo: 'TAV-0001', file: [join(c, 'sedia.blend')] })
  assert.equal(f.volte.length, 2); assert.equal(readFileSync(join(c, 'sedia.glb'), 'utf8'), 'glTF finto da v2 più lunga')
})

test('un .glb con lo stesso nome che il banco non ha fatto si usa e non si sovrascrive mai', async () => {
  const ctx = nuovo(), f = finto(), c = cartella(); ctx.converti = f.converti
  writeFileSync(join(c, 'orco.fbx'), 'fbx'); writeFileSync(join(c, 'orco.glb'), 'il mio glb')
  const m = await esegui(ctx, 'tavolo.metti', { tavolo: 'TAV-0001', file: [join(c, 'orco.fbx')] }) as ModelloTavolo
  assert.deepEqual(m.file, [join(c, 'orco.glb')]); assert.equal(f.volte.length, 0); assert.equal(readFileSync(join(c, 'orco.glb'), 'utf8'), 'il mio glb')
})

test('senza Blender: .obj e .stl si aprono lo stesso, .blend e .fbx danno BS-0019; una conversione rotta non lascia file', async () => {
  const ctx = nuovo(), c = cartella()
  writeFileSync(join(c, 'a.obj'), 'o'); writeFileSync(join(c, 'b.blend'), 'b')
  assert.deepEqual((await esegui(ctx, 'tavolo.metti', { tavolo: 'TAV-0001', file: [join(c, 'a.obj')] }) as ModelloTavolo).file, [join(c, 'a.obj')])
  assert.equal(await codiceErroreA(async () => esegui(ctx, 'tavolo.metti', { tavolo: 'TAV-0001', file: [join(c, 'b.blend')] })), 'BS-0019')
  ctx.converti = async (_o, d) => { writeFileSync(d, 'mezzo'); throw new Error('Blender caduto') }
  assert.equal(await codiceErroreA(async () => esegui(ctx, 'tavolo.metti', { tavolo: 'TAV-0001', file: [join(c, 'b.blend')] })), 'BS-0019')
  assert.ok(!existsSync(join(c, 'b.glb')) && !existsSync(join(c, 'b.glb.in-conversione')))
})

test('libreria: lo stesso modello in più formati conta una volta, il .glb per primo; i soli .blend si vedono e si convertono all\'apertura', async () => {
  assert.deepEqual(unoPerModello(['x.blend', 'x.fbx', 'x.glb', 'y.fbx', 'y.blend', 'z.obj']), ['x.glb', 'y.blend', 'z.obj'])
  const ctx = nuovo(), f = finto(), r = cartella(); ctx.converti = f.converti; ctx.libreria = r
  const d = join(r, 'originali', 'oggetti-e-armi')
  mkdirSync(join(d, 'sedie'), { recursive: true }); writeFileSync(join(d, 'sedie', 'sedia.blend'), 's'); writeFileSync(join(d, 'sedie', 'sedia.blend1'), 'copia')
  mkdirSync(join(d, 'spada')); writeFileSync(join(d, 'spada', 'spada.glb'), 'g'); writeFileSync(join(d, 'spada', 'spada.blend'), 'b')
  let l = esegui(ctx, 'libreria.sfoglia', { parte: 'originali' }) as Libreria
  assert.deepEqual(l.voci.map((v) => [v.nome, v.file, v.daConvertire]), [['sedie', ['sedia.blend'], true], ['spada', ['spada.glb'], false]])
  const m = await esegui(ctx, 'libreria.metti', { tavolo: 'TAV-0001', cartella: 'originali/oggetti-e-armi/sedie' }) as ModelloTavolo
  assert.deepEqual(m.file, [join(d, 'sedie', 'sedia.glb')])
  l = esegui(ctx, 'libreria.sfoglia', { parte: 'originali' }) as Libreria
  assert.deepEqual(l.voci[0].file, ['sedia.glb']); assert.equal(l.voci[0].daConvertire, false)
})
