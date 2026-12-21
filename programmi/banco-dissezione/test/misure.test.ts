// Prove delle misure dei pezzi (specifica 023, formato pezzi-misure/1): raggi osso per osso divisi per la lunghezza,
// spessore dei pezzi sopra la pelle, corpo di riferimento più vicino, controllo prima di salvare, voce nel fascicolo.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { leggiVoce } from '../../comune/src/fascicolo.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { AZIONI } from '../src/archivio/azioni.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { incamera } from '../src/archivio/libreria.ts'
import { DIREZIONI, FETTE, misurePezzi, misureValide, ossiDi, piuVicini, type CorpoRiferimento, type Xyz } from '../src/misure/misure.ts'

// uno scheletro dritto (X sinistra, Y su, Z avanti) e un braccio sinistro orizzontale lungo 0,3 m
const punti: Record<string, Xyz> = { anca_S: [0.1, 1, 0], anca_D: [-0.1, 1, 0], spalla_S: [0.2, 1.5, 0], spalla_D: [-0.2, 1.5, 0], gomito_S: [0.5, 1.5, 0], cima: [0, 1.8, 0] }

/** Un tubo attorno al braccio sx (da x0 a x1), raggio r: triangoli, 9 numeri l'uno. */
function tubo (r: number, x0 = 0.21, x1 = 0.49, giri = 32, passi = 30) {
  const t: number[] = [], p = (i: number, k: number) => { const a = i / giri * Math.PI * 2; return [x0 + (x1 - x0) * k / passi, 1.5 + Math.cos(a) * r, Math.sin(a) * r] }
  for (let k = 0; k < passi; k++) for (let i = 0; i < giri; i++) t.push(...p(i, k), ...p(i + 1, k), ...p(i + 1, k + 1), ...p(i, k), ...p(i + 1, k + 1), ...p(i, k + 1))
  return t
}

test('gli ossi di misura hanno il telaio della figura: e1 avanti', () => {
  const o = ossiDi(punti), b = o.find((x) => x.nome === 'braccio_S')!
  assert.ok(Math.abs(b.L - 0.3) < 1e-9)
  assert.deepEqual(b.e1.map((x) => Math.round(x)), [0, 0, 1])
  assert.deepEqual(o.map((x) => x.nome), ['busto', 'collo_testa', 'braccio_S'])
})

test('pelle e bracciale: raggi divisi per la lunghezza, spessore sopra la pelle in mm', () => {
  const pelle = tubo(0.04), bracciale = tubo(0.05, 0.3, 0.45), tri = Float32Array.from([...pelle, ...bracciale]), nt = tri.length / 9, np = pelle.length / 9
  const fP = new Uint8Array(nt), fB = new Uint8Array(nt); for (let t = 0; t < nt; t++) (t < np ? fP : fB)[t] = 1
  const rif: CorpoRiferimento[] = [{ nome: 'sottile', ossa: [{ osso: 'braccio_S', punti: 1, L: 0.3, raggi: new Array(FETTE * DIREZIONI).fill(0.03 / 0.3) }] }, { nome: 'giusto', ossa: [{ osso: 'braccio_S', punti: 1, L: 0.3, raggi: new Array(FETTE * DIREZIONI).fill(0.04 / 0.3) }] }]
  const m = misureValide(misurePezzi(tri, [{ nome: 'pelle', f: fP, materiale: 'pelle' }, { nome: 'bracciale', f: fB, materiale: 'metallo', gruppo: 'Armatura', tag: ['ferro'] }], punti, rif))
  assert.equal(m.riferimento[0].nome, 'giusto')
  const [p, b] = m.pezzi, rp = p.ossa.find((x) => x.osso === 'braccio_S')!
  for (const r of rp.raggi) assert.ok(r !== null && Math.abs(r - 0.04 / 0.3) < 0.002, String(r))
  assert.ok(p.rapporti[0].rapporti.every((x) => x !== null && Math.abs(x - 1) < 0.02))
  const s = b.spessore_mm!.find((x) => x.osso === 'braccio_S')!.mm.filter((x): x is number => x !== null)
  assert.ok(s.length > 0 && s.every((x) => Math.abs(x - 10) < 0.6), s.join(' '))
  assert.equal(p.spessore_mm, undefined); assert.deepEqual(b.tag, ['ferro'])
})

test('i corpi della base 0 sono nel Banco e si riconoscono fra loro', () => {
  const r = JSON.parse(readFileSync(new URL('../corpi/misure-base0.json', import.meta.url), 'utf8'))
  assert.equal(r.formato, 'misure-base0/1'); assert.equal(r.corpi.length, 8)
  for (const c of r.corpi) assert.equal(piuVicini(c.ossa, r.corpi)[0].nome, c.nome)
})

test('misure sbagliate si fermano; quelle buone vanno nella voce «misure»', () => {
  const no = (x: unknown) => { try { misureValide(x) } catch (e) { assert.ok(e instanceof ErroreComune); return e.message } assert.fail('accettate') }
  assert.match(no({ formato: 'altro' }), /formato/)
  assert.match(no({ formato: 'pezzi-misure/1', triangoli: 1, ossi: [], riferimento: [], pezzi: [{ nome: 'x', ossa: [{ osso: 'coda', raggi: [] }] }] }), /non valide/)
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'misure-'))), dir = mkdtempSync(join(tmpdir(), 'origine-')), file = join(dir, 'BRACCIO.glb')
  writeFileSync(file, 'braccio'); const codice = incamera(ctx, file).fascicolo.codice
  const tri = Float32Array.from(tubo(0.04)), f = new Uint8Array(tri.length / 9).fill(1)
  const m = misurePezzi(tri, [{ nome: 'pelle', f, materiale: 'pelle' }], punti, [])
  AZIONI['banco.colore'](ctx, { codice, zone: { formato: 'zone-colore/1', triangoli: f.length, zone: [] } })
  AZIONI['banco.misure'](ctx, { codice, misure: m })
  assert.equal((leggiVoce(ctx, { codice, voce: 'misure' }).dati as { formato: string }).formato, 'pezzi-misure/1')
})
