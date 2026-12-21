// LA GRIGLIA PER UNA SCATOLA: contiene [lo, hi] con un margine, ha il nodo x = 0 al centro (serve allo specchio) e il
// passo cresce quando la scatola è grande, così nessun lato supera i 380 nodi.
import type { Griglia, V3 } from '../forme/ricetta.ts'

const MAX_NODI = 380
export function grigliaPer (lo: V3, hi: V3, passo = 0.005, margine = 0.03): Griglia {
  const mx = Math.max(Math.abs(lo[0]), Math.abs(hi[0])) + margine, dy = hi[1] - lo[1] + 2 * margine, dz = hi[2] - lo[2] + 2 * margine
  // passo arrotondato al decimo di millimetro (sopra), così lo e passo restano esatti fra loro anche nel JSON
  const p = Math.ceil(Math.max(passo, (2 * mx) / (MAX_NODI - 1), dy / (MAX_NODI - 1), dz / (MAX_NODI - 1)) * 1e4 - 1e-9) / 1e4
  const mezzo = Math.ceil(mx / p), arr = (v: number) => Math.round(v * 1e9) / 1e9
  return { lo: [arr(-mezzo * p), arr(lo[1] - margine), arr(lo[2] - margine)], n: [2 * mezzo + 1, Math.ceil(dy / p) + 1, Math.ceil(dz / p) + 1], passo: p }
}
