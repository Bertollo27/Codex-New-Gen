// ANNULLA E RIPETI di una pagina (kit comune, Immer con le patch). Ogni modifica tiene solo la differenza e la sua
// inversa, non una copia di tutto, con un tetto di passi. Vale per lo stato che vive nella pagina (una bozza, la
// disposizione dei pannelli, un disegno non ancora mandato): quello che è già nel server lo annulla il server, che è
// l'unico giudice (docs/schede/nucleo-motori.md).

import { applyPatches, enablePatches, produceWithPatches, type Draft, type Patch } from 'immer'

enablePatches()

export class Storia<T extends object> {
  private indietro: { fai: Patch[]; disfa: Patch[] }[] = []
  private avanti: { fai: Patch[]; disfa: Patch[] }[] = []
  constructor(public stato: T, private tetto = 50) {}

  /** Cambia lo stato con una funzione che modifica la bozza; restituisce lo stato nuovo. */
  cambia(ricetta: (bozza: Draft<T>) => void): T {
    const [nuovo, fai, disfa] = produceWithPatches(this.stato, ricetta)
    if (!fai.length) return this.stato
    this.indietro.push({ fai, disfa }); if (this.indietro.length > this.tetto) this.indietro.shift()
    this.avanti = []
    return (this.stato = nuovo as T)
  }
  annulla(): T { const p = this.indietro.pop(); if (p) { this.avanti.push(p); this.stato = applyPatches(this.stato, p.disfa) as T } return this.stato }
  ripeti(): T { const p = this.avanti.pop(); if (p) { this.indietro.push(p); this.stato = applyPatches(this.stato, p.fai) as T } return this.stato }
  get puoAnnullare() { return this.indietro.length > 0 }
  get puoRipetere() { return this.avanti.length > 0 }
}
