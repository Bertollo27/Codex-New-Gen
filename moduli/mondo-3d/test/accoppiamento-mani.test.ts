// La fase 3 «Mani» SIMULATA: punti stimati dall'avambraccio (mano tipo), dita che si piegano da sole dentro i limiti,
// giunti ritoccati che comandano, pollice libero, firma del salvataggio. Il modello è il cilindro di prova: qui conta lo scheletro.
import { test, beforeEach } from 'node:test'
import assert from 'node:assert/strict'
import { eseguiSimulata as az } from '../client/src/simulazioni/indice.ts'
import { angoliDito, ricomincia, PUNTI_MANO } from '../client/src/simulazioni/accoppiamento.ts'
import type { Sagoma, StatoAccoppiamento, Terna } from '../forme/accoppiamento.ts'

/** un cilindro chiuso come file .glb: asse y, centro in (cx, 0, 0), raggio r, da y0 a y1; scala = unità del file */
function cilindro(r = 0.05, y0 = -1, y1 = 1, cx = 0, scala = 1): ArrayBuffer {
  const N = 48, pos: number[] = [], idx: number[] = []
  for (const y of [y0, y1]) for (let i = 0; i < N; i++) { const a = i / N * Math.PI * 2; pos.push((cx + r * Math.cos(a)) * scala, y * scala, r * Math.sin(a) * scala) }
  pos.push(cx * scala, y0 * scala, 0, cx * scala, y1 * scala, 0)
  for (let i = 0; i < N; i++) { const j = (i + 1) % N; idx.push(i, j, N + i, j, N + j, N + i, 2 * N, j, i, 2 * N + 1, N + i, N + j) }
  const bin = new Uint8Array(pos.length * 4 + idx.length * 4)
  new Float32Array(bin.buffer, 0, pos.length).set(pos); new Uint32Array(bin.buffer, pos.length * 4, idx.length).set(idx)
  const j = JSON.stringify({
    asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 }, indices: 1 }] }],
    accessors: [{ bufferView: 0, componentType: 5126, count: pos.length / 3, type: 'VEC3' }, { bufferView: 1, componentType: 5125, count: idx.length, type: 'SCALAR' }],
    bufferViews: [{ buffer: 0, byteOffset: 0, byteLength: pos.length * 4 }, { buffer: 0, byteOffset: pos.length * 4, byteLength: idx.length * 4 }],
    buffers: [{ byteLength: bin.length }],
  })
  const js = new TextEncoder().encode(j + ' '.repeat((4 - (j.length % 4)) % 4)), tot = 12 + 8 + js.length + 8 + bin.length
  const out = new Uint8Array(tot), dv = new DataView(out.buffer)
  dv.setUint32(0, 0x46546c67, true); dv.setUint32(4, 2, true); dv.setUint32(8, tot, true)
  dv.setUint32(12, js.length, true); dv.setUint32(16, 0x4e4f534a, true); out.set(js, 20)
  dv.setUint32(20 + js.length, bin.length, true); dv.setUint32(24 + js.length, 0x004e4942, true); out.set(bin, 28 + js.length)
  return out.buffer
}
// un corpo ad A alto 1,7 m che guarda verso +z (sinistra del personaggio = +x)
const CORPO: Record<string, Terna> = {
  cima: [0, 1.7, 0], testa: [0, 1.6, 0], naso: [0, 1.58, 0.1],
  spalla_S: [0.18, 1.4, 0], gomito_S: [0.26, 1.12, 0], polso_S: [0.32, 0.87, 0], anca_S: [0.1, 0.9, 0], ginocchio_S: [0.1, 0.5, 0], caviglia_S: [0.1, 0.08, 0], collopiede_S: [0.1, 0.05, 0.06], punta_S: [0.1, 0.02, 0.15],
  spalla_D: [-0.18, 1.4, 0], gomito_D: [-0.26, 1.12, 0], polso_D: [-0.32, 0.87, 0], anca_D: [-0.1, 0.9, 0], ginocchio_D: [-0.1, 0.5, 0], caviglia_D: [-0.1, 0.08, 0], collopiede_D: [-0.1, 0.05, 0.06], punta_D: [-0.1, 0.02, 0.15],
}
const sub = (a: Terna, b: Terna): Terna => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const dist = (a: Terna, b: Terna) => Math.hypot(...sub(a, b))
const P = (s: StatoAccoppiamento, k: string) => s.scheletro!.punti[k].xyz

