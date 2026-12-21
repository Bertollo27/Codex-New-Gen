// Prove dei margini (specifiche/007-margini.md): pieghe su forme note, margini fra famiglie, da salto di colore e attorno
// a una zona registrata, «Fino ai margini», «Linea», «Cola» che si ferma, salvataggio delle pieghe ed errori.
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
import type { PiegheSalvate } from '../src/colore/forme.ts'
import { DA_COLORE, DA_FAMIGLIA, DA_PIEGA, daByte, finoAiMargini, inByte, linea, margini, pieghe, PIEGA } from '../src/colore/margini.ts'
import { FATTA } from '../src/colore/pattern.ts'
import { conta, perColore } from '../src/colore/selezione.ts'
import { salda, type Superficie } from '../src/colore/superficie.ts'
import { salvaPieghe } from '../src/colore/zone.ts'

/** Griglia piana N×M di quadrati da 1 cm. */
function griglia (N = 20, M = 10) {
  const t: number[] = []
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) for (const [a, b] of [[i, j], [i + 1, j], [i + 1, j + 1], [i, j], [i + 1, j + 1], [i, j + 1]]) t.push(a * 0.01, b * 0.01, 0)
  return salda(Float32Array.from(t))
}
/** Una lamina larga 10 cm piegata a metà dell'angolo dato (profilo nel piano x-z, quadrati da 1 cm). */
function lamina (gradi: number) {
  const a = gradi * Math.PI / 180, prof: number[][] = [], t: number[] = []
  for (let i = 0; i <= 15; i++) prof.push([-0.15 + i * 0.01, 0])
  for (let i = 1; i <= 15; i++) prof.push([Math.cos(a) * i * 0.01, Math.sin(a) * i * 0.01])
  for (let i = 0; i + 1 < prof.length; i++) for (let j = 0; j < 10; j++) for (const [k, y] of [[i, j], [i + 1, j], [i + 1, j + 1], [i, j], [i + 1, j + 1], [i, j + 1]]) t.push(prof[k][0], y * 0.01, prof[k][1])
  return salda(Float32Array.from(t))
}
const lab = (s: Superficie, f: (x: number) => [number, number, number]) => { const L = new Float32Array(s.nv * 3); for (let v = 0; v < s.nv; v++) L.set(f(s.punti[v * 3]), v * 3); return L }

test('pieghe: il piano è piatto; la piega cresce con l\'angolo; la soglia decide; andata e ritorno in byte', () => {
  const G = pieghe(griglia()); assert.ok(G.every((g) => g < 0.01), String(Math.max(...G)))
  const max = (x: number) => Math.max(...pieghe(lamina(x)))
  const m = [30, 90, 170].map(max); assert.ok(m[0] < m[1] && m[1] < m[2], String(m))
  // sulle maglie fitte le normali lisciate smorzano molto: la soglia del cantiere (52°) non vede nemmeno una piega a 170°
  assert.ok(m[2] < PIEGA)
  const s = lamina(170), P = pieghe(s)
  assert.equal(margini(s, { piega: P }).filter(Boolean).length, 0)
  assert.ok(margini(s, { piega: P, soglia: 25 * Math.PI / 180 }).every((x) => x === 0 || x === DA_PIEGA))
  assert.ok(margini(s, { piega: P, soglia: 25 * Math.PI / 180 }).filter(Boolean).length >= 11)
  const b = inByte(P), R = daByte(b); assert.ok(R.every((g, i) => Math.abs(g - P[i]) < Math.PI / 255))
})

