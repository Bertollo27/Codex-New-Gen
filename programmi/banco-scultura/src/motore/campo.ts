// IL CAMPO DELLO SCULTORE: distanza firmata su una griglia (di solito 5 mm). Tre strati: la ricetta (volumi di base +
// masse fra attacchi), i ritocchi a pennello (rit) e il totale (tot = fin + rit) da cui esce la superficie.
// Di base il lato destro è lo specchio del sinistro (la griglia ha il nodo x = 0 al centro); «simmetrica: false» calcola tutto.
import { DA_FOTO, type Griglia, type Pennellata, type Ricetta, type Tratto, type V3 } from '../forme/ricetta.ts'
import { dist, len, prepara, smin, type Forma } from './masse.ts'
import { pennella } from './pennelli.ts'
import { ErroreComune } from '../laboratorio/errori.ts'

export class Campo {
  readonly P0: number; readonly LO: V3; readonly NX: number; readonly NY: number; readonly NZ: number; readonly N: number; readonly MEZZO: number
  readonly base: Float32Array; readonly mus: Float32Array; readonly fin: Float32Array; readonly rit: Float32Array; readonly tot: Float32Array
  readonly maschera: Float32Array    // 1 = protetto dai pennelli
  readonly netto: Uint8Array         // celle delle masse «nette»: la passata d'amalgama non le tocca
  copia: Float32Array | null = null  // il campo com'era all'inizio del gesto (tira, maniglia, proboscide, strato)
  private firmaBase = ''
  volume: Float32Array | null = null   // argilla da un modello importato (stessa griglia): fa da base
  volumeNome = ''
  private sim = true                 // ricetta simmetrica: si calcola il lato sinistro e il destro è lo specchio

  constructor (g: Griglia) {
    const [nx, ny, nz] = g.n, mezzo = -g.lo[0] / g.passo
    if (![nx, ny, nz].every((v) => Number.isInteger(v) && v >= 8 && v <= 400) || !(g.passo > 0.001 && g.passo < 0.1)) throw new ErroreComune('Griglia fuori misura', 'BS-0002')
    if (Math.abs(mezzo - Math.round(mezzo)) > 1e-6 || Math.round(mezzo) * 2 + 1 !== nx) throw new ErroreComune('La griglia deve avere x = 0 nel nodo centrale (serve per lo specchio)', 'BS-0002')
    this.P0 = g.passo; this.LO = g.lo; this.NX = nx; this.NY = ny; this.NZ = nz; this.N = nx * ny * nz; this.MEZZO = Math.round(mezzo)
    const f = () => new Float32Array(this.N)
    this.base = f(); this.mus = f(); this.fin = f(); this.rit = f(); this.tot = f(); this.maschera = f(); this.netto = new Uint8Array(this.N)
  }

  at (i: number, j: number, k: number) { return i + this.NX * (j + this.NY * k) }
  X (i: number) { return this.LO[0] + i * this.P0 }
  Y (j: number) { return this.LO[1] + j * this.P0 }
  Z (k: number) { return this.LO[2] + k * this.P0 }

  /** Scatola (indici, solo lato sinistro) oltre la quale la massa non sposta la superficie più di mezzo millimetro. */
  private scatolaMassa (q: Forma, k: number): number[] {
    let lo: number[], hi: number[]
    if (q.caps) { const m = q.r + 2 * k + 2 * this.P0; lo = [0, 1, 2].map((i) => Math.min(q.A[i], q.B[i]) - m); hi = [0, 1, 2].map((i) => Math.max(q.A[i], q.B[i]) + m) } else {
      const mr = Math.min(...q.R), marg = q.R.map((r) => Math.min(0.06, r * Math.max(0.012, 2 * k) / mr) + this.P0)
      const est = [0, 1, 2].map((i) => q.S.reduce((s, col, j) => s + Math.abs(col[i]) * (q.R[j] + marg[j]), 0))
      lo = q.C.map((c, i) => c - est[i]); hi = q.C.map((c, i) => c + est[i])
    }
    const g = (v: number, a: number) => Math.round((v - this.LO[a]) / this.P0)
    return [this.sim ? Math.max(this.MEZZO, g(Math.max(0, lo[0]), 0)) : Math.max(0, g(lo[0], 0)), Math.min(this.NX - 1, g(hi[0], 0)), Math.max(0, g(lo[1], 1)), Math.min(this.NY - 1, g(hi[1], 1)), Math.max(0, g(lo[2], 2)), Math.min(this.NZ - 1, g(hi[2], 2))]
  }

