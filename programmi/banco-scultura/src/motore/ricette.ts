// LAVORI SULLA RICETTA: misure leggibili di una massa, differenze fra due ricette (per dire a Nico cosa è cambiato),
// e le mosse dello scultore sulle masse (spessora, stendi). Funzioni pure, le usano le regole e «Trasforma in ricetta».
import type { Massa, Ricetta, V3 } from '../forme/ricetta.ts'
import { prepara, type Preparata } from './masse.ts'

export const cm = (v: number) => (v * 100).toFixed(1).replace('.', ',') + ' cm'
const lung = (m: Massa) => Math.hypot(m.B![0] - m.A![0], m.B![1] - m.A![1], m.B![2] - m.A![2])

/** Le misure di una massa come le vede Nico: nome, lettura, scrittura, minimo, massimo (metri). */
export type Misura = [string, (m: Massa) => number, (m: Massa, v: number) => void, number, number]
export const MISURE: Record<Massa['tipo'], Misura[]> = {
  ell: [['Larghezza', (m) => m.R![0], (m, v) => { m.R![0] = v }, 0.01, 0.2], ['Spessore', (m) => m.R![1], (m, v) => { m.R![1] = v }, 0.008, 0.15], ['Altezza', (m) => m.R![2], (m, v) => { m.R![2] = v }, 0.01, 0.25]],
  fuso: [['Larghezza', (m) => m.rw!, (m, v) => { m.rw = v }, 0.008, 0.12], ['Spessore', (m) => m.rd!, (m, v) => { m.rd = v }, 0.006, 0.1], ['Lunghezza', lung, allunga, 0.03, 0.5]],
  caps: [['Raggio', (m) => m.r!, (m, v) => { m.r = v }, 0.02, 0.12]],
}
function allunga (m: Massa, v: number) {
  const c = [0, 1, 2].map((i) => (m.A![i] + m.B![i]) / 2), s = v / lung(m)
  for (let i = 0; i < 3; i++) { m.A![i] = c[i] + (m.A![i] - c[i]) * s; m.B![i] = c[i] + (m.B![i] - c[i]) * s }
}

/** Le differenze fra due ricette, in frasi: «Pettorale: spessore 4,1 cm → 4,9 cm». */
export function differenze (r0: Ricetta, r1: Ricetta): string[] {
  const out: string[] = []
  if (Math.abs((r0.raccordo ?? 0.02) - (r1.raccordo ?? 0.02)) > 0.0002) out.push(`Raccordo con la base: ${cm(r0.raccordo ?? 0.02)} → ${cm(r1.raccordo ?? 0.02)}`)
  for (const m of r1.masse) {
    const o = r0.masse.find((x) => x.id === m.id); if (!o) { out.push(`${m.nome}: nuova`); continue }
    for (const [nome, get] of MISURE[m.tipo]) { const a = get(o), b = get(m); if (Math.abs(a - b) > 0.0004) out.push(`${m.nome}: ${nome.toLowerCase()} ${cm(a)} → ${cm(b)}`) }
    const ka = o.k ?? 0.005, kb = m.k ?? 0.005; if (Math.abs(ka - kb) > 0.0002) out.push(`${m.nome}: raccordo ${cm(ka)} → ${cm(kb)}`)
    const pa = m.tipo === 'ell' ? o.C : o.A, pb = m.tipo === 'ell' ? m.C : m.A
    if (pa && pb) { const s = Math.hypot(pa[0] - pb[0], pa[1] - pb[1], pa[2] - pb[2]); if (s > 0.002) out.push(`${m.nome}: spostato di ${cm(s)}`) }
    if (!!o.spenta !== !!m.spenta) out.push(`${m.nome}: ${m.spenta ? 'spenta' : 'riaccesa'}`)
    if (!!o.netta !== !!m.netta) out.push(`${m.nome}: passaggio ${m.netta ? 'netto' : 'amalgamato'}`)
  }
  return out
}

/** Ingrossa (d > 0) o assottiglia una massa lungo la direzione n (unitaria). */
export function spessora (m: Massa, n: V3, d: number): void {
  if (m.tipo === 'ell') { for (let j = 0; j < 3; j++) { m.R![j] = Math.max(0.006, m.R![j] + d * Math.abs(n[j])); m.C![j] += d * n[j] * 0.5 * Math.abs(n[j]) } } else if (m.tipo === 'fuso') {
    const q = prepara(m) as Preparata
    const ns = Math.abs(n[0] * q.S[0][0] + n[1] * q.S[0][1] + n[2] * q.S[0][2]), nf = Math.abs(n[0] * q.S[1][0] + n[1] * q.S[1][1] + n[2] * q.S[1][2])
    m.rw = Math.max(0.005, m.rw! + d * ns); m.rd = Math.max(0.005, m.rd! + d * nf)
  } else m.r = Math.max(0.005, m.r! + d)
}

/** Stende una massa verso d (metri): l'ellissoide si allarga e si sposta, il fuso allunga l'attacco giusto. */
export function stendi (x: Massa, d: V3): void {
  if (x.tipo === 'ell') { for (let j = 0; j < 3; j++) { x.R![j] += Math.abs(d[j]) / 2; x.C![j] += d[j] / 2 } } else if (x.tipo === 'fuso') {
    const u = [0, 1, 2].map((i) => x.B![i] - x.A![i]), l = Math.hypot(...u), uu = u.map((v) => v / l), par = d[0] * uu[0] + d[1] * uu[1] + d[2] * uu[2], perp = d.map((v, i) => v - par * uu[i])
    if (par > 0) x.B = x.B!.map((v, i) => v + par * uu[i]) as V3; else x.A = x.A!.map((v, i) => v + par * uu[i]) as V3
    x.A = x.A!.map((v, i) => v + perp[i] / 2) as V3; x.B = x.B!.map((v, i) => v + perp[i] / 2) as V3; x.rw = x.rw! + Math.hypot(...perp) / 2
  }
}
