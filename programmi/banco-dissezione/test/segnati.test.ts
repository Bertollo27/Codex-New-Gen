// Prove di «✋ Segna a mano» (specifiche/012-segna-a-mano.md): ordine dei punti, bambola a riposo portata sui clic
// (giro attorno all'alto, scala, spostamento) che stima i punti mancanti, controllo e salvataggio come «scheletro_foto».
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { apri, catena, leggiVoce } from '../../comune/src/fascicolo.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { esegui } from '../src/archivio/azioni.ts'
import { leggiRif, puntiBambola, type Xyz } from '../src/bambola/rif.ts'
import { OBBLIGATI, prossimo, stimaDaiSegnati } from '../src/scheletro/segnati.ts'
import { bambolaFinta } from './bambola-finta.ts'

const R = puntiBambola(leggiRif(bambolaFinta()))
// il modello: la bambola girata di 90° (guarda verso +X), grande 1,25 volte, spostata
const t = Math.PI / 2, k = 1.25, sp: Xyz = [2, 0.1, -1]
const sulModello = (v: Xyz): Xyz => [k * (v[0] * Math.cos(t) + v[2] * Math.sin(t)) + sp[0], k * v[1] + sp[1], k * (-v[0] * Math.sin(t) + v[2] * Math.cos(t)) + sp[2]]
const vicino = (a: number[], b: number[], e = 2e-3) => a.every((x, i) => Math.abs(x - b[i]) < e)

test('ordine dei punti: prima testa e anche, poi polsi e caviglie, poi il resto; i saltati si lasciano', () => {
  assert.deepEqual(OBBLIGATI, ['cima', 'anca_S', 'anca_D'])
  assert.equal(prossimo({}, new Set()), 'cima')
  assert.equal(prossimo({ cima: 1, anca_S: 1, anca_D: 1 }, new Set(['polso_S'])), 'polso_D')
})

test('la bambola portata sui clic stima i punti mancanti nel posto giusto', () => {
  const fatti = Object.fromEntries(['cima', 'anca_S', 'anca_D', 'polso_S', 'caviglia_D'].map((n) => [n, sulModello(R[n])]))
  const st = stimaDaiSegnati(fatti, R)
  assert.ok(Math.abs(st.scala - k) < 1e-3, String(st.scala))
  for (const n of ['spalla_S', 'spalla_D', 'polso_D', 'caviglia_S', 'naso', 'punta_D']) assert.ok(vicino(st.punti[n].xyz, sulModello(R[n])), n)
  assert.equal(st.punti.cima.segnato, true); assert.equal(st.punti.spalla_S.stimato, 'dalla bambola')
  // gomito a metà fra spalla e polso segnato; ginocchio a metà fra anca e caviglia segnate
  const m = (a: Xyz, b: Xyz) => a.map((x, i) => (x + b[i]) / 2)
  assert.ok(vicino(st.punti.gomito_S.xyz, m(st.punti.spalla_S.xyz, fatti.polso_S)))
  assert.ok(vicino(st.punti.ginocchio_D.xyz, m(fatti.anca_D, fatti.caviglia_D)))
  assert.ok(!st.stimati.includes('cima') && st.stimati.includes('naso'))
  // senza bambola restano solo i clic
  assert.deepEqual(Object.keys(stimaDaiSegnati(fatti, null).punti).sort(), Object.keys(fatti).sort())
})

test('salvataggio: voce «scheletro_foto» col metodo segnato; servono testa e anche; punti sconosciuti no', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-segna-')))
  const { codice } = apri(ctx, { nome: 'o.glb', impronta: sha256('o'), byte: 1 }).fascicolo
  const fatti = Object.fromEntries(['cima', 'anca_S', 'anca_D'].map((n) => [n, sulModello(R[n])]))
  const st = stimaDaiSegnati(fatti, R)
  const r = esegui(ctx, 'banco.scheletro-segnato', { codice, nome: 'o.glb', base: 30, bambola: 'RIF-0009-v1', punti: st.punti }) as { catena: { voce: string; stato: string }[] }
  assert.equal(r.catena.find((c) => c.voce === 'scheletro_foto')?.stato, 'fatto')
  const v = leggiVoce(ctx, { codice, voce: 'scheletro_foto' }) as unknown as { parametri: { metodo: string; segnati: string[] }; dati: { punti: Record<string, { segnato?: boolean; stimato?: string }> } }
  assert.equal(v.parametri.metodo, 'segnato'); assert.deepEqual(v.parametri.segnati, ['anca_D', 'anca_S', 'cima'])
  assert.equal(Object.keys(v.dati.punti).length, 16); assert.equal(v.dati.punti.polso_S.stimato, 'dalla bambola')
  assert.equal(catena(ctx, codice).find((c) => c.voce === 'scheletro')?.stato, 'manca')
  const no = (punti: unknown, re: RegExp) => assert.throws(() => esegui(ctx, 'banco.scheletro-segnato', { codice, nome: 'o.glb', base: 0, bambola: null, punti }), re)
  no({ cima: st.punti.cima, anca_S: st.punti.anca_S }, /BD-0022|anca_D/)
  no({ ...st.punti, orecchio: { xyz: [0, 0, 0], segnato: true } }, /orecchio/)
  no({ ...st.punti, cima: { xyz: [0, NaN, 0], segnato: true } }, /cima/)
})
