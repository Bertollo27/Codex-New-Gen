// LE MISURE DEI PEZZI rispetto alla base 0 (formato «pezzi-misure/1», concordato col thread della base 0 il 21/12).
// Nico 21/12 19:00: «parametrare i singoli pezzi rispetto il modello generico di riferimento… a questo punto il nostro
// sistema sa cosa vuole dire possente». Ogni punto di un pezzo va all'osso di misura più vicino; lungo l'osso 8 fette,
// in ogni fetta 8 direzioni attorno all'osso (0 = avanti, poi verso sinistra della figura…): il raggio è il 90°
// percentile della distanza dall'asse. I raggi si dividono per la lunghezza dell'osso, così modelli di grandezza
// diversa si confrontano; il rapporto col corpo di riferimento dice «quanto più grosso». Funzioni pure, senza three.js:
// la stessa funzione misura i corpi della base 0 (corpi/misure-base0.json, fatto da prove/misure-base0.mts).
import { ErroreComune } from '../archivio/errori.ts'

export type Xyz = [number, number, number]

/** Gli ossi di misura: da un punto dello scheletro del Banco a un altro («mid:a,b» = a metà fra due punti). */
export const OSSA_MISURA: [string, string, string][] = [
  ['busto', 'mid:anca_S,anca_D', 'mid:spalla_S,spalla_D'],
  ['collo_testa', 'mid:spalla_S,spalla_D', 'cima'],
  ...(['_S', '_D'] as const).flatMap((l): [string, string, string][] => [
    ['braccio' + l, 'spalla' + l, 'gomito' + l], ['avambraccio' + l, 'gomito' + l, 'polso' + l],
    ['coscia' + l, 'anca' + l, 'ginocchio' + l], ['gamba' + l, 'ginocchio' + l, 'caviglia' + l], ['piede' + l, 'caviglia' + l, 'punta' + l],
  ]),
]
export const FETTE = 8
export const DIREZIONI = 8

export interface Osso { nome: string; a: Xyz; b: Xyz; L: number; asse: Xyz; e1: Xyz; e2: Xyz }

const sub = (a: Xyz, b: Xyz): Xyz => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const dot = (a: Xyz, b: Xyz) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const cross = (a: Xyz, b: Xyz): Xyz => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const norm = (a: Xyz): Xyz => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l] }

/** Gli ossi di misura con il loro telaio: asse lungo l'osso, e1 = avanti della figura tolto l'asse, e2 = asse × e1. */
export function ossiDi (punti: Record<string, Xyz>): Osso[] {
  const p = (k: string): Xyz | null => {
    if (k.startsWith('mid:')) { const [x, y] = k.slice(4).split(',').map((q) => punti[q]); return x && y ? [(x[0] + y[0]) / 2, (x[1] + y[1]) / 2, (x[2] + y[2]) / 2] : null }
    return punti[k] ?? null
  }
  const sS = punti.spalla_S, sD = punti.spalla_D, aS = punti.anca_S, aD = punti.anca_D
  if (!sS || !sD || !aS || !aD) throw new ErroreComune('Misure dei pezzi: servono spalle e anche nello scheletro', 'BC-0001')
  // avanti della figura: sinistra × su (X a sinistra, Y su, Z avanti come la base 0)
  const sinistra = norm(sub(sS, sD)), su = norm(sub(p('mid:spalla_S,spalla_D')!, p('mid:anca_S,anca_D')!)), avanti = norm(cross(sinistra, su))
  const o: Osso[] = []
  for (const [nome, ka, kb] of OSSA_MISURA) {
    const a = p(ka), b = p(kb); if (!a || !b) continue
    const d = sub(b, a), L = Math.hypot(d[0], d[1], d[2]); if (L < 1e-6) continue
    const asse = norm(d), f = dot(avanti, asse)
    let e1: Xyz = [avanti[0] - f * asse[0], avanti[1] - f * asse[1], avanti[2] - f * asse[2]]
    if (Math.hypot(...e1) < 0.2) { const g = dot(su, asse); e1 = [su[0] - g * asse[0], su[1] - g * asse[1], su[2] - g * asse[2]] }   // osso quasi in avanti (piede): «su» fa da riferimento
    e1 = norm(e1)
    o.push({ nome, a, b, L, asse, e1, e2: cross(asse, e1) })
  }
  return o
}

