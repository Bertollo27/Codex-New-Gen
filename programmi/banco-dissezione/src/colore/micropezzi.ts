// I MICROPEZZI (Nico 24/12: «molti pezzi sono fino a microframmentati. dobbiamo decidere una dimensione minima sotto la
// quale il micropezzo va in automatico nel gruppo più prevalente che lo circonda»).
// Un pezzo è fatto di ISOLE: triangoli dello stesso pezzo che si toccano per un lato. Un'isola più piccola della soglia
// passa al pezzo vicino con cui condivide più lato; si comincia dalle più piccole e un'isola che ne ha mangiate altre
// conta con la sua nuova grandezza. La grandezza è il «lato equivalente» (radice dell'area) in frazione dell'altezza
// del modello, così la stessa soglia vale per un anello e per un drago. I pezzi bloccati (confermati o raggruppati a
// mano) non perdono né prendono triangoli. Le isole che non toccano nessun altro pezzo restano. Funzioni pure.
import type { Superficie } from './superficie.ts'

export interface RegoleMicropezzi {
  /** soglia: lato equivalente dell'isola in frazione dell'altezza del modello (0 = spento) */
  lato: number
}
export const REGOLE_MICROPEZZI: RegoleMicropezzi = { lato: 0.005 }

export interface EsitoMicropezzi {
  /** il pezzo di ogni triangolo dopo l'unione (-1 = nessuno, come prima) */
  pezzo: Int32Array
  /** isole passate ad altri pezzi e triangoli spostati */
  isoleUnite: number; triangoliSpostati: number
  /** isole sotto la soglia rimaste dove sono (staccate da tutti, o toccano solo pezzi bloccati) */
  isoleRimaste: number
}

/** L'area di ogni triangolo e l'altezza del modello (asse Y). */
export function misure (tri: Float32Array): { area: Float64Array; altezza: number } {
  const nt = tri.length / 9, area = new Float64Array(nt)
  let ymin = Infinity, ymax = -Infinity
  for (let t = 0; t < nt; t++) {
    const o = t * 9
    const ax = tri[o + 3] - tri[o], ay = tri[o + 4] - tri[o + 1], az = tri[o + 5] - tri[o + 2]
    const bx = tri[o + 6] - tri[o], by = tri[o + 7] - tri[o + 1], bz = tri[o + 8] - tri[o + 2]
    area[t] = Math.hypot(ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx) / 2
    for (const y of [tri[o + 1], tri[o + 4], tri[o + 7]]) { if (y < ymin) ymin = y; if (y > ymax) ymax = y }
  }
  return { area, altezza: nt ? ymax - ymin : 0 }
}

/** I vicini per lato di ogni triangolo (forma compatta: vic[ini[t]..ini[t+1]]). */
export function viciniPerLato (s: Superficie): { ini: Uint32Array; vic: Uint32Array } {
  const nt = s.nt, lati = new Map<number, number>(), coppie: number[] = []
  for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++) {
    const a = s.sald[t * 3 + k], b = s.sald[t * 3 + (k + 1) % 3]
    if (a === b) continue
    const q = a < b ? a * 4294967296 + b : b * 4294967296 + a, o = lati.get(q)
    if (o === undefined) lati.set(q, t); else coppie.push(t, o)
  }
  const ini = new Uint32Array(nt + 1)
  for (const t of coppie) ini[t + 1]++
  for (let t = 0; t < nt; t++) ini[t + 1] += ini[t]
  const vic = new Uint32Array(coppie.length), pos = ini.slice(0, nt)
  for (let i = 0; i < coppie.length; i += 2) { const a = coppie[i], b = coppie[i + 1]; vic[pos[a]++] = b; vic[pos[b]++] = a }
  return { ini, vic }
}

/**
 * Unisce le isole sotto la soglia al pezzo vicino con cui condividono più lato.
 * `pezzo`: il pezzo di ogni triangolo (-1 = nessuno); `bloccati`: pezzi da non toccare.
 */
