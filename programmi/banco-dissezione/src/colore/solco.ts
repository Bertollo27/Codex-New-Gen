// IL TAGLIO NEL SOLCO (Nico 21/12 18:52: «così com'è perfetto… se funziona bene ovunque potrebbe diventare il metodo
// default da lanciare a catena»). Un modello in blocco unico si divide lungo il solco fra un pezzo e il suo vicino:
// taglio minimo sul grafo dei triangoli fra due semi («dentro» = il pezzo, «fuori» = il vicino), dove tagliare un lato
// costa la sua lunghezza ma quasi niente se lì la superficie fa un solco. È lo script provato su Harley, Bryvora,
// Bloodrend e Ivorae (prove/taglio-solco), rifatto qui senza scipy. Funzioni pure, nell'ordine comune dei triangoli.
//
// La misura «solco del bordo» (mediana) dice se il taglio sta davvero in un solco: sui pezzi giusti 0,7-1,1, sui casi
// dubbi 0,0-0,1. Sotto SOLCO_DUBBIO il pezzo si segna «da guardare».
import { viciniTriangoli } from './fetta.ts'
import { NON_VISTO, type PezziProposta } from './proposta.ts'
import { byteInTesto, testoInByte } from './bitset.ts'
import type { Superficie } from './superficie.ts'

export const SOLCO_DUBBIO = 0.3

export interface Taglio {
  /** un byte per triangolo del modello: 1 = pezzo */
  facce: Uint8Array
  n: number
  latiBordo: number
  /** solco sui lati del bordo: 10°, 50°, 90° percentile (null = nessun lato di bordo: il pezzo era già staccato) */
  solco: [number, number, number] | null
  daGuardare: boolean
}

const percentile = (a: Float64Array | number[], p: number) => {
  if (!a.length) return 0
  const s = Float64Array.from(a).sort(), x = (s.length - 1) * p / 100, i = Math.floor(x)
  return i + 1 < s.length ? s[i] + (s[i + 1] - s[i]) * (x - i) : s[i]
}

/**
 * Taglio minimo fra i semi, dentro la regione (triangoli in «regione»). dentro/fuori: un byte per triangolo del modello.
 * forza: quanto il solco fa sconto (6 come la prova); giri: lisciatura delle normali sui vicini.
 */
