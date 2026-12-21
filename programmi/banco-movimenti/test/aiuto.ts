// Aiuti delle prove: una cartella dati nuova per ogni prova, e un glb minimo vero (un triangolo) scritto a mano.
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import type { Contesto } from '../src/laboratorio/archivio.ts'

export function contesto (radici: { nome: string; cartella: string }[] = []): Contesto {
  const d = mkdtempSync(join(tmpdir(), 'movimenti-'))
  let n = 0
  return { dati: join(d, 'dati'), radici, adesso: () => `2026-12-21T21:00:${String(n++ % 60).padStart(2, '0')}Z` }
}

/** Un .glb valido con un triangolo (abbastanza per le prove del programma: la pagina non c'è). */
export function glbMinimo (file: string) {
  const pos = new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0])
  const json = JSON.stringify({
    asset: { version: '2.0' }, scenes: [{ nodes: [0] }], scene: 0, nodes: [{ mesh: 0 }],
    meshes: [{ primitives: [{ attributes: { POSITION: 0 } }] }],
    buffers: [{ byteLength: 36 }], bufferViews: [{ buffer: 0, byteLength: 36 }],
    accessors: [{ bufferView: 0, componentType: 5126, count: 3, type: 'VEC3', min: [0, 0, 0], max: [1, 1, 0] }],
  })
  const j = Buffer.from(json.padEnd(Math.ceil(json.length / 4) * 4, ' ')), b = Buffer.from(pos.buffer)
  const testa = Buffer.alloc(12); testa.writeUInt32LE(0x46546c67, 0); testa.writeUInt32LE(2, 4); testa.writeUInt32LE(12 + 8 + j.length + 8 + b.length, 8)
  const c1 = Buffer.alloc(8); c1.writeUInt32LE(j.length, 0); c1.writeUInt32LE(0x4e4f534a, 4)
  const c2 = Buffer.alloc(8); c2.writeUInt32LE(b.length, 0); c2.writeUInt32LE(0x004e4942, 4)
  mkdirSync(join(file, '..'), { recursive: true })
  writeFileSync(file, Buffer.concat([testa, c1, j, c2, b]))
  return file
}
