// I PENNELLI: ogni pennellata cambia solo lo strato dei ritocchi (rit) e il totale, mai la ricetta dello scultore.
// La maschera (1 = protetto) scala ogni cambiamento. Lo stesso codice serve a Nico (col mouse) e a Claude (per script).
import type { Pennellata } from '../forme/ricetta.ts'
import { len, smin } from './masse.ts'
import type { Campo } from './campo.ts'

/** Peso della zona dipinta dell'estrusore e di «Stira»: il punto più vicino della zona, sfumato sul bordo. */
function pesoZona (d: Pennellata, x: number, y: number, z: number): number {
  let best = 0; const rz = d.r * (d.sf ?? 1)
  for (const q of d.zona!) { const rr = Math.hypot(x - q[0], y - q[1], z - q[2]); if (rr < rz) { const w0 = 1 - (rr / rz) ** 2; if (w0 * w0 > best) best = w0 * w0 } }
  return best
}

export function pennella (c: Campo, d: Pennellata): void {
  const { rit, tot, maschera, P0 } = c
  if (d.t === 'maschera-tutta') { if (d.modo === 'svuota') maschera.fill(0); else for (let p = 0; p < c.N; p++) maschera[p] = 1 - maschera[p]; return }
  if (d.inizio) c.fotografa() // lo strato misura la sua altezza dalla superficie com'era all'inizio della passata
  if ((d.t === 'tira' || d.t === 'maniglia' || d.t === 'proboscide' || d.t === 'strato') && !c.copia) c.fotografa()
  const copia = c.copia!, R = d.r, f = d.f
  const sc = d.zona ? c.zonaDi(d)
    : d.t === 'proboscide' ? c.zona([0, 1, 2].map((i) => (d.p[i] + d.q![i]) / 2) as [number, number, number], Math.hypot(d.q![0] - d.p[0], d.q![1] - d.p[1], d.q![2] - d.p[2]) / 2 + R + (d.k ?? 0))
      : c.zona(d.p, R + (d.v ? len(d.v) : 0))
  const [i0, i1, j0, j1, k0, k1] = sc, sy = c.NX, sz = c.NX * c.NY
  const vecchio = d.t === 'liscia' || d.t === 'amalgama' || d.t === 'stendi' ? tot.slice(0) : tot // la media legge i valori di prima del passaggio
  const libero = d.t === 'tira' || d.t === 'maniglia' || d.t === 'proboscide'
  for (let k = k0; k <= k1; k++) {
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        const x = c.X(i), y = c.Y(j), z = c.Z(k), dx = x - d.p[0], dy = y - d.p[1], dz = z - d.p[2], rr = Math.hypot(dx, dy, dz)
        if (!libero && rr > R) continue
        const p = c.at(i, j, k), w0 = Math.max(0, 1 - (rr / R) ** 2)
        const w = d.pr === 'netto' ? Math.max(0, 1 - (rr / R) ** 6) : d.pr === 'lineare' ? Math.max(0, 1 - rr / R) : w0 * w0 // profilo del pennello
        let nuovo = tot[p]
        switch (d.t) {
          case 'maschera': maschera[p] = d.modo === 'togli' ? Math.max(0, maschera[p] - f * w * 2) : Math.min(1, maschera[p] + f * w * 2); continue
          case 'gonfia': nuovo -= f * P0 * w; break
          case 'sgonfia': nuovo += f * P0 * w; break
          case 'solco': { const s = Math.max(0, 1 - rr / (R * (d.l ?? 0.45))); nuovo += f * P0 * 0.9 * s * s; break }
          case 'spigolo': { // pizzica verso il centro del pennello lungo il piano della superficie
            const n = d.n!, pl = dx * n[0] + dy * n[1] + dz * n[2], pz = (d.pz ?? 0.25) * f * w
            nuovo = c.campione(tot, x + (dx - pl * n[0]) * pz, y + (dy - pl * n[1]) * pz, z + (dz - pl * n[2]) * pz); break
          }
          case 'liscia': case 'amalgama': {
            const m = (vecchio[p - 1] + vecchio[p + 1] + vecchio[p - sy] + vecchio[p + sy] + vecchio[p - sz] + vecchio[p + sz]) / 6
            if (d.t === 'liscia') nuovo += (m - vecchio[p]) * Math.min(1, f * 1.2) * w
            else if (m < vecchio[p]) nuovo = vecchio[p] + (m - vecchio[p]) * Math.min(1, f * 1.5) * w // riempie i passaggi, non abbassa i rilievi
            break
          }
          case 'stendi': { // spatola: porta avanti la creta che sta dietro, a piccoli passi e con un tetto per passata
            const s2 = (d.passo ?? 0) * 0.6 * w, dir = d.dir!, q = c.campione(vecchio, x - dir[0] * s2, y - dir[1] * s2, z - dir[2] * s2), cap = 0.45 * P0 * f
            nuovo = vecchio[p] + Math.max(-cap, Math.min(cap, q - vecchio[p])) * w; break
          }
          case 'taglio': { // toglie solo ciò che sta sopra il piano del punto (più dentro con la profondità)
            const n = d.n!, pl = dx * n[0] + dy * n[1] + dz * n[2] + (d.prof ?? 0) / 1000
            if (pl > nuovo) nuovo += (pl - nuovo) * Math.min(1, f * 1.5) * w
            break
          }
          case 'strato': { const meta = copia[p] - (d.s ?? 3) / 1000 * w; if (meta < nuovo) nuovo += (meta - nuovo) * Math.min(1, f * 1.5); break }
          case 'appiattisci': case 'argilla': { // piano per il centro (argilla: un poco più in fuori), lungo la normale
            const n = d.n!, sp = d.t === 'argilla' ? (d.s ?? 3) / 1000 * f : 0, pl = dx * n[0] + dy * n[1] + dz * n[2] - sp
            const t = d.t === 'argilla' ? Math.min(nuovo, pl) : pl
            nuovo += (t - nuovo) * Math.min(1, f * 0.6) * w; break
          }
          case 'proboscide': { // tubo che si assottiglia dal punto di partenza a quello d'arrivo, fuso alla superficie di partenza
            const q = d.q!, ab = [q[0] - d.p[0], q[1] - d.p[1], q[2] - d.p[2]], l2 = ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2 || 1e-9
            const t = Math.max(0, Math.min(1, (dx * ab[0] + dy * ab[1] + dz * ab[2]) / l2)), rad = R * (1 - t) + R * (d.rp ?? 0.35) * t
            nuovo = smin(copia[p], Math.hypot(dx - ab[0] * t, dy - ab[1] * t, dz - ab[2] * t) - rad, d.k ?? 0.008); break
          }
          case 'tira': case 'maniglia': { // sposta il campo fotografato: tira = sfera morbida; maniglia = zona dipinta
            const ww = d.t === 'tira' ? (rr > R ? 0 : w) : pesoZona(d, x, y, z)
            if (ww <= 0) continue
            const v = d.v!; nuovo = c.campione(copia, x - v[0] * ww, y - v[1] * ww, z - v[2] * ww); break
          }
        }
        if (maschera[p]) nuovo = tot[p] + (nuovo - tot[p]) * (1 - maschera[p])
        rit[p] += nuovo - tot[p]; tot[p] = nuovo
      }
    }
  }
}