export function unisciMicropezzi (pezzo: Int32Array, vicini: { ini: Uint32Array; vic: Uint32Array }, area: Float64Array, altezza: number, bloccati: Set<number> = new Set(), r: RegoleMicropezzi = REGOLE_MICROPEZZI): EsitoMicropezzi {
  const nt = pezzo.length, fuori = new Int32Array(pezzo)
  const vuoto = { pezzo: fuori, isoleUnite: 0, triangoliSpostati: 0, isoleRimaste: 0 }
  if (!(r.lato > 0) || !(altezza > 0)) return vuoto
  const sogliaArea = (r.lato * altezza) ** 2
  // 1. le isole
  const isola = new Int32Array(nt).fill(-1), aree: number[] = [], pz: number[] = [], pila: number[] = []
  for (let t = 0; t < nt; t++) {
    if (isola[t] >= 0 || pezzo[t] < 0) continue
    const id = aree.length; aree.push(0); pz.push(pezzo[t]); isola[t] = id; pila.push(t)
    while (pila.length) {
      const u = pila.pop()!; aree[id] += area[u]
      for (let i = vicini.ini[u]; i < vicini.ini[u + 1]; i++) { const v = vicini.vic[i]; if (isola[v] < 0 && pezzo[v] === pezzo[u]) { isola[v] = id; pila.push(v) } }
    }
  }
  const n = aree.length
  // 2. i confini fra isole (quanti lati in comune)
  const confini: Map<number, number>[] = Array.from({ length: n }, () => new Map())
  for (let t = 0; t < nt; t++) {
    const a = isola[t]; if (a < 0) continue
    for (let i = vicini.ini[t]; i < vicini.ini[t + 1]; i++) { const b = isola[vicini.vic[i]]; if (b >= 0 && b !== a) confini[a].set(b, (confini[a].get(b) ?? 0) + 1) }
  }
  // 3. dalle più piccole: un'isola sotto la soglia va nell'isola vicina (non bloccata) con più lato in comune
  const capo = Int32Array.from({ length: n }, (_, i) => i)
  const trova = (i: number): number => { while (capo[i] !== i) { capo[i] = capo[capo[i]]; i = capo[i] } return i }
  const ordine = Array.from({ length: n }, (_, i) => i).sort((a, b) => aree[a] - aree[b])
  let unite = 0, rimaste = 0
  const unisci = (a: number, b: number) => {   // a entra in b (radici)
    capo[a] = b; aree[b] += aree[a]
    for (const [c, k] of confini[a]) { const rc = trova(c); if (rc === b) continue; confini[b].set(rc, (confini[b].get(rc) ?? 0) + k) }
    confini[a].clear(); confini[b].delete(a)
  }
  for (const i of ordine) {
    if (trova(i) !== i || aree[i] >= sogliaArea) continue
    if (bloccati.has(pz[i])) continue
    // il vicino migliore, contando i confini verso la sua radice
    const somme = new Map<number, number>()
    for (const [c, k] of confini[i]) { const rc = trova(c); if (rc !== i && !bloccati.has(pz[rc])) somme.set(rc, (somme.get(rc) ?? 0) + k) }
    let meglio = -1, mk = 0
    for (const [c, k] of somme) if (k > mk || (k === mk && meglio >= 0 && aree[c] > aree[meglio])) { mk = k; meglio = c }
    if (meglio < 0) { rimaste++; continue }
    unisci(i, meglio); unite++
    // le isole dello stesso pezzo che ora si toccano diventano una sola
    for (const [c] of [...confini[meglio]]) { const rc = trova(c); if (rc !== meglio && pz[rc] === pz[meglio]) unisci(rc, meglio) }
  }
  let spostati = 0
  for (let t = 0; t < nt; t++) { const a = isola[t]; if (a < 0) continue; const p = pz[trova(a)]; if (p !== pezzo[t]) { fuori[t] = p; spostati++ } }
  return { pezzo: fuori, isoleUnite: unite, triangoliSpostati: spostati, isoleRimaste: rimaste }
}
