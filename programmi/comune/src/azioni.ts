// LE AZIONI (porta unica fra la pagina e il programma): ogni dato in ingresso si controlla qui, prima di toccare il
// disco. La pagina chiama solo per nome. Qui i controlli comuni, le azioni del fascicolo e chi le esegue; ogni programma
// aggiunge le sue con lo stesso spazio di nomi (es. «banco.»).
import * as F from './fascicolo.ts'
import { restituisci } from './libreria.ts'
import { ErroreComune } from './errori.ts'
import { formaCodice } from './firme.ts'

export type Dati = Record<string, unknown>
export type Azioni = Record<string, (ctx: F.Contesto, x: unknown) => unknown>

export const oggetto = (x: unknown, cosa: string): Dati => { if (!x || typeof x !== 'object' || Array.isArray(x)) throw new ErroreComune(`${cosa}: serve un oggetto`, 'BC-0001'); return x as Dati }
export const testo = (x: Dati, k: string, re?: RegExp): string => {
  const v = x[k]
  if (typeof v !== 'string' || !v.trim() || v.length > 500 || (re && !re.test(v))) throw new ErroreComune(`«${k}» non valido`, 'BC-0001')
  return v
}
export const numero = (x: Dati, k: string): number => { const v = x[k]; if (typeof v !== 'number' || !Number.isFinite(v) || v < 0) throw new ErroreComune(`«${k}» non valido`, 'BC-0001'); return v }
export const VOCE = /^[a-z][a-z0-9_]*$/

/** Le azioni del fascicolo, col prefisso dei nomi dato dal programma (es. «banco» → banco.apri, banco.salva…). */
export function azioniFascicolo (spazio: string, prefisso: string): Azioni {
  const CODICE = formaCodice(prefisso), codice = (x: unknown, cosa: string) => testo(oggetto(x, cosa), 'codice', CODICE)
  return {
    [`${spazio}.apri`]: (ctx, x) => { const d = oggetto(x, `${spazio}.apri`); return F.apri(ctx, { nome: testo(d, 'nome'), impronta: testo(d, 'impronta', /^[0-9a-f]{64}$/), byte: numero(d, 'byte') }) },
    [`${spazio}.elenco`]: (ctx) => F.elenco(ctx),
    [`${spazio}.catena`]: (ctx, x) => F.catena(ctx, codice(x, `${spazio}.catena`)),
    [`${spazio}.leggi`]: (ctx, x) => { const d = oggetto(x, `${spazio}.leggi`); return F.leggiVoce(ctx, { codice: testo(d, 'codice', CODICE), voce: testo(d, 'voce', VOCE) }) },
    [`${spazio}.salva`]: (ctx, x) => {
      const d = oggetto(x, `${spazio}.salva`)
      if (!('dati' in d)) throw new ErroreComune('«dati» mancanti', 'BC-0001')
      return F.salva(ctx, { codice: testo(d, 'codice', CODICE), voce: testo(d, 'voce', VOCE), versione: testo(d, 'versione'), parametri: d.parametri == null ? {} : oggetto(d.parametri, 'parametri'), dati: d.dati })
    },
    [`${spazio}.approva`]: (ctx, x) => { const d = oggetto(x, `${spazio}.approva`); return F.approva(ctx, { codice: testo(d, 'codice', CODICE), approvazione: testo(d, 'approvazione', VOCE) }) },
    // ↶ annulla l'ultimo salvataggio di una voce (dallo storico sul disco) e quante versioni restano da riprendere
    [`${spazio}.annulla`]: (ctx, x) => { const d = oggetto(x, `${spazio}.annulla`), q = { codice: testo(d, 'codice', CODICE), voce: testo(d, 'voce', VOCE) }; return { voce: F.ripristina(ctx, q), restano: F.quanteNelloStorico(ctx, q), ripeti: F.quanteDaRipetereVoce(ctx, q), catena: F.catena(ctx, q.codice) } },
    // ↷ ripete l'ultimo annulla (Nico 21/12: «oltre all'undo ci deve essere il redo»)
    [`${spazio}.ripeti`]: (ctx, x) => { const d = oggetto(x, `${spazio}.ripeti`), q = { codice: testo(d, 'codice', CODICE), voce: testo(d, 'voce', VOCE) }; return { voce: F.ripeti(ctx, q), restano: F.quanteNelloStorico(ctx, q), ripeti: F.quanteDaRipetereVoce(ctx, q), catena: F.catena(ctx, q.codice) } },
    [`${spazio}.storico`]: (ctx, x) => { const d = oggetto(x, `${spazio}.storico`); return F.quanteNelloStorico(ctx, { codice: testo(d, 'codice', CODICE), voce: testo(d, 'voce', VOCE) }) },
    [`${spazio}.restituisci`]: (ctx, x) => restituisci(ctx, codice(x, `${spazio}.restituisci`)),
  }
}

export function esegui (azioni: Azioni, ctx: F.Contesto, nome: string, dati?: unknown): unknown {
  const a = Object.hasOwn(azioni, nome) ? azioni[nome] : undefined
  if (!a) throw new ErroreComune(`Azione sconosciuta: ${nome}`, 'BC-0009')
  return a(ctx, dati)
}