function pronto(): StatoAccoppiamento {
  az('mondo3d.accoppia.modello.apri', { nome: 'cilindro.glb', dati: cilindro() })
  az('mondo3d.accoppia.scheletro.leggi', { testo: JSON.stringify({ metodo: 'prova', punti: Object.fromEntries(Object.entries(CORPO).map(([k, xyz]) => [k, { xyz }])) }) })
  return az('mondo3d.accoppia.scheletro.salva') as StatoAccoppiamento
}

beforeEach(() => ricomincia())

test('✋ Mano: prima serve lo scheletro ufficiale; poi 21 punti stimati dall\'avambraccio e la vista ritagliata', () => {
  az('mondo3d.accoppia.modello.apri', { nome: 'cilindro.glb', dati: cilindro() })
  az('mondo3d.accoppia.scheletro.leggi', { testo: JSON.stringify({ punti: { gomito_S: { xyz: CORPO.gomito_S }, polso_S: { xyz: CORPO.polso_S } } }) })
  assert.throws(() => az('mondo3d.accoppia.mano.apri', { lato: '_S' }), /Mani: prima la fase 2/)
  ricomincia()
  let s = pronto()
  assert.equal(s.fasi[2].stato, 'in corso')
  s = az('mondo3d.accoppia.mano.apri', { lato: '_S' }) as StatoAccoppiamento
  const sx = PUNTI_MANO.filter((k) => k.endsWith('_S'))
  assert.equal(sx.length, 21)
  assert.ok(sx.every((k) => s.scheletro!.punti[k]?.stimato && !s.scheletro!.punti[k].ritoccato))
  assert.equal(s.faseAttiva, 'mani')
  assert.equal(s.taglio!.lato, '_S')
  assert.ok(dist(s.taglio!.centro, CORPO.polso_S) < 0.15)
  // la mano continua l'avambraccio: lunga ≈ 0,74 dell'avambraccio, il pollice sta avanti, il palmo guarda il corpo
  const H = dist(CORPO.polso_S, CORPO.gomito_S) * 0.74, apice = P(s, 'apice_medio_S')
  assert.ok(Math.abs(dist(apice, CORPO.polso_S) - H) < 0.03 * H + 0.01)
  assert.ok(P(s, 'apice_pollice_S')[2] > 0.04)
  assert.ok(P(s, 'apice_medio_S')[0] < P(s, 'nocca_medio_S')[0] + 0.03)
  assert.deepEqual(s.fasi[2].passi.map((p) => p.fatto), [true, false, false])
  assert.match(s.fasi[2].passi[0].testo, /Mano sx \(21\/21\)/)
  // la destra è speculare: il pollice ancora avanti
  s = az('mondo3d.accoppia.mano.apri', { lato: '_D' }) as StatoAccoppiamento
  assert.ok(P(s, 'apice_pollice_D')[2] > 0.04)
  assert.ok(Math.abs(P(s, 'nocca_indice_D')[0] + P(s, 'nocca_indice_S')[0]) < 0.005)
  // la seconda volta non cambia niente: i punti ci sono già
  const prima = JSON.stringify(s.scheletro!.punti)
  s = az('mondo3d.accoppia.mano.apri', { lato: '_D' }) as StatoAccoppiamento
  assert.equal(JSON.stringify(s.scheletro!.punti), prima)
  s = az('mondo3d.accoppia.mano.togliTaglio') as StatoAccoppiamento
  assert.equal(s.taglio, null)
})

