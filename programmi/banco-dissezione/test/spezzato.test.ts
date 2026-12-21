// Prove dello spezzato (specifiche/014-spezzato.md): la bambola dentro il modello, allungata osso per osso, regola delle
// coppie, grossezza; voce «spezzato» dietro il cancello dello scheletro ufficiale; «✓ Approva il manichino».
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { apri, catena } from '../../comune/src/fascicolo.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { esegui } from '../src/archivio/azioni.ts'
import { leggiRif, puntiBambola, type Xyz } from '../src/bambola/rif.ts'
import { portaRiferimento } from '../src/bambola/riferimenti.ts'
import { catenaTarata, nelloSpezzato } from '../src/bambola/spezzato.ts'
import { bambolaFinta } from './bambola-finta.ts'

const r = leggiRif(bambolaFinta()), R = puntiBambola(r)
const vicino = (a: number[], b: number[], e = 1e-3) => a.every((x, i) => Math.abs(x - b[i]) < e)

test('sullo scheletro della bambola stessa lo spezzato è la bambola a riposo', () => {
  const s = catenaTarata(r, R, R)
  assert.equal(s.traverso, 1)
  for (const g of Object.keys(r.gruppi)) assert.ok(vicino(nelloSpezzato(r, s, g, r.gruppi[g].c).toArray(), r.gruppi[g].c), g)
})

test('su un modello grande il doppio i pezzi raddoppiano; i perni cadono sui punti del modello', () => {
  const M = Object.fromEntries(Object.entries(R).map(([k, v]) => [k, v.map((x) => x * 2) as Xyz]))
  const s = catenaTarata(r, R, M)
  assert.ok(Math.abs(s.traverso - 2) < 1e-3)
  assert.ok(vicino(nelloSpezzato(r, s, 'coscia_S', r.gruppi.coscia_S.c).toArray(), r.gruppi.coscia_S.c.map((x) => x * 2), 2e-3))
  assert.ok(vicino(s.gruppi.coscia_S.pos, r.gruppi.coscia_S.perno.map((x) => x * 2), 2e-3))
  // grossezza: la coscia più sottile di traverso, spostata in avanti
  const g = catenaTarata(r, R, M, { coscia_S: { f: 0.8, sposta: [0, 0, 0.02] } })
  assert.equal(g.info.coscia_S.traverso, 1.6); assert.ok(Math.abs(g.gruppi.coscia_S.pos[2] - s.gruppi.coscia_S.pos[2] - 0.02) < 1e-4)
})

test('regola delle coppie: un gomito fuori posto non allunga un solo braccio', () => {
  const M = { ...R, gomito_D: [R.gomito_D[0], R.gomito_D[1] - 0.15, R.gomito_D[2]] as Xyz }
  const s = catenaTarata(r, R, M)
  assert.equal(s.info.braccio_S.lungo, s.info.braccio_D.lungo)
  assert.ok(Math.abs(s.info.braccio_S.lungo - 1) < 1e-3, 'vale il lato più in proporzione')
  assert.throws(() => catenaTarata(r, R, { cima: R.cima }), /anca_S/)
})

test('voce «spezzato»: dietro lo scheletro ufficiale; poi «✓ Approva il manichino» apre gli strati', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-spez-')))
  const { codice } = apri(ctx, { nome: 'o.glb', impronta: sha256('o'), byte: 1 }).fascicolo
  const rif = portaRiferimento(ctx, Buffer.from(JSON.stringify(bambolaFinta()))).chiave
  esegui(ctx, 'banco.bambola', { codice, rif })
  const punti = Object.fromEntries(Object.entries(R).filter(([k]) => !['testa', 'collopiede_S', 'collopiede_D'].includes(k)).map(([k, v]) => [k, { xyz: v, viste: [], scarto_cm: 0, segnato: true }]))
  esegui(ctx, 'banco.scheletro-segnato', { codice, nome: 'o.glb', base: 0, bambola: rif, punti })
  esegui(ctx, 'banco.scheletro', { codice, scheletro: { punti: Object.fromEntries(Object.entries(punti).map(([k, p]) => [k, { ...p, orig: p.xyz, ritoccato: false }])) } })
  assert.throws(() => esegui(ctx, 'banco.spezzato', { codice }), /BC-0007|Scheletro ufficiale/)
  esegui(ctx, 'banco.approva', { codice, approvazione: 'scheletro_ufficiale' })
  assert.throws(() => esegui(ctx, 'banco.spezzato', { codice, grossezza: { coscia_S: { f: 3 } } }), /coscia_S/)
  const x = esegui(ctx, 'banco.spezzato', { codice, grossezza: { coscia_S: { f: 0.9, sposta: [0, 0, 0.01] } } }) as { catena: { voce: string; stato: string }[] }
  const st = (v: string) => x.catena.find((c) => c.voce === v)?.stato
  assert.equal(st('spezzato'), 'fatto'); assert.equal(st('strati'), 'cancello')
  esegui(ctx, 'banco.approva', { codice, approvazione: 'manichino' })
  assert.notEqual(catena(ctx, codice).find((c) => c.voce === 'strati')?.stato, 'cancello')
})
