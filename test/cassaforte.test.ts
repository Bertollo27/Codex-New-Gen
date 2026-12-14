// La CASSAFORTE: i valori stanno cifrati, la chiave che li apre sta fuori dai dati, e verso fuori non esce mai un valore.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import * as cassaforte from '../server/nucleo/cassaforte.ts'

const SEGRETO = 'segreto-di-prova-9f8e7d6c5b4a'
function luogo() {
  const radice = mkdtempSync(join(tmpdir(), 'ng-cassaforte-'))
  return { radice, dati: join(radice, 'dati'), chiaveCassaforte: join(radice, 'fuori', 'chiave') }
}
const tuttiIFile = (d: string): string[] => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? tuttiIFile(p) : [p] })

test('un valore custodito non compare in chiaro nei dati e si riapre solo dentro il server', () => {
  const l = luogo()
  try {
    const codice = cassaforte.custodisci(l, 'Chiave di prova', SEGRETO)
    assert.match(codice, /^ch-[0-9A-HJKMNP-TV-Z]{4}$/)
    for (const f of tuttiIFile(l.dati)) assert.ok(!readFileSync(f, 'utf8').includes(SEGRETO), `in chiaro in ${f}`)
    assert.equal(cassaforte.usa(l, codice), SEGRETO)
    const e = cassaforte.elenco(l)
    assert.deepEqual(e.map(({ codice, nome, leggibile }) => ({ codice, nome, leggibile })), [{ codice, nome: 'Chiave di prova', leggibile: true }])
    assert.ok(!JSON.stringify(e).includes(SEGRETO))
  } finally { rmSync(l.radice, { recursive: true, force: true }) }
})

test('la cartella dei dati copiata altrove, senza la chiave, non apre niente', () => {
  const l = luogo()
  try {
    const codice = cassaforte.custodisci(l, 'Chiave', SEGRETO)
    const altrove = { dati: l.dati, chiaveCassaforte: join(l.radice, 'altro-pc', 'chiave') }
    assert.equal(cassaforte.usa(altrove, codice), null)
    assert.equal(cassaforte.elenco(altrove)[0].leggibile, false, 'resta in elenco, da reinserire')
    // sull'altro PC si reinserisce: si crea la sua chiave e il valore torna leggibile lì
    cassaforte.custodisci(altrove, 'Chiave', 'nuovo-valore', codice)
    assert.equal(cassaforte.usa(altrove, codice), 'nuovo-valore')
  } finally { rmSync(l.radice, { recursive: true, force: true }) }
})

test('un valore spostato sotto un altro codice non si apre (il codice fa parte della cifratura)', () => {
  const l = luogo()
  try {
    const a = cassaforte.custodisci(l, 'A', 'valore-a')
    const b = cassaforte.custodisci(l, 'B', 'valore-b')
    const f = join(l.dati, 'cassaforte', 'cassaforte.json')
    const file = JSON.parse(readFileSync(f, 'utf8'))
    file.voci[b] = { ...file.voci[a], nome: 'B' }
    writeFileSync(f, JSON.stringify(file))
    assert.equal(cassaforte.usa(l, b), null)
    assert.equal(cassaforte.usa(l, a), 'valore-a')
    cassaforte.togli(l, a)
    assert.equal(cassaforte.usa(l, a), null)
  } finally { rmSync(l.radice, { recursive: true, force: true }) }
})