test('le dita si piegano da sole dentro i limiti; un giunto ritoccato comanda', () => {
  pronto()
  let s = az('mondo3d.accoppia.mano.apri', { lato: '_S' }) as StatoAccoppiamento
  const n0 = P(s, 'nocca_indice_S'), L0 = dist(n0, P(s, 'giunto2_indice_S'))
  // la punta va verso il palmo (verso il corpo, -x): il dito si chiude
  const a = P(s, 'apice_indice_S'), chiusa: Terna = [a[0] - 0.04, a[1] + 0.03, a[2]]
  s = az('mondo3d.accoppia.punto.sposta', { punto: 'apice_indice_S', xyz: chiusa }) as StatoAccoppiamento
  const g = angoliDito('_S', 'indice')!
  assert.ok(g[0] >= -20 && g[0] <= 90 && g[1] >= -5 && g[1] <= 100 && g[2] >= -5 && g[2] <= 80, `angoli fuori dai limiti: ${g}`)
  assert.ok(g[1] > 20, `il dito non si è piegato: ${g}`)
  assert.ok(Math.abs(dist(n0, P(s, 'giunto2_indice_S')) - L0) < 0.002)
  assert.ok(!s.scheletro!.punti.giunto2_indice_S.ritoccato)
  // Nico sposta il 2° giunto: resta dov'è anche quando muove di nuovo la punta, si piega solo il 3°
  const g2 = [n0[0] + 0.005, n0[1] - 0.04, n0[2]].map((v) => +v.toFixed(4)) as Terna
  az('mondo3d.accoppia.punto.sposta', { punto: 'giunto2_indice_S', xyz: g2 })
  const g3prima = P(az('mondo3d.accoppia.stato') as StatoAccoppiamento, 'giunto3_indice_S')
  s = az('mondo3d.accoppia.punto.sposta', { punto: 'apice_indice_S', xyz: a }) as StatoAccoppiamento
  assert.deepEqual(P(s, 'giunto2_indice_S'), g2)
  assert.notDeepEqual(P(s, 'giunto3_indice_S'), g3prima)
  // il pollice è libero: i giunti stanno sulla linea verso la punta
  const np = P(s, 'nocca_pollice_S'), ap: Terna = [np[0] + 0.02, np[1] - 0.03, np[2] + 0.06]
  s = az('mondo3d.accoppia.punto.sposta', { punto: 'apice_pollice_S', xyz: ap }) as StatoAccoppiamento
  for (const k of ['giunto2_pollice_S', 'giunto3_pollice_S']) {
    const q = P(s, k), lato = dist(np, q) + dist(q, ap) - dist(np, ap)
    assert.ok(lato < 0.001, `${k} fuori dalla linea`)
  }
})

test('le mani entrano nello scheletro ufficiale; un ritocco dopo il salvataggio va salvato di nuovo, Annulla lo riporta', () => {
  pronto()
  az('mondo3d.accoppia.mano.apri', { lato: '_S' })
  az('mondo3d.accoppia.mano.apri', { lato: '_D' })
  let s = az('mondo3d.accoppia.scheletro.salva') as StatoAccoppiamento
  assert.equal(s.fasi[2].stato, 'fatta')
  s = az('mondo3d.accoppia.punto.assi', { punto: 'apice_medio_D', asse: 'v', cm: 1 }) as StatoAccoppiamento
  assert.equal(s.fasi[2].passi[2].fatto, false)
  s = az('mondo3d.accoppia.annulla') as StatoAccoppiamento
  assert.equal(s.fasi[2].stato, 'fatta')
  // lo scheletro esportato si rilegge con le mani
  const f = az('mondo3d.accoppia.scheletro.esporta') as { testo: string }
  s = az('mondo3d.accoppia.scheletro.leggi', { testo: f.testo }) as StatoAccoppiamento
  assert.equal(Object.keys(s.scheletro!.punti).length, 19 + 42)
  assert.ok(s.scheletro!.ossa.some(([x, y]) => x === 'palmo_S' && y === 'nocca_pollice_S'))
})

test('la sagoma delle mani: 21 punti per mano più il polso, pollice verso l\'esterno', () => {
  const sg = az('mondo3d.accoppia.sagoma') as Sagoma
  assert.equal(sg.mani.length, 2)
  const [sx, dx] = sg.mani
  assert.equal(Object.keys(sx.punti).length, 22)
  assert.ok(sx.punti.apice_pollice_S[0] > sx.punti.apice_mignolo_S[0])
  assert.ok(dx.punti.apice_pollice_D[0] < dx.punti.apice_mignolo_D[0])
  assert.ok(sx.punti.apice_medio_S[1] < sx.punti.palmo_S[1])
})
