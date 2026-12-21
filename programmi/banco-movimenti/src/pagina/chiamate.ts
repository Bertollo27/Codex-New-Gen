// LE CHIAMATE AL PROGRAMMA: passano dalla base comune, così un errore arriva a Nico col suo codice e il segno
// d'attesa compare solo dopo 0,6 s.
import { chiama as chiamaComune } from '../../../comune/src/pagina/chiama.ts'
import type { Risposta } from './forme.ts'

const avv = document.querySelector<HTMLElement>('#avviso')!
let timer = 0
export function avvisa (testo: string, errore = true) {
  avv.textContent = testo; avv.classList.toggle('buono', !errore); avv.hidden = false
  clearTimeout(timer); timer = window.setTimeout(() => { avv.hidden = true }, errore ? 7000 : 2500)
}
export const chiama = <T>(f: () => Promise<Risposta<T>>) => chiamaComune(f, { attesa: document.querySelector<HTMLElement>('#attesa')!, avvisa: (t) => avvisa(t) })
export const azione = <T>(nome: string, dati?: unknown) => chiama(() => window.movimenti.azione<T>(nome, dati))
export const TAVOLO = new URLSearchParams(location.search).get('tavolo') ?? ''
export const esc = (s: string) => s.replace(/[&<>"']/g, (x) => `&#${x.charCodeAt(0)};`)
