// IL CATALOGO DELL'ATTREZZERIA (Nico 17/12/2026): codici fissi unici e in fila, campi completi, una scheda per
// attrezzo, nessuna cartella fuori dal catalogo.

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'

const BASE = join(import.meta.dirname, '..', 'attrezzi')
const catalogo = JSON.parse(readFileSync(join(BASE, 'catalogo.json'), 'utf8'))
const CAMPI = ['codice', 'nome', 'famiglia', 'cosa', 'chi', 'dove', 'forma', 'scopo', 'stato', 'padrone', 'versione', 'verificato', 'scheda']

test('ogni attrezzo ha codice fisso unico, campi completi e la sua scheda', () => {
  const visti = new Set<string>()
  for (const a of catalogo.attrezzi) {
    for (const c of CAMPI) assert.ok(a[c] !== undefined && a[c] !== '', `${a.codice}: manca ${c}`)
    assert.match(a.codice, /^ATT-\d{4}$/)
    assert.ok(!visti.has(a.codice), `codice ripetuto ${a.codice}`)
    visti.add(a.codice)
    assert.ok(catalogo.stati.includes(a.stato), `${a.codice}: stato ${a.stato}`)
    assert.ok(catalogo.forme.includes(a.forma), `${a.codice}: forma ${a.forma}`)
    assert.ok(catalogo.scopi.includes(a.scopo), `${a.codice}: scopo ${a.scopo}`)
    assert.ok(a.famiglia in catalogo.famiglie, `${a.codice}: famiglia ${a.famiglia}`)
    assert.ok(existsSync(join(BASE, a.scheda)), `${a.codice}: manca ${a.scheda}`)
  }
})

test('nessuna cartella di attrezzo fuori dal catalogo', () => {
  const codici = new Set(catalogo.attrezzi.map((a: { codice: string }) => a.codice))
  for (const voce of readdirSync(BASE)) {
    if (statSync(join(BASE, voce)).isDirectory()) assert.ok(codici.has(voce), `cartella ${voce} non è nel catalogo`)
  }
})
