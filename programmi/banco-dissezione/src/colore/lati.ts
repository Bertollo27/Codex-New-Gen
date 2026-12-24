// DESTRA E SINISTRA DELLA SCANSIONE (Nico 24/12: «quando segni qualcosa come sinistro non deve essere alla mia sinistra
// ma a quella del modello»). Il riconoscitore marcava braccio_sx e mano_sx dal lato di chi guarda (scheletro.py del
// riconoscitore, 24/12). Qui si controlla ogni scansione contro lo scheletro del modello: la zona «_sx» deve stare dal
// lato dei punti «_S». Se tutte le coppie stanno al contrario, i nomi delle zone si scambiano (una volta sola: una
// scansione già giusta resta com'è, così un file corretto non si gira due volte). Senza scheletro non si decide.
// Funzioni pure.
import { testoInByte } from './bitset.ts'
import type { PezziProposta } from './proposta.ts'

export type EsitoLati = 'giusti' | 'invertiti' | 'dubbio' | 'senza scheletro'
import { nomeCorpo, type ZoneColore } from './forme.ts'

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
export function scambiaLati<T extends Pick<PezziProposta, 'zone'>> (p: T): T & { lati: 'modello' } {
  return { ...p, lati: 'modello', zone: p.zone.map((z) => z.endsWith('_sx') ? z.slice(0, -3) + '_dx' : z.endsWith('_dx') ? z.slice(0, -3) + '_sx' : z) }
}

/**
 * Cosa fare dei lati di una scansione che entra: con lo scheletro decide la geometria; senza, una proposta segnata
 * «lati: modello» è già giusta e una vecchia (riconoscitore fino alla 0.7.0, studio dei pezzi) ha i lati di chi guarda.
 */
export function decidiLati (p: Pick<PezziProposta, 'zone' | 'zona' | 'facce' | 'lati' | 'programma'>, tri: Float32Array, punti: Punti | null): { esito: EsitoLati; perche: string } {
  const g = controllaLati(p, tri, punti)
  if (g.esito !== 'senza scheletro') return { esito: g.esito, perche: 'scheletro' }
  if (!coppie(p.zone).length) return { esito: 'dubbio', perche: 'niente zone sx/dx' }
  return latiDelModello(p) ? { esito: 'giusti', perche: 'scansione nuova' } : { esito: 'invertiti', perche: 'scansione vecchia' }
}

/** Vero se i lati sx/dx della proposta sono già del modello: segnata «lati: modello», o fatta dal riconoscitore 0.7.1 in poi. */
export function latiDelModello (p: Pick<PezziProposta, 'lati' | 'programma'>): boolean {
  if (p.lati === 'modello') return true
  const pr = p.programma as { codice?: unknown; versione?: unknown } | undefined
  if (!pr || pr.codice === 'studio-pezzi') return false
  const m = /(\d+)\.(\d+)(?:\.(\d+))?/.exec(String(pr.versione ?? ''))
  if (!m) return false
  const [a, b, c] = [+m[1], +m[2], +(m[3] ?? 0)]
  return a > 0 || b > 7 || (b === 7 && c >= 1)
}

/** La parola che segna, fra le zone già nel fascicolo, che i lati sono stati girati sul modello (una volta sola). */
export const LATI_GIRATI = 'lati:modello'

/** I pezzi nati dalla scansione (il primo passo è «scansione»): solo loro hanno i lati della scansione; quelli fatti a mano no. */
const daScansione = (z: { passi: { azione?: unknown }[] }) => z.passi[0]?.azione === 'scansione'
const gira = (c: string) => c.endsWith('_sx') ? c.slice(0, -3) + '_dx' : c.endsWith('_dx') ? c.slice(0, -3) + '_sx' : c

/**
 * I pezzi della scansione di un fascicolo coi lati girati (quelli fatti a mano restano): corpo braccio_sx ↔ braccio_dx (anche nel nome «tipo · braccio sx»), le
 * zone confermate, un passo «lati_girati». Una volta sola: con LATI_GIRATI fra le applicate non si rigira.
 */
export function giraZone (z0: ZoneColore): { zone: ZoneColore; girate: number; giaFatto: boolean } {
  if (z0.applicate?.includes(LATI_GIRATI)) return { zone: z0, girate: 0, giaFatto: true }
  let girate = 0
  const zone = z0.zone.map((z) => {
    if (!z.corpo || gira(z.corpo) === z.corpo || !daScansione(z)) return z
    girate++
    const vecchio = nomeCorpo(z.corpo), nuovo = nomeCorpo(gira(z.corpo))
    return { ...z, corpo: gira(z.corpo), nome: z.nome.split(' · ').map((x) => x === vecchio ? nuovo : x).join(' · '), passi: [...z.passi, { azione: 'lati_girati', da: z.corpo }] }
  })
  return { zone: { ...z0, zone, confermate: z0.confermate?.map(gira), applicate: [...(z0.applicate ?? []), LATI_GIRATI] }, girate, giaFatto: false }
}

/** Da che parte stanno i pezzi sx della scansione nel fascicolo rispetto alle dx, lungo l'asse dello scheletro (come controllaLati). */
export function controllaZone (z0: ZoneColore, tri: Float32Array, punti: Punti | null, spacchetta: (f: string, n: number) => Uint8Array): EsitoLati {
  const asse = punti ? asseSinistra(punti) : null
  if (!asse) return 'senza scheletro'
  const somma = new Map<string, [number, number]>()
  for (const z of z0.zone) {
    if (!z.corpo || gira(z.corpo) === z.corpo || !daScansione(z)) continue
    const f = spacchetta(z.facce, z0.triangoli), a = somma.get(z.corpo) ?? [0, 0]
    for (let t = 0; t < f.length; t++) if (f[t]) { const o = t * 9; a[0] += ((tri[o] + tri[o + 3] + tri[o + 6]) * asse[0] + (tri[o + 1] + tri[o + 4] + tri[o + 7]) * asse[1] + (tri[o + 2] + tri[o + 5] + tri[o + 8]) * asse[2]) / 3; a[1]++ }
    somma.set(z.corpo, a)
  }
  let giusti = 0, invertiti = 0
  for (const [c, [s, n]] of somma) {
    if (!c.endsWith('_sx')) continue
    const d = somma.get(gira(c)); if (!n || !d?.[1]) continue
    const v = s / n - d[0] / d[1]; if (v > 0) giusti++; else if (v < 0) invertiti++
  }
  return giusti && !invertiti ? 'giusti' : invertiti && !giusti ? 'invertiti' : 'dubbio'
}
