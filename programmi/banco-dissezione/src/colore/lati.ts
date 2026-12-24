// DESTRA E SINISTRA DELLA SCANSIONE (Nico 24/12: «quando segni qualcosa come sinistro non deve essere alla mia sinistra
// ma a quella del modello»). Il riconoscitore marcava braccio_sx e mano_sx dal lato di chi guarda (scheletro.py del
// riconoscitore, 24/12). Qui si controlla ogni scansione contro lo scheletro del modello: la zona «_sx» deve stare dal
// lato dei punti «_S». Se tutte le coppie stanno al contrario, i nomi delle zone si scambiano (una volta sola: una
// scansione già giusta resta com'è, così un file corretto non si gira due volte). Senza scheletro non si decide.
// Funzioni pure.
import { testoInByte } from './bitset.ts'
import type { PezziProposta } from './proposta.ts'

export type EsitoLati = 'giusti' | 'invertiti' | 'dubbio' | 'senza scheletro'

type Punti = Record<string, { xyz: [number, number, number] } | undefined>

/** L'asse da destra a sinistra del modello: spalle, sennò anche, sennò polsi. */
export function asseSinistra (punti: Punti): [number, number, number] | null {
  for (const k of ['spalla', 'anca', 'polso', 'gomito']) {
    const s = punti[`${k}_S`]?.xyz, d = punti[`${k}_D`]?.xyz
    if (s && d) { const v: [number, number, number] = [s[0] - d[0], s[1] - d[1], s[2] - d[2]], n = Math.hypot(...v); if (n > 1e-6) return [v[0] / n, v[1] / n, v[2] / n] }
  }
  return null
}

/** Le coppie di zone sx/dx presenti nella proposta (braccio_sx con braccio_dx…). */
export const coppie = (zone: string[]) => zone.filter((z) => z.endsWith('_sx') && zone.includes(z.slice(0, -3) + '_dx')).map((z) => [z, z.slice(0, -3) + '_dx'] as const)

/**
 * Da che parte stanno le zone sx rispetto alle dx, lungo l'asse destra→sinistra dello scheletro. «tri» = i triangoli
 * nell'ordine comune (9 numeri ciascuno), nello stesso spazio dello scheletro.
 */
export function controllaLati (p: Pick<PezziProposta, 'zone' | 'zona' | 'facce'>, tri: Float32Array, punti: Punti | null): { esito: EsitoLati; scarti: Record<string, number> } {
  const asse = punti ? asseSinistra(punti) : null
  if (!asse) return { esito: 'senza scheletro', scarti: {} }
  const cp = coppie(p.zone)
  if (!cp.length) return { esito: 'dubbio', scarti: {} }
  const zona = testoInByte(p.zona, p.facce), somma = new Float64Array(p.zone.length), n = new Float64Array(p.zone.length)
  for (let t = 0; t < p.facce; t++) {
    const z = zona[t]; if (z >= p.zone.length) continue
    const o = t * 9, x = (tri[o] + tri[o + 3] + tri[o + 6]) / 3, y = (tri[o + 1] + tri[o + 4] + tri[o + 7]) / 3, w = (tri[o + 2] + tri[o + 5] + tri[o + 8]) / 3
    somma[z] += x * asse[0] + y * asse[1] + w * asse[2]; n[z]++
  }
  const scarti: Record<string, number> = {}
  let giusti = 0, invertiti = 0
  for (const [s, d] of cp) {
    const is = p.zone.indexOf(s), id = p.zone.indexOf(d)
    if (!n[is] || !n[id]) continue
    const v = somma[is] / n[is] - somma[id] / n[id]
    scarti[s.slice(0, -3)] = +v.toFixed(4)
    if (v > 0) giusti++; else if (v < 0) invertiti++
  }
  return { esito: giusti && !invertiti ? 'giusti' : invertiti && !giusti ? 'invertiti' : 'dubbio', scarti }
}

/** La proposta coi nomi delle zone sx e dx scambiati (i triangoli restano dove sono). */
export function scambiaLati<T extends Pick<PezziProposta, 'zone'>> (p: T): T {
  return { ...p, zone: p.zone.map((z) => z.endsWith('_sx') ? z.slice(0, -3) + '_dx' : z.endsWith('_dx') ? z.slice(0, -3) + '_sx' : z) }
}
