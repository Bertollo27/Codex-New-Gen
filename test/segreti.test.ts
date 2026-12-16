// SEGRETI (pilastro Sicurezza, 16/12/2026): nessuna chiave nel repository. Le chiavi stanno solo nella cassaforte.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'

const FORME: [string, RegExp][] = [
  ['chiave privata', /-----BEGIN [A-Z ]*PRIVATE KEY-----/],
  ['chiave Anthropic', /sk-ant-[A-Za-z0-9_-]{20,}/],
  ['chiave OpenAI', /sk-(proj-)?[A-Za-z0-9]{32,}/],
  ['gettone GitHub', /gh[pousr]_[A-Za-z0-9]{30,}/],
  ['chiave AWS', /AKIA[0-9A-Z]{16}/],
  ['chiave Google', /AIza[0-9A-Za-z_-]{35}/],
  ['gettone Slack', /xox[baprs]-[A-Za-z0-9-]{10,}/],
]
const BINARI = /\.(png|jpe?g|webp|gif|ico|glb|gltf|bin|ogg|mp3|wav|flac|zip|woff2?|ttf|blend|exr|hdr)$/i

test('nessuna chiave nei file del repository', () => {
  const trovate: string[] = []
  for (const f of execFileSync('git', ['ls-files'], { encoding: 'utf8' }).split('\n').filter(f => f && !BINARI.test(f))) {
    let t: string
    try { t = readFileSync(f, 'utf8') } catch { continue }
    for (const [nome, re] of FORME) if (re.test(t)) trovate.push(`${f}: ${nome}`)
  }
  assert.deepEqual(trovate, [], 'Togli la chiave dal file e mettila nella cassaforte')
})
