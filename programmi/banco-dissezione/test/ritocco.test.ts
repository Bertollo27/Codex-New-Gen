// Prove del ritocco dello scheletro (specifiche/004-ritocco-scheletro.md): sezioni su forme note (un braccio dentro una
// manica), centro del volume, assi delle fette, salvataggio e approvazione «ufficiale» che decade col ritocco.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { approva, apri, catena, salva } from '../../comune/src/fascicolo.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import type { ScheletroFoto, Xyz } from '../src/scheletro/forme.ts'
import { daFoto } from '../src/scheletro/partenza.ts'
import { eUfficiale, salvaScheletro } from '../src/scheletro/ritocco.ts'
import { anelli, assePunto, basePiano, centroDelVolume, pianiFette, taglia, triangoliVicini } from '../src/scheletro/sezioni.ts'

/** Un tubo verticale (lungo y) di raggio r centrato in (cx, cz), da y0 a y1: triangoli 9 numeri l'uno. */
function tubo (cx: number, cz: number, r: number, y0: number, y1: number, n = 32): number[] {
  const t: number[] = []
  for (let i = 0; i < n; i++) {
    const a = (i / n) * 2 * Math.PI, b = ((i + 1) / n) * 2 * Math.PI, A = [cx + r * Math.cos(a), cz + r * Math.sin(a)], B = [cx + r * Math.cos(b), cz + r * Math.sin(b)]
    t.push(A[0], y0, A[1], B[0], y0, B[1], B[0], y1, B[1], A[0], y0, A[1], B[0], y1, B[1], A[0], y1, A[1])
  }
  return t
}
const cm = (a: Xyz, b: Xyz) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) * 100

test('sezione di un tubo: un anello chiuso che contiene il punto, area giusta', () => {
  const tri = Float32Array.from(tubo(0, 0, 0.05, 0, 1)), { u, v } = basePiano([0, 1, 0])
  const A = anelli(taglia(tri, [0.01, 0.5, 0], [0, 1, 0], u, v))
  assert.equal(A.length, 1); assert.ok(A[0].chiuso && A[0].contiene)
  assert.ok(Math.abs(A[0].area - Math.PI * 0.05 ** 2) / (Math.PI * 0.05 ** 2) < 0.01)
})

test('centro del volume: un braccio dentro una manica larga va al centro del braccio, non della manica', () => {
  const tri = Float32Array.from([...tubo(0.02, 0, 0.04, 0, 1), ...tubo(0.05, 0.02, 0.12, 0.2, 0.8)])
  const c = centroDelVolume(tri, [0.04, 0.5, 0.01], [0, 1, 0])!
  assert.ok(cm(c, [0.02, 0.5, 0]) < 0.2, `${cm(c, [0.02, 0.5, 0])} cm`)
  // caso limite: fuori da tutto e lontano più di 15 cm, niente proposta
  assert.equal(centroDelVolume(tri, [0.6, 0.5, 0], [0, 1, 0]), null)
})

test('triangoli vicini: solo quelli il cui ingombro tocca il cubo attorno al punto', () => {
  const tri = Float32Array.from([...tubo(0, 0, 0.05, 0, 0.1), ...tubo(3, 3, 0.05, 0, 0.1)])
  assert.equal(triangoliVicini(tri, [0, 0.05, 0], 0.3).length, tri.length / 2)
})

