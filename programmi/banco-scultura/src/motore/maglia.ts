// SCOLPIRE UN MODELLO IMPORTATO DIRETTAMENTE (Nico 21/12: «i tool non modificano ma fanno ruotare il modello»): gli
// stessi pennelli dell'argilla, ma sui vertici della maglia del modello, senza farne prima argilla. Niente three qui:
// posizioni e indici sono array semplici, così le prove girano in Node e Claude può usarlo per script.
// I vertici doppi (cuciture delle UV, spigoli duri) si saldano: si muovono insieme e la maglia non si strappa.
import type { Pennellata, V3 } from '../forme/ricetta.ts'

/** Pennellate che sui vertici non hanno senso (cambiano la forma della maglia, non la sua superficie). */
export const SOLO_ARGILLA: ReadonlySet<string> = new Set(['proboscide'])

const K = 2048 // celle per lato nella chiave della griglia di ricerca
const chiave = (i: number, j: number, k: number) => ((i + 1024) * K + (j + 1024)) * K + (k + 1024)

export class Maglia {
  readonly canon: Uint32Array        // vertice originale → vertice saldato
  readonly n: number                 // vertici saldati
  readonly pos: Float32Array         // posizioni saldate
  readonly nor: Float32Array         // normali saldate
  readonly maschera: Float32Array    // 1 = protetto
  private readonly membriA: Uint32Array; private readonly membri: Uint32Array   // saldato → originali
  private readonly tri: Uint32Array
  private readonly vtA: Uint32Array; private readonly vt: Uint32Array           // saldato → triangoli
  private readonly vvA: Uint32Array; private readonly vv: Uint32Array           // saldato → vicini
  private cella = 0.01
  private griglia = new Map<number, number[]>()
  private derivaMax = 0              // quanto si è mosso al più un vertice dall'ultima griglia
  private foto: Float32Array | null = null
  private tocchi: Map<number, [number, number, number]> | null = null   // il gesto in corso: com'erano i vertici toccati
  private ultimiTira: number[] = []
  readonly diagonale: number
  private segno = 1                  // −1 se i triangoli del file girano al contrario (fuori = dove dicono le sue normali)

