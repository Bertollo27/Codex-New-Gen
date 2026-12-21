// Le icone dei pulsanti devono esistere su Windows 10 (la macchina minima): niente emoji nate dopo Unicode 12.
// Nata dal pc2 il 21/12/2026: «🪣 Fino ai margini» (Unicode 13) si vedeva come un quadratino vuoto.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const troppoNuova = (o: number) => o >= 0x1FA70 || (o >= 0x1F6D6 && o <= 0x1F6DF) || [0x1F90C, 0x1F972, 0x1F977, 0x1F978, 0x1F9A3, 0x1F9A4, 0x1F9AB, 0x1F9AC, 0x1F9AD, 0x1F9CB, 0x1F9CC].includes(o)

test('nessuna icona troppo nuova per Windows 10 nella pagina', () => {
  const cartella = fileURLToPath(new URL('../src/pagina/', import.meta.url)), trovate: string[] = []
  for (const f of readdirSync(cartella)) {
    if (!/\.(ts|html)$/.test(f)) continue
    for (const ch of readFileSync(join(cartella, f), 'utf8')) if (troppoNuova(ch.codePointAt(0)!)) trovate.push(`${f}: ${ch}`)
  }
  assert.deepEqual(trovate, [])
})
