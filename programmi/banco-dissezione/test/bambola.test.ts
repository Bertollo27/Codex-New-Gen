// Prove della bambola di riferimento (specifiche/011-bambola.md) su una bambola finta fatta di scatole: lettura del
// file RIF (assi, gruppi, perni), punti a riposo, posa dallo scheletro, riferimenti portati nel Banco e scelta per modello.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import * as THREE from 'three'
import { apri, catena, leggiVoce } from '../../comune/src/fascicolo.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { aMondo, gruppoDi, leggiRif, posaDaScheletro, puntiBambola, trasformi, type FileRif, type Xyz } from '../src/bambola/rif.ts'
import { bambolaFinta } from './bambola-finta.ts'
import { elencoRiferimenti, leggiRiferimento, portaRiferimento, scegliBambola } from '../src/bambola/riferimenti.ts'

const vicino = (a: number[], b: number[], e = 1e-3) => a.every((x, i) => Math.abs(x - b[i]) < e)

test('lettura del file RIF: assi del Banco, gruppi rigidi, perni dai giunti', () => {
  const r = leggiRif(bambolaFinta())
  assert.equal(r.codice, 'RIF-0009'); assert.equal(r.pezzi.length, 26)
  assert.deepEqual(['sfera_clavicola_S', 'palmo_D', 'indice_2_S', 'petto'].map(gruppoDi), ['spalla_S', 'mano_D', 'mano_S', 'petto'])
  assert.ok(vicino(r.gruppi.testa.c, [0, 1.5, 0]), String(r.gruppi.testa.c))           // Z su → Y su
  assert.ok(vicino(r.gruppi.coscia_S.perno, [0.08, 0.92, 0]))
  assert.ok(vicino(r.gruppi.piede_S.c, [0.08, 0.04, 0.05]), 'il piede sporge in avanti (+Z)')
  assert.ok(Math.abs(r.gruppi.bacino.vol - 0.3 * 0.2 * 0.15) < 1e-6)
  const no = (f: (d: FileRif) => void) => { const d = bambolaFinta(); f(d); return () => leggiRif(d) }
  assert.throws(no((d) => { d.codice = 'X' }), /codice/)
  assert.throws(no((d) => { d.pezzi = d.pezzi.slice(0, 10) }), /pezzi/)
  assert.throws(no((d) => { d.giunti = d.giunti.filter((g) => g.codice !== 'G02') }), /G02/)
  assert.throws(no((d) => { d.pezzi = d.pezzi.filter((p) => p.nome !== 'testa') }), /testa/)
})

test('punti a riposo: gli stessi dello scheletro, al loro posto', () => {
  const P = puntiBambola(leggiRif(bambolaFinta()))
  assert.ok(Math.abs(P.cima[1] - 1.61) < 1e-3, 'la cima è il punto più alto della testa'); assert.ok(P.naso[2] > 0.09, 'il naso è davanti')
  assert.ok(P.spalla_S[0] > 0 && P.spalla_D[0] < 0, 'sinistra della figura = +X')
  assert.ok(vicino(P.anca_S, [0.08, 0.92, 0])); assert.ok(P.punta_S[2] > 0.05 && P.punta_S[1] < 0.03, 'la punta è avanti e in basso')
  assert.equal(Object.keys(P).length, 19)
})

test('posa dallo scheletro: a riposo i perni restano; con lo scheletro girato di 90° le ossa seguono', () => {
  const r = leggiRif(bambolaFinta()), R = puntiBambola(r)
  const T0 = trasformi(r, posaDaScheletro(r, R, null))
  for (const g of Object.keys(r.gruppi)) assert.ok(vicino(T0[g].pos.toArray(), r.gruppi[g].perno, 1e-6), g)
  // lo scheletro del modello: la bambola girata di 90° attorno all'alto, con il braccio sinistro alzato in fuori
  const giro = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.PI / 2)
  const M: Record<string, Xyz> = Object.fromEntries(Object.entries(R).map(([k, v]) => [k, new THREE.Vector3(...v).applyQuaternion(giro).toArray() as Xyz]))
  M.gomito_S = new THREE.Vector3(...R.spalla_S).add(new THREE.Vector3(0.17, 0, 0)).applyQuaternion(giro).toArray() as Xyz
  const T = trasformi(r, posaDaScheletro(r, R, M))
  const dir = (a: THREE.Vector3, b: THREE.Vector3) => b.clone().sub(a).normalize()
  const s = aMondo(r, T, 'braccio_S', R.spalla_S), g = aMondo(r, T, 'gomito_S', R.gomito_S)
  assert.ok(dir(s, g).distanceTo(dir(new THREE.Vector3(...M.spalla_S), new THREE.Vector3(...M.gomito_S))) < 1e-3, 'il braccio sinistro va in fuori')
  const a = aMondo(r, T, 'coscia_S', R.anca_S), gi = aMondo(r, T, 'ginocchio_S', R.ginocchio_S)
  assert.ok(dir(a, gi).distanceTo(dir(new THREE.Vector3(...M.anca_S), new THREE.Vector3(...M.ginocchio_S))) < 1e-3, 'la gamba segue')
  const n = aMondo(r, T, 'testa', R.naso).sub(aMondo(r, T, 'testa', R.testa)), atteso = new THREE.Vector3(...R.naso).sub(new THREE.Vector3(...R.testa)).applyQuaternion(giro)
  assert.ok(n.distanceTo(atteso) < 1e-6 && n.x > 0.05, 'il viso guarda dove guarda il modello (+X dopo il giro)')
})

const errore = (codice: string) => (e: unknown) => e instanceof ErroreComune && e.codice === codice

test('bambole portate nel Banco: controllo, copia, elenco, scelta per modello', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-rif-'))), byte = Buffer.from(JSON.stringify(bambolaFinta()))
  assert.deepEqual(elencoRiferimenti(ctx), [])
  assert.throws(() => portaRiferimento(ctx, Buffer.from('non json')), errore('BD-0021'))
  assert.throws(() => portaRiferimento(ctx, Buffer.from(JSON.stringify({ codice: 'RIF-0001' }))), errore('BD-0021'))
  const r = portaRiferimento(ctx, byte); portaRiferimento(ctx, byte)
  assert.deepEqual({ ...r, impronta: undefined }, { chiave: 'RIF-0009-v1', codice: 'RIF-0009', versione: 1, nome: 'Bambola di prova', altezza: 1.61, impronta: undefined })
  portaRiferimento(ctx, Buffer.from(JSON.stringify(bambolaFinta('RIF-0009', 2))))
  assert.deepEqual(elencoRiferimenti(ctx).map((x) => x.chiave), ['RIF-0009-v1', 'RIF-0009-v2'])
  assert.equal(leggiRiferimento(ctx, 'RIF-0009-v1').impronta, sha256(byte).slice(0, 16))
  assert.throws(() => leggiRiferimento(ctx, '../x'), errore('BC-0001')); assert.throws(() => leggiRiferimento(ctx, 'RIF-0001-v1'), errore('BD-0021'))
  const { codice } = apri(ctx, { nome: 'h.glb', impronta: sha256('h'), byte: 1 }).fascicolo
  scegliBambola(ctx, { codice, rif: 'RIF-0009-v2' })
  assert.equal(catena(ctx, codice).find((s) => s.voce === 'bambola')?.stato, 'fatto')
  assert.deepEqual((leggiVoce(ctx, { codice, voce: 'bambola' }).dati as { codice: string; versione: number }).versione, 2)
})