test('margini: fra due famiglie un lato solo; dal salto di colore; attorno a una zona registrata', () => {
  const s = griglia(), fam = new Uint8Array(s.nv)
  for (let v = 0; v < s.nv; v++) fam[v] = s.punti[v * 3] < 0.1 ? 0 : 1
  const M = margini(s, { fam })
  for (let v = 0; v < s.nv; v++) { const x = Math.round(s.punti[v * 3] * 100); assert.equal(M[v], x === 9 ? DA_FAMIGLIA : 0, `x=${x}`) }
  // il colore conta solo senza famiglie: salto rosso → blu a x = 10 cm
  const L = lab(s, (x) => (x < 0.1 ? [50, 60, 40] : [50, -10, -60])), C = margini(s, { lab: L })
  for (let v = 0; v < s.nv; v++) { const x = Math.round(s.punti[v * 3] * 100); assert.equal(C[v], x === 9 || x === 10 ? DA_COLORE : 0, `x=${x}`) }
  assert.equal(margini(s, { fam, lab: L }).filter((m) => m & DA_COLORE).length, 0)
  // una zona registrata a destra (FATTA): margine sul lato rimasto
  const z = fam.map((f) => (f ? FATTA : 0)), Z = margini(s, { fam: z })
  assert.equal(Z.filter(Boolean).length, 11)
})

test('«Fino ai margini» si ferma alla linea; «Linea» la prende tutta o dice che non c\'è', () => {
  const s = griglia(), fam = new Uint8Array(s.nv)
  for (let v = 0; v < s.nv; v++) fam[v] = s.punti[v * 3] < 0.1 ? 0 : 1
  const M = margini(s, { fam }), L = lab(s, () => [50, 0, 0])
  const v0 = [...Array(s.nv).keys()].find((v) => s.punti[v * 3] < 0.005 && s.punti[v * 3 + 1] < 0.005)!
  const sel = finoAiMargini(s, M, L, v0, 10)
  assert.equal(conta(sel), 9 * 11)   // x da 0 a 8 cm, y da 0 a 10 cm
  const vicino = [...Array(s.nv).keys()].find((v) => Math.round(s.punti[v * 3] * 100) === 6 && Math.round(s.punti[v * 3 + 1] * 100) === 5)!
  const l = linea(s, M, vicino)!; assert.equal(conta(l), 11)
  assert.equal(linea(s, M, v0, 3), null)
  // il colore ferma anche lui: il raggio stretto non passa una macchia diversa
  const L2 = lab(s, (x) => (x < 0.035 ? [50, 0, 0] : [50, 40, 0]))
  assert.equal(conta(finoAiMargini(s, M, L2, v0, 10)), 4 * 11)
})

test('«Cola» che si ferma ai margini', () => {
  const s = griglia(), fam = new Uint8Array(s.nv)
  for (let v = 0; v < s.nv; v++) fam[v] = s.punti[v * 3] < 0.1 ? 0 : 1
  const M = margini(s, { fam }), L = lab(s, (x) => [50, x * 100, 0])
  const r = { seme: [50, 0, 0] as [number, number, number], tol: 0.5, cola: true, salto: 100 }
  assert.equal(conta(perColore(s, L, r)), s.nv)
  assert.equal(conta(perColore(s, L, { ...r, ferma: M })), 9 * 11)
})

test('pieghe nel fascicolo: si salvano (voce «pieghe»), errori sulle forme sbagliate', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-pie-'))), { codice } = apri(ctx, { nome: 'a.glb', impronta: sha256('a'), byte: 1 }).fascicolo
  const P = (x: Partial<PiegheSalvate> = {}): PiegheSalvate => ({ formato: 'pieghe-banco/1', triangoli: 12, punti: 8, valori: byteInTesto(new Uint8Array(8).fill(90)), ...x })
  salvaPieghe(ctx, { codice, pieghe: P() })
  assert.equal(catena(ctx, codice).find((s) => s.voce === 'pieghe')?.stato, 'fatto')
  const err = (p: unknown) => { try { salvaPieghe(ctx, { codice, pieghe: p }) } catch (e) { assert.ok(e instanceof ErroreComune); return e.message } assert.fail('nessun errore') }
  assert.match(err(P({ formato: 'x' as 'pieghe-banco/1' })), /formato/)
  assert.match(err(P({ punti: 9 })), /forma sconosciuta/)
  assert.match(err(P({ punti: 100 })), /punti/)
})
