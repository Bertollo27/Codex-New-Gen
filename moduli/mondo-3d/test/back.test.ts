// Prove del back del modulo Mondo 3D (grado 1): vocabolario, progetti, forme, proprietà, Annulla, glTF.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, existsSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui, catalogo } from '../server/azioni.ts'
import { dimenticaProgetti } from '../server/progetti.ts'
import { dimenticaVocabolario } from '../server/vocabolario.ts'
import { quaternione } from '../server/gltf.ts'
import type { ProgettoVista, Valore, Vocabolario, VoceElenco } from '../condiviso.ts'

const nuovo = () => ({ dati: mkdtempSync(join(tmpdir(), 'mondo3d-')) })
const az = <T>(ctx: { dati: string }, nome: string, dati?: unknown) => esegui(ctx, nome, dati) as T
const riavvio = () => { dimenticaProgetti(); dimenticaVocabolario() }

test('il catalogo ha solo azioni mondo3d.* con descrizione', () => {
  const c = catalogo()
  assert.ok(c.length >= 14)
  assert.ok(c.every((a) => a.nome.startsWith('mondo3d.') && a.descrizione.length > 10))
})

test('il vocabolario nasce con la base neutra e codici fissi; rinominare non cambia il codice', () => {
  const ctx = nuovo()
  const v = az<Vocabolario>(ctx, 'mondo3d.vocabolario.leggi')
  assert.deepEqual(v.proprieta.map((p) => p.chiave), ['tipo', 'materiale', 'tinta', 'ordine', 'condizione', 'ceto', 'uso', 'animazione', 'suono', 'dettaglio'])
  assert.ok(v.valori.every((x) => /^pv-\d{4}$/.test(x.codice)))
  assert.ok(v.valori.filter((x) => x.proprieta === 'materiale').every((x) => /^#[0-9a-f]{6}$/.test(x.colore!)))
  const legno = v.valori.find((x) => x.nome === 'legno scuro')!
  const r = az<Valore>(ctx, 'mondo3d.valore.cambia', { codice: legno.codice, nome: 'noce' })
  assert.equal(r.codice, legno.codice)
  riavvio()
  assert.equal(az<Vocabolario>(ctx, 'mondo3d.vocabolario.leggi').valori.find((x) => x.codice === legno.codice)!.nome, 'noce')
})

test('valori nuovi: codice successivo, niente doppioni, colore obbligatorio per materiale', () => {
  const ctx = nuovo()
  const a = az<Valore>(ctx, 'mondo3d.valore.aggiungi', { proprieta: 'tipo', nome: 'altare' })
  const b = az<Valore>(ctx, 'mondo3d.valore.aggiungi', { proprieta: 'materiale', nome: 'ossidiana', colore: '#EEEEEE' })
  assert.equal(Number(b.codice.slice(3)), Number(a.codice.slice(3)) + 1)
  assert.equal(b.colore, '#eeeeee')
  assert.throws(() => az(ctx, 'mondo3d.valore.aggiungi', { proprieta: 'tipo', nome: 'Altare' }), /c'è già/)
  assert.throws(() => az(ctx, 'mondo3d.valore.aggiungi', { proprieta: 'materiale', nome: 'giada' }), /colore/)
  assert.throws(() => az(ctx, 'mondo3d.valore.aggiungi', { proprieta: 'dettaglio', nome: 'molto' }), /senza valori/)
})

test('progetto: forme in metri, proprietà controllate, colore deciso dal back', () => {
  const ctx = nuovo()
  const p = az<ProgettoVista>(ctx, 'mondo3d.progetto.crea', { nome: 'Osteria', livello: 'luogo' })
  assert.match(p.codice, /^p3-\d{4}$/)
  const { forma } = az<{ forma: string }>(ctx, 'mondo3d.forma.aggiungi', { progetto: p.codice, primitiva: 'blocco' })
  assert.equal(forma, 'fo-0001')
  const v = az<Vocabolario>(ctx, 'mondo3d.vocabolario.leggi').valori
  const pietra = v.find((x) => x.nome === 'pietra')!, rosso = v.find((x) => x.nome === 'rosso')!
  let r = az<ProgettoVista>(ctx, 'mondo3d.forma.proprieta', { progetto: p.codice, forme: [forma], proprieta: { materiale: pietra.codice, dettaglio: 2 } })
  assert.equal(r.forme[0].colore, pietra.colore)
  r = az<ProgettoVista>(ctx, 'mondo3d.forma.proprieta', { progetto: p.codice, forme: [forma], proprieta: { tinta: rosso.codice } })
  assert.equal(r.forme[0].colore, rosso.colore, 'la tinta vince sul materiale')
  r = az<ProgettoVista>(ctx, 'mondo3d.forma.proprieta', { progetto: p.codice, forme: [forma], proprieta: { tinta: null } })
  assert.equal(r.forme[0].colore, pietra.colore)
  assert.throws(() => az(ctx, 'mondo3d.forma.proprieta', { progetto: p.codice, forme: [forma], proprieta: { materiale: rosso.codice } }), /valore sconosciuto/, 'un valore di un\'altra proprietà non vale')
  assert.throws(() => az(ctx, 'mondo3d.forma.proprieta', { progetto: p.codice, forme: [forma], proprieta: { dettaglio: 7 } }), /da 0 a 3/)
  assert.throws(() => az(ctx, 'mondo3d.forma.proprieta', { progetto: p.codice, forme: [forma], proprieta: { peso: 3 } }), /sconosciuta/)
  r = az<ProgettoVista>(ctx, 'mondo3d.forma.cambia', { progetto: p.codice, forma, pos: [1.23456, 2, 3], rot: [0, 0, 370], dim: [2, 1, 0.5] })
  assert.deepEqual(r.forme[0].pos, [1.235, 2, 3])
  assert.deepEqual(r.forme[0].rot, [0, 0, 10])
  assert.throws(() => az(ctx, 'mondo3d.forma.cambia', { progetto: p.codice, forma, dim: [0, 1, 1] }), /misura/)
})

test('un cambio sbagliato non tocca il progetto (tutto o niente)', () => {
  const ctx = nuovo()
  const p = az<ProgettoVista>(ctx, 'mondo3d.progetto.crea', { nome: 'Prova' })
  const a = az<{ forma: string }>(ctx, 'mondo3d.forma.aggiungi', { progetto: p.codice, primitiva: 'sfera' }).forma
  const prima = az<ProgettoVista>(ctx, 'mondo3d.progetto.leggi', { progetto: p.codice })
  assert.throws(() => az(ctx, 'mondo3d.forma.togli', { progetto: p.codice, forme: [a, 'fo-9999'] }))
  assert.deepEqual(az<ProgettoVista>(ctx, 'mondo3d.progetto.leggi', { progetto: p.codice }), prima)
})

test('Annulla torna indietro e i codici delle forme non si riusano; tutto resta dopo un riavvio', () => {
  const ctx = nuovo()
  const p = az<ProgettoVista>(ctx, 'mondo3d.progetto.crea', { nome: 'Prova' })
  const a = az<{ forma: string }>(ctx, 'mondo3d.forma.aggiungi', { progetto: p.codice, primitiva: 'blocco' }).forma
  az(ctx, 'mondo3d.forma.aggiungi', { progetto: p.codice, primitiva: 'cono' })
  let r = az<ProgettoVista>(ctx, 'mondo3d.progetto.annulla', { progetto: p.codice })
  assert.deepEqual(r.forme.map((f) => f.codice), [a])
  r = az<{ progetto: ProgettoVista; forma: string }>(ctx, 'mondo3d.forma.duplica', { progetto: p.codice, forma: a }).progetto
  assert.deepEqual(r.forme.map((f) => f.codice), [a, 'fo-0003'], 'fo-0002 era stato dato e non torna')
  riavvio()
  r = az<ProgettoVista>(ctx, 'mondo3d.progetto.leggi', { progetto: p.codice })
  assert.equal(r.forme.length, 2)
  assert.ok(r.annullabile)
  const altro = az<ProgettoVista>(ctx, 'mondo3d.progetto.crea', { nome: 'Secondo' })
  assert.equal(altro.codice, 'p3-0002')
  const l = az<VoceElenco[]>(ctx, 'mondo3d.progetto.togli', { progetto: p.codice })
  assert.deepEqual(l.map((x) => x.codice), ['p3-0002'])
  assert.ok(!existsSync(join(ctx.dati, 'mondo-3d', 'progetti', `${p.codice}.storia.json`)))
})

test('il glTF porta forme in scala vera e proprietà negli extras', () => {
  const ctx = nuovo()
  const p = az<ProgettoVista>(ctx, 'mondo3d.progetto.crea', { nome: 'Ponte' })
  const v = az<Vocabolario>(ctx, 'mondo3d.vocabolario.leggi').valori
  const legno = v.find((x) => x.nome === 'legno chiaro')!
  for (const primitiva of ['blocco', 'cilindro', 'piano', 'sfera', 'cono']) az(ctx, 'mondo3d.forma.aggiungi', { progetto: p.codice, primitiva })
  az(ctx, 'mondo3d.forma.proprieta', { progetto: p.codice, forme: ['fo-0001'], proprieta: { materiale: legno.codice, dettaglio: 1 } })
  az(ctx, 'mondo3d.forma.cambia', { progetto: p.codice, forma: 'fo-0001', pos: [3, 4, 0.5], dim: [2, 1, 1] })
  const g = az<any>(ctx, 'mondo3d.progetto.gltf', { progetto: p.codice })
  assert.equal(g.asset.version, '2.0')
  assert.equal(g.nodes.length, 6)
  const n = g.nodes[1]
  assert.deepEqual(n.translation, [3, 4, 0.5])
  assert.deepEqual(n.scale, [2, 1, 1])
  assert.deepEqual(n.extras.proprieta, { materiale: { codice: legno.codice, nome: 'legno chiaro' }, dettaglio: 1 })
  assert.equal(g.nodes[3].scale[2], 1, 'il piano non si schiaccia')
  assert.ok(g.buffers[0].uri.startsWith('data:application/octet-stream;base64,'))
  assert.equal(Buffer.from(g.buffers[0].uri.split(',')[1], 'base64').length, g.buffers[0].byteLength)
  assert.throws(() => az(ctx, 'mondo3d.progetto.gltf', { progetto: az<ProgettoVista>(ctx, 'mondo3d.progetto.crea', { nome: 'Vuoto' }).codice }), /vuoto/)
})

test('muro curvo: angolo e spessore controllati, maglia in glTF condivisa fra muri uguali', () => {
  const ctx = nuovo()
  const p = az<ProgettoVista>(ctx, 'mondo3d.progetto.crea', { nome: 'Torre' })
  const { forma } = az<{ forma: string }>(ctx, 'mondo3d.forma.aggiungi', { progetto: p.codice, primitiva: 'curvo' })
  let f = az<ProgettoVista>(ctx, 'mondo3d.progetto.leggi', { progetto: p.codice }).forme[0]
  assert.deepEqual(f.curva, { angolo: 90, spessore: 0.5 })
  assert.deepEqual(f.dim, [6, 6, 2.5])
  f = az<ProgettoVista>(ctx, 'mondo3d.forma.cambia', { progetto: p.codice, forma, curva: { angolo: 360, spessore: 0.8 } }).forme[0]
  assert.deepEqual(f.curva, { angolo: 360, spessore: 0.8 })
  assert.throws(() => az(ctx, 'mondo3d.forma.cambia', { progetto: p.codice, forma, curva: { angolo: 5, spessore: 0.8 } }), /angolo/)
  assert.throws(() => az(ctx, 'mondo3d.forma.cambia', { progetto: p.codice, forma, dim: [1, 1, 2] }), /spessore/, 'il diametro non scende sotto lo spessore')
  const b = az<{ forma: string }>(ctx, 'mondo3d.forma.aggiungi', { progetto: p.codice, primitiva: 'blocco' }).forma
  assert.throws(() => az(ctx, 'mondo3d.forma.cambia', { progetto: p.codice, forma: b, curva: { angolo: 90, spessore: 0.5 } }), /solo sul muro curvo/)
  az(ctx, 'mondo3d.forma.duplica', { progetto: p.codice, forma })
  const g = az<any>(ctx, 'mondo3d.progetto.gltf', { progetto: p.codice })
  assert.equal(g.meshes.length, 2, 'i due muri curvi uguali condividono la maglia')
  assert.deepEqual(g.nodes[1].extras.curva, { angolo: 360, spessore: 0.8 })
  const pos = g.accessors[g.meshes[0].primitives[0].attributes.POSITION]
  assert.deepEqual(pos.max.map((x: number) => Math.round(x * 1000) / 1000), [0.5, 0.5, 0.5])
})

test('rotazioni come in Blender: z di 90° gira x su y', () => {
  const [x, y, z, w] = quaternione([0, 0, 90])
  assert.ok(Math.abs(x) < 1e-9 && Math.abs(y) < 1e-9 && Math.abs(z - Math.SQRT1_2) < 1e-9 && Math.abs(w - Math.SQRT1_2) < 1e-9)
  // x di 90° poi z di 90° (ordine di Blender) = qz·qx
  const q = quaternione([90, 0, 90]), h = 0.5
  assert.deepEqual(q.map((n) => Math.round(n * 1e9) / 1e9), [h, h, h, h])
})
