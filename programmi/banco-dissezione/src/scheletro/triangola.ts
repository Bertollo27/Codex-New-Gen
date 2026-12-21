// TRIANGOLAZIONE DELLO SCHELETRO (specifiche/003-scheletro-foto.md): dai punti che MediaPipe riconosce in ogni foto
// ai punti 3D, con l'incrocio pesato dei raggi delle viste. Funzioni pure, senza three.js: si provano con camere finte.
// Metodo del cantiere (Nico 19/12 14:46-14:48, «come la motion capture di un video»), riscritto e provato.
import type { FotoModello, Matrice, PuntoScheletro, ScheletroFoto, Vista, Xyz } from './forme.ts'

/** I punti di MediaPipe Pose che il Banco usa (indice → nome; _S = sinistra del personaggio). */
export const NOMI_POSE: Record<number, string> = {
  0: 'naso', 7: 'orecchio_S', 8: 'orecchio_D', 11: 'spalla_S', 12: 'spalla_D', 13: 'gomito_S', 14: 'gomito_D', 15: 'polso_S', 16: 'polso_D',
  23: 'anca_S', 24: 'anca_D', 25: 'ginocchio_S', 26: 'ginocchio_D', 27: 'caviglia_S', 28: 'caviglia_D', 31: 'punta_S', 32: 'punta_D',
}

/**
 * I percorsi delle linee: ogni catena unisce i punti presenti uno dopo l'altro, saltando quelli che mancano. Così un
 * punto aggiunto a mano (es. il collo del piede fra caviglia e punta) entra nel suo percorso (Nico 21/12 15:57).
 */
export const CATENE: string[][] = [
  ...['_S', '_D'].flatMap((l) => [['spalla', 'gomito', 'polso'], ['anca', 'ginocchio', 'caviglia', 'collopiede', 'punta'], ['spalla', 'anca']].map((c) => c.map((k) => k + l))),
  ['spalla_S', 'spalla_D'], ['anca_S', 'anca_D'],
]

/** Le linee fra i punti presenti, lungo le catene. */
export function ossaPresenti (c: (k: string) => boolean): [string, string][] {
  const o: [string, string][] = []
  for (const cat of CATENE) { const p = cat.filter(c); for (let i = 1; i < p.length; i++) o.push([p[i - 1], p[i]]) }
  return o
}

export const VERSIONE = '1'
/** Le regole del calcolo: entrano nella firma della voce, così cambiarle rende «da rifare» i risultati vecchi. */
export const REGOLE = { angoloMax: 50, visibilitaMin: 0.5, toleranza_m: 0.05, cimaDalleOrecchie: 0.85 }

type V = [number, number, number]
const sotto = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const punto = (a: V, b: V) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const lungo = (a: V) => Math.hypot(a[0], a[1], a[2])
const arrotonda = (v: V): Xyz => [+v[0].toFixed(4), +v[1].toFixed(4), +v[2].toFixed(4)]

/** Matrice (per colonne) per punto, con la divisione prospettica. */
export function applica (m: Matrice, x: number, y: number, z: number): V {
  const w = m[3] * x + m[7] * y + m[11] * z + m[15]
  return [(m[0] * x + m[4] * y + m[8] * z + m[12]) / w, (m[1] * x + m[5] * y + m[9] * z + m[13]) / w, (m[2] * x + m[6] * y + m[10] * z + m[14]) / w]
}

export interface Raggio { o: V; d: V; peso: number; angolo: number }

/** Il raggio che parte dalla camera e passa per il punto (x, y) della foto (0-1, dall'alto a sinistra). */
export function raggio (v: Vista, x: number, y: number, peso = 1): Raggio {
  const nx = 2 * x - 1, ny = 1 - 2 * y
  const vicino = applica(v.mondo, ...applica(v.proiezioneInversa, nx, ny, -1)), lontano = applica(v.mondo, ...applica(v.proiezioneInversa, nx, ny, 1))
  const d = sotto(lontano, vicino), l = lungo(d)
  return { o: vicino, d: [d[0] / l, d[1] / l, d[2] / l], peso, angolo: v.angolo }
}

