// Prove della libreria (Nico 20/12 21:24: il modello si sposta dentro il Banco): sul disco vero, cartelle temporanee.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { catena, type Contesto } from '../../comune/src/fascicolo.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { compagniDi, fileModello, incamera, restituisci } from '../src/archivio/libreria.ts'

const cartella = (p: string) => mkdtempSync(join(tmpdir(), p))
const nuovo = (): Contesto => contesto(cartella('banco-dati-'))
const codiceErrore = (f: () => unknown) => { try { f() } catch (e) { assert.ok(e instanceof ErroreComune, String(e)); return e.codice } assert.fail('nessun errore') }

test('un .glb entra nella libreria: l\'originale lascia la cartella, la copia è identica', () => {
  const ctx = nuovo(), dir = cartella('origine-'), f = join(dir, 'Harley.glb')
  writeFileSync(f, 'glb finto di harley')
  const r = incamera(ctx, f)
  assert.ok(!existsSync(f))
  assert.equal(readFileSync(fileModello(ctx, r.fascicolo.codice), 'utf8'), 'glb finto di harley')
  assert.equal(r.fascicolo.modello?.origine, f)
})

test('il .banco.json del cantiere accanto al modello entra con lui e le sue analisi si importano', () => {
  const ctx = nuovo(), dir = cartella('origine-'), f = join(dir, 'BRYVORA — The Iron Bulwark.glb')
  writeFileSync(f, 'bryvora')
  writeFileSync(join(dir, 'bryvora_the_iron_bulwark.banco.json'), JSON.stringify({ formato: 'banco-analisi/1', chiave: 'bryvora_the_iron_bulwark', pattern: { k: 3 }, margini: { url: 'x' } }))
  const r = incamera(ctx, f)
  assert.deepEqual(r.importate, ['pattern', 'margini'])
  assert.ok(!existsSync(join(dir, 'bryvora_the_iron_bulwark.banco.json')))
  assert.equal(catena(ctx, r.fascicolo.codice).find((s) => s.voce === 'margini')?.stato, 'fatto')
})

test('un .gltf porta con sé buffer e trame; un .obj il suo .mtl e le trame', () => {
  const ctx = nuovo(), dir = cartella('origine-')
  mkdirSync(join(dir, 'trame'))
  writeFileSync(join(dir, 'corpo.bin'), 'bin'); writeFileSync(join(dir, 'trame', 'pelle.png'), 'png')
  writeFileSync(join(dir, 'orco.gltf'), JSON.stringify({ buffers: [{ uri: 'corpo.bin' }], images: [{ uri: 'trame/pelle.png' }, { uri: 'data:image/png;base64,AA' }, { uri: '../fuori.png' }] }))
  assert.deepEqual(compagniDi(join(dir, 'orco.gltf')).sort(), ['corpo.bin', 'trame/pelle.png'])
  const r = incamera(ctx, join(dir, 'orco.gltf'))
  assert.ok(existsSync(join(ctx.dati, 'fascicoli', r.fascicolo.codice, 'modello', 'trame', 'pelle.png')))
  assert.ok(!existsSync(join(dir, 'corpo.bin')))
  const d2 = cartella('origine-')
  writeFileSync(join(d2, 'botte.obj'), 'mtllib botte.mtl\nv 0 0 0\n'); writeFileSync(join(d2, 'botte.mtl'), 'newmtl a\nmap_Kd -s 1 1 1 legno.jpg\n'); writeFileSync(join(d2, 'legno.jpg'), 'jpg')
  assert.deepEqual(compagniDi(join(d2, 'botte.obj')).sort(), ['botte.mtl', 'legno.jpg'])
})

test('caso limite: lo stesso modello già in libreria non si sposta di nuovo, il doppione resta al suo posto', () => {
  const ctx = nuovo(), a = join(cartella('o-'), 'h.glb'), b = join(cartella('o-'), 'copia di h.glb')
  writeFileSync(a, 'uguale'); writeFileSync(b, 'uguale')
  incamera(ctx, a)
  const r = incamera(ctx, b)
  assert.ok(r.giaDentro); assert.ok(existsSync(b))
  assert.deepEqual(r.fascicolo.nomi, ['h.glb', 'copia di h.glb'])
})

test('restituisci rimette il file dov\'era; le analisi restano e si ritrovano rientrando', () => {
  const ctx = nuovo(), dir = cartella('origine-'), f = join(dir, 'h.glb')
  writeFileSync(f, 'h'); writeFileSync(join(dir, 'h.banco.json'), JSON.stringify({ formato: 'banco-analisi/1', pattern: { k: 1 } }))
  const { fascicolo } = incamera(ctx, f)
  restituisci(ctx, fascicolo.codice)
  assert.equal(readFileSync(f, 'utf8'), 'h')
  assert.equal(codiceErrore(() => fileModello(ctx, fascicolo.codice)), 'BC-0010')
  const r = incamera(ctx, f)
  assert.equal(r.fascicolo.codice, fascicolo.codice)
  assert.equal(catena(ctx, fascicolo.codice).find((s) => s.voce === 'pattern')?.stato, 'fatto')
})

test('errori: formato sconosciuto, file assente, restituzione su un file già presente, .gltf rotto', () => {
  const ctx = nuovo(), dir = cartella('origine-')
  writeFileSync(join(dir, 'x.txt'), 'x')
  assert.equal(codiceErrore(() => incamera(ctx, join(dir, 'x.txt'))), 'BC-0001')
  assert.equal(codiceErrore(() => incamera(ctx, join(dir, 'manca.glb'))), 'BC-0010')
  writeFileSync(join(dir, 'h.glb'), 'h')
  const { fascicolo } = incamera(ctx, join(dir, 'h.glb'))
  writeFileSync(join(dir, 'h.glb'), 'un altro file con lo stesso nome')
  assert.equal(codiceErrore(() => restituisci(ctx, fascicolo.codice)), 'BC-0012')
  assert.ok(existsSync(fileModello(ctx, fascicolo.codice)))
  writeFileSync(join(dir, 'rotto.gltf'), '{rotto')
  assert.equal(codiceErrore(() => incamera(ctx, join(dir, 'rotto.gltf'))), 'BD-0013')
  assert.ok(existsSync(join(dir, 'rotto.gltf')))
})
