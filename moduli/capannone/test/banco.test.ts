// LE PROVE VELOCI DEL BANCO DEI MOTORI (capannone, Nico 17/12/2026): seme ripetibile, scenario uguale a parità di
// seme, giro con le sonde, rapporto e obiettivi. Girano su GitHub a ogni push; le misure pesanti stanno sul pc2.

import { test, after } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { dado, figlio, impronta, codiceDelMondo, prossimo } from '../banco/seme.ts'
import { SCALE } from '../banco/scenario.ts'
import { gira } from '../banco/giro.ts'
import { confronta, scriviEsito, testo } from '../banco/rapporto.ts'
import { motoreVuoto } from '../banco/motori/vuoto.ts'
import type { MotoreBanco } from '../banco/motore.ts'

const radice = mkdtempSync(join(tmpdir(), 'ng-capannone-'))
after(() => rmSync(radice, { recursive: true, force: true }))
let n = 0
const giro = (motori: MotoreBanco[], seme = 7, scatti = 8) => gira({ dati: radice, campagna: `prova-${++n}`, ricetta: SCALE['50'], seme, scatti, motori })

test('il seme: stesso seme stessi numeri, figli indipendenti, codice del mondo leggibile', () => {
  const a = dado(42), b = dado(42)
  const sa = Array.from({ length: 5 }, () => a.numero())
  assert.deepEqual(sa, Array.from({ length: 5 }, () => b.numero()))
  assert.ok(sa.every((x) => x >= 0 && x < 1))
  assert.notEqual(figlio(1, 'P-00001'), figlio(1, 'P-00002'))
  assert.equal(figlio(1, 'P-00001'), figlio(1, 'P-00001'))
  assert.notEqual(prossimo(1), 1)
  assert.equal(impronta('a'), 0xe40c292c, 'FNV-1a a 32 bit come la demo dei semi')
  assert.match(codiceDelMondo(123456), /^NG-[0-9A-Z]+$/)
  const d = dado(3)
  const conti = { x: 0, y: 0 }
  for (let i = 0; i < 2000; i++) conti[d.scegli(['x', 'y'] as const, [3, 1])]++
  assert.ok(conti.x > conti.y * 2, 'i pesi contano')
  assert.throws(() => d.scegli([]), /Niente da scegliere/)
})

test('lo scenario: stesso seme stesso villaggio (impronta uguale), seme diverso villaggio diverso', () => {
  const a = giro([], 7, 1), b = giro([], 7, 1), c = giro([], 8, 1)
  assert.equal(a.abitanti, 50)
  assert.equal(a.impronta, b.impronta)
  assert.notEqual(a.impronta, c.impronta)
})

test('il giro: misura tempo e motori, sonde verdi col motore vuoto, rapporto ed esito scritti', () => {
  const r = giro([motoreVuoto()], 7, 8)
  assert.equal(r.scatti, 8)
  assert.deepEqual(Object.keys(r.perMotore).sort(), ['tempo', 'vuoto'])
  assert.ok(r.scatto.totale > 0 && r.scatto.massimo >= r.scatto.p95)
  assert.deepEqual(r.problemi, [])
  assert.ok(r.pesoKB > 0)
  const t = testo(r, confronta(r))
  assert.match(t, /50 PNG/)
  const cartella = join(radice, 'esiti')
  const file = scriviEsito(r, [], cartella, new Date('2026-12-17T07:00:00Z'))
  const riga = JSON.parse(readFileSync(file, 'utf8').trim())
  assert.equal(riga.png, 50)
  assert.equal(file.endsWith('2026-12-17.jsonl'), true)
})

test('le sonde: un motore che sbaglia viene annotato con scatto e chiave, e il giro continua', () => {
  let conto = 0
  const rotto: MotoreBanco = {
    id: 'rotto', nome: 'Rotto', prepara() { conto = 0 }, scatto() { conto += 1 },
    sonde: () => [{ id: 'tetto', famiglia: 'confini', controlla: () => (conto > 3 ? `P-00001 oltre il tetto (${conto})` : null) }],
    stato: () => String(conto),
  }
  const r = giro([motoreVuoto(), rotto], 7, 6)
  assert.equal(r.problemi.length, 3)
  assert.deepEqual(r.problemi[0], { sonda: 'rotto.tetto', famiglia: 'confini', scatto: 4, problema: 'P-00001 oltre il tetto (4)' })
  assert.throws(() => giro([motoreVuoto(), motoreVuoto()]), /stesso id/)
})

test('gli obiettivi: valgono solo per la loro taglia; giorno e mese si stimano dallo scatto medio se il giro è corto', () => {
  const r = giro([motoreVuoto()], 7, 2)
  assert.deepEqual(confronta(r), [], 'i 50 PNG non hanno obiettivi')
  const finto = { ...r, abitanti: 500, scatto: { totale: 20, medio: 10, p95: 12, massimo: 12 } }
  const c = confronta(finto)
  assert.deepEqual(c.map((x) => [x.voce, x.ms, x.verde, x.stimato]), [['scatto', 12, true, false], ['giorno', 960, false, true], ['mese', 28800, false, true]])
})

test('il rapporto: giorno e mese sono i peggiori del giro, non la media', () => {
  const r = { abitanti: 500, scatti: 96 * 31, minuti: 15, scatto: { totale: 0, medio: 1, p95: 2, massimo: 3 }, giorni: [...Array(30).fill(100), 700] } as unknown as Parameters<typeof confronta>[0]
  const c = Object.fromEntries(confronta(r).map((x) => [x.voce, x]))
  assert.equal(c.giorno.ms, 700)
  assert.equal(c.giorno.verde, false)
  assert.equal(c.mese.ms, 29 * 100 + 700, 'gli ultimi 30 giorni, che sono i peggiori')
  assert.equal(c.mese.stimato, false)
})

test('salto di un giorno con più motori insieme (Nico 17/12): nessun limite, verde, sopra 1,5 s un avviso nella lista', () => {
  const base = { abitanti: 500, scatti: 96 * 30, minuti: 15, scatto: { totale: 0, medio: 1, p95: 2, massimo: 3 }, giorni: [...Array(29).fill(500), 1600], impronta: 'x', giorniPerMotore: {}, problemi: [], memoriaMB: { massima: 1 } }
  const solo = Object.fromEntries(confronta({ ...base, motori: ['paese', 'relazioni'] } as unknown as Parameters<typeof confronta>[0]).map((x) => [x.voce, x]))
  assert.equal(solo.giorno.verde, false, 'un motore solo: resta 0,6 s')
  const insieme = confronta({ ...base, motori: ['paese', 'relazioni', 'mercato'] } as unknown as Parameters<typeof confronta>[0])
  const g = insieme.filter((x) => x.voce === 'giorno')
  assert.equal(g.length, 1)
  assert.deepEqual([g[0].verde, g[0].avviso, g[0].sopra, g[0].obiettivo], [true, true, true, 1500])
  const cartella = mkdtempSync(join(tmpdir(), 'avvisi-'))
  scriviEsito({ ...base, scenario: 'v', motori: ['paese', 'relazioni', 'mercato'] } as unknown as Parameters<typeof scriviEsito>[0], insieme, cartella)
  const note = readFileSync(join(cartella, 'da-ottimizzare.jsonl'), 'utf8').trim().split('\n').map((l) => JSON.parse(l))
  assert.deepEqual(note.map((n) => [n.voce, n.ms, n.soglia]), [['giorno', 1600, 1500]])
  rmSync(cartella, { recursive: true, force: true })
})
