// Struttura per l'installer (A40/A41/A46, docs/moduli.md): cresce insieme al programma. Ogni programma esterno che il
// back lancia ha il suo manifesto, l'elenco nomina tutti e solo i manifesti, e ogni modulo serve ad azioni vere.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join, relative, sep } from 'node:path'
import { catalogo } from '../server/azioni/indice.ts'

const RADICE = join(import.meta.dirname, '..')
const CARTELLA = join(RADICE, 'installazione', 'moduli')
const elenco: string[] = JSON.parse(readFileSync(join(RADICE, 'installazione', 'moduli.json'), 'utf8')).moduli
const manifesti = readdirSync(CARTELLA).filter((n) => n.endsWith('.json')).map((n) => ({ file: n, m: JSON.parse(readFileSync(join(CARTELLA, n), 'utf8')) }))
const file = (d: string): string[] => readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? file(p) : /\.ts$/.test(n) ? [p] : [] })

test('l\'elenco nomina tutti e solo i manifesti, ognuno nel file col suo codice', () => {
  assert.deepEqual([...elenco].sort(), manifesti.map((x) => x.m.codice).sort())
  for (const { file: n, m } of manifesti) assert.equal(n, `${m.codice}.json`)
})

test('ogni manifesto ha i campi del formato e una versione vera', () => {
  for (const { m } of manifesti) {
    assert.match(m.codice, /^[A-Z]{3}-\d{4}$/, m.codice)
    for (const c of ['nome', 'gruppo', 'versione', 'fonte']) assert.ok(typeof m[c] === 'string' && m[c].trim(), `${m.codice}: ${c}`)
    assert.ok(['obbligatorio', 'facoltativo'].includes(m.necessita), `${m.codice}: necessita`)
    assert.ok(['dentro', 'scaricato', 'a-cura-del-master'].includes(m.consegna), `${m.codice}: consegna`)
    assert.doesNotMatch(m.versione, /ultim|latest/i, `${m.codice}: versione mai «ultima»`)
    assert.ok(typeof m.peso_mb === 'number' && m.peso_mb > 0, `${m.codice}: peso_mb`)
    assert.ok(m.licenza?.nome && m.licenza?.url && typeof m.licenza?.ridistribuibile === 'boolean', `${m.codice}: licenza`)
    if (m.consegna !== 'a-cura-del-master') assert.equal(m.licenza.ridistribuibile, true, `${m.codice}: si consegna solo se ridistribuibile`)
    assert.ok(m.verifica?.comando && m.verifica?.esito_atteso, `${m.codice}: verifica`)
    for (const d of m.dipende_da ?? []) assert.ok(elenco.includes(d), `${m.codice}: dipende da ${d}, che non c'è`)
  }
})

test('un modulo che nessuna azione usa non entra', () => {
  const azioni = new Set(catalogo().map((a) => a.nome))
  for (const { m } of manifesti) {
    assert.ok(m.usato_da?.length, `${m.codice}: usato_da vuoto`)
    for (const a of m.usato_da) assert.ok(azioni.has(a), `${m.codice}: l'azione ${a} non esiste nel catalogo`)
  }
})

test('ogni file del back che lancia un programma esterno ha il suo manifesto', () => {
  const chiamati = new Set(manifesti.flatMap((x) => x.m.chiamato_da ?? []))
  const lanciano = file(join(RADICE, 'server')).filter((p) => /from\s+['"]node:child_process['"]/.test(readFileSync(p, 'utf8'))).map((p) => relative(RADICE, p).split(sep).join('/'))
  for (const p of lanciano) assert.ok(chiamati.has(p), `${p} lancia un programma esterno ma nessun manifesto in installazione/moduli/ lo nomina in chiamato_da`)
  for (const p of chiamati) assert.ok(lanciano.includes(p), `${p} è in chiamato_da ma non lancia programmi (o non esiste)`)
})
