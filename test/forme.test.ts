// FORME PROVVISORIE FUORI DAL CORE (regola CA11, Nico 17/12/2026). Le forme dei dati di una pagina in prova stanno
// nel suo distretto, in moduli/<distretto>/forme/, e si usano da pagine e simulazioni con «import type». Entrano in
// condiviso/ (core) una volta sola, rifinite, quando la pagina è approvata e il processo passa nel back: allora il
// back le usa. Questa prova lo controlla: ogni forma di condiviso/ è usata dal back; le eccezioni di prima stanno in
// test/forme-condiviso.json e possono solo diminuire (contratti dell'interfaccia approvati e debito da rifinire).

import { test } from 'node:test'
import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'

const codice = execFileSync('git', ['ls-files', '*.ts', '*.tsx'], { encoding: 'utf8' }).split('\n').filter(Boolean)
const testi = Object.fromEntries(codice.map((f) => [f, readFileSync(f, 'utf8')]))
const FORME = /^moduli\/[^/]+\/forme\//
const DICHIARA = /^export\s+(?:declare\s+)?(?:async\s+)?(?:function|const|class|let|interface|type|enum)\s+(\w+)/gm
const usa = (testo: string, nome: string) => new RegExp(`\\b${nome}\\b`).test(testo)

/** Il testo di una dichiarazione esportata, fino alla prossima. */
function corpo(f: string, nome: string) {
  const t = testi[f]
  const i = t.search(new RegExp(`^export\\s+(?:declare\\s+)?(?:async\\s+)?(?:function|const|class|let|interface|type|enum)\\s+${nome}\\b`, 'm'))
  const j = t.slice(i + 1).search(/^export\s/m)
  return t.slice(i, j < 0 ? undefined : i + 1 + j)
}

/** Le forme di condiviso/ che il back non usa, né direttamente né dentro un'altra forma che usa. */
export function formeSenzaBack(): string[] {
  const nomi = codice.filter((f) => f.startsWith('condiviso/')).flatMap((f) => [...testi[f].matchAll(DICHIARA)].map((m) => [f, m[1]] as const))
  const back = codice.filter((f) => f.startsWith('server/'))
  const delBack = new Set(nomi.filter(([, n]) => back.some((f) => usa(testi[f], n))).map(([, n]) => n))
  for (let cambiato = true; cambiato; ) {
    cambiato = false
    for (const [f, n] of nomi) if (delBack.has(n)) for (const [, m] of nomi) if (!delBack.has(m) && usa(corpo(f, n), m)) { delBack.add(m); cambiato = true }
  }
  return nomi.filter(([, n]) => !delBack.has(n)).map(([f, n]) => `${f}#${n}`).sort()
}

test('una forma entra in condiviso/ solo quando il back la usa (le provvisorie vanno in moduli/<distretto>/forme/)', () => {
  const ammesse: string[] = JSON.parse(readFileSync('test/forme-condiviso.json', 'utf8')).forme
  const nuove = formeSenzaBack().filter((x) => !ammesse.includes(x))
  assert.deepEqual(nuove, [], 'Forma provvisoria nel core: spostala in moduli/<distretto>/forme/ finché il processo non passa nel back (CA11)')
})

test('il core non dipende dalle forme provvisorie dei distretti', () => {
  const sbagli = codice.filter((f) => /^(server|condiviso)\//.test(f) && /from\s+['"][^'"]*moduli\/[^/'"]+\/forme\//.test(testi[f]))
  assert.deepEqual(sbagli, [])
})

test('le forme dei distretti sono solo tipi: niente codice che gira', () => {
  const sbagli = codice.filter((f) => FORME.test(f)).filter((f) => /^\s*(export\s+)?(const|let|var|function|class|enum)\b/m.test(testi[f]) || /^import\s+(?!type\b)/m.test(testi[f]))
  assert.deepEqual(sbagli, [], 'Solo «export type», «export interface» e «import type» (le pagine le importano con «import type»)')
})
