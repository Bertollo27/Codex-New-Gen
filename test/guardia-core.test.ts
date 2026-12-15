// Guardia del core (Nico 15/12/2026, docs/core.md): una PR che tocca il core passa solo con il commento a mano del
// proprietario «approvo il core», scritto dopo l'ultimo cambiamento; mai insieme a modifiche in prova.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { giudica, eCore, type Confini, type Commento } from '../.github/guardia-core.ts'

const RADICE = join(import.meta.dirname, '..')
const confini: Confini = JSON.parse(readFileSync(join(RADICE, 'core.json'), 'utf8'))
const spinta = '2026-12-15T10:00:00Z'
const base = { confini, proprietario: 'Nico', ultimoCambiamento: spinta }
const mano = (body: string, created_at = '2026-12-15T11:00:00Z'): Commento => ({ user: { login: 'nico' }, body, created_at, performed_via_github_app: null })
const f = (filename: string, status = 'modified') => ({ filename, status })

test('i confini: il back, il condiviso, le prove del back e la guardia sono core; pagine e simulazioni no', () => {
  for (const p of ['server/avvio.ts', 'server/db/migrazioni/001.sql', 'condiviso/tipi.ts', 'test/nucleo.test.ts', 'test/pagine-senza-logica.test.ts', '.github/guardia-core.ts', 'core.json']) assert.ok(eCore(p, confini), p)
  for (const p of ['client/src/App.tsx', 'client/src/simulazioni/bacheca.ts', 'test/simulazioni.test.ts', 'docs/core.md', 'installazione/moduli.json', 'strumenti/avvio/avvia.ps1']) assert.ok(!eCore(p, confini), p)
})

test('fuori dal core passa da sola', () => {
  assert.equal(giudica({ ...base, file: [f('client/src/App.tsx'), f('docs/metodo.md')], commenti: [] }).stato, 'success')
})

test('core senza il sì: bloccata', () => {
  assert.equal(giudica({ ...base, file: [f('server/avvio.ts')], commenti: [] }).stato, 'failure')
})

test('core col commento a mano del proprietario dopo l\'ultimo cambiamento: passa', () => {
  assert.equal(giudica({ ...base, file: [f('server/avvio.ts')], commenti: [mano('Ok, approvo il core.')] }).stato, 'success')
})

test('il sì scritto da un\'app (i thread di Claude), da un altro o prima dell\'ultimo cambiamento non conta', () => {
  const casi: Commento[] = [
    { ...mano('approvo il core'), performed_via_github_app: { slug: 'claude' } },
    { ...mano('approvo il core'), user: { login: 'qualcuno' } },
    mano('approvo il core', '2026-12-15T09:59:00Z'),
    mano('approvo la pagina'),
  ]
  for (const c of casi) assert.equal(giudica({ ...base, file: [f('server/avvio.ts')], commenti: [c] }).stato, 'failure', JSON.stringify(c))
})

test('anche spostare un file fuori dal core lo tocca', () => {
  assert.equal(giudica({ ...base, file: [{ filename: 'docs/vecchio.ts', status: 'renamed', previous_filename: 'server/vecchio.ts' }], commenti: [] }).stato, 'failure')
})

test('mai mescolare: core e simulazioni cambiate insieme è bloccata anche col sì; cancellare la simulazione si può', () => {
  const sì = [mano('approvo il core')]
  assert.equal(giudica({ ...base, file: [f('server/azioni/x.ts'), f('client/src/simulazioni/x.ts')], commenti: sì }).stato, 'failure')
  assert.equal(giudica({ ...base, file: [f('server/azioni/x.ts'), f('client/src/simulazioni/x.ts', 'removed')], commenti: sì }).stato, 'success')
})

test('la guardia gira dal ramo main, mai dal codice della PR', () => {
  const flusso = readFileSync(join(RADICE, '.github', 'workflows', 'guardia-core.yml'), 'utf8')
  assert.match(flusso, /pull_request_target:/)
  assert.doesNotMatch(flusso, /^\s+pull_request:/m)
  assert.match(flusso, /ref: \$\{\{ github\.event\.repository\.default_branch \}\}/)
})
