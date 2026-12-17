// IL REGISTRO DELLE LENTEZZE (Nico 17/12/2026): soglie per tipo, solo le attese oltre soglia, 30 giorni, classifica,
// forma uguale allo schema (prova di contratto), errori col codice NG-0004, azioni vere.
import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, rmSync, writeFileSync, mkdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { esegui } from '../server/azioni/indice.ts'
import { SOGLIE_AVVISO_MS, RIGHE_MASSIME, GIORNI_TENUTI, classifica, convalida, daTenere, leggi, segna } from '../server/nucleo/lentezze.ts'
import { Errore } from '../condiviso/errori.ts'
import type { Lentezza, VoceLentezze } from '../condiviso/attesa.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-lentezze-'))
after(() => rmSync(radice, { recursive: true, force: true }))
const ADESSO = new Date('2026-12-17T10:00:00Z')
const buona = { cosa: 'mappa.leggi', tipo: 'azione', durataMs: 2500, dispositivo: 'telefono' }
const codice = (f: () => unknown) => { try { f(); return null } catch (e) { return e instanceof Errore ? e.codice : 'altro' } }

test('le soglie sono quelle proposte a Nico', () => {
  assert.deepEqual(SOGLIE_AVVISO_MS, { azione: 2000, anteprima: 5000, grosso: 20000 })
})

test('contratto: la convalida segue lo schema JSON', () => {
  const s = JSON.parse(readFileSync('condiviso/schemi/lentezza.schema.json', 'utf8'))
  assert.deepEqual(Object.keys(convalida(buona, ADESSO)).sort(), [...s.required].sort())
  assert.deepEqual(s.properties.tipo.enum, Object.keys(SOGLIE_AVVISO_MS))
  assert.deepEqual(s.properties.dispositivo.enum, ['pc', 'telefono'])
  for (const campo of s.required.filter((c: string) => c !== 'quando')) {
    const senza: Record<string, unknown> = { ...buona }; delete senza[campo]
    assert.equal(codice(() => convalida(senza, ADESSO)), 'NG-0004', `senza ${campo}`)
  }
  assert.equal(codice(() => convalida({ ...buona, quando: 'x' }, ADESSO)), 'NG-0004', 'additionalProperties: false')
})

test('casi limite e d\'errore della convalida', () => {
  assert.equal(convalida({ ...buona, durataMs: 0 }, ADESSO).durataMs, 0)
  assert.equal(convalida({ ...buona, durataMs: 3_600_000 }, ADESSO).durataMs, 3_600_000)
  assert.equal(convalida({ ...buona, cosa: '  x  ' }, ADESSO).cosa, 'x')
  for (const male of [null, 'testo', { ...buona, durataMs: -1 }, { ...buona, durataMs: 3_600_001 }, { ...buona, durataMs: 1.5 },
    { ...buona, tipo: 'altro' }, { ...buona, dispositivo: 'tv' }, { ...buona, cosa: '' }, { ...buona, cosa: 'a\nb' }, { ...buona, cosa: 'x'.repeat(121) }])
    assert.equal(codice(() => convalida(male, ADESSO)), 'NG-0004', JSON.stringify(male))
})

test('si scrive solo oltre la soglia del tipo, e i giorni vecchi si potano', () => {
  const d = join(radice, 'a')
  assert.deepEqual(segna(d, { ...buona, durataMs: 1999 }, ADESSO), { segnata: false })
  assert.deepEqual(segna(d, { ...buona, tipo: 'grosso', durataMs: 19_999 }, ADESSO), { segnata: false })
  assert.deepEqual(leggi(d, ADESSO), [])
  assert.deepEqual(segna(d, buona, ADESSO), { segnata: true })
  assert.equal(leggi(d, ADESSO).length, 1)
  assert.equal(leggi(d, new Date(ADESSO.getTime() + (GIORNI_TENUTI + 1) * 86_400_000)).length, 0, 'dopo 30 giorni non conta più')
  mkdirSync(join(d, 'registro'), { recursive: true })
  writeFileSync(join(d, 'registro', 'lentezze.jsonl'), '{"cosa":"vecchia","tipo":"azione","durataMs":3000,"dispositivo":"pc","quando":"2026-10-01T00:00:00Z"}\nrotta{\n')
  segna(d, buona, ADESSO)
  const righe = readFileSync(join(d, 'registro', 'lentezze.jsonl'), 'utf8').trim().split('\n')
  assert.equal(righe.length, 1, 'la riga vecchia e quella rotta spariscono alla scrittura')
})

test('non più di RIGHE_MASSIME righe, le più recenti', () => {
  const r: Lentezza[] = Array.from({ length: RIGHE_MASSIME + 3 }, (_, i) => ({ cosa: `p${i}`, tipo: 'azione', durataMs: 2100, dispositivo: 'pc', quando: ADESSO.toISOString() }))
  const t = daTenere(r, ADESSO)
  assert.equal(t.length, RIGHE_MASSIME); assert.equal(t[0].cosa, 'p3')
})

test('classifica: prima chi fa perdere più tempo', () => {
  const r = (cosa: string, durataMs: number, quando = ADESSO.toISOString()): Lentezza => ({ cosa, tipo: 'azione', durataMs, dispositivo: 'pc', quando })
  const c = classifica([r('a', 3000), r('a', 5000), r('a', 4000), r('b', 30_000), r('c', 2100, '2026-12-17T11:00:00Z')])
  assert.deepEqual(c.map((v) => v.cosa), ['b', 'a', 'c'])
  assert.deepEqual(c[1], { cosa: 'a', tipo: 'azione', volte: 3, medianaMs: 4000, massimoMs: 5000, ultima: ADESSO.toISOString() } satisfies VoceLentezze)
  assert.equal(classifica([], 5).length, 0)
  assert.equal(classifica([r('a', 3000), r('b', 3000)], 1).length, 1)
})

test('le azioni vere: soglie, segna e classifica', async () => {
  const d = join(radice, 'b'), ctx = { dati: d }
  assert.deepEqual(await esegui(ctx, 'lentezza.soglie', {}), SOGLIE_AVVISO_MS)
  assert.deepEqual(await esegui(ctx, 'lentezza.segna', { ...buona, durataMs: 9000 }), { segnata: true })
  const c = await esegui(ctx, 'lentezza.classifica', { quanti: 'tanti' }) as VoceLentezze[]
  assert.equal(c[0].cosa, 'mappa.leggi'); assert.equal(c[0].medianaMs, 9000)
  assert.throws(() => esegui(ctx, 'lentezza.segna', { cosa: 'x' }), (e: unknown) => e instanceof Errore && e.codice === 'NG-0004')
})
