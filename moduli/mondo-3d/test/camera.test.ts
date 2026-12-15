// Prove della camera di ogni livello: valori di base, limiti, fissa/sblocca, ambienti d'esempio.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui } from '../server/azioni.ts'
import { dimenticaProgetti } from '../server/progetti.ts'
import { dimenticaVocabolario } from '../server/vocabolario.ts'
import { dimenticaCamera } from '../server/camera.ts'
import type { Camera, ProgettoVista, VoceElenco } from '../condiviso.ts'

const nuovo = () => ({ dati: mkdtempSync(join(tmpdir(), 'mondo3d-cam-')) })
const az = <T>(ctx: { dati: string }, nome: string, dati?: unknown) => esegui(ctx, nome, dati) as T
const riavvio = () => { dimenticaProgetti(); dimenticaVocabolario(); dimenticaCamera() }
const incl = (c: Camera) => Object.fromEntries(c.livelli.map((l) => [l.livello, l.inclinazione]))

test('la camera nasce con Atlante 70, Zona 80, Luogo 90 e non fissata', () => {
  const c = az<Camera>(nuovo(), 'mondo3d.camera.leggi')
  assert.deepEqual(incl(c), { luogo: 90, zona: 80, atlante: 70 })
  assert.equal(c.fissata, null)
  assert.deepEqual([c.min, c.max, c.passo], [30, 90, 5])
})

test('imposta: solo da 30 a 90 a passi di 5, e resta dopo un riavvio', () => {
  const ctx = nuovo()
  for (const i of [25, 95, 72, 60.5, '60']) assert.throws(() => az(ctx, 'mondo3d.camera.imposta', { livello: 'zona', inclinazione: i }))
  assert.throws(() => az(ctx, 'mondo3d.camera.imposta', { livello: 'mondo', inclinazione: 60 }))
  az(ctx, 'mondo3d.camera.imposta', { livello: 'zona', inclinazione: 60 })
  riavvio()
  assert.equal(incl(az<Camera>(ctx, 'mondo3d.camera.leggi')).zona, 60)
})

test('fissata non si cambia; sbloccata sì', () => {
  const ctx = nuovo()
  const f = az<Camera>(ctx, 'mondo3d.camera.fissa')
  assert.ok(f.fissata)
  assert.throws(() => az(ctx, 'mondo3d.camera.fissa'))
  assert.throws(() => az(ctx, 'mondo3d.camera.imposta', { livello: 'luogo', inclinazione: 85 }), /fissata/)
  riavvio()
  assert.ok(az<Camera>(ctx, 'mondo3d.camera.leggi').fissata)
  az(ctx, 'mondo3d.camera.sblocca')
  assert.equal(incl(az<Camera>(ctx, 'mondo3d.camera.imposta', { livello: 'luogo', inclinazione: 85 })).luogo, 85)
})

test("ogni livello ha il suo ambiente d'esempio: creato una volta, poi riaperto", () => {
  const ctx = nuovo()
  for (const l of ['luogo', 'zona', 'atlante'] as const) {
    const p = az<ProgettoVista>(ctx, 'mondo3d.camera.prova', { livello: l })
    assert.equal(p.livello, l)
    assert.ok(p.forme.length >= 8)
    assert.ok(p.forme.some((f) => Object.keys(f.proprieta).length > 0))
    riavvio()
    assert.equal(az<ProgettoVista>(ctx, 'mondo3d.camera.prova', { livello: l }).codice, p.codice)
  }
  assert.equal(az<VoceElenco[]>(ctx, 'mondo3d.progetti.elenco').length, 3)
  assert.deepEqual(Object.keys(az<Camera>(ctx, 'mondo3d.camera.leggi').prove).sort(), ['atlante', 'luogo', 'zona'])
})

test("se il master cancella l'ambiente d'esempio, la prova lo ricrea", () => {
  const ctx = nuovo()
  const p = az<ProgettoVista>(ctx, 'mondo3d.camera.prova', { livello: 'luogo' })
  az(ctx, 'mondo3d.progetto.togli', { progetto: p.codice })
  assert.deepEqual(az<Camera>(ctx, 'mondo3d.camera.leggi').prove, {})
  assert.notEqual(az<ProgettoVista>(ctx, 'mondo3d.camera.prova', { livello: 'luogo' }).codice, p.codice)
})