export function tagliaNelSolco (s: Superficie, regione: ArrayLike<number>, dentro: Uint8Array, fuori: Uint8Array, forza = 6, giri = 3): Taglio {
  const NB = viciniTriangoli(s), P = s.punti, S = s.sald, n = regione.length
  const loc = new Int32Array(s.nt).fill(-1)
  for (let i = 0; i < n; i++) loc[regione[i]] = i
  // normali (pesate con l'area) e centri dei triangoli della regione
  const N = new Float64Array(n * 3), C = new Float64Array(n * 3), M = new Float64Array(n * 3)
  for (let i = 0; i < n; i++) {
    const t = regione[i], a = S[t * 3] * 3, b = S[t * 3 + 1] * 3, c = S[t * 3 + 2] * 3
    const ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2]
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, A = Math.hypot(nx, ny, nz) + 1e-20
    N[i * 3] = nx / A; N[i * 3 + 1] = ny / A; N[i * 3 + 2] = nz / A
    M[i * 3] = nx; M[i * 3 + 1] = ny; M[i * 3 + 2] = nz
    for (let k = 0; k < 3; k++) C[i * 3 + k] = (P[a + k] + P[b + k] + P[c + k]) / 3
  }
  // i lati interni alla regione (una volta sola), con la loro lunghezza
  const ea: number[] = [], eb: number[] = [], el: number[] = []
  for (let i = 0; i < n; i++) {
    const t = regione[i]
    for (let j = 0; j < 3; j++) {
      const u = NB[t * 3 + j]; if (u < 0 || u < t || loc[u] < 0) continue
      const p = S[t * 3 + j] * 3, q = S[t * 3 + (j + 1) % 3] * 3
      ea.push(i); eb.push(loc[u]); el.push(Math.hypot(P[p] - P[q], P[p + 1] - P[q + 1], P[p + 2] - P[q + 2]))
    }
  }
  const m = ea.length
  // normali lisciate sui vicini, per non seguire il rumore della superficie
  for (let g = 0; g < giri; g++) {
    const X = M.slice()
    for (let e = 0; e < m; e++) for (let k = 0; k < 3; k++) { X[ea[e] * 3 + k] += M[eb[e] * 3 + k]; X[eb[e] * 3 + k] += M[ea[e] * 3 + k] }
    M.set(X)
  }
  for (let i = 0; i < n; i++) { const l = Math.hypot(M[i * 3], M[i * 3 + 1], M[i * 3 + 2]) + 1e-20; M[i * 3] /= l; M[i * 3 + 1] /= l; M[i * 3 + 2] /= l }
  // solco di ogni lato: > 0 dove la superficie si piega verso l'interno
  const q = new Float64Array(m), cap = new Float64Array(m)
  const piega = (X: Float64Array, a: number, b: number, d: number[]) => Math.max((X[a * 3] - X[b * 3]) * d[0] + (X[a * 3 + 1] - X[b * 3 + 1]) * d[1] + (X[a * 3 + 2] - X[b * 3 + 2]) * d[2], 0)
  for (let e = 0; e < m; e++) {
    const a = ea[e], b = eb[e], d = [C[b * 3] - C[a * 3], C[b * 3 + 1] - C[a * 3 + 1], C[b * 3 + 2] - C[a * 3 + 2]], l = Math.hypot(d[0], d[1], d[2]) + 1e-20
    d[0] /= l; d[1] /= l; d[2] /= l
    q[e] = 2 * piega(M, a, b, d) + piega(N, a, b, d)
  }
  // lunghezze in millesimi di millimetro; un minimo dell'1% del lato mediano evita tagli gratis
  const minimo = Math.floor(percentile(el, 50) * 1e6 * 0.01)
  for (let e = 0; e < m; e++) cap[e] = Math.max(Math.floor(el[e] * 1e6 * Math.exp(-q[e] * forza)) + minimo, 1)
  let nd = 0, nf = 0
  for (let i = 0; i < n; i++) {
    const t = regione[i]
    if (dentro[t] && fuori[t]) throw new Error('i due semi si sovrappongono')
    if (dentro[t]) nd++; if (fuori[t]) nf++
  }
  if (!nd || !nf) throw new Error(`semi vuoti nella regione: dentro ${nd}, fuori ${nf} triangoli`)
  const lato = flussoMassimo(n, ea, eb, cap, (i) => dentro[regione[i]] === 1, (i) => fuori[regione[i]] === 1)
  const facce = new Uint8Array(s.nt), bordo: number[] = []
  let k = 0
  for (let i = 0; i < n; i++) if (lato[i]) { facce[regione[i]] = 1; k++ }
  for (let e = 0; e < m; e++) if (lato[ea[e]] !== lato[eb[e]]) bordo.push(q[e])
  const solco = bordo.length ? [10, 50, 90].map((p) => +percentile(bordo, p).toFixed(3)) as [number, number, number] : null
  // senza lati di bordo il pezzo è già staccato dal vicino (gusci separati): niente da guardare
  return { facce, n: k, latiBordo: bordo.length, solco, daGuardare: !!solco && solco[1] < SOLCO_DUBBIO }
}

/**
 * La correzione a due pennellate: la regione è la scatola dei due semi allargata del 4,2% della figura (come la catena).
 * null se il taglio non riesce (semi fuori dalla regione).
 */