/** Per ogni punto l'osso di misura più vicino (distanza dal segmento) e la quota lungo l'osso (0-1). */
export function assegna (P: Float32Array | Float64Array, ossi: Osso[]): { osso: Int16Array; t: Float32Array } {
  const n = P.length / 3, osso = new Int16Array(n).fill(-1), t = new Float32Array(n)
  for (let i = 0; i < n; i++) {
    const x: Xyz = [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]]
    let best = Infinity
    for (let k = 0; k < ossi.length; k++) {
      const o = ossi[k], q = dot(sub(x, o.a), o.asse) / o.L, c = Math.max(0, Math.min(1, q))
      const r = sub(x, [o.a[0] + o.asse[0] * c * o.L, o.a[1] + o.asse[1] * c * o.L, o.a[2] + o.asse[2] * c * o.L]), d = dot(r, r)
      if (d < best) { best = d; osso[i] = k; t[i] = q }
    }
  }
  return { osso, t }
}

export interface MisuraOsso {
  osso: string
  /** quanti punti del pezzo stanno su quest'osso */
  punti: number
  /** FETTE × DIREZIONI raggi divisi per la lunghezza dell'osso (null = nessun punto lì) */
  raggi: (number | null)[]
  /** lunghezza dell'osso in metri */
  L: number
}

const percentile90 = (a: number[]) => { a.sort((x, y) => x - y); return a[Math.min(a.length - 1, Math.floor(a.length * 0.9))] }

/** Le misure dei punti P (posizioni, 3 numeri per punto) osso per osso; «scelti» = quali punti contano (tutti se assente). */
export function misuraPunti (P: Float32Array | Float64Array, ossi: Osso[], scelti?: Uint8Array): MisuraOsso[] {
  const { osso, t } = assegna(P, ossi), n = P.length / 3
  const sacchi = ossi.map(() => Array.from({ length: FETTE * DIREZIONI }, () => [] as number[])), conta = new Array(ossi.length).fill(0)
  for (let i = 0; i < n; i++) {
    if (scelti && !scelti[i]) continue
    const k = osso[i]; if (k < 0 || t[i] < 0 || t[i] >= 1) continue
    const o = ossi[k], x: Xyz = [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]], r = sub(x, o.a), along = dot(r, o.asse)
    const rr: Xyz = [r[0] - along * o.asse[0], r[1] - along * o.asse[1], r[2] - along * o.asse[2]]
    const u = dot(rr, o.e1), v = dot(rr, o.e2), ang = (Math.atan2(v, u) + Math.PI * 2) % (Math.PI * 2)
    const f = Math.min(FETTE - 1, Math.floor(t[i] * FETTE)), d = Math.round(ang / (Math.PI * 2 / DIREZIONI)) % DIREZIONI
    sacchi[k][f * DIREZIONI + d].push(Math.hypot(u, v) / o.L); conta[k]++
  }
  return ossi.map((o, k) => ({ osso: o.nome, punti: conta[k], L: +o.L.toFixed(4), raggi: sacchi[k].map((s) => (s.length ? +percentile90(s).toFixed(4) : null)) })).filter((m) => m.punti > 0)
}

export interface CorpoRiferimento { nome: string; ossa: MisuraOsso[] }

/**
 * Il corpo di riferimento più vicino a una pelle misurata: la media di |log(rapporto)| sui raggi presenti in entrambi.
 * Torna i corpi in ordine, il primo è il più vicino.
 */
export function piuVicini (pelle: MisuraOsso[], corpi: CorpoRiferimento[]): { nome: string; distanza: number }[] {
  return corpi.map((c) => {
    let s = 0, n = 0
    for (const m of pelle) {
      const r = c.ossa.find((x) => x.osso === m.osso); if (!r) continue
      for (let j = 0; j < m.raggi.length; j++) { const a = m.raggi[j], b = r.raggi[j]; if (a && b) { s += Math.abs(Math.log(a / b)); n++ } }
    }
    return { nome: c.nome, distanza: n ? +(s / n).toFixed(4) : Infinity }
  }).sort((x, y) => x.distanza - y.distanza)
}

/** Rapporti fetta per fetta fra un pezzo e il corpo di riferimento (1 = uguale, 1,3 = 30% più grosso). */
export function rapporti (pezzo: MisuraOsso[], rif: CorpoRiferimento): { osso: string; rapporti: (number | null)[] }[] {
  return pezzo.map((m) => {
    const r = rif.ossa.find((x) => x.osso === m.osso)
    return { osso: m.osso, rapporti: m.raggi.map((a, j) => (a && r?.raggi[j] ? +(a / r.raggi[j]!).toFixed(3) : null)) }
  })
}

export interface PezzoDaMisurare { nome: string; f: Uint8Array; materiale: string; gruppo?: string; corpo?: string; tag?: string[] }