  /** normaliFile: le normali del file, se ci sono: dicono da che parte è «fuori» quando i triangoli girano al contrario. */
  constructor (posizioni: ArrayLike<number>, indice: ArrayLike<number> | null, normaliFile?: ArrayLike<number>) {
    const nv = posizioni.length / 3
    let lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity]
    for (let v = 0; v < nv; v++) for (let a = 0; a < 3; a++) { const x = posizioni[3 * v + a]; if (x < lo[a]) lo[a] = x; if (x > hi[a]) hi[a] = x }
    this.diagonale = Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) || 1
    // saldatura: stessa posizione (a un milionesimo della diagonale) = stesso vertice
    const q = this.diagonale * 1e-6, mappa = new Map<string, number>(), canon = new Uint32Array(nv), pp: number[] = []
    for (let v = 0; v < nv; v++) {
      const x = posizioni[3 * v], y = posizioni[3 * v + 1], z = posizioni[3 * v + 2], k = `${Math.round(x / q)},${Math.round(y / q)},${Math.round(z / q)}`
      let c = mappa.get(k); if (c === undefined) { c = pp.length / 3; mappa.set(k, c); pp.push(x, y, z) }
      canon[v] = c
    }
    this.canon = canon; this.n = pp.length / 3; this.pos = Float32Array.from(pp); this.nor = new Float32Array(this.n * 3); this.maschera = new Float32Array(this.n)
    ;[this.membriA, this.membri] = csr(this.n, nv, (f) => { for (let v = 0; v < nv; v++) f(canon[v], v) })
    const nt = indice ? indice.length / 3 : nv / 3, tri = new Uint32Array(nt * 3)
    for (let t = 0; t < nt * 3; t++) tri[t] = canon[indice ? indice[t] : t]
    this.tri = tri
    ;[this.vtA, this.vt] = csr(this.n, nt * 3, (f) => { for (let t = 0; t < nt; t++) for (let a = 0; a < 3; a++) f(tri[3 * t + a], t) })
    const vic: Set<number>[] = Array.from({ length: this.n }, () => new Set<number>())
    for (let t = 0; t < nt; t++) for (let a = 0; a < 3; a++) { const u = tri[3 * t + a], w = tri[3 * t + (a + 1) % 3]; if (u !== w) { vic[u].add(w); vic[w].add(u) } }
    ;[this.vvA, this.vv] = csr(this.n, vic.reduce((s, x) => s + x.size, 0), (f) => vic.forEach((s, c) => s.forEach((w) => f(c, w))))
    this.normali(null)
    if (normaliFile && normaliFile.length === posizioni.length) {
      let d = 0; for (let v = 0; v < nv; v++) { const c = canon[v]; d += this.nor[3 * c] * normaliFile[3 * v] + this.nor[3 * c + 1] * normaliFile[3 * v + 1] + this.nor[3 * c + 2] * normaliFile[3 * v + 2] }
      if (d < 0) { this.segno = -1; this.normali(null) }
    }
    this.rifaiGriglia(this.diagonale / 60)
  }

  /** La griglia per trovare in fretta i vertici vicini al pennello. */
  rifaiGriglia (cella = this.cella) {
    this.cella = cella; this.griglia.clear(); this.derivaMax = 0
    const p = this.pos
    for (let c = 0; c < this.n; c++) {
      const k = chiave(Math.floor(p[3 * c] / cella), Math.floor(p[3 * c + 1] / cella), Math.floor(p[3 * c + 2] / cella))
      const l = this.griglia.get(k); if (l) l.push(c); else this.griglia.set(k, [c])
    }
  }
  /** I vertici entro r da p (posizioni del momento). */
  vicini (p: ArrayLike<number>, r: number, da: Float32Array = this.pos): number[] {
    const rr = r + this.derivaMax, s = this.cella, out: number[] = []
    const i0 = Math.floor((p[0] - rr) / s), i1 = Math.floor((p[0] + rr) / s), j0 = Math.floor((p[1] - rr) / s), j1 = Math.floor((p[1] + rr) / s), k0 = Math.floor((p[2] - rr) / s), k1 = Math.floor((p[2] + rr) / s)
    for (let i = i0; i <= i1; i++) for (let j = j0; j <= j1; j++) for (let k = k0; k <= k1; k++) {
      const l = this.griglia.get(chiave(i, j, k)); if (!l) continue
      for (const c of l) if (Math.hypot(da[3 * c] - p[0], da[3 * c + 1] - p[1], da[3 * c + 2] - p[2]) <= r) out.push(c)
    }
    return out
  }

  /** Comincia un gesto: si ricorda com'era la maglia (per «Tira», «Stira», l'estrusore e per annullare). */
  inizia () { this.foto = this.pos.slice(0); this.tocchi = new Map(); this.ultimiTira = [] }
  /** Finisce il gesto: restituisce cosa serve per annullarlo (o null se non ha cambiato niente). */
  finisci (): Map<number, [number, number, number]> | null {
    const t = this.tocchi; this.tocchi = null; this.foto = null; this.ultimiTira = []
    this.rifaiGriglia()
    return t && t.size ? t : null
  }
  /** Rimette com'erano i vertici di un gesto; restituisce quelli cambiati. */
  annulla (t: Map<number, [number, number, number]>): number[] {
    const cc = [...t.keys()]
    for (const [c, v] of t) { this.pos[3 * c] = v[0]; this.pos[3 * c + 1] = v[1]; this.pos[3 * c + 2] = v[2] }
    this.normali(cc); this.rifaiGriglia(); return cc
  }

  /** «Tira», la maniglia e l'estrusore mostrano il gesto intero a ogni movimento: prima si torna alla foto di inizio
   *  gesto, poi si rimettono tutte le pennellate del tratto (anche quella dello specchio, che si somma). */
  ripristina (): number[] {
    const F = this.foto, cc = this.ultimiTira; if (!F) return []
    for (const c of cc) { this.pos[3 * c] = F[3 * c]; this.pos[3 * c + 1] = F[3 * c + 1]; this.pos[3 * c + 2] = F[3 * c + 2] }
    this.ultimiTira = []; if (cc.length) this.normali(cc)
    return cc
  }

  private ricorda (c: number) { if (this.tocchi && !this.tocchi.has(c)) this.tocchi.set(c, [this.pos[3 * c], this.pos[3 * c + 1], this.pos[3 * c + 2]]) }

  /**
   * Una pennellata in coordinate del modello. passo = di quanto si muove la superficie in una pennellata a forza 1
   * (5 mm nel mondo, come la griglia dell'argilla). Restituisce i vertici saldati cambiati.
   */
  pennella (d: Pennellata, passo: number): number[] {
    if (SOLO_ARGILLA.has(d.t)) return []
    if (d.t === 'maschera-tutta') { if (d.modo === 'svuota') this.maschera.fill(0); else for (let c = 0; c < this.n; c++) this.maschera[c] = 1 - this.maschera[c]; return [] }
    const R = d.r, f = d.f, P = this.pos, N = this.nor
    const libero = d.t === 'tira' || d.t === 'maniglia'
    if (libero && !this.foto) this.inizia()
    const base = libero ? this.foto! : P
    const ids = d.zona ? [...new Set(d.zona.flatMap((q) => this.vicini(q, R * (d.sf ?? 1), base)))] : this.vicini(d.p, R, base)
    if (libero) this.ultimiTira = [...new Set([...this.ultimiTira, ...ids])]
    const vecchi = d.t === 'liscia' || d.t === 'amalgama' ? new Map(ids.map((c) => [c, this.media(c)] as const)) : null
    const piano = d.n ?? this.normaleMedia(ids)
    const cambiati: number[] = []
    for (const c of ids) {
      const x = base[3 * c], y = base[3 * c + 1], z = base[3 * c + 2], dx = x - d.p[0], dy = y - d.p[1], dz = z - d.p[2], rr = Math.hypot(dx, dy, dz)
      const w0 = Math.max(0, 1 - (rr / R) ** 2)
      const w = (d.pr === 'netto' ? Math.max(0, 1 - (rr / R) ** 6) : d.pr === 'lineare' ? Math.max(0, 1 - rr / R) : w0 * w0) * (1 - this.maschera[c])
      if (d.t === 'maschera') { this.maschera[c] = d.modo === 'togli' ? Math.max(0, this.maschera[c] - f * w0 * w0 * 2) : Math.min(1, this.maschera[c] + f * w0 * w0 * 2); continue }
      const nx = N[3 * c], ny = N[3 * c + 1], nz = N[3 * c + 2]
      let mx = 0, my = 0, mz = 0
      switch (d.t) {
        case 'gonfia': case 'sgonfia': { const s = (d.t === 'gonfia' ? 1 : -1) * f * passo * w; mx = nx * s; my = ny * s; mz = nz * s; break }
        case 'solco': { const t = Math.max(0, 1 - rr / (R * (d.l ?? 0.45))), s = -f * passo * 0.9 * t * t * (1 - this.maschera[c]); mx = nx * s; my = ny * s; mz = nz * s; break }
        case 'spigolo': { // pizzica verso il centro lungo il piano della superficie
          const pl = dx * piano[0] + dy * piano[1] + dz * piano[2], pz = (d.pz ?? 0.25) * f * w
          mx = -(dx - pl * piano[0]) * pz; my = -(dy - pl * piano[1]) * pz; mz = -(dz - pl * piano[2]) * pz; break
        }
        case 'liscia': case 'amalgama': {
          const m = vecchi!.get(c)!, lx = m[0] - x, ly = m[1] - y, lz = m[2] - z
          if (d.t === 'liscia') { const k = Math.min(1, f * 1.2) * w; mx = lx * k; my = ly * k; mz = lz * k } else if (lx * nx + ly * ny + lz * nz > 0) {
            const k = Math.min(1, f * 1.5) * w; mx = lx * k; my = ly * k; mz = lz * k // riempie i passaggi (la media sta fuori), non abbassa i rilievi
          }
          break
        }
        case 'stendi': { // spatola: porta avanti la superficie nella direzione del passaggio, con un tetto per passata
          const dir = d.dir!, s = Math.min((d.passo ?? 0) * 0.6, 0.45 * passo * 2) * w * Math.min(1, f * 1.5); mx = dir[0] * s; my = dir[1] * s; mz = dir[2] * s; break
        }
        case 'appiattisci': case 'argilla': case 'taglio': {
          const sp = d.t === 'argilla' ? (d.s ?? 3) / 1000 * f * (passo / 0.005) : d.t === 'taglio' ? -(d.prof ?? 0) / 1000 * (passo / 0.005) : 0
          const h = dx * piano[0] + dy * piano[1] + dz * piano[2] - sp
          if ((d.t === 'argilla' && h >= 0) || (d.t === 'taglio' && h <= 0)) break
          const k = -h * Math.min(1, f * (d.t === 'taglio' ? 1.5 : 0.6)) * w; mx = piano[0] * k; my = piano[1] * k; mz = piano[2] * k; break
        }
        case 'strato': { // alza di uno spessore fisso dalla superficie di inizio gesto: ripassando non cresce oltre
          const F = this.foto ?? P, s = (d.s ?? 3) / 1000 * (passo / 0.005), su = (P[3 * c] - F[3 * c]) * nx + (P[3 * c + 1] - F[3 * c + 1]) * ny + (P[3 * c + 2] - F[3 * c + 2]) * nz
          const k = Math.max(0, s * w - su) * Math.min(1, f * 1.5); mx = nx * k; my = ny * k; mz = nz * k; break
        }
        case 'tira': case 'maniglia': {
          const ww = d.t === 'tira' ? w : pesoZona(d, x, y, z) * (1 - this.maschera[c]), v = d.v!
          this.ricorda(c); P[3 * c] += v[0] * ww; P[3 * c + 1] += v[1] * ww; P[3 * c + 2] += v[2] * ww
          cambiati.push(c); continue
        }
      }
      if (!mx && !my && !mz) continue
      this.ricorda(c)
      P[3 * c] += mx; P[3 * c + 1] += my; P[3 * c + 2] += mz
      this.derivaMax = Math.max(this.derivaMax, Math.hypot(mx, my, mz))
      cambiati.push(c)
    }
    if (libero) { const gia = new Set(cambiati); for (const c of this.ultimiTira) if (!gia.has(c)) cambiati.push(c); this.derivaMax = Math.max(this.derivaMax, Math.hypot(...(d.v ?? [0, 0, 0]))) }
    if (cambiati.length) this.normali(cambiati)
    return cambiati
  }

  private media (c: number): V3 {
    const a = this.vvA[c], b = this.vvA[c + 1], P = this.pos; if (a === b) return [P[3 * c], P[3 * c + 1], P[3 * c + 2]]
    let x = 0, y = 0, z = 0
    for (let i = a; i < b; i++) { const w = this.vv[i]; x += P[3 * w]; y += P[3 * w + 1]; z += P[3 * w + 2] }
    const n = b - a; return [x / n, y / n, z / n]
  }
  private normaleMedia (ids: number[]): V3 {
    let x = 0, y = 0, z = 0; for (const c of ids) { x += this.nor[3 * c]; y += this.nor[3 * c + 1]; z += this.nor[3 * c + 2] }
    const l = Math.hypot(x, y, z) || 1; return [x / l, y / l, z / l]
  }

  /** Rifà le normali (tutte, o dei vertici cambiati e dei loro vicini). */
  normali (cambiati: number[] | null) {
    const P = this.pos, N = this.nor, tri = this.tri
    let quali: Iterable<number>
    if (!cambiati) quali = { [Symbol.iterator]: function * (this: Maglia) { for (let c = 0; c < this.n; c++) yield c }.bind(this) }
    else { const s = new Set(cambiati); for (const c of cambiati) for (let i = this.vvA[c]; i < this.vvA[c + 1]; i++) s.add(this.vv[i]); quali = s }
    for (const c of quali) {
      let x = 0, y = 0, z = 0
      for (let i = this.vtA[c]; i < this.vtA[c + 1]; i++) {
        const t = this.vt[i], a = tri[3 * t], b = tri[3 * t + 1], e = tri[3 * t + 2]
        const ux = P[3 * b] - P[3 * a], uy = P[3 * b + 1] - P[3 * a + 1], uz = P[3 * b + 2] - P[3 * a + 2], vx = P[3 * e] - P[3 * a], vy = P[3 * e + 1] - P[3 * a + 1], vz = P[3 * e + 2] - P[3 * a + 2]
        x += uy * vz - uz * vy; y += uz * vx - ux * vz; z += ux * vy - uy * vx // area per normale
      }
      const l = (Math.hypot(x, y, z) || 1) * this.segno; N[3 * c] = x / l; N[3 * c + 1] = y / l; N[3 * c + 2] = z / l
    }
    if (cambiati) this.ultimeNormali = quali as Set<number>
  }
  /** I vertici saldati di cui l'ultima pennellata ha cambiato la normale (cambiati e vicini). */
  ultimeNormali: Set<number> = new Set()

  /** Riporta le posizioni e le normali saldate sui vertici originali (nelle geometrie di three). */
  scrivi (posizioni: Float32Array, normali: Float32Array | null, quali: Iterable<number>) {
    for (const c of quali) for (let i = this.membriA[c]; i < this.membriA[c + 1]; i++) {
      const v = this.membri[i]
      posizioni[3 * v] = this.pos[3 * c]; posizioni[3 * v + 1] = this.pos[3 * c + 1]; posizioni[3 * v + 2] = this.pos[3 * c + 2]
      if (normali) { normali[3 * v] = this.nor[3 * c]; normali[3 * v + 1] = this.nor[3 * c + 1]; normali[3 * v + 2] = this.nor[3 * c + 2] }
    }
  }
}

function pesoZona (d: Pennellata, x: number, y: number, z: number): number {
  let best = 0; const rz = d.r * (d.sf ?? 1)
  for (const q of d.zona!) { const rr = Math.hypot(x - q[0], y - q[1], z - q[2]); if (rr < rz) { const w0 = 1 - (rr / rz) ** 2; if (w0 * w0 > best) best = w0 * w0 } }
  return best
}

/** Liste compresse: per ogni chiave 0..n-1 i suoi valori, in due array (inizi e valori). */
function csr (n: number, tot: number, giro: (f: (k: number, v: number) => void) => void): [Uint32Array, Uint32Array] {
  const conta = new Uint32Array(n + 1); giro((k) => { conta[k + 1]++ })
  for (let i = 0; i < n; i++) conta[i + 1] += conta[i]
  const vals = new Uint32Array(tot), pos = conta.slice(0, n); giro((k, v) => { vals[pos[k]++] = v })
  return [conta, vals]
}
