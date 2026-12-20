// LE AZIONI DELL'ARCHIVIO (porta unica fra la pagina e il programma): ogni dato in ingresso si controlla qui, prima
// di toccare il disco. La pagina chiama solo per nome.
import * as F from './fascicolo.ts'
import { esporta, importa } from './ponte.ts'
import { restituisci } from './libreria.ts'
import { ErroreBanco } from './errori.ts'

type D = Record<string, unknown>
const oggetto = (x: unknown, cosa: string): D => { if (!x || typeof x !== 'object' || Array.isArray(x)) throw new ErroreBanco(`${cosa}: serve un oggetto`, 'BD-0001'); return x as D }
const testo = (x: D, k: string, re?: RegExp): string => {
  const v = x[k]
  if (typeof v !== 'string' || !v.trim() || v.length > 500 || (re && !re.test(v))) throw new ErroreBanco(`«${k}» non valido`, 'BD-0001')
  return v
}
const numero = (x: D, k: string): number => { const v = x[k]; if (typeof v !== 'number' || !Number.isFinite(v) || v < 0) throw new ErroreBanco(`«${k}» non valido`, 'BD-0001'); return v }
const CODICE = /^bd-[0-9a-f]{12}$/, VOCE = /^[a-z][a-z0-9_]*$/

export const AZIONI: Record<string, (ctx: F.Contesto, x: unknown) => unknown> = {
  'banco.apri': (ctx, x) => { const d = oggetto(x, 'banco.apri'); return F.apri(ctx, { nome: testo(d, 'nome'), impronta: testo(d, 'impronta', /^[0-9a-f]{64}$/), byte: numero(d, 'byte') }) },
  'banco.elenco': (ctx) => F.elenco(ctx),
  'banco.catena': (ctx, x) => F.catena(ctx, testo(oggetto(x, 'banco.catena'), 'codice', CODICE)),
  'banco.leggi': (ctx, x) => { const d = oggetto(x, 'banco.leggi'); return F.leggiVoce(ctx, { codice: testo(d, 'codice', CODICE), voce: testo(d, 'voce', VOCE) }) },
  'banco.salva': (ctx, x) => {
    const d = oggetto(x, 'banco.salva')
    if (!('dati' in d)) throw new ErroreBanco('«dati» mancanti', 'BD-0001')
    return F.salva(ctx, { codice: testo(d, 'codice', CODICE), voce: testo(d, 'voce', VOCE), versione: testo(d, 'versione'), parametri: d.parametri == null ? {} : oggetto(d.parametri, 'parametri'), dati: d.dati })
  },
  'banco.approva': (ctx, x) => { const d = oggetto(x, 'banco.approva'); return F.approva(ctx, { codice: testo(d, 'codice', CODICE), approvazione: testo(d, 'approvazione', VOCE) }) },
  'banco.importa': (ctx, x) => { const d = oggetto(x, 'banco.importa'); return importa(ctx, { codice: testo(d, 'codice', CODICE), json: oggetto(d.json, 'json') }) },
  'banco.restituisci': (ctx, x) => restituisci(ctx, testo(oggetto(x, 'banco.restituisci'), 'codice', CODICE)),
  'banco.esporta': (ctx, x) => esporta(ctx, { codice: testo(oggetto(x, 'banco.esporta'), 'codice', CODICE) }),
}

export function esegui (ctx: F.Contesto, nome: string, dati?: unknown): unknown {
  const a = AZIONI[nome]
  if (!a) throw new ErroreBanco(`Azione sconosciuta: ${nome}`, 'BD-0010')
  return a(ctx, dati)
}
