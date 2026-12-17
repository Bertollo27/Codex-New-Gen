// LICENZE DELLE DIPENDENZE (pilastro Licenze, 16/12/2026): solo licenze che permettono di distribuire NG. Una
// dipendenza con licenza nuova si aggiunge qui solo dopo averla controllata.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

// OFL-1.1: i caratteri dei temi (Nico 17/12), dentro il programma; la licenza permette di distribuirli con un programma
// venduto, purché non si vendano da soli e restino col loro nome.
const AMMESSE = new Set(['OFL-1.1', 'MIT', 'ISC', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', '0BSD', 'CC0-1.0', 'CC-BY-4.0', 'Zlib', 'BlueOak-1.0.0', 'Python-2.0', 'Unlicense'])

/** Una espressione SPDX semplice: con OR basta una licenza ammessa, con AND servono tutte. */
function ammessa(l: string): boolean {
  const x = l.replace(/[()]/g, '').trim()
  if (x.includes(' OR ')) return x.split(' OR ').some(ammessa)
  if (x.includes(' AND ')) return x.split(' AND ').every(ammessa)
  return AMMESSE.has(x)
}

test('ogni dipendenza ha una licenza ammessa', () => {
  const lock = JSON.parse(readFileSync('package-lock.json', 'utf8')) as { packages: Record<string, { license?: string }> }
  const fuori = Object.entries(lock.packages).filter(([k]) => k).filter(([, v]) => !v.license || !ammessa(v.license)).map(([k, v]) => `${k.replace(/.*node_modules\//, '')}: ${v.license ?? 'senza licenza'}`)
  assert.deepEqual(fuori, [])
})
