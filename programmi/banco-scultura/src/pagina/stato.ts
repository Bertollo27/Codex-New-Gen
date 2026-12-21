// LO STATO DELLA PAGINA: solo la scelta in corso (scultura aperta, versione, ricetta che stai cambiando, ritocchi non
// ancora salvati, strumento). Quello che resta sta nel programma, che lo salva sul disco.
import type { Messaggio, Ricetta, Scultura, Tratto, V3, Versione } from '../forme/ricetta.ts'
import type { Rete } from '../motore/superficie.ts'

export const S = {
  sculture: [] as Scultura[],
  codice: '' as string,
  versioni: [] as Versione[],
  att: 0,                                   // indice della versione su cui lavori
  ric: null as unknown as Ricetta,          // ricetta in lavorazione
  tratti: [] as Tratto[],                   // ritocchi in lavorazione (quelli della versione + i nuovi)
  modificata: false,
  scelta: null as string | null,            // id della massa scelta
  attrezzo: 'scegli',
  chat: [] as Messaggio[],
  allegato: null as null | { punto?: V3; normale?: V3; freccia?: [V3, V3]; masse: string[] },
  rete: null as Rete | null,
}

export const $ = <T extends HTMLElement = HTMLElement>(sel: string) => document.querySelector(sel) as T
export const esc = (t: unknown) => String(t ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]!))
export const copia = <T>(o: T): T => structuredClone(o)
export const cm = (v: number) => (v * 100).toFixed(1).replace('.', ',') + ' cm'
export const trova = (id: string) => S.ric.masse.find((m) => m.id === id) ?? S.ric.base.find((m) => m.id === id)

let avvisoT = 0
export function avvisa (t: string, err = false) {
  const a = $('#avviso'); a.textContent = t; a.className = err ? 'err' : ''; a.hidden = false
  clearTimeout(avvisoT); avvisoT = window.setTimeout(() => { a.hidden = true }, 4200)
}
