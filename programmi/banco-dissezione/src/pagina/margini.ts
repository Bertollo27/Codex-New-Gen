// I MARGINI NELLA PAGINA: le pieghe della forma si calcolano una volta per modello e si salvano (voce «pieghe»);
// i margini si rifanno da pieghe, famiglie di pattern e colori ogni volta che le famiglie cambiano (un attimo).
// I conti stanno in src/colore/margini.ts; qui solo chi tiene cosa e il salvataggio.
import { byteInTesto, testoInByte } from '../colore/bitset.ts'
import type { PiegheSalvate } from '../colore/forme.ts'
import { PIEGA, daByte, inByte, margini, pieghe } from '../colore/margini.ts'
import type { Superficie } from '../colore/superficie.ts'
import type { StatoCatena } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'

type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>

export class MarginiPagina {
  private salvate: PiegheSalvate | null = null
  private G: Float32Array | null = null
  private fam: Uint8Array | null = null
  /** i margini di ogni punto (0 = libero), null finché la superficie non è pronta */
  M: Uint8Array | null = null
  suCatena: (c: StatoCatena[]) => void = () => {}
  /** da quale piega (gradi) la forma fa margine: base quella del cantiere, Nico la abbassa (impostazione del programma) */
  gradi = Number(localStorage.getItem('banco.sogliaPiega')) || Math.round(PIEGA * 180 / Math.PI)
  private chiama: Chiama

  constructor (chiama: Chiama) { this.chiama = chiama }

  /** Un modello nuovo: le pieghe salvate (o null). */
  carica (salvate: PiegheSalvate | null) { this.salvate = salvate?.formato === 'pieghe-banco/1' ? salvate : null; this.G = null; this.fam = null; this.M = null }

  /** La superficie è pronta: pieghe dal fascicolo se sono di questi punti, altrimenti calcolate e salvate. */
  prepara (s: Superficie, L: Float32Array, codice: string) {
    const p = this.salvate
    if (p && p.triangoli === s.nt && p.punti === s.nv) this.G = daByte(testoInByte(p.valori, p.punti))
    else {
      const t0 = performance.now(), b = inByte(pieghe(s)); this.G = daByte(b)
      console.info(`Margini: pieghe di ${s.nv} punti in ${Math.round(performance.now() - t0)} ms`)
      const pieghe_: PiegheSalvate = { formato: 'pieghe-banco/1', triangoli: s.nt, punti: s.nv, valori: byteInTesto(b) }
      this.salvate = pieghe_; void this.salva(codice, pieghe_)
    }
    this.rifai(s, L)
  }

  /** Le famiglie sono cambiate (trovate, unite, divise, una zona registrata): i margini si rifanno. */
  famiglie (fam: Uint8Array | null, s: Superficie | null, L: Float32Array | null) { this.fam = fam; if (s && L && this.G) this.rifai(s, L) }

  /** Nuova soglia delle pieghe: si ricorda e i margini si rifanno. */
  soglia (gradi: number, s: Superficie | null, L: Float32Array | null) { this.gradi = gradi; localStorage.setItem('banco.sogliaPiega', String(gradi)); if (s && L && this.G) this.rifai(s, L) }

  private rifai (s: Superficie, L: Float32Array) {
    const t0 = performance.now(); this.M = margini(s, { fam: this.fam, lab: L, piega: this.G, soglia: this.gradi * Math.PI / 180 })
    console.info(`Margini: rifatti in ${Math.round(performance.now() - t0)} ms`)
  }

  private async salva (codice: string, pieghe: PiegheSalvate) {
    if (!(await this.chiama(() => window.banco.azione('banco.pieghe', { codice, pieghe })))) return
    const c = await this.chiama(() => window.banco.azione<StatoCatena[]>('banco.catena', { codice }))
    if (c) this.suCatena(c)
  }
}
