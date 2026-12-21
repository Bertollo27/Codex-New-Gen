// Prove dell'icona dei banchi: PNG e ICO validi, stesso simbolo, colori diversi.
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { COLORI_BANCHI, disegnaIcona, scriviIcone } from '../src/icona.ts'

test('ICO con 7 misure fino a 256 e PNG valido; angoli trasparenti, simbolo bianco al centro, colore del banco intorno', () => {
  const d = mkdtempSync(join(tmpdir(), 'icona-')), f = scriviIcone(COLORI_BANCHI['banco-dissezione'], d)
  const ico = readFileSync(f.ico); assert.equal(ico.readUInt16LE(2), 1); assert.equal(ico.readUInt16LE(4), 7)
  assert.deepEqual([...readFileSync(f.png).subarray(1, 4)].map((c) => String.fromCharCode(c)).join(''), 'PNG')
  const a = disegnaIcona('#b23a48', 64), px = (x: number, y: number) => [...a.subarray((y * 64 + x) * 4, (y * 64 + x) * 4 + 4)]
  assert.equal(px(0, 0)[3], 0)
  assert.deepEqual(px(32, 38).slice(0, 3), [255, 255, 255])
  const b = disegnaIcona('#2f7fc1', 64)
  assert.notDeepEqual(px(8, 32), [...b.subarray((32 * 64 + 8) * 4, (32 * 64 + 8) * 4 + 4)])
  assert.equal(new Set(Object.values(COLORI_BANCHI)).size, Object.values(COLORI_BANCHI).length)
})
