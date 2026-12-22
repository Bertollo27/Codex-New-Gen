// Prove del taglio nel solco rifatto su tutti i modelli (Nico 22/12): i pezzi grezzi mai toccati si sostituiscono, quelli
// di Nico restano e non perdono triangoli, il calcolo non scrive nel fascicolo, l'applica salta le zone cambiate dopo, e
// un secondo giro con la stessa scansione non rifà niente.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { leggiVoce, salva } from '../../comune/src/fascicolo.ts'
import { fileModello } from '../../comune/src/libreria.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { esegui } from '../src/archivio/azioni.ts'
import { incamera } from '../src/archivio/libreria.ts'
import { byteInTesto, impacchetta, spacchetta } from '../src/colore/bitset.ts'
import type { ZoneColore } from '../src/colore/forme.ts'
import { pezziDaProposta, type PezziProposta } from '../src/colore/proposta.ts'
import { pezzoIntatto, rifaiTaglio } from '../src/colore/rifai.ts'
import { leggiModello, triangoliMondo } from '../src/modello/carica.ts'
import { punteggio, senzaTrame } from '../src/strumenti/taglio-tutti.ts'
import { execFileSync } from 'node:child_process'
import * as THREE from 'three'

/** Un .glb minimo: un cilindro alto 1,8 m con un solco a un quarto dell'altezza (posizioni e indici, niente altro). */
function glbFinto (): Uint8Array {
  const g = new THREE.CylinderGeometry(0.2, 0.2, 1.8, 48, 90), pos = g.attributes.position
  for (let i = 0; i < pos.count; i++) { const y = pos.getY(i) + 0.9; if (Math.abs(y - 0.4) < 0.015) { pos.setX(i, pos.getX(i) * 0.9); pos.setZ(i, pos.getZ(i) * 0.9) } pos.setY(i, y) }
  const P = new Float32Array(pos.array), I = new Uint32Array(g.index!.array)
  const bin = new Uint8Array(P.byteLength + I.byteLength); bin.set(new Uint8Array(P.buffer), 0); bin.set(new Uint8Array(I.buffer), P.byteLength)
  let lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity]
  for (let i = 0; i < P.length; i += 3) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], P[i + k]); hi[k] = Math.max(hi[k], P[i + k]) }
  const j = { asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }], meshes: [{ primitives: [{ attributes: { POSITION: 0 }, indices: 1, material: 0 }] }],
    materials: [{ pbrMetallicRoughness: { baseColorTexture: { index: 0 } } }], textures: [{ source: 0 }], images: [{ uri: 'manca.png' }],
    buffers: [{ byteLength: bin.length }], bufferViews: [{ buffer: 0, byteOffset: 0, byteLength: P.byteLength }, { buffer: 0, byteOffset: P.byteLength, byteLength: I.byteLength }],
    accessors: [{ bufferView: 0, componentType: 5126, count: P.length / 3, type: 'VEC3', min: lo, max: hi }, { bufferView: 1, componentType: 5125, count: I.length, type: 'SCALAR' }] }
  let t = new TextEncoder().encode(JSON.stringify(j)); if (t.length % 4) { const q = new Uint8Array(t.length + 4 - t.length % 4).fill(0x20); q.set(t); t = q }
  const out = new Uint8Array(28 + t.length + bin.length), v = new DataView(out.buffer)
  v.setUint32(0, 0x46546c67, true); v.setUint32(4, 2, true); v.setUint32(8, out.length, true); v.setUint32(12, t.length, true); v.setUint32(16, 0x4e4f534a, true); out.set(t, 20)
  v.setUint32(20 + t.length, bin.length, true); v.setUint32(24 + t.length, 0x004e4942, true); out.set(bin, 28 + t.length)
  return out
}

const zoneDa = (p: PezziProposta): ZoneColore => ({ formato: 'zone-colore/1', triangoli: p.facce, applicate: ['scansione:x'],
  zone: pezziDaProposta(p).map((q, i) => ({ id: `z${i}`, nome: q.nome, materiale: q.materiale, nascosta: false, spenta: false, passi: q.passi, n: q.facce.reduce((a, b) => a + b, 0), facce: impacchetta(q.facce), corpo: q.corpo })) })