export function tagliaInScatola (s: Superficie, dentro: Uint8Array, fuori: Uint8Array): Taglio | null {
  const P = s.punti, lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity], b0 = [...lo], b1 = [...hi]
  for (let v = 0; v < s.nv; v++) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], P[v * 3 + k]); hi[k] = Math.max(hi[k], P[v * 3 + k]) }
  const M = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.042
  const centro = (t: number, k: number) => (P[s.sald[t * 3] * 3 + k] + P[s.sald[t * 3 + 1] * 3 + k] + P[s.sald[t * 3 + 2] * 3 + k]) / 3
  for (let t = 0; t < s.nt; t++) if (dentro[t] || fuori[t]) for (let k = 0; k < 3; k++) { const x = centro(t, k); b0[k] = Math.min(b0[k], x - M); b1[k] = Math.max(b1[k], x + M) }
  const regione: number[] = []
  for (let t = 0; t < s.nt; t++) { let ok = true; for (let k = 0; k < 3 && ok; k++) { const x = centro(t, k); ok = x >= b0[k] && x <= b1[k] } if (ok) regione.push(t) }
  try { return tagliaNelSolco(s, regione, dentro, fuori) } catch { return null }
}

/**
 * Flusso massimo (Dinic) fra la sorgente (legata ai nodi «dentro») e il pozzo (nodi «fuori»); ogni lato vale nei due
 * versi. Torna per ogni nodo 1 se dopo il taglio sta dalla parte della sorgente.
 */
function flussoMassimo (n: number, ea: number[], eb: number[], cap: Float64Array, sorg: (i: number) => boolean, pozzo: (i: number) => boolean): Uint8Array {
  const SO = n, PO = n + 1, NN = n + 2, TANTO = 1e15
  const da: number[] = [], a: number[] = [], c: number[] = []
  const arco = (u: number, v: number, x: number, y: number) => { da.push(u); a.push(v); c.push(x); da.push(v); a.push(u); c.push(y) }
  for (let e = 0; e < ea.length; e++) arco(ea[e], eb[e], cap[e], cap[e])
  for (let i = 0; i < n; i++) { if (sorg(i)) arco(SO, i, TANTO, 0); if (pozzo(i)) arco(i, PO, TANTO, 0) }
  // archi raggruppati per nodo di partenza (forma compatta); l'arco inverso di k è k ^ 1
  const A = da.length, inizio = new Int32Array(NN + 1)
  for (let k = 0; k < A; k++) inizio[da[k] + 1]++
  for (let v = 0; v < NN; v++) inizio[v + 1] += inizio[v]
  const ordine = new Int32Array(A), pos = inizio.slice(0, NN)
  for (let k = 0; k < A; k++) ordine[pos[da[k]]++] = k
  const res = Float64Array.from(c), livello = new Int32Array(NN), it = new Int32Array(NN), coda = new Int32Array(NN)
  const bfs = () => {
    livello.fill(-1); livello[SO] = 0; let t = 0, h = 0; coda[t++] = SO
    while (h < t) {
      const v = coda[h++]
      for (let j = inizio[v]; j < inizio[v + 1]; j++) { const k = ordine[j], w = a[k]; if (res[k] > 0 && livello[w] < 0) { livello[w] = livello[v] + 1; coda[t++] = w } }
    }
    return livello[PO] >= 0
  }
  // ricerca in profondità senza ricorsione: pila di archi dalla sorgente
  const pila = new Int32Array(NN)
  while (bfs()) {
    for (let v = 0; v < NN; v++) it[v] = inizio[v]
    for (;;) {
      let v = SO, h = 0
      while (v !== PO) {
        let avanti = false
        while (it[v] < inizio[v + 1]) {
          const k = ordine[it[v]], w = a[k]
          if (res[k] > 0 && livello[w] === livello[v] + 1) { pila[h++] = k; v = w; avanti = true; break }
          it[v]++
        }
        if (avanti) continue
        if (v === SO) break
        livello[v] = -1; const k = pila[--h]; v = da[k]; it[v]++
      }
      if (v !== PO) break
      let f = Infinity
      for (let i = 0; i < h; i++) f = Math.min(f, res[pila[i]])
      for (let i = 0; i < h; i++) { res[pila[i]] -= f; res[pila[i] ^ 1] += f }
    }
  }
  // dalla parte della sorgente = raggiungibili nel residuo
  const vis = new Uint8Array(NN); let t = 0, h = 0; coda[t++] = SO; vis[SO] = 1
  while (h < t) {
    const v = coda[h++]
    for (let j = inizio[v]; j < inizio[v + 1]; j++) { const k = ordine[j], w = a[k]; if (res[k] > 0 && !vis[w]) { vis[w] = 1; coda[t++] = w } }
  }
  return vis.subarray(0, n)
}

