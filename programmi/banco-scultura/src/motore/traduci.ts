// «TRASFORMA IN RICETTA»: la media dei ritocchi a pennello su ogni massa diventa una misura della massa (spessore lungo
// la normale media). I dettagli fini (solchi, spigoli) si perdono: per quelli restano i ritocchi.
import type { Ricetta, V3 } from '../forme/ricetta.ts'
import type { Campo } from './campo.ts'
import { indiceMasse, massaDi } from './masse.ts'
import { spessora } from './ricette.ts'
import type { Rete } from './superficie.ts'

export function traduci (c: Campo, r: Ricetta, rete: Rete): { ricetta: Ricetta; cambiate: number } {
  const somma = r.masse.map(() => ({ d: 0, n: [0, 0, 0] as V3, k: 0 })), v = rete.v, h = c.P0, ind = indiceMasse(r.masse)
  for (let i = 0; i < rete.massa.length; i++) {
    const x = v[3 * i], y = v[3 * i + 1], z = v[3 * i + 2], ri = c.campione(c.rit, x, y, z)
    // la massa sotto il ritocco: la superficie si è spostata di |ri|, quindi si cerca un poco più lontano
    const mi = Math.abs(ri) < 0.0005 ? rete.massa[i] : massaDi(ind, x, y, z, 0.006 + Math.abs(ri), r.simmetrica !== false); if (mi < 0) continue
    const s = somma[mi], T = c.tot
    const g: V3 = [c.campione(T, x + h, y, z) - c.campione(T, x - h, y, z), c.campione(T, x, y + h, z) - c.campione(T, x, y - h, z), c.campione(T, x, y, z + h) - c.campione(T, x, y, z - h)]
    const l = Math.hypot(...g) || 1; if (x < 0) g[0] *= -1 // le masse sono scritte per il lato sinistro
    s.d -= ri; s.k++; for (let j = 0; j < 3; j++) s.n[j] += g[j] / l
  }
  const nuova = structuredClone(r); let cambiate = 0
  somma.forEach((s, mi) => {
    if (s.k < 8) return
    const d = s.d / s.k; if (Math.abs(d) < 0.0003) return // volume uguale: il ritocco si spalma su tutta la massa, sotto 0,3 mm non vale
    const l = Math.hypot(...s.n) || 1
    spessora(nuova.masse[mi], s.n.map((x) => x / l) as V3, d); cambiate++
  })
  return { ricetta: nuova, cambiate }
}
