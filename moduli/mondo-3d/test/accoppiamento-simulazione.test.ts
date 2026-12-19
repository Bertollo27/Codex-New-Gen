// La logica SIMULATA della pagina «Accoppiamento» (lettura del modello, scheletro, punto dal clic a metà spessore,
// centro del volume nella sezione, fette, salvataggio, Annulla, fasi): è quella che il back dovrà rifare uguale.
// Il modello di prova è un cilindro verticale (raggio 5 cm, alto 2 m) scritto come .glb qui sotto: nessun file esterno.
import { test, beforeEach } from 'node:test'
import assert from 'node:assert/strict'
import { eseguiSimulata as az } from '../client/src/simulazioni/indice.ts'
import { leggiGltf, ricomincia } from '../client/src/simulazioni/accoppiamento.ts'
import type { ModelloAperto, Precisione, StatoAccoppiamento } from '../forme/accoppiamento.ts'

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
const SCHELETRO = JSON.stringify({ metodo: 'prova', punti: { gomito_S: { xyz: [0.02, 0.3, 0.01], viste: [-20, 20], scarto_cm: 2 }, naso: { xyz: [0, 0.8, 0] }, sconosciuto: { xyz: [0, 0, 0] } } })

beforeEach(() => ricomincia())

test('legge un .glb e misura in metri; un file in centimetri torna in metri', () => {
  const g = leggiGltf(cilindro())
  assert.equal(g.idx.length / 3, 48 * 4)
  const m = az('mondo3d.accoppia.modello.apri', { nome: 'cilindro.glb', dati: cilindro() }) as ModelloAperto
  assert.equal(m.info.statura, 2)
  const cm = az('mondo3d.accoppia.modello.apri', { nome: 'cm.glb', dati: cilindro(0.05, -1, 1, 0, 100) }) as ModelloAperto
  assert.ok(cm.info.daCentimetri)
  assert.equal(cm.info.statura, 2)
  assert.throws(() => az('mondo3d.accoppia.modello.apri', { nome: 'x', dati: 'niente' }), /Manca il file/)
})

test('lo scheletro si legge da un file: solo i punti conosciuti, gli altri restano da mettere', () => {
  assert.throws(() => az('mondo3d.accoppia.scheletro.leggi', { testo: SCHELETRO }), /Apri prima il modello/)
  az('mondo3d.accoppia.modello.apri', { nome: 'cilindro.glb', dati: cilindro() })
  const s = az('mondo3d.accoppia.scheletro.leggi', { testo: SCHELETRO }) as StatoAccoppiamento
  assert.deepEqual(Object.keys(s.scheletro!.punti).sort(), ['gomito_S', 'naso'])
  assert.equal(s.scheletro!.mancano.length, 17)
  assert.ok(s.scheletro!.punti.naso.superficie && !s.scheletro!.punti.gomito_S.superficie)
  assert.throws(() => az('mondo3d.accoppia.scheletro.salva'), /Mancano ancora 17 punti/)
})

test('il clic mette il punto a metà spessore; per i punti di superficie resta dove entra', () => {
  az('mondo3d.accoppia.modello.apri', { nome: 'cilindro.glb', dati: cilindro() })
  az('mondo3d.accoppia.scheletro.leggi', { testo: SCHELETRO })
  let s = az('mondo3d.accoppia.punto.dalRaggio', { punto: 'gomito_S', origine: [0, 0.3, 2], verso: [0, 0, -1] }) as StatoAccoppiamento
  const g = s.scheletro!.punti.gomito_S
  assert.ok(Math.abs(g.xyz[2]) < 0.002 && Math.abs(g.xyz[1] - 0.3) < 1e-6, `a metà spessore: ${g.xyz}`)
  assert.ok(g.ritoccato)
  s = az('mondo3d.accoppia.punto.dalRaggio', { punto: 'cima', origine: [0, 0.5, 2], verso: [0, 0, -1] }) as StatoAccoppiamento
  assert.ok(s.scheletro!.punti.cima.xyz[2] > 0.045, 'la sommità resta in superficie')
  assert.throws(() => az('mondo3d.accoppia.punto.dalRaggio', { punto: 'gomito_S', origine: [1, 0, 2], verso: [0, 0, -1] }), /non tocca/)
})

