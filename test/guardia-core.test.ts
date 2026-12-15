// Guardia del core (Nico 15/12/2026, A44, docs/core.md): una PR che tocca il core passa solo col riquadro «Approvazione
// del core» completo, legato alla versione che Nico ha confermato in chat; mai insieme a modifiche in prova.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { giudica, eCore, leggiApprovazione, type Confini } from '../.github/guardia-core.ts'

const RADICE = join(import.meta.dirname, '..')
const confini: Confini = JSON.parse(readFileSync(join(RADICE, 'core.json'), 'utf8'))
const versione = 'abc1234def5678abc1234def5678abc1234def56'
const riquadro = (cambia: Record<string, string> = {}) => {
  const voci: Record<string, string> = { Demo: 'https://esempio/demo', 'Perché': 'serve al motore del tempo', 'Cosa tocca': 'server/tempo/tempo.ts', Rischi: 'nessuno sui dati', Alternative: 'lasciarlo com\'è', Conferma: 'card cmsg_X del 15/12', Versione: 'abc1234', ...cambia }
  return `## Cosa cambia\n\ntesto\n\n## Approvazione del core\n\n${Object.entries(voci).map(([k, v]) => `- **${k}**: ${v}`).join('\n')}\n\n## Prove\n\nok`
}
const base = { confini, versione }
const f = (filename: string, status = 'modified') => ({ filename, status })

test('i confini: il back, il condiviso, le prove del back e la guardia sono core; pagine e simulazioni no', () => {
  for (const p of ['server/avvio.ts', 'server/db/migrazioni/001.sql', 'condiviso/tipi.ts', 'test/nucleo.test.ts', 'test/pagine-senza-logica.test.ts', '.github/guardia-core.ts', 'core.json']) assert.ok(eCore(p, confini), p)
  for (const p of ['client/src/App.tsx', 'client/src/simulazioni/bacheca.ts', 'test/simulazioni.test.ts', 'docs/core.md', 'installazione/moduli.json', 'strumenti/avvio/avvia.ps1']) assert.ok(!eCore(p, confini), p)
})

test('fuori dal core passa da sola', () => {
  assert.equal(giudica({ ...base, file: [f('client/src/App.tsx'), f('docs/metodo.md')], descrizione: '' }).stato, 'success')
})

test('core senza riquadro: bloccata', () => {
  assert.equal(giudica({ ...base, file: [f('server/avvio.ts')], descrizione: '## Cosa cambia\n\ntesto' }).stato, 'failure')
})

test('core col riquadro completo e la versione in cima: passa', () => {
  assert.equal(giudica({ ...base, file: [f('server/avvio.ts')], descrizione: riquadro() }).stato, 'success')
  assert.equal(leggiApprovazione(riquadro())?.['cosa tocca'], 'server/tempo/tempo.ts')
})

test('riquadro incompleto o con voci vuote: bloccata', () => {
  for (const voce of ['Demo', 'Perché', 'Cosa tocca', 'Rischi', 'Alternative', 'Conferma', 'Versione']) {
    assert.equal(giudica({ ...base, file: [f('server/avvio.ts')], descrizione: riquadro({ [voce]: '…' }) }).stato, 'failure', voce)
  }
})

test('un commit dopo la conferma cambia la versione: torna bloccata', () => {
  assert.equal(giudica({ ...base, file: [f('server/avvio.ts')], descrizione: riquadro({ Versione: 'fff9999' }) }).stato, 'failure')
})

test('anche spostare un file fuori dal core lo tocca', () => {
  assert.equal(giudica({ ...base, file: [{ filename: 'docs/vecchio.ts', status: 'renamed', previous_filename: 'server/vecchio.ts' }], descrizione: '' }).stato, 'failure')
})

test('mai mescolare: core e simulazioni cambiate insieme è bloccata anche approvata; cancellare la simulazione si può', () => {
  assert.equal(giudica({ ...base, file: [f('server/azioni/x.ts'), f('client/src/simulazioni/x.ts')], descrizione: riquadro() }).stato, 'failure')
  assert.equal(giudica({ ...base, file: [f('server/azioni/x.ts'), f('client/src/simulazioni/x.ts', 'removed')], descrizione: riquadro() }).stato, 'success')
})

test('la guardia gira dal ramo main, mai dal codice della PR', () => {
  const flusso = readFileSync(join(RADICE, '.github', 'workflows', 'guardia-core.yml'), 'utf8')
  assert.match(flusso, /pull_request_target:/)
  assert.doesNotMatch(flusso, /^\s+pull_request:/m)
  assert.match(flusso, /ref: \$\{\{ github\.event\.repository\.default_branch \}\}/)
})
