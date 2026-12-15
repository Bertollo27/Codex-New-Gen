// Le pagine del modulo mostrano e mandano azioni, niente altro (regola di NG): parlano col back solo da server.ts,
// importano solo librerie di disegno e, dal back, solo i tipi; ogni azione che chiamano esiste nel catalogo.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { catalogo } from '../server/azioni.ts'

const PAGINE = join(import.meta.dirname, '..', 'client', 'src')
const file = readdirSync(PAGINE).filter((n) => /\.(ts|tsx)$/.test(n))
const AMMESSE = new Set(['react', 'react-dom/client', 'three', 'three/addons/controls/OrbitControls.js', 'three/addons/controls/TransformControls.js'])

test('le pagine importano solo pagine, librerie di disegno e tipi', () => {
  const sbagli: string[] = []
  for (const n of file) for (const m of readFileSync(join(PAGINE, n), 'utf8').matchAll(/^\s*import\s+(type\s+)?[^'"]*?from\s+['"]([^'"]+)['"]|^\s*import\s+['"]([^'"]+)['"]/gm)) {
    const da = m[2] ?? m[3]
    if (da.startsWith('./')) continue
    if (da === '../../condiviso.ts' && m[1]) continue
    if (!AMMESSE.has(da)) sbagli.push(`${n}: ${da}`)
  }
  assert.deepEqual(sbagli, [])
})

test('si parla col back solo da server.ts', () => {
  assert.deepEqual(file.filter((n) => n !== 'server.ts' && /\bfetch\s*\(|XMLHttpRequest|WebSocket/.test(readFileSync(join(PAGINE, n), 'utf8'))), [])
})

test('ogni azione chiamata dalle pagine esiste nel catalogo del modulo', () => {
  const vere = new Set(catalogo().map((a) => a.nome))
  const chiamate = file.flatMap((n) => [...readFileSync(join(PAGINE, n), 'utf8').matchAll(/'(mondo3d(?:\.[a-z]+)+)'/g)].map((m) => m[1]))
  assert.ok(chiamate.length > 5)
  assert.deepEqual(chiamate.filter((c) => !vere.has(c)), [])
})