  private stampa (campo: Float32Array, q: Forma, k: number) {
    const [i0, i1, j0, j1, k0, k1] = this.scatolaMassa(q, k)
    for (let kk = k0; kk <= k1; kk++) {
      const z = this.Z(kk)
      for (let j = j0; j <= j1; j++) { const y = this.Y(j); let p = this.at(i0, j, kk); for (let i = i0; i <= i1; i++, p++) campo[p] = smin(campo[p], dist(q, this.X(i), y, z), k) }
    }
  }

  /** Rifà il campo della ricetta (fin) e il totale con i ritocchi che ci sono. La base si tiene finché non cambia. */
  calcola (r: Ricetta): void {
    const sim = r.simmetrica !== false
    if (sim !== this.sim) { this.sim = sim; this.firmaBase = '' }
    const fb = JSON.stringify(r.base) + (r.volume ? '|' + r.volume.file + (this.volume ? '' : '?') : '')
    if (fb !== this.firmaBase) {
      if (r.volume && this.volume) this.base.set(this.volume); else this.base.fill(1)
      for (const m of r.base) this.stampa(this.base, prepara(m), m.k ?? 0.04); this.firmaBase = fb
    }
    this.mus.fill(1); this.segnaNette(r)
    for (const m of r.masse) if (!m.spenta) this.stampa(this.mus, prepara(m), m.k ?? 0.005)
    const K = r.raccordo ?? 0.02, tagli = r.tagli ?? []
    for (let kk = 0; kk < this.NZ; kk++) {
      const z = this.Z(kk)
      for (let j = 0; j < this.NY; j++) {
        const i0 = sim ? this.MEZZO : 0
        let p = this.at(i0, j, kk)
        for (let i = i0; i < this.NX; i++, p++) {
          let d = this.mus[p] >= 1 ? this.base[p] : smin(this.base[p], this.mus[p], K)
          const x = this.X(i)
          for (const t of tagli) {
            if (t.oltreX != null && !(x > t.oltreX + 1e-9)) continue
            const c = t.tipo === 'sotto' ? t.z - z : z - t.z
            if (d < c) d = c
          }
          this.fin[p] = d; if (sim) this.fin[this.at(2 * this.MEZZO - i, j, kk)] = d
        }
      }
    }
    if (r.argilla?.passate) this.passataAmalgama(r.argilla.passate, r.argilla.forza)
    for (let p = 0; p < this.N; p++) this.tot[p] = this.fin[p] + this.rit[p]
  }

