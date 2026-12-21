// Prove dello scheletro dalle foto (specifiche/003-scheletro-foto.md): camere vere di three.js attorno a uno scheletro
// noto, punti proiettati come farebbe MediaPipe, poi la triangolazione deve ritrovarli. Sul disco vero per il salvataggio.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import * as THREE from 'three'
import { sha256 } from '../../comune/src/firme.ts'
import { catena, apri } from '../../comune/src/fascicolo.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { fotoValida, salvaScheletroFoto } from '../src/scheletro/calcolo.ts'
import type { FotoModello, PuntoFoto, Vista, Xyz } from '../src/scheletro/forme.ts'
import { NOMI_POSE, incrocio, raggio, scheletroDaFoto, scarto } from '../src/scheletro/triangola.ts'

// uno scheletro finto alto 1,7 m, coordinate del «file» (non centrate apposta)
const VERO: Record<string, Xyz> = {
  naso: [0.3, 1.62, 0.12], orecchio_S: [0.38, 1.6, 0.02], orecchio_D: [0.22, 1.6, 0.02], spalla_S: [0.5, 1.42, 0], spalla_D: [0.1, 1.42, 0],
  gomito_S: [0.58, 1.15, 0.02], gomito_D: [0.02, 1.15, 0.02], polso_S: [0.62, 0.9, 0.08], polso_D: [-0.02, 0.9, 0.08], anca_S: [0.42, 0.95, 0], anca_D: [0.18, 0.95, 0],
  ginocchio_S: [0.43, 0.5, 0.03], ginocchio_D: [0.17, 0.5, 0.03], caviglia_S: [0.44, 0.08, -0.02], caviglia_D: [0.16, 0.08, -0.02], punta_S: [0.45, 0.01, 0.15], punta_D: [0.15, 0.01, 0.15],
}
const CENTRO = new THREE.Vector3(0.3, 0.85, 0)
const INDICE = Object.fromEntries(Object.entries(NOMI_POSE).map(([i, n]) => [n, Number(i)]))

/** Una foto finta: camera come quella dell'officina, punti proiettati; «disturbo» sposta i punti di qualche pixel. */
function vista (angolo: number, disturbo: (nome: string) => [number, number] = () => [0, 0], visibile = (_: string) => 1): Vista {
  const cam = new THREE.PerspectiveCamera(30, 1, 0.01, 100), r = angolo * Math.PI / 180, d = 1.7 * 0.85 / Math.tan(15 * Math.PI / 180)
  cam.position.set(CENTRO.x + Math.sin(r) * d, CENTRO.y + 0.05, CENTRO.z + Math.cos(r) * d); cam.lookAt(CENTRO); cam.updateMatrixWorld(); cam.updateProjectionMatrix()
  const punti: PuntoFoto[] = Array.from({ length: 33 }, () => ({ x: 0.5, y: 0.5, visibilita: 0 }))
  for (const [n, xyz] of Object.entries(VERO)) {
    const p = new THREE.Vector3(...xyz).project(cam), [dx, dy] = disturbo(n)
    punti[INDICE[n]] = { x: (p.x + 1) / 2 + dx / 640, y: (1 - p.y) / 2 + dy / 640, visibilita: visibile(n) }
  }
  return { angolo, proiezioneInversa: [...cam.projectionMatrixInverse.elements], mondo: [...cam.matrixWorld.elements], punti }
}
const foto = (viste: Vista[]): FotoModello => ({ base: 0, viste, riconoscitore: 'prova' })
const cm = (a: Xyz, b: Xyz) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) * 100
const ANGOLI = [-75, -45, -30, -15, 0, 15, 30, 45, 75]