/** Il punto più vicino a tutti i raggi (minimi quadrati pesati); null se i raggi sono quasi paralleli. */
export function incrocio (R: Raggio[]): V | null {
  const A = [0, 0, 0, 0, 0, 0, 0, 0, 0], B = [0, 0, 0]
  for (const { o, d, peso } of R) for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) {
    const m = (r === c ? 1 : 0) - d[r] * d[c]; A[r * 3 + c] += peso * m; B[r] += peso * m * o[c]
  }
  const det = A[0] * (A[4] * A[8] - A[5] * A[7]) - A[1] * (A[3] * A[8] - A[5] * A[6]) + A[2] * (A[3] * A[7] - A[4] * A[6])
  if (Math.abs(det) < 1e-9) return null
  const col = (i: number) => { const M = A.slice(); for (let r = 0; r < 3; r++) M[r * 3 + i] = B[r]; return M[0] * (M[4] * M[8] - M[5] * M[7]) - M[1] * (M[3] * M[8] - M[5] * M[6]) + M[2] * (M[3] * M[7] - M[4] * M[6]) }
  return [col(0) / det, col(1) / det, col(2) / det]
}

/** Distanza fra un punto e un raggio. */
export function scarto (X: V, r: Raggio): number { const w = sotto(X, r.o), t = punto(w, r.d); return lungo([w[0] - r.d[0] * t, w[1] - r.d[1] * t, w[2] - r.d[2] * t]) }

/** Incrocio, poi si toglie la vista che sbaglia di più finché tutte stanno entro la tolleranza (ne restano almeno 2). */
export function puntoDaRaggi (R0: Raggio[], toleranza = REGOLE.toleranza_m): PuntoScheletro | null {
  let R = R0
  if (R.length < 2) return null
  let X = incrocio(R); if (!X) return null
  while (R.length > 2) {
    const s = R.map((r) => scarto(X!, r)), k = s.indexOf(Math.max(...s))
    if (s[k] <= toleranza) break
    const resto = R.filter((_, j) => j !== k), Y = incrocio(resto)
    if (!Y) break
    R = resto; X = Y
  }
  return { xyz: arrotonda(X), viste: R.map((r) => r.angolo), scarto_cm: +(Math.max(...R.map((r) => scarto(X!, r))) * 100).toFixed(1) }
}

/** Lo scheletro dalle foto: un punto per ogni nome di NOMI_POSE visto da almeno due viste vicine al davanti, poi la cima. */
export function scheletroDaFoto (f: FotoModello, modello: string): ScheletroFoto {
  const punti: Record<string, PuntoScheletro> = {}
  const usate = f.viste.filter((v) => Math.abs(v.angolo) <= REGOLE.angoloMax && v.punti.length)
  for (const [i, nome] of Object.entries(NOMI_POSE)) {
    const R: Raggio[] = []
    for (const v of usate) { const p = v.punti[Number(i)]; if (p && p.visibilita >= REGOLE.visibilitaMin) R.push(raggio(v, p.x, p.y, p.visibilita)) }
    const p = puntoDaRaggi(R)
    if (p) punti[nome] = p
  }
  // la cima della testa dalle orecchie (il copricapo può coprire la testa): punto medio + 0,85 × distanza fra le orecchie lungo l'asse collo-testa
  const { orecchio_S: oS, orecchio_D: oD, spalla_S: sS, spalla_D: sD } = punti
  if (oS && oD && sS && sD) {
    const m: V = [(oS.xyz[0] + oD.xyz[0]) / 2, (oS.xyz[1] + oD.xyz[1]) / 2, (oS.xyz[2] + oD.xyz[2]) / 2]
    const collo: V = [(sS.xyz[0] + sD.xyz[0]) / 2, (sS.xyz[1] + sD.xyz[1]) / 2, (sS.xyz[2] + sD.xyz[2]) / 2]
    const a = sotto(m, collo), l = lungo(a), dist = lungo(sotto(oS.xyz, oD.xyz)) * REGOLE.cimaDalleOrecchie
    punti.cima = { xyz: arrotonda([m[0] + a[0] / l * dist, m[1] + a[1] / l * dist, m[2] + a[2] / l * dist]), viste: oS.viste, scarto_cm: Math.max(oS.scarto_cm, oD.scarto_cm), stimato: 'dalle orecchie' }
  }
  delete punti.orecchio_S; delete punti.orecchio_D
  const angoli = f.viste.map((v) => v.angolo)
  return { modello, base: f.base, metodo: `foto da ${f.viste.length} angoli (${Math.min(...angoli)}..${Math.max(...angoli)}°, davanti a ${f.base}°) + ${f.riconoscitore} + incrocio dei raggi fra -${REGOLE.angoloMax}° e ${REGOLE.angoloMax}° con visibilità ≥ ${REGOLE.visibilitaMin}`, punti }
}
