// Le forme del pannello e la parola del cursore: senza Node, le usa anche la pagina.
export interface Etichetta { fino: number; testo: string }
export interface Cursore { id: string; titolo: string; min: number; max: number; passo: number; predefinito: number; descrizione?: string; gruppo?: string; etichette?: Etichetta[] }
export interface Pannello { cursori: Cursore[]; avviso?: string }


/** La parola che dice dove sta il cursore («comune», «lussuosa»…), se il pannello le dà. */
export function etichetta (c: Cursore, v: number): string {
  if (!c.etichette) return ''
  return (c.etichette.find((e) => v <= e.fino + 1e-9) ?? c.etichette[c.etichette.length - 1]!).testo
}