test('pezzo intatto: solo i grezzi mai toccati', () => {
  const p: PezziProposta = { formato: 'pezzi-proposta/1', tipi: ['pelle', 'stivale'], zone: ['busto', 'gambe'], facce: 4, lab: byteInTesto(new Uint8Array([0, 0, 1, 1])), sicurezza: byteInTesto(new Uint8Array(4).fill(90)), zona: byteInTesto(new Uint8Array([0, 0, 1, 1])) }
  const z = zoneDa(p)
  assert.ok(z.zone.every((x) => pezzoIntatto(x, z)))
  assert.ok(!pezzoIntatto({ ...z.zone[1], nome: 'stivale sinistro' }, z))
  assert.ok(!pezzoIntatto({ ...z.zone[1], tag: ['cuoio'] }, z))
  assert.ok(!pezzoIntatto({ ...z.zone[1], passi: z.zone[1].passi.concat([{ azione: 'messi', triangoli: 3 }]) }, z))
  assert.ok(!pezzoIntatto(z.zone[1], { ...z, confermate: ['gambe'] }))
  assert.ok(!pezzoIntatto(z.zone[1], { ...z, insiemi: [{ id: 'g', nome: 'g', pezzi: [z.zone[1].id] }] }))
  // un pezzo nuovo non prende i triangoli di uno tenuto
  const tocco = { ...z, zone: [z.zone[0], { ...z.zone[1], nome: 'stivale mio' }] }
  const nuovi = pezziDaProposta({ ...p, lab: byteInTesto(new Uint8Array([1, 1, 1, 1])) })
  const e = rifaiTaglio(tocco, nuovi, 'abc')
  assert.equal(e.tolti, 1); assert.deepEqual(e.tenuti, ['stivale mio']); assert.equal(e.ceduti, 2)
  const nuovo = e.zone.zone.find((x) => x.nome === 'stivale · busto')!
  assert.deepEqual([...spacchetta(nuovo.facce, 4)], [1, 1, 0, 0])
  assert.ok(e.zone.applicate!.includes('taglio:abc:v1') && e.zone.applicate!.includes('scansione:abc'))
  assert.ok(rifaiTaglio(e.zone, nuovi, 'abc').giaFatto)
})

test('script: calcola non tocca il fascicolo, applica mette il taglio e salta le zone cambiate', async () => {
  const dati = mkdtempSync(join(tmpdir(), 'banco-taglio-')), dir = mkdtempSync(join(tmpdir(), 'orig-')), f = join(dir, 'orco.glb')
  writeFileSync(f, glbFinto())
  const ctx = contesto(dati), codice = incamera(ctx, f).fascicolo.codice
  const m = await leggiModello('orco.glb', senzaTrame(new Uint8Array(readFileSync(fileModello(ctx, codice))))), tri = triangoliMondo(m.oggetto), nt = tri.length / 9
  // scansione finta: sotto un quarto dell'altezza «stivale», sopra «pelle»; zona gambe/busto
  let y0 = Infinity, y1 = -Infinity; for (let i = 1; i < tri.length; i += 3) { y0 = Math.min(y0, tri[i]); y1 = Math.max(y1, tri[i]) }
  const lab = new Uint8Array(nt), zona = new Uint8Array(nt)
  for (let t = 0; t < nt; t++) { const y = (tri[t * 9 + 1] + tri[t * 9 + 4] + tri[t * 9 + 7]) / 3; lab[t] = y < y0 + (y1 - y0) * 0.22 ? 1 : 0; zona[t] = y < y0 + (y1 - y0) * 0.5 ? 1 : 0 }
  const p: PezziProposta = { formato: 'pezzi-proposta/1', tipi: ['pelle', 'stivale', 'da_classificare'], zone: ['busto', 'gambe'], facce: nt, lab: byteInTesto(lab), sicurezza: byteInTesto(new Uint8Array(nt).fill(90)), zona: byteInTesto(zona) }
  salva(ctx, { codice, voce: 'pezzi_proposta', versione: '1', parametri: {}, dati: p })
  esegui(ctx, 'banco.colore', { codice, zone: zoneDa(p) })
  const prima = leggiVoce(ctx, { codice, voce: 'colore' }).firma
  const script = join(import.meta.dirname, '..', 'src', 'strumenti', 'taglio-tutti.ts')
  const out = execFileSync(process.execPath, [script, dati, 'calcola'], { encoding: 'utf8' })
  assert.match(out, /calcolato/)
  assert.equal(leggiVoce(ctx, { codice, voce: 'colore' }).firma, prima, 'il calcolo non scrive nel fascicolo')
  assert.ok(existsSync(join(dati, 'taglio-nel-solco', codice, 'prima-dopo.png')) && existsSync(join(dati, 'taglio-nel-solco', 'tavola.html')))
  execFileSync(process.execPath, [script, dati, 'applica'], { encoding: 'utf8' })
  const z = leggiVoce(ctx, { codice, voce: 'colore' }).dati as ZoneColore
  assert.ok(z.zone.some((x) => x.passi.some((q) => q.azione === 'taglio_rifatto')))
  assert.match(execFileSync(process.execPath, [script, dati, 'calcola'], { encoding: 'utf8' }), /già fatto/)
})

