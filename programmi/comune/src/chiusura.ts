// PRIMA DI CHIUDERE (Nico 22/12: «prima della chiusura se un elemento non è stato salvato un avviso ti porta il conto
// degli elementi non salvati con annulla, salva tutti o continua»). Vale per una scheda e per tutta la finestra.
// La pagina si registra con registraLavoroNonSalvato (pagina/chiusura.ts); qui non si importa Electron.
import { NOME_LAVORO } from './pagina/chiusura.ts'

export interface PaginaDaChiudere {
  /** come la vede chi usa il programma (nome del modello, del tavolo…) */
  nome: string
  executeJavaScript (codice: string, gesto?: boolean): Promise<unknown>
}
export interface Domanda { showMessageBoxSync (w: unknown, o: { type: string; buttons: string[]; defaultId: number; cancelId: number; title: string; message: string; detail?: string; noLink?: boolean }): number }

export const PULSANTI = ['Salva tutti', 'Continua senza salvare', 'Annulla'] as const

/** Chiede alla pagina che cosa non è salvato; null = la pagina non lo sa dire (non registrata o bloccata). */
export async function nonSalvati (p: PaginaDaChiudere, attesaMs = 1500): Promise<string[] | null> {
  return chiedi(p, `globalThis.${NOME_LAVORO}?.conto() ?? null`, attesaMs)
}

async function chiedi (p: PaginaDaChiudere, js: string, attesaMs: number): Promise<string[] | null> {
  let t: ReturnType<typeof setTimeout> | undefined
  const tempo = new Promise<null>((r) => { t = setTimeout(() => r(null), attesaMs) })
  try {
    const r = await Promise.race([p.executeJavaScript(js, true).catch(() => null), tempo])
    return Array.isArray(r) ? r.map(String) : null
  } finally { clearTimeout(t) }
}

/** Il testo dell'avviso: quanti elementi e quali, pagina per pagina. */
export function testoAvviso (elenco: { nome: string; voci: string[] }[]): { message: string; detail: string } {
  const n = elenco.reduce((s, e) => s + e.voci.length, 0)
  return {
    message: n === 1 ? 'C\'è 1 elemento non salvato.' : `Ci sono ${n} elementi non salvati.`,
    detail: elenco.map((e) => `${e.nome}: ${e.voci.join(', ')}`).join('\n') + '\n\nSalva tutti = li scrivo sul disco e poi chiudo. Continua senza salvare = chiudo e si perdono. Annulla = resto aperto.',
  }
}

/**
 * Prima di chiudere: true = si può chiudere. Se non c'è niente da salvare non chiede nulla.
 * Se «Salva tutti» non riesce a salvare qualcosa lo dice e chiede di nuovo (mai chiusura in silenzio).
 */
export async function primaDiChiudere (dialog: Domanda, w: unknown, pagine: PaginaDaChiudere[]): Promise<boolean> {
  let elenco = await raccogli(pagine, (p) => nonSalvati(p))
  while (elenco.length) {
    const { message, detail } = testoAvviso(elenco)
    const r = dialog.showMessageBoxSync(w, { type: 'warning', buttons: [...PULSANTI], defaultId: 0, cancelId: 2, noLink: true, title: 'Lavoro non salvato', message, detail })
    if (r === 1) return true
    if (r !== 0) return false
    // se una pagina non risponde al salvataggio, i suoi elementi restano nel conto (mai «salvato» per silenzio)
    elenco = (await Promise.all(elenco.map(async (e) => ({ ...e, voci: (await chiedi(e.p, `globalThis.${NOME_LAVORO}?.salvaTutto() ?? null`, 30000)) ?? e.voci }))))
      .filter((e) => e.voci.length)
    if (elenco.length) elenco = elenco.map((e) => ({ ...e, nome: e.nome + ' (salvataggio non riuscito)' }))
  }
  return true
}

async function raccogli (pagine: PaginaDaChiudere[], f: (p: PaginaDaChiudere) => Promise<string[] | null>) {
  const r = await Promise.all(pagine.map(async (p) => ({ p, nome: p.nome, voci: (await f(p)) ?? [] })))
  return r.filter((e) => e.voci.length)
}
