// Prove della pelle anatomica (specifiche/017-pelle.md): file della pelle, cursori e ricette col tetto, adattamento dentro
// un modello che è la pelle stessa, «tieni nel disegno», forma nel fascicolo e voce «pelle» dietro «✓ Approva il manichino».
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { apri } from '../../comune/src/fascicolo.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { esegui } from '../src/archivio/azioni.ts'
import { puntiBambola, leggiRif } from '../src/bambola/rif.ts'
import { portaRiferimento } from '../src/bambola/riferimenti.ts'
import { pelleDaTesto, pelleInTesto, PELLE_DONNA } from '../src/pelle/forme.ts'
import { adattaPelle, contieniPelle, leggiPelle, posaPelle, statoVuoto, valoriPelle, type Pelle, type StatoPelle } from '../src/pelle/pelle.ts'
import { pelleValida } from '../src/pelle/salva-pelle.ts'
import type { Xyz } from '../src/bambola/rif.ts'
import { bambolaFinta } from './bambola-finta.ts'

const file = JSON.parse(readFileSync(new URL('../corpi/pelle-mh-donna.json', import.meta.url), 'utf8'))
const p = leggiPelle(file)
const M = p.punti as Record<string, Xyz>
/** Il modello fatto con la pelle stessa nello stato dato: triangoli in fila. */
function modello (pp: Pelle, st: StatoPelle): Float32Array {
  const { pos } = posaPelle(pp, M, st), TM = new Float32Array(pp.idx.length * 3)
  for (let t = 0; t < pp.idx.length; t++) TM.set(pos.subarray(pp.idx[t] * 3, pp.idx[t] * 3 + 3), t * 3)
  return TM
}

test('il file della pelle si legge, e uno rotto si ferma', () => {
  assert.ok(p.n > 10000 && p.cursori.length >= 20 && Object.keys(p.ricette).length >= 5)
  assert.throws(() => leggiPelle({ ...file, n: 3 }), /forma sconosciuta/)
  assert.throws(() => leggiPelle({ ...file, n: file.n + 1 }), /lunghezze/)
  assert.throws(() => leggiPelle({ ...file, punti: {} }), /punti mancanti/)
})

test('le ricette muovono più cursori, col tetto a ±1,5', () => {
  const [r, pesi] = Object.entries(p.ricette)[0], k = Object.keys(pesi).find((x) => pesi[x])!
  const st = { ...statoVuoto(), ric: { [r]: 1 }, cur: { [k]: 0.2 } }
  assert.ok(Math.abs(valoriPelle(p, st)[k] - Math.max(-1.5, Math.min(1.5, 0.2 + pesi[k]))) < 1e-9)
  assert.equal(valoriPelle(p, { ...statoVuoto(), cur: { [k]: 9 } })[k], 1.5)
})

test('dentro un modello che è la pelle stessa, braccia e gambe restano della loro grossezza', () => {
  const ad = adattaPelle(p, M, statoVuoto(), modello(p, statoVuoto()))
  for (const g of ['braccio_S', 'braccio_D', 'avambraccio_S', 'coscia_S', 'coscia_D', 'stinco_S']) {
    assert.ok(ad[g], g); assert.ok(Math.abs(ad[g].f - 1) < 0.12, `${g}: ${ad[g].f}`)
  }
})

test('«tieni nel disegno» riporta dentro una pelle più grassa del modello', () => {
  const magro = modello(p, { ...statoVuoto(), cur: { grasso: -1 } }), k = contieniPelle(p, M, statoVuoto(), magro)
  assert.ok(k.primaFuori > k.punti * 0.05, `fuori prima ${k.primaFuori}/${k.punti}`)
  assert.ok(k.dopoFuori < k.primaFuori / 3, `fuori dopo ${k.dopoFuori} (prima ${k.primaFuori})`)
  assert.equal(k.corr.length, p.n)
})

test('la pelle passa dal testo del fascicolo e torna uguale; una rotta si ferma', () => {
  const corr = new Float32Array(p.n); for (let i = 0; i < p.n; i++) corr[i] = ((i % 7) - 3) * 0.001
  const st: StatoPelle = { cur: { muscolo: 0.4 }, ric: { [Object.keys(p.ricette)[0]]: 1 }, adatta: { coscia_S: { f: 1.1, sposta: [0.01, 0, 0] } }, corr }
  const t = pelleValida(JSON.parse(JSON.stringify(pelleInTesto(PELLE_DONNA, p.n, st, { margine: 0.003, smorza: 0.03, gonfia: 0.03 }, { fuoriPrima: 10, fuoriDopo: 1, punti: 100 }))))
  const d = pelleDaTesto(t)
  assert.deepEqual(d.cur, st.cur); assert.deepEqual(d.ric, st.ric); assert.deepEqual(d.adatta, st.adatta)
  for (let i = 0; i < p.n; i++) assert.ok(Math.abs(d.corr![i] - corr[i]) < 1e-4)
  const buona = pelleInTesto(PELLE_DONNA, p.n, st, null, null), no = (x: unknown) => assert.throws(() => pelleValida(x), (e: unknown) => e instanceof ErroreComune && e.codice === 'BC-0001')
  no({ ...buona, pelle: 'altra' }); no({ ...buona, cur: { muscolo: 3 } }); no({ ...buona, adatta: { 'coscia S': { f: 1, sposta: null } } }); no({ ...buona, esito: { fuoriPrima: -1, fuoriDopo: 0, punti: 1 } })
})

test('la pelle sta dietro «✓ Approva il manichino»', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-pelle-'))), { codice } = apri(ctx, { nome: 'o.glb', impronta: sha256('o'), byte: 1 }).fascicolo
  const r = leggiRif(bambolaFinta('RIF-0009', 1, false, 0.3)), R = puntiBambola(r)
  const rif = portaRiferimento(ctx, Buffer.from(JSON.stringify(bambolaFinta()))).chiave
  esegui(ctx, 'banco.bambola', { codice, rif })
  const punti = Object.fromEntries(Object.entries(R).filter(([k]) => !['testa', 'collopiede_S', 'collopiede_D'].includes(k)).map(([k, v]) => [k, { xyz: v, viste: [], scarto_cm: 0, segnato: true }]))
  esegui(ctx, 'banco.scheletro-segnato', { codice, nome: 'o.glb', base: 0, bambola: rif, punti })
  esegui(ctx, 'banco.scheletro', { codice, scheletro: { punti: Object.fromEntries(Object.entries(punti).map(([k, q]) => [k, { ...q, orig: q.xyz, ritoccato: false }])) } })
  esegui(ctx, 'banco.approva', { codice, approvazione: 'scheletro_ufficiale' })
  esegui(ctx, 'banco.spezzato', { codice })
  const pelle = pelleInTesto(PELLE_DONNA, p.n, { ...statoVuoto(), cur: { muscolo: 1 } }, null, null)
  assert.throws(() => esegui(ctx, 'banco.pelle', { codice, pelle }), /BC-0007|manichino/)
  esegui(ctx, 'banco.approva', { codice, approvazione: 'manichino' })
  const c = (esegui(ctx, 'banco.pelle', { codice, pelle }) as { catena: { voce: string; stato: string }[] }).catena
  assert.equal(c.find((x) => x.voce === 'pelle')?.stato, 'fatto')
})