test('foto perfette: ogni punto torna al suo posto (meno di 1 mm) e la cima sta sopra le orecchie', () => {
  const s = scheletroDaFoto(foto(ANGOLI.map((a) => vista(a))), 'finto.glb')
  for (const n of Object.keys(VERO).filter((k) => !k.startsWith('orecchio'))) assert.ok(cm(s.punti[n].xyz, VERO[n]) < 0.1, `${n}: ${cm(s.punti[n].xyz, VERO[n])} cm`)
  assert.ok(!s.punti.orecchio_S && s.punti.cima.stimato === 'dalle orecchie')
  assert.ok(s.punti.cima.xyz[1] > 1.6 + 0.1)
  // le viste a ±75° si fotografano ma non entrano nell'incrocio
  assert.deepEqual(s.punti.naso.viste, [-45, -30, -15, 0, 15, 30, 45])
})

test('una vista che sbaglia di molto si scarta e il punto resta giusto', () => {
  const sbaglia = vista(30, (n) => (n === 'gomito_D' ? [60, -40] : [0, 0]))
  const s = scheletroDaFoto(foto(ANGOLI.map((a) => (a === 30 ? sbaglia : vista(a)))), 'finto.glb')
  assert.ok(!s.punti.gomito_D.viste.includes(30))
  assert.ok(cm(s.punti.gomito_D.xyz, VERO.gomito_D) < 0.5)
})

test('caso limite: un punto visto poco (visibilità < 0,5) da tutte le viste tranne una non c\'è', () => {
  const s = scheletroDaFoto(foto(ANGOLI.map((a) => vista(a, undefined, (n) => (n === 'polso_S' && a !== 0 ? 0.2 : 1)))), 'finto.glb')
  assert.equal(s.punti.polso_S, undefined)
  assert.ok(s.punti.polso_D)
})

test('rumore di qualche pixel come quello di MediaPipe: errore medio sotto 1 cm', () => {
  let seme = 7; const caso = () => ((seme = (seme * 16807) % 2147483647) / 2147483647 - 0.5) * 6
  const s = scheletroDaFoto(foto(ANGOLI.map((a) => vista(a, () => [caso(), caso()]))), 'finto.glb')
  const errori = Object.keys(VERO).filter((k) => !k.startsWith('orecchio')).map((n) => cm(s.punti[n].xyz, VERO[n]))
  assert.ok(errori.reduce((a, b) => a + b) / errori.length < 1, errori.join(' '))
})

test('raggi paralleli non si incrociano; lo scarto è la distanza dal raggio', () => {
  const v = vista(0), r1 = raggio(v, 0.5, 0.5), r2 = { ...r1, o: [r1.o[0] + 1, r1.o[1], r1.o[2]] as [number, number, number] }
  assert.equal(incrocio([r1, r2]), null)
  assert.ok(Math.abs(scarto([r1.o[0] + 0.3, r1.o[1], r1.o[2]], r1) - 0.3) < 1e-9)
})

test('nel fascicolo: voce «scheletro_foto» fatta, firmata con le regole; niente figura = BD-0017; forma sbagliata = BD-0016', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-sk-'))), { codice } = apri(ctx, { nome: 'finto.glb', impronta: sha256('finto'), byte: 5 }).fascicolo
  const r = salvaScheletroFoto(ctx, { codice, nome: 'finto.glb', foto: foto(ANGOLI.map((a) => vista(a))) })
  assert.equal(r.voce.versione, '1'); assert.deepEqual((r.voce.parametri as { viste: number[] }).viste, ANGOLI)
  assert.equal(catena(ctx, codice).find((s) => s.voce === 'scheletro_foto')?.stato, 'fatto')
  const vuota = foto(ANGOLI.map((a) => vista(a, undefined, () => 0)))
  const codiceErr = (f: () => unknown) => { try { f() } catch (e) { assert.ok(e instanceof ErroreComune); return e.codice } assert.fail('nessun errore') }
  assert.equal(codiceErr(() => salvaScheletroFoto(ctx, { codice, nome: 'finto.glb', foto: vuota })), 'BD-0017')
  assert.equal(codiceErr(() => fotoValida({ base: 0, viste: [{ angolo: 0 }], riconoscitore: 'x' })), 'BD-0016')
})