test('modelli studio: proposta e modello trovati per chiave, foto e tavola in fila, proposta che non combacia segnata', async () => {
  const dati = mkdtempSync(join(tmpdir(), 'banco-studio-')), prop = mkdtempSync(join(tmpdir(), 'proposte-')), mod = mkdtempSync(join(tmpdir(), 'modelli-'))
  const b = glbFinto(); mkdirSync(join(mod, 'cilindro-di-prova', 'source'), { recursive: true }); writeFileSync(join(mod, 'cilindro-di-prova', 'source', 'CILINDRO  Di prova.glb'), b)
  const m = await leggiModello('c.glb', senzaTrame(b)), nt = triangoliMondo(m.oggetto).length / 9
  const lab = new Uint8Array(nt).map((_, t) => (t < nt / 4 ? 1 : 0))
  const p = (n: number): PezziProposta => ({ formato: 'pezzi-proposta/1', tipi: ['pelle', 'stivale', 'da_classificare'], zone: ['gambe'], facce: n, lab: byteInTesto(lab.subarray(0, n)), sicurezza: byteInTesto(new Uint8Array(n).fill(90)), zona: byteInTesto(new Uint8Array(n)) })
  writeFileSync(join(prop, 'cilindro.pezzi_proposta.json'), JSON.stringify(p(nt))); writeFileSync(join(prop, 'cilindro_di.pezzi_proposta.json'), JSON.stringify(p(nt - 1))); writeFileSync(join(prop, 'cilindro_rotto.pezzi_proposta.json'), JSON.stringify({ ...p(nt), zona: byteInTesto(new Uint8Array(nt).fill(7)) }))
  const script = join(import.meta.dirname, '..', 'src', 'strumenti', 'taglio-tutti.ts')
  const out = execFileSync(process.execPath, [script, dati, 'studio', prop, mod], { encoding: 'utf8' })
  assert.match(out, /cilindro: [\d.]+ s, punteggio/); assert.match(out, /cilindro_di: modello non trovato con/); assert.match(out, /cilindro_rotto: proposta non valida/)
  assert.ok(existsSync(join(dati, 'taglio-nel-solco', 'studio-cilindro', 'prima-dopo.png')))
  assert.match(readFileSync(join(dati, 'taglio-nel-solco', 'tavola.html'), 'utf8'), /riuscita \d+%/)
})

test('punteggio: chi perde il tipo dei triangoli scende anche con un solco perfetto', () => {
  const es = [{ tipo: 'ala', n: 10, solco: [1, 1, 1] as [number, number, number], daGuardare: false }], tipi = ['ala', 'da_classificare']
  assert.equal(punteggio(es, new Uint8Array([0, 0, 0, 0]), new Uint8Array([0, 0, 0, 0]), tipi), 1)
  assert.equal(punteggio(es, new Uint8Array([0, 0, 0, 0]), new Uint8Array([0, 0, 1, 1]), tipi), 0.5)
})

test('confronto fra scansione vecchia e nuova: quote, foto, tavola in fila; la vecchia scartata dal Banco si mostra lo stesso', async () => {
  const { confronta, quote } = await import('../src/strumenti/confronta-scansioni.ts')
  const vec = mkdtempSync(join(tmpdir(), 'vecchie-')), nuo = mkdtempSync(join(tmpdir(), 'nuove-')), mod = mkdtempSync(join(tmpdir(), 'modelli-')), usc = mkdtempSync(join(tmpdir(), 'confronto-'))
  const b = glbFinto(); mkdirSync(join(mod, 'cilindro-di-prova'), { recursive: true }); writeFileSync(join(mod, 'cilindro-di-prova', 'CILINDRO.glb'), b)
  const nt = triangoliMondo((await leggiModello('c.glb', senzaTrame(b))).oggetto).length / 9
  const p = (lab: Uint8Array, zona = new Uint8Array(nt)): PezziProposta => ({ formato: 'pezzi-proposta/1', tipi: ['pelle', 'stivale', 'da_classificare'], zone: ['gambe'], facce: nt, lab: byteInTesto(lab), sicurezza: byteInTesto(new Uint8Array(nt).fill(90)), zona: byteInTesto(zona) })
  const vecchia = new Uint8Array(nt).map((_, t) => (t < nt / 2 ? 2 : 0)), nuova = new Uint8Array(nt).map((_, t) => (t < nt / 4 ? 1 : 0))
  writeFileSync(join(vec, 'cilindro.pezzi_proposta.json'), JSON.stringify(p(vecchia, new Uint8Array(nt).fill(255))))
  writeFileSync(join(nuo, 'cilindro.pezzi_proposta.json'), JSON.stringify(p(nuova)))
  writeFileSync(join(nuo, 'sparito.pezzi_proposta.json'), JSON.stringify(p(nuova)))
  assert.deepEqual(quote(p(nuova)), { tipiVeri: 1, daClassificare: 0, nonVisto: 0 })
  const r = await confronta(vec, nuo, mod, usc)
  const c = r.find((x) => x.chiave === 'cilindro')!
  assert.equal(c.prima!.tipiVeri, 0.5); assert.equal(c.dopo!.tipiVeri, 1); assert.ok(c.pezzi! >= 1)
  assert.ok(existsSync(join(usc, 'cilindro.png')))
  assert.match(r.find((x) => x.chiave === 'sparito')!.esito, /modello non trovato/)
  assert.match(readFileSync(join(usc, 'tavola.html'), 'utf8'), /Migliorano 1, peggiorano 0/)
})
