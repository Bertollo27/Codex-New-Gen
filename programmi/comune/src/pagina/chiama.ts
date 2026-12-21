// LA CHIAMATA DELLA PAGINA: ogni chiamata al programma passa da qui. Se va male, chi usa il programma vede il messaggio
// col codice; il segno d'attesa compare solo dopo 0,6 s (obiettivi: clic entro 0,1 s, azioni entro 0,2 s).
import type { Risposta } from '../risposta.ts'

export const ATTESA_MS = 600

export async function chiama<T> (f: () => Promise<Risposta<T>>, ui: { attesa: HTMLElement; avvisa: (testo: string) => void; suErrore?: (codice: string) => void }): Promise<T | null> {
  const t = setTimeout(() => { ui.attesa.hidden = false }, ATTESA_MS)
  try {
    const r = await f()
    if (!r.ok) { ui.avvisa(`${r.messaggio} (${r.codice})`); ui.suErrore?.(r.codice); return null }
    return r.valore
  } finally { clearTimeout(t); ui.attesa.hidden = true }
}
