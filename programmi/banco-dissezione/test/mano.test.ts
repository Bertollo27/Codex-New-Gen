// Prove delle mani (specifiche/013-mani.md): punti della mano della bambola, mano portata sul modello, nomi e ossa,
// centro dello spessore dorso-palmo.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { leggiRif, puntiBambola, type Xyz } from '../src/bambola/rif.ts'
import * as THREE from 'three'
import { ditaDaiPunti, puntiManoRif, qManoDaiPunti, stimaMano } from '../src/bambola/mano.ts'
import { eMano, NOMI_MANO, ossaMano } from '../src/scheletro/mano.ts'
import { centroSpessore, normalePalmo } from '../src/scheletro/sezioni.ts'
import { bambolaFinta } from './bambola-finta.ts'

const vicino = (a: number[], b: number[], e = 2e-3) => a.every((x, i) => Math.abs(x - b[i]) < e)

test('i punti della mano della bambola: palmo, nocche, giunti dai giunti del file, punte in fondo alle dita', () => {
  const r = leggiRif(bambolaFinta('RIF-0009', 1, true)), H = puntiManoRif(r, '_S')!
  assert.equal(Object.keys(H).length, 21)
  assert.ok(vicino(H.palmo_S, [0.2, 0.78, 0]))
  assert.ok(vicino(H.giunto2_indice_S, [0.2, 0.692, 0.015]), String(H.giunto2_indice_S))     // Y del file → -Z del Banco
  assert.ok(Math.abs(H.apice_medio_S[1] - 0.658) < 1e-3, 'la punta è il fondo dell\'ultima falange')
  assert.equal(puntiManoRif(leggiRif(bambolaFinta()), '_S')?.palmo_S?.length, 3, 'senza dita resta il palmo')
})

test('la mano portata sul modello: scala dall\'avambraccio, attaccata al polso, girata col braccio', () => {
  const r = leggiRif(bambolaFinta('RIF-0009', 1, true)), R = puntiBambola(r)
  // modello: la bambola grande il doppio e spostata; braccio sinistro alzato in orizzontale (T)
  const M: Record<string, Xyz> = Object.fromEntries(Object.entries(R).map(([k, v]) => [k, [v[0] * 2 + 1, v[1] * 2, v[2] * 2] as Xyz]))
  const s = M.spalla_S; M.gomito_S = [s[0] + 0.4, s[1], s[2]]; M.polso_S = [s[0] + 0.8, s[1], s[2]]
  const st = stimaMano(r, R, M, '_S')!
  const avR = Math.hypot(...R.polso_S.map((v, i) => v - R.gomito_S[i])), d = Math.hypot(...st.palmo_S.map((v, i) => v - M.polso_S[i]))
  const dR = Math.hypot(...puntiManoRif(r, '_S')!.palmo_S.map((v, i) => v - R.polso_S[i]))
  assert.ok(Math.abs(d - dR * 0.4 / avR) < 1e-3, `${d} ${dR}`)
  assert.ok(st.apice_medio_S[0] > st.palmo_S[0] + 0.05, 'le dita continuano il braccio verso fuori')
  assert.ok(Math.abs(st.apice_medio_S[1] - M.polso_S[1]) < 0.03, 'e restano alla sua altezza')
  assert.equal(stimaMano(r, R, { polso_S: M.polso_S }, '_S'), null)
})

test('nomi, ossa e riconoscimento dei punti della mano', () => {
  assert.equal(NOMI_MANO.giunto2_indice_D, '2° giunto indice dx'); assert.equal(NOMI_MANO.apice_pollice_S, 'punta pollice sx')
  assert.equal(ossaMano('_S').length, 21); assert.ok(eMano('nocca_medio_D') && !eMano('polso_D'))
})

test('centro dello spessore dorso-palmo: a metà fra le due facce, anche se il punto è vicino a una', () => {
  // una lastra 10 × 10 × 2 cm (spessore lungo X), centrata in x = 0,3
  const tri: number[] = []
  const q = (a: Xyz, b: Xyz, c: Xyz, d: Xyz) => tri.push(...a, ...b, ...c, ...a, ...c, ...d)
  for (const x of [0.29, 0.31]) q([x, -0.05, -0.05], [x, 0.05, -0.05], [x, 0.05, 0.05], [x, -0.05, 0.05])
  const c = centroSpessore(Float32Array.from(tri), [0.295, 0.01, 0], [1, 0, 0])!
  assert.ok(vicino(c, [0.3, 0.01, 0], 1e-4), String(c))
  assert.equal(centroSpessore(Float32Array.from(tri), [0.5, 0, 0], [1, 0, 0]), null, 'fuori dalla lastra oltre 5 cm: niente')
  const n = normalePalmo({ nocca_indice_S: { xyz: [0, 0, 1] }, nocca_mignolo_S: { xyz: [0, 0, 0] }, nocca_medio_S: { xyz: [0, -1, 0.5] }, palmo_S: { xyz: [0, 0, 0.5] } }, '_S')!
  assert.ok(Math.abs(Math.abs(n[0]) - 1) < 1e-9)
})

test('le dita della bambola sui punti della mano: ferme a riposo, piegate verso la punta spostata', () => {
  const r = leggiRif(bambolaFinta('RIF-0009', 1, true)), H = puntiManoRif(r, '_S')!, perno = r.gruppi.mano_S.perno
  const loc = (x: Xyz) => new THREE.Vector3().fromArray(x)
  const F = ditaDaiPunti(r, '_S', H, loc)
  assert.equal(Object.keys(F).length, 20)
  for (const f of Object.values(F)) { assert.ok(Math.abs(f.q.w) > 0.9999); assert.ok(vicino(f.p.toArray(), perno.map((v) => -v), 1e-5)) }
  // la punta dell'indice va in avanti (+Z): la 3ª falange si gira, la nocca resta ferma
  const M = { ...H, apice_indice_S: [H.giunto3_indice_S[0], H.giunto3_indice_S[1] - 0.005, H.giunto3_indice_S[2] + 0.015] as Xyz }
  const G = ditaDaiPunti(r, '_S', M, loc), f3 = G.indice_3_S
  assert.ok(Math.abs(f3.q.w) < 0.95, 'la 3ª falange si piega'); assert.ok(Math.abs(G.indice_1_S.q.w) > 0.9999, 'la 1ª no')
  const punta = loc(H.apice_indice_S).applyQuaternion(f3.q).add(f3.p).add(loc(perno))
  assert.ok(punta.z > H.apice_indice_S[2] + 0.01, 'la punta della bambola va avanti')
  // la mano girata di 90° attorno all'alto: il palmo segue
  const giro = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2)
  const Mg = Object.fromEntries(Object.entries(H).map(([k, v]) => [k, loc(v).applyQuaternion(giro).toArray() as Xyz]))
  assert.ok(qManoDaiPunti(H, Mg, '_S')!.angleTo(giro) < 1e-4)
})
