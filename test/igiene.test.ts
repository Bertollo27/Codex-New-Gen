// IGIENE DEL CONTESTO (VibeRight, «Ottimizzare uso IA», 16/12/2026): le istruzioni per l'assistente restano corte e i
// documenti piccoli, così l'assistente legge solo ciò che serve.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync, statSync } from 'node:fs'

const file = execFileSync('git', ['ls-files'], { encoding: 'utf8' }).split('\n').filter(Boolean)

test('AGENTS.md sotto le 150 righe e CLAUDE.md solo un rimando', () => {
  assert.ok(readFileSync('AGENTS.md', 'utf8').split('\n').length < 150)
  const c = readFileSync('CLAUDE.md', 'utf8')
  assert.ok(c.includes('@AGENTS.md') && c.split('\n').length <= 10, 'CLAUDE.md rimanda ad AGENTS.md e non ripete le regole')
})

test('i documenti di docs/ stanno sotto i 4 KB', () => {
  const grandi = file.filter(f => /^docs\/.*\.md$/.test(f) && statSync(f).size > 4096)
  assert.deepEqual(grandi, [], 'Dividi il documento per argomento (VibeRight: documenti sotto i 4 KB)')
})