export interface EsitoCatena { tipo: string; n: number; solco: [number, number, number] | null; daGuardare: boolean }

/**
 * La catena dopo la scansione: per ogni tipo di pezzo (non la pelle, non «da classificare») i semi vengono dalla
 * scansione stessa (i triangoli più sicuri del tipo, a gruppi collegati, fino a 4 per tipo); il «fuori» sono gli altri
 * tipi ben visti più il bordo della regione (una scatola attorno al seme). Il taglio corregge la proposta: dentro al
 * taglio il tipo, i triangoli del tipo rimasti fuori prendono il tipo dei vicini. Torna la proposta corretta e gli esiti
 * (quelli con solco basso sono «da guardare»).
 */
export function catenaNelSolco (s: Superficie, p: PezziProposta): { proposta: PezziProposta; esiti: EsitoCatena[]; dubbi: Uint8Array } {
  const nt = p.facce, lab = testoInByte(p.lab, nt).slice(), sic = testoInByte(p.sicurezza, nt), NB = viciniTriangoli(s)
  const DC = p.tipi.indexOf('da_classificare'), PELLE = p.tipi.indexOf('pelle')
  const C = new Float32Array(nt * 3), P = s.punti
  let lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity]
  for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++) {
    const x = (P[s.sald[t * 3] * 3 + k] + P[s.sald[t * 3 + 1] * 3 + k] + P[s.sald[t * 3 + 2] * 3 + k]) / 3
    C[t * 3 + k] = x; lo[k] = Math.min(lo[k], x); hi[k] = Math.max(hi[k], x)
  }
  // margini in proporzione alla figura (la prova: 8 e 2 cm su ~1,9 m)
  const alto = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]), MARGINE = alto * 0.042, BORDO = alto * 0.0105
  const MIN_SEME = Math.max(30, Math.min(800, Math.round(nt * 0.001)))
  const visti: number[] = []
  for (let t = 0; t < nt; t++) if (lab[t] !== NON_VISTO && lab[t] !== DC) visti.push(sic[t])
  const sogliaFuori = percentile(visti, 50)
  const lab0 = testoInByte(p.lab, nt), esiti: EsitoCatena[] = [], dubbi = new Uint8Array(nt), tolto = new Uint8Array(nt).fill(NON_VISTO)
  for (let it = 0; it < p.tipi.length; it++) {
    if (it === DC || it === PELLE) continue
    const suoi: number[] = []
    for (let t = 0; t < nt; t++) if (lab0[t] === it) suoi.push(sic[t])
    if (!suoi.length) continue
    const soglia = percentile(suoi, 60), seme = new Uint8Array(nt)
    for (let t = 0; t < nt; t++) if (lab0[t] === it && sic[t] >= soglia) seme[t] = 1
    // gruppi collegati del seme, i più grandi prima
    const gruppo = new Int32Array(nt).fill(-1), grandezze: number[] = [], coda: number[] = []
    for (let t = 0; t < nt; t++) {
      if (!seme[t] || gruppo[t] >= 0) continue
      const g = grandezze.length; gruppo[t] = g; coda.length = 0; coda.push(t); let k = 0
      while (k < coda.length) { const u = coda[k++]; for (let j = 0; j < 3; j++) { const w = NB[u * 3 + j]; if (w >= 0 && seme[w] && gruppo[w] < 0) { gruppo[w] = g; coda.push(w) } } }
      grandezze.push(coda.length)
    }
    const ordine = grandezze.map((_, g) => g).sort((x, y) => grandezze[y] - grandezze[x]).slice(0, 4)
    for (const g of ordine) {
      if (grandezze[g] < MIN_SEME) break
      const dentro = new Uint8Array(nt), b0 = [Infinity, Infinity, Infinity], b1 = [-Infinity, -Infinity, -Infinity]
      for (let t = 0; t < nt; t++) if (gruppo[t] === g) { dentro[t] = 1; for (let k = 0; k < 3; k++) { b0[k] = Math.min(b0[k], C[t * 3 + k]); b1[k] = Math.max(b1[k], C[t * 3 + k]) } }
      for (let k = 0; k < 3; k++) { b0[k] -= MARGINE; b1[k] += MARGINE }
      const regione: number[] = [], fuori = new Uint8Array(nt)
      for (let t = 0; t < nt; t++) {
        let ok = true, vicino = false
        for (let k = 0; k < 3 && ok; k++) { const x = C[t * 3 + k]; ok = x >= b0[k] && x <= b1[k]; if (x - b0[k] < BORDO || b1[k] - x < BORDO) vicino = true }
        if (!ok) continue
        regione.push(t)
        // il bordo della scatola è «fuori»: chiude le vie d'uscita
        if (!dentro[t] && (vicino || (lab0[t] !== it && lab0[t] !== NON_VISTO && lab0[t] !== DC && sic[t] >= sogliaFuori))) fuori[t] = 1
      }
      let x: Taglio
      try { x = tagliaNelSolco(s, regione, dentro, fuori) } catch { continue }
      for (const t of regione) {
        if (x.facce[t]) { lab[t] = it; if (x.daGuardare) dubbi[t] = 1 } else if (lab[t] === it) { lab[t] = 254; tolto[t] = it }   // da riassegnare, mai al tipo da cui è stato tolto
      }
      esiti.push({ tipo: p.tipi[it], n: x.n, solco: x.solco, daGuardare: x.daGuardare })
    }
  }
  // i triangoli tolti a un tipo prendono il tipo dei vicini, non quello da cui sono stati tolti (al massimo 30 giri;
  // chi resta va in «da classificare», o «mai visto» se la scansione non ha quel tipo)
  for (let giro = 0; giro < 30; giro++) {
    let cambiati = 0, restano = 0
    const prima = lab.slice()
    for (let t = 0; t < nt; t++) {
      if (prima[t] !== 254) continue
      let preso = -1
      for (let j = 0; j < 3 && preso < 0; j++) { const w = NB[t * 3 + j]; if (w >= 0 && prima[w] !== 254 && prima[w] !== tolto[t] && prima[w] !== NON_VISTO) preso = prima[w] }
      if (preso >= 0) { lab[t] = preso; cambiati++ } else restano++
    }
    if (!restano || !cambiati) break
  }
  for (let t = 0; t < nt; t++) if (lab[t] === 254) lab[t] = DC >= 0 ? DC : NON_VISTO
  return { proposta: { ...p, lab: byteInTesto(lab) }, esiti, dubbi }
}

/**
 * Interruttore del taglio nel solco all'apertura (Nico 22/12: nato prima del riconoscitore, oggi peggiora i pezzi):
 * spento di base, si riaccende solo scrivendo «si» nella chiave. Il taglio a mano (✂ Vicino, ✂ Nel solco) e lo
 * script taglio-tutti restano.
 */
export const CHIAVE_TAGLIO_AUTOMATICO = 'banco.taglioNelSolcoAutomatico'
export const taglioAutomaticoAcceso = (valore: string | null | undefined): boolean => valore === 'si'