test('cursori ±20 cm dal punto delle foto, ⊙ al centro del volume, torna al punto delle foto', () => {
  az('mondo3d.accoppia.modello.apri', { nome: 'cilindro.glb', dati: cilindro() })
  az('mondo3d.accoppia.scheletro.leggi', { testo: SCHELETRO })
  let s = az('mondo3d.accoppia.punto.cursori', { punto: 'gomito_S', cm: [50, 0, -3] }) as StatoAccoppiamento
  assert.deepEqual(s.scheletro!.punti.gomito_S.xyz, [0.22, 0.3, -0.02])
  s = az('mondo3d.accoppia.punto.azzera', { punto: 'gomito_S' }) as StatoAccoppiamento
  assert.deepEqual(s.scheletro!.punti.gomito_S.xyz, [0.02, 0.3, 0.01])
  s = az('mondo3d.accoppia.punto.centro', { punto: 'gomito_S' }) as StatoAccoppiamento
  const c = s.scheletro!.punti.gomito_S.xyz
  assert.ok(Math.hypot(c[0], c[2]) < 0.003, `al centro del cilindro: ${c}`)
})

test('la precisione dà 3 fette col contorno del modello e il centro proposto', () => {
  az('mondo3d.accoppia.modello.apri', { nome: 'cilindro.glb', dati: cilindro() })
  az('mondo3d.accoppia.scheletro.leggi', { testo: SCHELETRO })
  const p = az('mondo3d.accoppia.precisione', { punto: 'gomito_S', zoom: 0 }) as Precisione
  assert.deepEqual(p.fette.map((f) => f.piano), ['tr', 'sa', 'fr'])
  assert.equal(p.mezzo, 0.08)
  const tr = p.fette[0]
  assert.ok(tr.contorni.some((c) => c.chiuso), 'la trasversale del cilindro è un anello chiuso')
  assert.ok(p.dalCentro! > 1.5 && p.dalCentro! < 3, `il centro dista ~2,2 cm: ${p.dalCentro}`)
  assert.equal(p.gestoCentro, 'Al centro del volume')
})

test('Annulla e Ripeti; il salvataggio ufficiale vuole tutti i 19 punti; le fasi seguono il lavoro', () => {
  az('mondo3d.accoppia.modello.apri', { nome: 'cilindro.glb', dati: cilindro() })
  let s = az('mondo3d.accoppia.stato') as StatoAccoppiamento
  assert.equal(s.fasi[0].stato, 'fatta')
  assert.equal(s.fasi[1].stato, 'in corso')
  assert.ok(s.fasi.slice(2).every((f) => f.stato === 'chiusa'))
  az('mondo3d.accoppia.scheletro.leggi', { testo: SCHELETRO })
  az('mondo3d.accoppia.punto.cursori', { punto: 'gomito_S', cm: [1, 0, 0] })
  s = az('mondo3d.accoppia.annulla') as StatoAccoppiamento
  assert.deepEqual(s.scheletro!.punti.gomito_S.xyz, [0.02, 0.3, 0.01])
  assert.equal(s.storia.ripeti, 'cursori di gomito sx')
  s = az('mondo3d.accoppia.ripeti') as StatoAccoppiamento
  assert.deepEqual(s.scheletro!.punti.gomito_S.xyz, [0.03, 0.3, 0.01])
  // tutti i punti messi a mano col clic: poi si può salvare ufficiale
  for (const k of s.scheletro!.mancano) az('mondo3d.accoppia.punto.dalRaggio', { punto: k, origine: [0, 0, 2], verso: [0, 0, -1] })
  s = az('mondo3d.accoppia.scheletro.salva') as StatoAccoppiamento
  assert.equal(s.scheletro!.stato, 'ufficiale')
  assert.equal(s.fasi[1].stato, 'fatta')
  assert.throws(() => az('mondo3d.accoppia.fase', { fase: 'pelle' }), /prossimo passo/)
})

test('le note si attaccano a un punto del modello col punto dello scheletro più vicino', () => {
  az('mondo3d.accoppia.modello.apri', { nome: 'cilindro.glb', dati: cilindro() })
  az('mondo3d.accoppia.scheletro.leggi', { testo: SCHELETRO })
  const p = az('mondo3d.accoppia.colpo', { origine: [0, 0.75, 2], verso: [0, 0, -1] }) as number[]
  assert.ok(Math.abs(p[2] - 0.05) < 0.002)
  const s = az('mondo3d.accoppia.nota.salva', { testo: 'naso troppo basso', xyz: p, vista: 'fronte' }) as StatoAccoppiamento
  assert.equal(s.note[0].puntoVicino, 'naso')
  assert.throws(() => az('mondo3d.accoppia.nota.salva', { testo: ' ', xyz: p }), /vuota/)
})