  private segnaNette (r: Ricetta) {
    this.netto.fill(0)
    for (const m of r.masse) {
      if (!m.netta || m.spenta) continue
      const q = prepara(m), [i0, i1, j0, j1, k0, k1] = this.scatolaMassa(q, 0.005)
      for (let k = k0; k <= k1; k++) for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        if (dist(q, this.X(i), this.Y(j), this.Z(k)) < 0.006) { this.netto[this.at(i, j, k)] = 1; if (this.sim) this.netto[this.at(2 * this.MEZZO - i, j, k)] = 1 }
      }
    }
  }

  /** Passata d'amalgama dello scultore (regola di Nico 21/12): liscia i passaggi vicino alla superficie, non le masse nette. */
  private passataAmalgama (passate: number, forza: number) {
    const sy = this.NX, sz = this.NX * this.NY, fascia = 0.015, tmp = new Float32Array(this.N)
    for (let g = 0; g < passate; g++) {
      tmp.set(this.fin)
      for (let k = 1; k < this.NZ - 1; k++) {
        for (let j = 1; j < this.NY - 1; j++) {
          let p = this.at(1, j, k)
          for (let i = 1; i < this.NX - 1; i++, p++) {
            const v = tmp[p]; if (v > fascia || v < -fascia || this.netto[p]) continue
            const m = (tmp[p - 1] + tmp[p + 1] + tmp[p - sy] + tmp[p + sy] + tmp[p - sz] + tmp[p + sz] + 2 * v) / 8
            this.fin[p] = v + (m - v) * forza
          }
        }
      }
    }
  }

  /** Valore di un campo in un punto qualunque (trilineare). */
  campione (c: Float32Array, x: number, y: number, z: number): number {
    let gx = (x - this.LO[0]) / this.P0, gy = (y - this.LO[1]) / this.P0, gz = (z - this.LO[2]) / this.P0
    gx = Math.max(0, Math.min(this.NX - 1.001, gx)); gy = Math.max(0, Math.min(this.NY - 1.001, gy)); gz = Math.max(0, Math.min(this.NZ - 1.001, gz))
    const i = gx | 0, j = gy | 0, k = gz | 0, fx = gx - i, fy = gy - j, fz = gz - k, p = this.at(i, j, k), sy = this.NX, sz = this.NX * this.NY
    const l = (a: number, b: number, t: number) => a + (b - a) * t
    return l(l(l(c[p], c[p + 1], fx), l(c[p + sy], c[p + 1 + sy], fx), fy), l(l(c[p + sz], c[p + 1 + sz], fx), l(c[p + sy + sz], c[p + 1 + sy + sz], fx), fy), fz)
  }

  /** Scatola di indici attorno a un punto con raggio r. */
  zona (p: V3, r: number): number[] {
    const c = [0, 1, 2].map((a) => (p[a] - this.LO[a]) / this.P0), g = Math.ceil(r / this.P0) + 1
    return [Math.max(1, Math.floor(c[0] - g)), Math.min(this.NX - 2, Math.ceil(c[0] + g)), Math.max(1, Math.floor(c[1] - g)), Math.min(this.NY - 2, Math.ceil(c[1] + g)), Math.max(1, Math.floor(c[2] - g)), Math.min(this.NZ - 2, Math.ceil(c[2] + g))]
  }
  /** Scatola che contiene una zona dipinta, il suo bordo sfumato e la corsa. */
  zonaDi (d: Pennellata): number[] {
    const m = d.r * (d.sf ?? 1) + (d.v ? len(d.v) : 0), zz = d.zona!
    const lo = [0, 1, 2].map((i) => Math.min(...zz.map((q) => q[i])) - m), hi = [0, 1, 2].map((i) => Math.max(...zz.map((q) => q[i])) + m)
    const g = (v: number, a: number) => (v - this.LO[a]) / this.P0
    return [Math.max(1, Math.floor(g(lo[0], 0))), Math.min(this.NX - 2, Math.ceil(g(hi[0], 0))), Math.max(1, Math.floor(g(lo[1], 1))), Math.min(this.NY - 2, Math.ceil(g(hi[1], 1))), Math.max(1, Math.floor(g(lo[2], 2))), Math.min(this.NZ - 2, Math.ceil(g(hi[2], 2)))]
  }

  fotografa () { this.copia = this.tot.slice() }
  pennellata (d: Pennellata) { pennella(this, d) }
  azzeraRitocchi () { this.rit.fill(0); this.maschera.fill(0); this.tot.set(this.fin) }

  /** Rigioca i tratti salvati, nello stesso ordine e con la stessa foto per tratto che c'era dal vivo. */
  rigioca (tratti: Tratto[]) {
    for (const tr of tratti) {
      if (tr.some((d) => DA_FOTO.has(d.t))) this.fotografa()
      for (const d of tr) this.pennellata(d)
    }
  }
}

/** Lo specchio di una pennellata sull'altro lato (x → −x). */
export function specchio (d: Pennellata): Pennellata {
  const s = structuredClone(d), f = (v?: V3) => { if (v) v[0] *= -1 }
  f(s.p); f(s.n); f(s.dir); f(s.v); f(s.q); s.zona?.forEach(f)
  return s
}
