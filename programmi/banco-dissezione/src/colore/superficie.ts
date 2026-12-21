// LA SUPERFICIE DEL MODELLO come rete di punti (funzioni pure): i vertici nello stesso posto (entro 0,2 mm) diventano
// un punto solo («saldati»), così la selezione passa da un triangolo al vicino anche dove il file ha i bordi delle UV.
// Ordine dei triangoli = quello di triangoliMondo (il file, maglia per maglia): è l'indice comune di tutte le zone.
import { labDaLineare } from './lab.ts'

export interface Superficie {
  /** triangoli e punti saldati */
  nt: number; nv: number
  /** per ogni angolo di triangolo (3 per triangolo) il suo punto saldato */
  sald: Uint32Array
  /** i vicini di ogni punto (forma compatta: adj[deg[v]..deg[v+1]]) */
  deg: Uint32Array; adj: Uint32Array
  /** posizione di ogni punto (3 numeri) */
  punti: Float32Array
}

const PASSO = 5000   // 1/5000 m = 0,2 mm, come il cantiere

export function salda (tri: Float32Array): Superficie {
  const nc = tri.length / 3, nt = nc / 3, sald = new Uint32Array(nc)
  let cap = 1; while (cap < nc * 2) cap <<= 1
  const chiavi = new Int32Array(cap * 3), usato = new Int32Array(cap).fill(-1), punti: number[] = []
  for (let i = 0; i < nc; i++) {
    const x = Math.round(tri[i * 3] * PASSO), y = Math.round(tri[i * 3 + 1] * PASSO), z = Math.round(tri[i * 3 + 2] * PASSO)
    let h = (Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791)) & (cap - 1)
    for (;;) {
      const s = usato[h]
      if (s < 0) { usato[h] = punti.length / 3; chiavi[h * 3] = x; chiavi[h * 3 + 1] = y; chiavi[h * 3 + 2] = z; sald[i] = punti.length / 3; punti.push(tri[i * 3], tri[i * 3 + 1], tri[i * 3 + 2]); break }
      if (chiavi[h * 3] === x && chiavi[h * 3 + 1] === y && chiavi[h * 3 + 2] === z) { sald[i] = s; break }
      h = (h + 1) & (cap - 1)
    }
  }
  const nv = punti.length / 3, deg = new Uint32Array(nv + 1)
  for (let i = 0; i < nc; i++) deg[sald[i] + 1] += 2
  for (let v = 1; v <= nv; v++) deg[v] += deg[v - 1]
  const tutti = new Uint32Array(deg[nv]), pp = deg.slice(0, nv)
  for (let f = 0; f < nt; f++) {
    const a = sald[f * 3], b = sald[f * 3 + 1], c = sald[f * 3 + 2]
    tutti[pp[a]++] = b; tutti[pp[a]++] = c; tutti[pp[b]++] = a; tutti[pp[b]++] = c; tutti[pp[c]++] = a; tutti[pp[c]++] = b
  }
  // ogni vicino una volta sola (un lato sta in due triangoli): metà lavoro per chi gira sui vicini
  const d2 = new Uint32Array(nv + 1), adj = new Uint32Array(tutti.length); let o = 0
  for (let v = 0; v < nv; v++) {
    const da = o
    for (let j = deg[v]; j < deg[v + 1]; j++) { const x = tutti[j]; let c = da; while (c < o && adj[c] !== x) c++; if (c === o && x !== v) adj[o++] = x }
    d2[v + 1] = o
  }
  return { nt, nv, sald, deg: d2, adj: adj.slice(0, o), punti: Float32Array.from(punti) }
}

/**
 * Il colore Lab di ogni punto saldato: la media della luce (RGB lineare, 3 numeri per angolo) dei suoi angoli, poi in
 * Lab. Si fa la media prima della conversione: un milione e mezzo di conversioni invece di nove (Aurencast).
 */
export function labPerPunto (s: Superficie, lineare: Float32Array): Float32Array {
  const M = new Float32Array(s.nv * 3), n = new Uint32Array(s.nv)
  for (let i = 0; i < s.sald.length; i++) { const v = s.sald[i]; M[v * 3] += lineare[i * 3]; M[v * 3 + 1] += lineare[i * 3 + 1]; M[v * 3 + 2] += lineare[i * 3 + 2]; n[v]++ }
  for (let v = 0; v < s.nv; v++) { const k = n[v] || 1, l = labDaLineare(M[v * 3] / k, M[v * 3 + 1] / k, M[v * 3 + 2] / k); M[v * 3] = l[0]; M[v * 3 + 1] = l[1]; M[v * 3 + 2] = l[2] }
  return M
}
