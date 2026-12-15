// Prove della cottura: il back prepara il lavoro, lancia «Blender» e tiene l'ultima cottura riuscita.
// Qui Blender è finto (uno script che scrive i file attesi), così le prove girano senza il programma vero.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { chmodSync, existsSync, mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui } from '../server/azioni.ts'
import { fileCottura, lavoro } from '../server/cottura.ts'
import { codiceBase } from '../server/vocabolario.ts'
import type { Cottura, ProgettoVista } from '../condiviso.ts'

const nuovo = () => ({ dati: mkdtempSync(join(tmpdir(), 'mondo3d-cot-')) })
const az = <T>(ctx: { dati: string }, nome: string, dati?: unknown) => esegui(ctx, nome, dati) as T
const finto = (esito: 0 | 1) => {
  const f = join(mkdtempSync(join(tmpdir(), 'blender-')), 'blender')
  // argomenti come per il vero: -b --factory-startup -P cuoci.py -- lavoro.json
  writeFileSync(f, esito ? '#!/bin/sh\necho "ValueError: forma sbagliata"; exit 1\n'
    : '#!/bin/sh\nd=$(dirname "$6")\necho "[cottura] fatto"\nprintf x > "$d/colore.png"\necho \'{"strati":["colore"],"larghezza":10,"altezza":8,"secondi":1,"dispositivo":"CPU","inclinazione":90}\' > "$d/dati.json"\n')
  chmodSync(f, 0o755)
  return f
}
const attendi = async (ctx: { dati: string }, p: string) => {
  for (let i = 0; i < 100; i++) {
    const c = az<Cottura>(ctx, 'mondo3d.cottura.stato', { progetto: p })
    if (c.stato !== 'in corso') return c
    await new Promise((r) => setTimeout(r, 20))
  }
  throw new Error('la cottura non finisce')
}

test('senza Blender non si cuoce; il percorso si controlla prima di salvarlo', () => {
  const ctx = nuovo()
  const p = az<ProgettoVista>(ctx, 'mondo3d.camera.prova', { livello: 'luogo' })
  assert.equal(az<Cottura>(ctx, 'mondo3d.cottura.stato', { progetto: p.codice }).blender, null)
  assert.throws(() => az(ctx, 'mondo3d.cottura.cuoci', { progetto: p.codice }), /Blender non trovato/)
  assert.throws(() => az(ctx, 'mondo3d.cottura.blender', { percorso: join(ctx.dati, 'non-c-e.exe') }))
  assert.throws(() => az(ctx, 'mondo3d.cottura.blender', { percorso: ctx.dati }))
})

test('il lavoro porta camera del livello, colori e lo strato dei tetti', () => {
  const ctx = nuovo()
  const p = az<ProgettoVista>(ctx, 'mondo3d.camera.prova', { livello: 'zona' })
  az(ctx, 'mondo3d.camera.imposta', { livello: 'zona', inclinazione: 65 })
  const l = lavoro(ctx, p.codice, '/x')
  assert.equal(l.inclinazione, 65)
  assert.equal(l.forme.length, p.forme.length)
  assert.deepEqual(l.forme.map((f) => f.id), p.forme.map((_, i) => i + 1))
  const tetti = l.forme.filter((f) => f.strato === 'tetto')
  assert.equal(tetti.length, p.forme.filter((f) => f.proprieta.tipo === codiceBase('tipo', 'tetto')).length)
  assert.ok(tetti.length > 0 && l.forme.every((f) => /^#[0-9a-f]{6}$/.test(f.colore)))
  const vuoto = az<ProgettoVista>(ctx, 'mondo3d.progetto.crea', { nome: 'vuoto', livello: 'luogo' })
  assert.throws(() => lavoro(ctx, vuoto.codice, '/x'), /vuoto/)
})

test('cottura riuscita: resta come ultima, e diventa vecchia quando il progetto cambia', async () => {
  const ctx = nuovo()
  az(ctx, 'mondo3d.cottura.blender', { percorso: finto(0) })
  const p = az<ProgettoVista>(ctx, 'mondo3d.camera.prova', { livello: 'luogo' })
  assert.equal(az<Cottura>(ctx, 'mondo3d.cottura.cuoci', { progetto: p.codice }).stato, 'in corso')
  assert.throws(() => az(ctx, 'mondo3d.cottura.cuoci', { progetto: p.codice }), /già/)
  const c = await attendi(ctx, p.codice)
  assert.equal(c.stato, 'fatta')
  assert.equal(c.ultima?.vecchia, false)
  assert.ok(fileCottura(ctx, p.codice, 'colore.png'))
  az(ctx, 'mondo3d.forma.cambia', { progetto: p.codice, forma: p.forme[0].codice, nome: 'Pavimento nuovo' })
  assert.equal(az<Cottura>(ctx, 'mondo3d.cottura.stato', { progetto: p.codice }).ultima?.vecchia, true)
})

test("cottura fallita: si legge l'errore e l'ultima riuscita resta", async () => {
  const ctx = nuovo()
  az(ctx, 'mondo3d.cottura.blender', { percorso: finto(0) })
  const p = az<ProgettoVista>(ctx, 'mondo3d.camera.prova', { livello: 'luogo' })
  az(ctx, 'mondo3d.cottura.cuoci', { progetto: p.codice }); await attendi(ctx, p.codice)
  az(ctx, 'mondo3d.cottura.blender', { percorso: finto(1) })
  az(ctx, 'mondo3d.cottura.cuoci', { progetto: p.codice })
  const c = await attendi(ctx, p.codice)
  assert.equal(c.stato, 'errore')
  assert.match(c.errore!, /forma sbagliata/)
  assert.ok(c.ultima)
})

test('dalla pagina si leggono solo i file della cottura', () => {
  const ctx = nuovo()
  for (const [p, n] of [['p3-0001', '../stato.json'], ['p3-0001', 'lavoro.json'], ['../x', 'colore.png'], ['p3-0001', 'colore.png']])
    assert.equal(fileCottura(ctx, p, n), null)
  assert.equal(existsSync(join(ctx.dati, 'mondo-3d', 'cotture')), false)
})

test('il manifesto di Blender del modulo è in regola (come quelli di installazione/)', async () => {
  const { readFileSync, readdirSync } = await import('node:fs')
  const { catalogo } = await import('../server/azioni.ts')
  const radice = join(import.meta.dirname, '..', '..', '..')
  const m = JSON.parse(readFileSync(join(import.meta.dirname, '..', 'installazione', 'SIS-0005.json'), 'utf8'))
  const vere = new Set(catalogo().map((a) => a.nome))
  assert.ok(m.usato_da.length && m.usato_da.every((a: string) => vere.has(a)))
  assert.ok(!/ultima/i.test(m.versione))
  const lanciano = readdirSync(join(import.meta.dirname, '..', 'server')).filter((n) => /node:child_process/.test(readFileSync(join(import.meta.dirname, '..', 'server', n), 'utf8')))
    .map((n) => `moduli/mondo-3d/server/${n}`)
  assert.deepEqual(lanciano, m.chiamato_da)
  assert.ok(m.chiamato_da.every((f: string) => existsSync(join(radice, f))))
})
