// LA SCANSIONE A PEZZI (Nico 21/12 06:45: «scansionato a pezzi l'intero modello… tutto diviso quasi giusto, poi ritocco
// rapido col pennello»). La fa lo studio dei pezzi (riconoscitore a zone del corpo) e arriva come pezzi-proposta/1: per
// ogni triangolo, nell'ordine comune dei triangoli, il tipo proposto, la sicurezza e la zona del corpo. Qui si controlla
// e si trasforma in pezzi (zone del colore con la loro zona del corpo), ancora da classificare. Funzioni pure.
import { ErroreComune } from '../archivio/errori.ts'
import { testoInByte } from './bitset.ts'
import type { Materiale, Passo } from './forme.ts'

export interface PezziProposta {
  formato: 'pezzi-proposta/1'
  tipi: string[]
  zone: string[]
  facce: number
  /** base64, un byte per triangolo: indice nei tipi, 255 = mai visto */
  lab: string
  /** base64, un byte per triangolo: 0-100, quanto le foto sono d'accordo */
  sicurezza: string
  /** base64, un byte per triangolo: indice nelle zone */
  zona: string
  programma?: unknown
  firma?: unknown
  conta?: unknown
  /** «modello» = sx e dx sono del modello (riconoscitore 0.7.1 in poi, o file già girato); senza = scansione vecchia, lati di chi guarda */
  lati?: 'modello'
}

export const NON_VISTO = 255
const no = (t: string) => new ErroreComune(`Scansione dei pezzi: ${t}`, 'BC-0001')
const parola = (x: unknown) => typeof x === 'string' && /^[a-z][a-z0-9_]{0,39}$/.test(x)

/** Controlla la proposta (forma, nomi, lunghezze); torna la proposta senza campi estranei. */
export function propostaValida (x: unknown): PezziProposta {
  const p = x as PezziProposta
  if (!p || typeof p !== 'object' || p.formato !== 'pezzi-proposta/1') throw no('formato sconosciuto')
  if (!Number.isInteger(p.facce) || p.facce < 1 || p.facce > 2e7) throw no('numero di triangoli non valido')
  if (!Array.isArray(p.tipi) || !p.tipi.length || p.tipi.length > 250 || !p.tipi.every(parola)) throw no('tipi non validi')
  if (!Array.isArray(p.zone) || !p.zone.length || p.zone.length > 250 || !p.zone.every(parola)) throw no('zone del corpo non valide')
  for (const k of ['lab', 'sicurezza', 'zona'] as const) {
    let b: Uint8Array
    try { b = testoInByte(String(p[k]), p.facce) } catch { throw no(`«${k}» non ha un byte per triangolo`) }
    const max = k === 'lab' ? p.tipi.length : k === 'zona' ? p.zone.length : 101
    for (let t = 0; t < b.length; t++) if (b[t] >= max && !(k === 'lab' && b[t] === NON_VISTO)) throw no(`«${k}» del triangolo ${t} fuori scala`)
  }
  return { formato: p.formato, tipi: p.tipi, zone: p.zone, facce: p.facce, lab: p.lab, sicurezza: p.sicurezza, zona: p.zona, ...(p.programma ? { programma: p.programma } : {}), ...(p.firma ? { firma: p.firma } : {}), ...(p.lati === 'modello' ? { lati: 'modello' as const } : {}) }
}

export interface PezzoProposto { nome: string; materiale: Materiale; corpo: string; facce: Uint8Array; passi: Passo[]; incerti: number; dubbi?: number }

const conta = (f: Uint8Array) => { let n = 0; for (const x of f) n += x; return n }

/**
 * I pezzi proposti: uno per ogni tipo dentro ogni zona del corpo («stivale · gambe»), coi suoi triangoli. Restano da
 * classificare (materiale «da taggare», niente gruppo), tranne la pelle. I triangoli mai visti non vanno in nessun pezzo.
 * «incerti» = quanti triangoli del pezzo hanno sicurezza sotto la soglia (per far guardare prima quelli).
 */
export function pezziDaProposta (p: PezziProposta, soglia = 60, dubbi?: Uint8Array): PezzoProposto[] {
  const lab = testoInByte(p.lab, p.facce), zona = testoInByte(p.zona, p.facce), sic = testoInByte(p.sicurezza, p.facce)
  const T = p.tipi.length, chiave = (z: number, t: number) => z * T + t, conti = new Map<number, number>()
  for (let i = 0; i < p.facce; i++) if (lab[i] !== NON_VISTO) { const k = chiave(zona[i], lab[i]); conti.set(k, (conti.get(k) ?? 0) + 1) }
  const pezzi = new Map<number, PezzoProposto>()
  for (const k of [...conti.keys()].sort((a, b) => a - b)) {
    const z = Math.floor(k / T), t = k % T, tipo = p.tipi[t], corpo = p.zone[z]
    pezzi.set(k, { nome: `${tipo.replace(/_/g, ' ')} · ${corpo.replace(/_/g, ' ')}`, materiale: tipo === 'pelle' ? 'pelle' : 'da taggare', corpo, facce: new Uint8Array(p.facce), passi: [{ azione: 'scansione', tipo }], incerti: 0 })
  }
  for (let i = 0; i < p.facce; i++) {
    if (lab[i] === NON_VISTO) continue
    const q = pezzi.get(chiave(zona[i], lab[i]))!; q.facce[i] = 1; if (sic[i] < soglia) q.incerti++
    if (dubbi?.[i]) q.dubbi = (q.dubbi ?? 0) + 1
  }
  // TAGLIO NEL SOLCO (specifica 022): un pezzo con un quarto o più dei triangoli da un taglio fuori dal solco si segna
  for (const q of pezzi.values()) {
    if (!dubbi) continue
    const n = conta(q.facce), d = q.dubbi ?? 0
    q.passi.push({ azione: 'taglio_solco', da_guardare: d * 4 >= n })
    if (d * 4 >= n) q.nome += ' · da guardare'
  }
  return [...pezzi.values()]
}
