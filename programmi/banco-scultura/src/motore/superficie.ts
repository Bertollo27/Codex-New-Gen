// LA SUPERFICIE: «surface nets» sul campo totale (un vertice per cella attraversata, quadrati sugli spigoli che
// cambiano segno). Dà vertici in metri e triangoli; per ogni vertice anche la massa che c'è sotto e la maschera.
import type { Ricetta } from '../forme/ricetta.ts'
import { indiceMasse, massaDi } from './masse.ts'
import type { Campo } from './campo.ts'

export interface Rete { v: Float32Array; i: Uint32Array; massa: Int16Array; maschera: Float32Array }

const OFF = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]]
const SPIG = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]]

export function superficie (c: Campo, r: Ricetta): Rete {
  const F = c.tot, sy = c.NX, sz = c.NX * c.NY, cella = new Int32Array(c.N).fill(-1), v: number[] = [], idx: number[] = [], g = new Float32Array(8)
  for (let k = 0; k < c.NZ - 1; k++) {
    for (let j = 0; j < c.NY - 1; j++) {
      for (let i = 0; i < c.NX - 1; i++) {
        const p = c.at(i, j, k); let m = 0
        for (let q = 0; q < 8; q++) { g[q] = F[p + OFF[q][0] + OFF[q][1] * sy + OFF[q][2] * sz]; if (g[q] < 0) m |= 1 << q }
        if (m === 0 || m === 255) continue
        let sx = 0, syy = 0, szz = 0, n = 0
        for (const [a, b] of SPIG) {
          if ((g[a] < 0) === (g[b] < 0)) continue
          const t = g[a] / (g[a] - g[b])
          sx += OFF[a][0] + (OFF[b][0] - OFF[a][0]) * t; syy += OFF[a][1] + (OFF[b][1] - OFF[a][1]) * t; szz += OFF[a][2] + (OFF[b][2] - OFF[a][2]) * t; n++
        }
        cella[p] = v.length / 3; v.push(c.X(i) + sx / n * c.P0, c.Y(j) + syy / n * c.P0, c.Z(k) + szz / n * c.P0)
      }
    }
  }
  const quad = (a: number, b: number, cc: number, d: number, dentro: boolean) => {
    if (a < 0 || b < 0 || cc < 0 || d < 0) return
    if (dentro) idx.push(a, b, cc, a, cc, d); else idx.push(a, cc, b, a, d, cc)
  }
  for (let k = 1; k < c.NZ - 1; k++) {
    for (let j = 1; j < c.NY - 1; j++) {
      for (let i = 1; i < c.NX - 1; i++) {
        const p = c.at(i, j, k), a = F[p] < 0
        if (a !== (F[p + 1] < 0)) quad(cella[p - sy - sz], cella[p - sz], cella[p], cella[p - sy], a)   // spigolo lungo x
        if (a !== (F[p + sy] < 0)) quad(cella[p - sz - 1], cella[p - 1], cella[p], cella[p - sz], a)    // lungo y
        if (a !== (F[p + sz] < 0)) quad(cella[p - 1 - sy], cella[p - sy], cella[p], cella[p - 1], a)    // lungo z
      }
    }
  }
  const vv = new Float32Array(v), nv = vv.length / 3, massa = new Int16Array(nv), mk = new Float32Array(nv), ind = indiceMasse(r.masse)
  for (let q = 0; q < nv; q++) {
    const x = vv[3 * q], y = vv[3 * q + 1], z = vv[3 * q + 2]
    massa[q] = massaDi(ind, x, y, z, 0.006, r.simmetrica !== false); mk[q] = c.campione(c.maschera, x, y, z)
  }
  return { v: vv, i: new Uint32Array(idx), massa, maschera: mk }
}
