// Prove della fase Colore (specifiche/005-colore.md): punti saldati, colori Lab, selezione per colore con e senza
// «Cola», pennello e gomma, triangoli presi, un bit per triangolo, salvataggio delle zone ed errori.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { apri, catena, leggiVoce } from '../../comune/src/fascicolo.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { impacchetta, spacchetta } from '../src/colore/bitset.ts'
import type { ZoneColore } from '../src/colore/forme.ts'
import { LINEARE, aLab, labInRgb } from '../src/colore/lab.ts'
import { conta, facceDa, pennella, perColore, puntiDa } from '../src/colore/selezione.ts'
import { labPerPunto, salda } from '../src/colore/superficie.ts'
import { salvaZoneColore } from '../src/colore/zone.ts'

/** Una striscia di quadrati lungo x (2 triangoli l'uno), coi vertici ripetuti come ai bordi delle UV. */
function striscia (n: number, lato = 0.01): Float32Array {
  const t: number[] = []
  for (let i = 0; i < n; i++) { const a = i * lato, b = a + lato; t.push(a, 0, 0, b, 0, 0, b, lato, 0, a, 0, 0, b, lato, 0, a, lato, 0) }
  return Float32Array.from(t)
}

test('punti saldati: i vertici ripetuti diventano uno, i vicini si conoscono', () => {
  const s = salda(striscia(3))
  assert.equal(s.nt, 6); assert.equal(s.nv, 8)
  const v0 = s.sald[0], vicini = new Set(s.adj.subarray(s.deg[v0], s.deg[v0 + 1]))
  assert.deepEqual([...vicini].sort(), [s.sald[1], s.sald[2], s.sald[5]].sort())
  // 0,1 mm di scarto si salda, 1 mm no
  const quasi = Float32Array.from([0, 0, 0, 1, 0, 0, 0, 1, 0, 0.0001, 0, 0, 1, 0, 0, 0, 1, 0.001])
  assert.equal(salda(quasi).nv, 4)
})

test('colori Lab: bianco 100, nero 0, andata e ritorno in RGB', () => {
  assert.ok(Math.abs(aLab(255, 255, 255)[0] - 100) < 0.01); assert.ok(Math.abs(aLab(0, 0, 0)[0]) < 0.01)
  for (const c of [[200, 30, 40], [20, 120, 220], [128, 128, 128], [250, 220, 10]] as [number, number, number][]) assert.deepEqual(labInRgb(aLab(c[0], c[1], c[2])), c)
})

test('per colore: il raggio ΔE prende i punti simili; «Cola» si allarga sui vicini finché il colore non salta', () => {
  const s = salda(striscia(10)), perAngolo = new Float32Array(s.sald.length * 3)
  // a sinistra rosso che sfuma piano verso l'arancio, a destra blu
  for (let i = 0; i < s.sald.length; i++) {
    const x = s.punti[s.sald[i] * 3], c = x < 0.06 ? [200, Math.round(40 + x * 1500), 40] : [30, 60, 200]; perAngolo.set(c.map((v) => LINEARE[v]), i * 3)
  }
  const L = labPerPunto(s, perAngolo), seme = aLab(200, 40, 40)
  const stretta = perColore(s, L, { seme, tol: 8 }), colata = perColore(s, L, { seme, tol: 8, cola: true, salto: 40 })
  assert.ok(conta(stretta) > 0 && conta(colata) > conta(stretta))
  for (let v = 0; v < s.nv; v++) if (s.punti[v * 3] > 0.065) assert.equal(colata[v], 0, 'la colata non passa al blu')
})

test('pennello e gomma: i punti entro il raggio; i triangoli presi hanno almeno 2 angoli', () => {
  const s = salda(striscia(10)), sel = new Uint8Array(s.nv)
  assert.equal(pennella(s, sel, [0, 0, 0], 0.0105, 1), 3)
  const f = facceDa(s, sel); assert.equal(conta(f), 2)
  assert.equal(pennella(s, sel, [0, 0, 0], 0.005, 0), 1)
  assert.equal(conta(facceDa(s, sel)), 0)
  assert.equal(conta(puntiDa(s, f)), 4)
})

test('un bit per triangolo: andata e ritorno anche con numeri non multipli di 8; lunghezza sbagliata = errore', () => {
  const f = new Uint8Array(1003); f[0] = f[7] = f[8] = f[1002] = 1
  const t = impacchetta(f); assert.deepEqual(spacchetta(t, 1003), f)
  assert.throws(() => spacchetta(t, 2000))
})

test('salda un milione di triangoli in poco tempo', () => {
  const n = 1000, t = new Float32Array(n * n * 2 * 9 / 2); let o = 0
  for (let i = 0; i < n / 2 && o < t.length; i++) for (let j = 0; j < n; j++) {
    const a = i * 0.001, b = j * 0.001, q = [a, b, 0, a + 0.001, b, 0, a + 0.001, b + 0.001, 0, a, b, 0, a + 0.001, b + 0.001, 0, a, b + 0.001, 0]; t.set(q, o); o += 18
  }
  const t0 = performance.now(), s = salda(t), ms = performance.now() - t0
  assert.equal(s.nt, t.length / 9); assert.equal(s.nv, (n / 2 + 1) * (n + 1))
  assert.ok(ms < 3000, `${Math.round(ms)} ms`)
})

const ZONE = (facce: Uint8Array, extra: Record<string, unknown> = {}): ZoneColore => ({ formato: 'zone-colore/1', triangoli: facce.length, zone: [{ id: 'z-1', nome: 'corsetto', materiale: 'cuoio', colore_lab: [40.123, 20, 10], nascosta: false, spenta: false, passi: [{ azione: 'pennello', raggio_cm: 1.5 }], n: 0, facce: impacchetta(facce), ...extra }] })

test('zone nel fascicolo: si salvano, si rileggono, la catena le segna fatte', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-col-'))), { codice } = apri(ctx, { nome: 'a.glb', impronta: sha256('a'), byte: 1 }).fascicolo
  const f = new Uint8Array(20); f[3] = f[4] = 1
  salvaZoneColore(ctx, { codice, zone: ZONE(f) })
  const z = leggiVoce(ctx, { codice, voce: 'colore' }).dati as ZoneColore
  assert.equal(z.zone[0].n, 2); assert.deepEqual(z.zone[0].colore_lab, [40.1, 20, 10])
  assert.equal(catena(ctx, codice).find((s) => s.voce === 'colore')?.stato, 'fatto')
  salvaZoneColore(ctx, { codice, zone: { formato: 'zone-colore/1', triangoli: 20, zone: [] } })
})

test('errori: materiale sconosciuto, zona vuota, triangoli della lunghezza sbagliata, codice ripetuto, formato', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-col-'))), { codice } = apri(ctx, { nome: 'a.glb', impronta: sha256('a'), byte: 1 }).fascicolo
  const err = (zone: unknown) => { try { salvaZoneColore(ctx, { codice, zone }) } catch (e) { assert.ok(e instanceof ErroreComune); return e.codice + ' ' + e.message } assert.fail('nessun errore') }
  const f = new Uint8Array(20); f[3] = 1
  assert.match(err(ZONE(f, { materiale: 'plastica' })), /BC-0001.*materiale/)
  assert.match(err(ZONE(new Uint8Array(20))), /vuota/)
  assert.match(err({ ...ZONE(f), triangoli: 200 }), /forma sconosciuta/)
  const due = ZONE(f); due.zone.push({ ...due.zone[0] })
  assert.match(err(due), /ripetuto/)
  assert.match(err({ formato: 'altro' }), /formato/)
})
