// Prove dei pattern (specifiche/006-pattern.md): firme su un'immagine nota (metà liscia rossa, metà a righe blu),
// famiglie stabili, unisci, dividi con due esempi, andata e ritorno triangoli ↔ punti, salvataggio ed errori.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { apri, catena } from '../../comune/src/fascicolo.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { byteInTesto } from '../src/colore/bitset.ts'
import type { PatternSalvati } from '../src/colore/forme.ts'
import { FATTA, cercaFamiglie, conteggi, descrivi, dividi, famiglieFacce, famigliePunti, firmeAngoli, firmePunti, unisci } from '../src/colore/pattern.ts'
import { salda } from '../src/colore/superficie.ts'
import { salvaPattern } from '../src/colore/zone.ts'

/** Immagine 256×128: a sinistra rosso liscio, a destra righe blu e bianche larghe 2 px. */
function immagine () {
  const W = 256, H = 128, D = new Uint8Array(W * H * 4)
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const o = (y * W + x) * 4, c = x < 128 ? [200, 30, 30] : (x >> 1) % 2 ? [30, 40, 200] : [235, 235, 240]; D.set([...c, 255], o) }
  return { D, W, H }
}
/** Una griglia di quadrati 20×10 sul piano, con le UV che coprono l'immagine. */
function griglia () {
  const t: number[] = [], uv: number[] = [], N = 20, M = 10
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) {
    const q = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j], [i + 1, j + 1], [i, j + 1]]
    for (const [a, b] of q) { t.push(a * 0.01, b * 0.01, 0); uv.push(Math.min(0.999, a / N), Math.min(0.999, b / M)) }
  }
  return { tri: Float32Array.from(t), uv: Float32Array.from(uv) }
}

test('firme e famiglie: la metà liscia e la metà a righe finiscono in famiglie diverse, sempre le stesse', () => {
  const { tri, uv } = griglia(), s = salda(tri), F = firmePunti(s, firmeAngoli(immagine(), uv, false), 2)
  const f = cercaFamiglie(s, F, 2), f2 = cercaFamiglie(s, F, 2)
  assert.deepEqual(f.fam, f2.fam)
  const sx = new Set<number>(), dx = new Set<number>()
  for (let v = 0; v < s.nv; v++) { const x = s.punti[v * 3]; if (x < 0.07) sx.add(f.fam[v]); if (x > 0.13) dx.add(f.fam[v]) }
  assert.equal(sx.size, 1); assert.equal(dx.size, 1); assert.notDeepEqual([...sx], [...dx])
  const righe = f.centri[[...dx][0]]; assert.match(descrivi(righe), /decorato|venato/); assert.match(descrivi(f.centri[[...sx][0]]), /liscio/)
})

test('unisci e dividi con due esempi; conteggi senza i punti già in zona', () => {
  const { tri, uv } = griglia(), s = salda(tri), F = firmePunti(s, firmeAngoli(immagine(), uv, false), 2), f = cercaFamiglie(s, F, 3)
  const tot = s.nv; unisci(f, [0, 1, 2]); assert.equal(f.k, 1); assert.equal(conteggi(f)[0], tot)
  let e0 = -1, e1 = -1; for (let v = 0; v < s.nv; v++) { const x = s.punti[v * 3]; if (x < 0.02 && e0 < 0) e0 = v; if (x > 0.18 && e1 < 0) e1 = v }
  const n = dividi(f, F, 0, e0, e1); assert.equal(f.k, 2); assert.ok(n > tot * 0.3 && n < tot * 0.7, String(n))
  f.fam[0] = FATTA; assert.equal(conteggi(f).reduce((a, b) => a + b, 0), tot - 1)
})

test('triangoli ↔ punti: la famiglia per triangolo è la maggioranza; il ritorno ridà le stesse famiglie dei triangoli', () => {
  const { tri } = griglia(), s = salda(tri), fam = new Uint8Array(s.nv)
  for (let v = 0; v < s.nv; v++) fam[v] = s.punti[v * 3] < 0.1 ? 0 : 1
  const ft = famiglieFacce(s, fam), indietro = famiglieFacce(s, famigliePunti(s, ft))
  let diversi = 0; for (let t = 0; t < s.nt; t++) diversi += ft[t] !== indietro[t] ? 1 : 0
  assert.ok(diversi <= s.nt * 0.05, `${diversi} su ${s.nt}`)
})

const SALVATI = (facce: Uint8Array, extra: Partial<PatternSalvati> = {}): PatternSalvati => ({ formato: 'pattern-banco/1', triangoli: facce.length, k: 2, centri: [[1, 2, 3, 4, 5, 6], [6, 5, 4, 3, 2, 1]], media: [0, 0, 0, 0, 0, 0], scala: [1, 1, 1, 1, 1, 1], voci: [{ nome: 'liscio 1', materiale: 'tessuto' }, { nome: 'righe', materiale: 'metallo' }], facce: byteInTesto(facce), ...extra })

test('famiglie nel fascicolo: si salvano (voce «famiglie»), errori sulle forme sbagliate', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-pat-'))), { codice } = apri(ctx, { nome: 'a.glb', impronta: sha256('a'), byte: 1 }).fascicolo
  const f = Uint8Array.from([0, 1, 1, FATTA, 0])
  salvaPattern(ctx, { codice, pattern: SALVATI(f) })
  assert.equal(catena(ctx, codice).find((s) => s.voce === 'famiglie')?.stato, 'fatto')
  const err = (p: unknown) => { try { salvaPattern(ctx, { codice, pattern: p }) } catch (e) { assert.ok(e instanceof ErroreComune); return e.message } assert.fail('nessun errore') }
  assert.match(err(SALVATI(Uint8Array.from([0, 1, 7, 0, 0]))), /famiglia che non c'è/)
  assert.match(err(SALVATI(f, { voci: [{ nome: 'x', materiale: 'plastica' as 'altro' }, { nome: 'y', materiale: 'osso' }] })), /materiali/)
  assert.match(err(SALVATI(f, { triangoli: 9 })), /forma sconosciuta/)
  assert.match(err(SALVATI(f, { centri: [[1, 2, 3]] })), /firme/)
})
