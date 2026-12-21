// DA MODELLO AD ARGILLA: la rete di un modello importato diventa un campo di distanza firmata sulla griglia dello
// scultore, così si scolpisce coi pennelli come una scultura. Funziona anche con modelli a pezzi che si compenetrano
// (un muscolo per oggetto): conta l'involucro, ciò che si raggiunge da fuori. Il campo viaggia in Int16 (1/20000 m).
import type { Griglia, V3 } from '../forme/ricetta.ts'

export const SCALA_VOLUME = 20000
const LONTANO = 0.05

/** Punto più vicino di un triangolo a p (Ericson, «Real-Time Collision Detection» 5.1.5): torna la distanza al quadrato
 *  e scrive il punto in q. */
function piuVicino (px: number, py: number, pz: number, t: Float32Array, o: number, q: number[]): number {
  const ax = t[o], ay = t[o + 1], az = t[o + 2], bx = t[o + 3], by = t[o + 4], bz = t[o + 5], cx = t[o + 6], cy = t[o + 7], cz = t[o + 8]
  const abx = bx - ax, aby = by - ay, abz = bz - az, acx = cx - ax, acy = cy - ay, acz = cz - az
  const apx = px - ax, apy = py - ay, apz = pz - az
  const d1 = abx * apx + aby * apy + abz * apz, d2 = acx * apx + acy * apy + acz * apz
  let x: number, y: number, z: number
  if (d1 <= 0 && d2 <= 0) { x = ax; y = ay; z = az } else {
    const bpx = px - bx, bpy = py - by, bpz = pz - bz, d3 = abx * bpx + aby * bpy + abz * bpz, d4 = acx * bpx + acy * bpy + acz * bpz
    if (d3 >= 0 && d4 <= d3) { x = bx; y = by; z = bz } else {
      const vc = d1 * d4 - d3 * d2
      if (vc <= 0 && d1 >= 0 && d3 <= 0) { const v = d1 / (d1 - d3); x = ax + v * abx; y = ay + v * aby; z = az + v * abz } else {
        const cpx = px - cx, cpy = py - cy, cpz = pz - cz, d5 = abx * cpx + aby * cpy + abz * cpz, d6 = acx * cpx + acy * cpy + acz * cpz
        if (d6 >= 0 && d5 <= d6) { x = cx; y = cy; z = cz } else {
          const vb = d5 * d2 - d1 * d6
          if (vb <= 0 && d2 >= 0 && d6 <= 0) { const w = d2 / (d2 - d6); x = ax + w * acx; y = ay + w * acy; z = az + w * acz } else {
            const va = d3 * d6 - d5 * d4
            if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) { const w = (d4 - d3) / (d4 - d3 + (d5 - d6)); x = bx + w * (cx - bx); y = by + w * (cy - by); z = bz + w * (cz - bz) } else {
              const den = 1 / (va + vb + vc), v = vb * den, w = vc * den; x = ax + abx * v + acx * w; y = ay + aby * v + acy * w; z = az + abz * v + acz * w
            }
          }
        }
      }
    }
  }
  q[0] = x; q[1] = y; q[2] = z
  return (px - x) ** 2 + (py - y) ** 2 + (pz - z) ** 2
}