test('assi delle fette: lungo l\'osso dal genitore; le tre fette perpendicolari fra loro', () => {
  const P = { spalla_S: { xyz: [0.2, 1.4, 0] as Xyz }, gomito_S: { xyz: [0.2, 1.1, 0] as Xyz }, spalla_D: { xyz: [-0.2, 1.4, 0] as Xyz } }
  assert.deepEqual(assePunto(P, 'gomito_S').map((x) => Math.round(x * 100) / 100), [0, -1, 0])
  const F = pianiFette(assePunto(P, 'gomito_S')), dot = (a: number[], b: number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
  assert.ok(Math.abs(dot(F.trasversale.n, F.sagittale.n)) < 1e-9 && Math.abs(dot(F.trasversale.n, F.frontale.n)) < 1e-9 && Math.abs(dot(F.sagittale.n, F.frontale.n)) < 1e-9)
  assert.deepEqual(assePunto(P, 'naso'), [0, 1, 0])
})

const FOTO: ScheletroFoto = { modello: 'h.glb', metodo: 'prova', base: 0, punti: { spalla_S: { xyz: [0.2, 1.4, 0], viste: [0, 15], scarto_cm: 1 }, gomito_S: { xyz: [0.2, 1.1, 0], viste: [0, 15], scarto_cm: 2 } } }

test('ritocco: si salva, si approva ufficiale; un ritocco dopo lo riporta a bozza e richiude il cancello', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-rit-'))), { codice } = apri(ctx, { nome: 'h.glb', impronta: sha256('h'), byte: 1 }).fascicolo
  salva(ctx, { codice, voce: 'scheletro_foto', versione: '1', parametri: {}, dati: FOTO })
  const sk = daFoto(FOTO)
  salvaScheletro(ctx, { codice, scheletro: sk })
  approva(ctx, { codice, approvazione: 'scheletro_ufficiale' })
  assert.ok(eUfficiale(ctx, codice))
  assert.equal(catena(ctx, codice).find((s) => s.voce === 'spezzato')?.stato, 'manca')
  sk.punti.gomito_S.xyz = [0.21, 1.1, 0]; sk.punti.gomito_S.ritoccato = true
  salvaScheletro(ctx, { codice, scheletro: sk })
  assert.ok(!eUfficiale(ctx, codice))
  assert.equal(catena(ctx, codice).find((s) => s.voce === 'spezzato')?.stato, 'cancello')
})

test('partenza dalle foto rifatte: i ritocchi di prima restano, gli altri punti seguono le foto nuove', () => {
  const prima = daFoto(FOTO); prima.punti.gomito_S.xyz = [0.25, 1.1, 0]; prima.punti.gomito_S.ritoccato = true
  const nuove: ScheletroFoto = { ...FOTO, punti: { spalla_S: { xyz: [0.19, 1.41, 0], viste: [0], scarto_cm: 1 }, gomito_S: { xyz: [0.18, 1.12, 0], viste: [0], scarto_cm: 1 } } }
  const s = daFoto(nuove, prima)
  assert.deepEqual(s.punti.gomito_S.xyz, [0.25, 1.1, 0]); assert.deepEqual(s.punti.gomito_S.orig, [0.18, 1.12, 0])
  assert.deepEqual(s.punti.spalla_S.xyz, [0.19, 1.41, 0]); assert.equal(s.punti.spalla_S.ritoccato, false)
})

test('errori: scheletro senza foto prima, troppo pochi punti; un punto lontano o incompleto NON blocca più il salvataggio', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-rit-'))), { codice } = apri(ctx, { nome: 'h.glb', impronta: sha256('h'), byte: 1 }).fascicolo
  const codiceErr = (f: () => unknown) => { try { f() } catch (e) { assert.ok(e instanceof ErroreComune); return e.codice } assert.fail('nessun errore') }
  const sk = daFoto(FOTO)
  assert.equal(codiceErr(() => salvaScheletro(ctx, { codice, scheletro: sk })), 'BC-0006')
  salva(ctx, { codice, voce: 'scheletro_foto', versione: '1', parametri: {}, dati: FOTO })
  // lontano dalle foto (spostato con la maniglia): si salva e conta come ritoccato (Nico 21/12: il lavoro non si blocca)
  sk.punti.gomito_S.xyz = [1, 1.1, 0]
  assert.equal(salvaScheletro(ctx, { codice, scheletro: sk }).parametri.ritoccati, 1)
  // campi di contorno mancanti o rotti (scheletro arrivato dal cantiere): si completano; un punto senza coordinate resta fuori
  const rotto = { punti: { ...sk.punti, spalla_S: { xyz: [0.2, 1.4, 0] }, gomito_S: { ...sk.punti.gomito_S, viste: null, scarto_cm: null }, naso: { xyz: [0, null, 0] } } }
  const r = salvaScheletro(ctx, { codice, scheletro: rotto })
  assert.deepEqual(r.scartati, ['naso'])
  const dati = JSON.parse(readFileSync(join(ctx.dati, 'fascicoli', codice, 'analisi', 'scheletro.json'), 'utf8')).dati
  assert.deepEqual(dati.punti.spalla_S.orig, [0.2, 1.4, 0]); assert.deepEqual(dati.punti.gomito_S.viste, []); assert.equal(dati.punti.gomito_S.scarto_cm, 0)
  assert.equal(codiceErr(() => salvaScheletro(ctx, { codice, scheletro: { punti: { a: { xyz: [0, 0] } } } })), 'BC-0001')
})
