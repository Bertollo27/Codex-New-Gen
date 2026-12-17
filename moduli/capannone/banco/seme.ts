// IL SEME DEL BANCO (capannone dei motori, Nico 17/12/2026). Stesso dado della demo dei semi controllati (thread
// «Studiare i semi controllati in tutto NG»), così quando il Dado del Codex arriva nel core il banco cambia solo
// l'import: H = FNV-1a a 32 bit sul testo, figlio(seme, codice) = H(seme/codice), numeri da splitmix32.
// Il seme si ricava sempre da un codice fisso (P-0001, F-0003…), mai dal nome o dalla posizione.

/** FNV-1a a 32 bit sul testo: l'impronta di base di semi e stati. */
export function impronta(testo: string): number {
  let h = 0x811c9dc5
  for (let i = 0; i < testo.length; i++) {
    h ^= testo.charCodeAt(i)
    h = Math.imul(h, 0x01000193) >>> 0
  }
  return h >>> 0
}

/** Il seme figlio di un dettaglio: cambiare un dettaglio non cambia gli altri. */
export const figlio = (seme: number, codice: string): number => impronta(`${seme}/${codice}`)

/** Il seme di «Rimescola»: il prossimo della stessa catena. */
export const prossimo = (seme: number): number => impronta(`${seme}+`)

/** Il codice del mondo da condividere: «NG-» e il seme in base 36. */
export const codiceDelMondo = (seme: number): string => `NG-${seme.toString(36).toUpperCase()}`

export interface Dado {
  /** Un numero fra 0 (compreso) e 1 (escluso). */
  numero(): number
  /** Un intero fra da e a, compresi. */
  intero(da: number, a: number): number
  /** Un elemento a caso, oppure pesato se ci sono i pesi. */
  scegli<T>(voci: readonly T[], pesi?: readonly number[]): T
}

/** Il dado di un seme: splitmix32, veloce e uguale su ogni macchina. */
export function dado(seme: number): Dado {
  let s = seme >>> 0
  const numero = (): number => {
    s = (s + 0x9e3779b9) >>> 0
    let z = s
    z = Math.imul(z ^ (z >>> 16), 0x85ebca6b) >>> 0
    z = Math.imul(z ^ (z >>> 13), 0xc2b2ae35) >>> 0
    return ((z ^ (z >>> 16)) >>> 0) / 0x1_0000_0000
  }
  return {
    numero,
    intero: (da, a) => da + Math.floor(numero() * (a - da + 1)),
    scegli: (voci, pesi) => {
      if (!voci.length) throw new Error('Niente da scegliere')
      if (!pesi) return voci[Math.floor(numero() * voci.length)]
      const tot = pesi.reduce((x, y) => x + y, 0)
      let r = numero() * tot
      for (let i = 0; i < voci.length; i++) { r -= pesi[i]; if (r < 0) return voci[i] }
      return voci[voci.length - 1]
    },
  }
}