/** Il campo firmato di una rete (triangoli in fila, 9 numeri ciascuno, metri dei dati: z su). Negativo = dentro. */
export function daTriangoli (tri: Float32Array, g: Griglia): Float32Array {
  const [NX, NY, NZ] = g.n, h = g.passo, N = NX * NY * NZ, sy = NX, sz = NX * NY
  const d2 = new Float32Array(N).fill(Infinity), lato = new Int8Array(N), q = [0, 0, 0]
  const banda = 2.2 * h
  // 1) distanza vera vicino alla superficie (banda di un paio di celle), col lato dato dalla normale del triangolo
  for (let o = 0; o < tri.length; o += 9) {
    const lo = [0, 1, 2].map((a) => Math.min(tri[o + a], tri[o + 3 + a], tri[o + 6 + a]) - banda)
    const hi = [0, 1, 2].map((a) => Math.max(tri[o + a], tri[o + 3 + a], tri[o + 6 + a]) + banda)
    const i0 = Math.max(0, Math.ceil((lo[0] - g.lo[0]) / h)), i1 = Math.min(NX - 1, Math.floor((hi[0] - g.lo[0]) / h))
    const j0 = Math.max(0, Math.ceil((lo[1] - g.lo[1]) / h)), j1 = Math.min(NY - 1, Math.floor((hi[1] - g.lo[1]) / h))
    const k0 = Math.max(0, Math.ceil((lo[2] - g.lo[2]) / h)), k1 = Math.min(NZ - 1, Math.floor((hi[2] - g.lo[2]) / h))
    if (i0 > i1 || j0 > j1 || k0 > k1) continue
    const ux = tri[o + 3] - tri[o], uy = tri[o + 4] - tri[o + 1], uz = tri[o + 5] - tri[o + 2], vx = tri[o + 6] - tri[o], vy = tri[o + 7] - tri[o + 1], vz = tri[o + 8] - tri[o + 2]
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx
    for (let k = k0; k <= k1; k++) {
      const z = g.lo[2] + k * h
      for (let j = j0; j <= j1; j++) {
        const y = g.lo[1] + j * h
        let p = i0 + sy * j + sz * k
        for (let i = i0; i <= i1; i++, p++) {
          const x = g.lo[0] + i * h, dd = piuVicino(x, y, z, tri, o, q)
          if (dd < d2[p]) { d2[p] = dd; lato[p] = (x - q[0]) * nx + (y - q[1]) * ny + (z - q[2]) * nz >= 0 ? 1 : -1 }
        }
      }
    }
  }
  // 2) fuori = ciò che si raggiunge dal bordo della griglia senza attraversare la superficie
  const muro = (p: number) => d2[p] < (0.75 * h) ** 2
  const fuori = new Uint8Array(N), pila = new Int32Array(N); let n = 0
  const semina = (p: number) => { if (!fuori[p] && !muro(p)) { fuori[p] = 1; pila[n++] = p } }
  for (let k = 0; k < NZ; k++) for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) if (i === 0 || j === 0 || k === 0 || i === NX - 1 || j === NY - 1 || k === NZ - 1) semina(i + sy * j + sz * k)
  while (n) {
    const p = pila[--n], i = p % NX, j = ((p / NX) | 0) % NY, k = (p / sz) | 0
    if (i > 0) semina(p - 1); if (i < NX - 1) semina(p + 1); if (j > 0) semina(p - sy); if (j < NY - 1) semina(p + sy); if (k > 0) semina(p - sz); if (k < NZ - 1) semina(p + sz)
  }
  // 3) il segno: lontano = fuori o dentro; vicino alla superficie conta la normale solo se accanto c'è il fuori
  //    (le facce dei pezzi compenetrati, chiuse dentro l'involucro, restano dentro)
  const out = new Float32Array(N)
  for (let k = 0; k < NZ; k++) for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
    const p = i + sy * j + sz * k
    if (d2[p] === Infinity) { out[p] = fuori[p] ? LONTANO : -LONTANO; continue }
    const d = Math.min(Math.sqrt(d2[p]), LONTANO)
    if (fuori[p]) { out[p] = d; continue }
    let vicinoFuori = false
    for (let dk = -2; dk <= 2 && !vicinoFuori; dk++) for (let dj = -2; dj <= 2 && !vicinoFuori; dj++) for (let di = -2; di <= 2; di++) {
      const a = i + di, b = j + dj, c = k + dk
      if (a >= 0 && b >= 0 && c >= 0 && a < NX && b < NY && c < NZ && fuori[a + sy * b + sz * c]) { vicinoFuori = true; break }
    }
    out[p] = vicinoFuori && lato[p] > 0 ? d : -d
  }
  return out
}

export const aInt16 = (f: Float32Array) => { const r = new Int16Array(f.length); for (let i = 0; i < f.length; i++) r[i] = Math.max(-32767, Math.min(32767, Math.round(f[i] * SCALA_VOLUME))); return r }
export const daInt16 = (r: Int16Array) => { const f = new Float32Array(r.length); for (let i = 0; i < r.length; i++) f[i] = r[i] / SCALA_VOLUME; return f }
export type { V3 }
