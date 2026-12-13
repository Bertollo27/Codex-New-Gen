// REGOLA DI NICO (13/12/2026): tutti i processi stanno nel back. L'interfaccia (client/src) può importare solo
// file suoi, librerie di disegno e i TIPI condivisi (con `import type`); mai il server, mai codice di condiviso/.
// E parla col programma solo attraverso client/src/server.ts (fetch altrove = vietato).

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative, resolve, dirname, sep } from 'node:path'

const RADICE = join(import.meta.dirname, '..', 'client', 'src')
const CONDIVISO = join(import.meta.dirname, '..', 'condiviso')
const LIBRERIE_AMMESSE = new Set(['react', 'react-dom', 'react-dom/client', 'react/jsx-runtime'])

function file(d: string): string[] {
  return readdirSync(d).flatMap((n) => { const p = join(d, n); return statSync(p).isDirectory() ? file(p) : /\.(ts|tsx)$/.test(n) ? [p] : [] })
}

test('il front importa solo file suoi, librerie di disegno e tipi condivisi', () => {
  const sbagli: string[] = []
  for (const f of file(RADICE)) {
    const s = readFileSync(f, 'utf8'), dove = relative(RADICE, f)
    for (const m of s.matchAll(/^\s*import\s+(type\s+)?[^'"]*?from\s+['"]([^'"]+)['"]/gm)) {
      const [, soloTipi, da] = m
      if (!da.startsWith('.')) { if (!LIBRERIE_AMMESSE.has(da)) sbagli.push(`${dove}: libreria non ammessa nel front (${da}); se serve, va aggiunta qui con un perché`); continue }
      const vero = resolve(dirname(f), da)
      if (vero.startsWith(RADICE + sep)) continue
      if (vero.startsWith(CONDIVISO + sep)) { if (!soloTipi) sbagli.push(`${dove}: da condiviso/ solo «import type» (${da})`); continue }
      sbagli.push(`${dove}: importa da fuori dell'interfaccia (${da})`)
    }
  }
  assert.deepEqual(sbagli, [])
})

test('il front parla col programma solo da client/src/server.ts', () => {
  const sbagli = file(RADICE).filter((f) => !f.endsWith('server.ts') && /\bfetch\s*\(|XMLHttpRequest|WebSocket/.test(readFileSync(f, 'utf8'))).map((f) => relative(RADICE, f))
  assert.deepEqual(sbagli, [])
})
