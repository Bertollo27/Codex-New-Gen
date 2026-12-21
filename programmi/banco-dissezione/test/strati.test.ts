// Prove degli strati e dei gusci (specifiche/016-strati.md): distanze dalla bambola montata, strato per triangolo, gusci
// per strato e zona, frammenti; forme nel fascicolo; voci «strati» e «gusci» dietro «✓ Approva il manichino».
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { apri, catena } from '../../comune/src/fascicolo.ts'
import { sha256 } from '../../comune/src/firme.ts'
import { ErroreComune } from '../src/archivio/errori.ts'
import { contesto } from '../src/archivio/archivio.ts'
import { esegui } from '../src/archivio/azioni.ts'
import { grigliaBambola, triangoliBambola } from '../src/bambola/grossezza.ts'
import { leggiRif, puntiBambola } from '../src/bambola/rif.ts'
import { portaRiferimento } from '../src/bambola/riferimenti.ts'
import { catenaTarata } from '../src/bambola/spezzato.ts'
import { salda } from '../src/colore/superficie.ts'
import { gusciDaTesto, gusciInTesto, stratiDaTesto, stratiInTesto } from '../src/strati/forme.ts'
import { stratiValidi } from '../src/strati/salva-strati.ts'
import { calcolaGusci, misuraStrati, STRATI } from '../src/strati/strati.ts'
import { bambolaFinta } from './bambola-finta.ts'

const r = leggiRif(bambolaFinta('RIF-0009', 1, false, 0.3)), R = puntiBambola(r), sp = catenaTarata(r, R, R)
/** Una griglia piana di n×n quadrati (2n² triangoli) di lato l, a quota y, centrata in (x, z). */
function piano (n: number, l: number, x: number, y: number, z: number): number[] {
  const out: number[] = [], d = l / n
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const a = [x - l / 2 + i * d, y, z - l / 2 + j * d], b = [a[0] + d, y, a[2]], c = [a[0] + d, y, a[2] + d], e = [a[0], y, a[2] + d]
    out.push(...a, ...b, ...c, ...a, ...c, ...e)
  }
  return out
}
// il modello: la bambola stessa (pelle), un cappello 4 cm sopra la testa (aderente o imbottito, piccolo: frammento),
// un bastone lontano un metro (largo, vicino a un osso)
const corpo = Array.from(triangoliBambola(r, sp, Object.keys(r.gruppi)))
const tutto = Float32Array.from([...corpo, ...piano(3, 0.1, 0, 1.66, 0), ...piano(20, 0.5, 1.2, 1.0, 0)])
const nCorpo = corpo.length / 9

test('la bambola stessa è pelle, il resto prende il suo strato e i gusci il loro nome', () => {
  const s = salda(tutto), st = misuraStrati(s, grigliaBambola(r, sp)), pelle = STRATI.findIndex((x) => x.id === 'pelle'), largo = STRATI.findIndex((x) => x.id === 'largo')
  for (let f = 0; f < nCorpo; f++) assert.equal(st.strati[f], pelle, `triangolo ${f}`)
  for (let f = nCorpo + 18; f < s.nt; f++) assert.equal(st.strati[f], largo)
  assert.ok(st.percentuali.pelle > 10 && st.percentuali.largo > 50, JSON.stringify(st.percentuali))
  const g = calcolaGusci(s, st, R), nomi = g.gusci.map((u) => u.nome)
  assert.ok(nomi.includes('largo o accessorio · vicino a braccio sx') || nomi.some((n) => n.startsWith('largo o accessorio · vicino a')), nomi.join(' | '))
  assert.ok(g.gusci.some((u) => u.frammenti), 'il cappello piccolo va nei frammenti')
  assert.equal(g.gusci.reduce((a, u) => a + u.triangoli, 0), s.nt)
  for (let f = 0; f < s.nt; f++) assert.equal(g.gusci[g.guscio[f]].strato, STRATI[st.strati[f]].id)
})

