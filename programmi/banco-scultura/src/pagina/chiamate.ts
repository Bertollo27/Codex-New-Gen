// LE CHIAMATE AL PROGRAMMA: ogni chiamata passa dalla base comune, così un errore arriva a Nico col suo codice e il
// segno d'attesa compare solo dopo 0,6 s.
import { chiama as chiamaComune } from '../../../comune/src/pagina/chiama.ts'
import type { PortaScultura, Risposta } from '../forme/pagina.ts'
import { $, avvisa } from './stato.ts'

declare global { interface Window { scultura: PortaScultura } }

export const chiama = <T>(f: () => Promise<Risposta<T>>) => chiamaComune(f, { attesa: $('#attesa'), avvisa: (t) => avvisa(t, true) })
export const azione = <T>(nome: string, dati?: unknown) => chiama(() => window.scultura.azione<T>(nome, dati))