export interface PezzoMisurato {
  nome: string; materiale: string; gruppo: string | null; corpo: string | null; tag: string[]
  triangoli: number
  /** baricentro dei triangoli (media dei centri, metri, coordinate del modello) */
  baricentro: Xyz
  ossa: MisuraOsso[]
  /** rapporti col corpo di riferimento più vicino, fetta per fetta */
  rapporti: { osso: string; rapporti: (number | null)[] }[]
  /** per i pezzi che non sono pelle: quanto sporgono sopra la pelle del modello, in mm, fetta per fetta */
  spessore_mm?: { osso: string; mm: (number | null)[] }[]
}

export interface PezziMisure {
  formato: 'pezzi-misure/1'
  triangoli: number
  ossi: { nome: string; L: number }[]
  /** i corpi della base 0 più vicini alla pelle del modello (il primo è il riferimento) */
  riferimento: { nome: string; distanza: number }[]
  pezzi: PezzoMisurato[]
}

const ePelle = (p: PezzoDaMisurare) => p.materiale === 'pelle' || p.gruppo === 'Corpo'

/**
 * Le misure di tutti i pezzi (tri = 9 numeri per triangolo, nell'ordine comune). La pelle (materiale pelle o gruppo
 * Corpo) sceglie il corpo di riferimento più vicino; gli altri pezzi hanno anche lo spessore sopra la pelle.
 */
export function misurePezzi (tri: Float32Array, pezzi: PezzoDaMisurare[], punti: Record<string, Xyz>, rif: CorpoRiferimento[]): PezziMisure {
  const nt = tri.length / 9, ossi = ossiDi(punti)
  const puntiDi = (f: Uint8Array) => { const P: number[] = []; for (let t = 0; t < nt; t++) if (f[t]) for (let k = 0; k < 9; k++) P.push(tri[t * 9 + k]); return Float32Array.from(P) }
  const pelleF = new Uint8Array(nt); for (const p of pezzi) if (ePelle(p)) for (let t = 0; t < nt; t++) if (p.f[t]) pelleF[t] = 1
  const pelle = pelleF.some((x) => x) ? misuraPunti(puntiDi(pelleF), ossi) : []
  const riferimento = pelle.length && rif.length ? piuVicini(pelle, rif).slice(0, 3) : []
  const scelto = rif.find((c) => c.nome === riferimento[0]?.nome)
  return {
    formato: 'pezzi-misure/1', triangoli: nt, ossi: ossi.map((o) => ({ nome: o.nome, L: +o.L.toFixed(4) })), riferimento,
    pezzi: pezzi.map((p) => {
      const P = puntiDi(p.f), n = P.length / 9, b: Xyz = [0, 0, 0]
      for (let i = 0; i < P.length; i += 3) for (let k = 0; k < 3; k++) b[k] += P[i + k] / (n * 3)
      const ossa = misuraPunti(P, ossi)
      const spessore = ePelle(p) ? undefined : ossa.map((m) => {
        const q = pelle.find((x) => x.osso === m.osso)
        return { osso: m.osso, mm: m.raggi.map((r, j) => (r !== null && q?.raggi[j] != null ? +((r - q.raggi[j]!) * m.L * 1000).toFixed(1) : null)) }
      })
      return { nome: p.nome, materiale: p.materiale, gruppo: p.gruppo ?? null, corpo: p.corpo ?? null, tag: p.tag ?? [], triangoli: n,
        baricentro: b.map((x) => +x.toFixed(4)) as Xyz, ossa, rapporti: scelto ? rapporti(ossa, scelto) : [], ...(spessore ? { spessore_mm: spessore } : {}) }
    }),
  }
}

/** Controlla le misure prima di salvarle (forma, nomi, numeri finiti, grandezza). */
export function misureValide (x: unknown): PezziMisure {
  const m = x as PezziMisure, no = (t: string) => new ErroreComune(`Misure dei pezzi: ${t}`, 'BC-0001')
  if (!m || typeof m !== 'object' || m.formato !== 'pezzi-misure/1') throw no('formato sconosciuto')
  if (!Number.isInteger(m.triangoli) || m.triangoli < 1) throw no('numero di triangoli non valido')
  if (!Array.isArray(m.pezzi) || m.pezzi.length > 500 || !Array.isArray(m.ossi) || !Array.isArray(m.riferimento)) throw no('elenchi mancanti')
  const nomi = new Set(OSSA_MISURA.map((o) => o[0]))
  const numero = (v: unknown) => v === null || (typeof v === 'number' && Number.isFinite(v))
  for (const p of m.pezzi) {
    if (typeof p.nome !== 'string' || p.nome.length > 120) throw no('nome di un pezzo non valido')
    for (const o of p.ossa) if (!nomi.has(o.osso) || o.raggi.length !== FETTE * DIREZIONI || !o.raggi.every(numero)) throw no(`misure di «${p.nome}» non valide`)
  }
  if (JSON.stringify(m).length > 20e6) throw no('troppo grandi')
  return m
}