test('strati e gusci passano dal testo del fascicolo e tornano uguali', () => {
  const s = salda(tutto), st = misuraStrati(s, grigliaBambola(r, sp)), g = calcolaGusci(s, st, R)
  const t = stratiDaTesto(stratiValidi(JSON.parse(JSON.stringify(stratiInTesto(st)))))
  assert.deepEqual([...t.strati], [...st.strati]); assert.deepEqual([...t.zone], [...st.zone])
  for (let v = 0; v < s.nv; v++) assert.ok(Math.abs(t.distanze[v] - st.distanze[v]) < 1e-4)
  const h = gusciDaTesto(JSON.parse(JSON.stringify(gusciInTesto(g)))); assert.deepEqual([...h.guscio], [...g.guscio]); assert.deepEqual(h.gusci, g.gusci)
  const rotto = { ...stratiInTesto(st), gruppi: ['x'] }
  assert.throws(() => stratiValidi(rotto), (e: unknown) => e instanceof ErroreComune && e.codice === 'BC-0001')
})

test('strati e gusci stanno dietro «✓ Approva il manichino»', () => {
  const ctx = contesto(mkdtempSync(join(tmpdir(), 'banco-strati-'))), { codice } = apri(ctx, { nome: 'o.glb', impronta: sha256('o'), byte: 1 }).fascicolo
  const s = salda(tutto), st = misuraStrati(s, grigliaBambola(r, sp)), g = calcolaGusci(s, st, R)
  const rif = portaRiferimento(ctx, Buffer.from(JSON.stringify(bambolaFinta()))).chiave
  esegui(ctx, 'banco.bambola', { codice, rif })
  const punti = Object.fromEntries(Object.entries(R).filter(([k]) => !['testa', 'collopiede_S', 'collopiede_D'].includes(k)).map(([k, v]) => [k, { xyz: v, viste: [], scarto_cm: 0, segnato: true }]))
  esegui(ctx, 'banco.scheletro-segnato', { codice, nome: 'o.glb', base: 0, bambola: rif, punti })
  esegui(ctx, 'banco.scheletro', { codice, scheletro: { punti: Object.fromEntries(Object.entries(punti).map(([k, p]) => [k, { ...p, orig: p.xyz, ritoccato: false }])) } })
  esegui(ctx, 'banco.approva', { codice, approvazione: 'scheletro_ufficiale' })
  esegui(ctx, 'banco.spezzato', { codice })
  assert.throws(() => esegui(ctx, 'banco.strati', { codice, strati: stratiInTesto(st) }), /BC-0007|manichino/)
  esegui(ctx, 'banco.approva', { codice, approvazione: 'manichino' })
  assert.throws(() => esegui(ctx, 'banco.gusci', { codice, gusci: gusciInTesto(g) }), /BC-0006|Strati/)
  esegui(ctx, 'banco.strati', { codice, strati: stratiInTesto(st) })
  const c = (esegui(ctx, 'banco.gusci', { codice, gusci: gusciInTesto(g) }) as { catena: { voce: string; stato: string }[] }).catena
  assert.equal(c.find((x) => x.voce === 'strati')?.stato, 'fatto'); assert.equal(c.find((x) => x.voce === 'gusci')?.stato, 'fatto')
  // un ritocco dello scheletro richiude tutto: strati e gusci tornano dietro il cancello
  esegui(ctx, 'banco.scheletro', { codice, scheletro: { punti: Object.fromEntries(Object.entries(punti).map(([k, p]) => [k, { ...p, xyz: k === 'naso' ? [p.xyz[0], p.xyz[1] + 0.01, p.xyz[2]] : p.xyz, orig: p.xyz, ritoccato: k === 'naso' }])) } })
  assert.notEqual(catena(ctx, codice).find((x) => x.voce === 'gusci')?.stato, 'fatto')
})
