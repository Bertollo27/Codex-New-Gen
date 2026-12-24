// Le forme del pannello e la parola del cursore: senza Node, le usa anche la pagina.
export interface Etichetta { fino: number; testo: string }
export interface Cursore { id: string; titolo: string; min: number; max: number; passo: number; predefinito: number; descrizione?: string; gruppo?: string; etichette?: Etichetta[] }
/** Un menu a scelta: campo = dove va nella ricetta («sedute.composizione»); il valore predefinito è «automatico»
 *  e non si scrive nella ricetta (il motore decide da sé). */
export interface Valore { id: string | number; testo: string }
export interface Scelta { id: string; campo: string; titolo: string; valori: Valore[]; predefinito: string | number; descrizione?: string; gruppo?: string }
export interface Pannello { cursori: Cursore[]; scelte?: Scelta[]; avviso?: string }


/** La parola che dice dove sta il cursore («comune», «lussuosa»…), se il pannello le dà. */
export function etichetta (c: Cursore, v: number): string {
  if (!c.etichette) return ''
  return (c.etichette.find((e) => v <= e.fino + 1e-9) ?? c.etichette[c.etichette.length - 1]!).testo
}
