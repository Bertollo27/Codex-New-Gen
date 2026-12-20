// LE AZIONI DELLA BOTTEGA (porta unica fra la pagina e il programma): ogni dato in ingresso si controlla qui, prima
// di toccare il disco. La pagina chiama solo per nome.
import type { Scelta, Valori } from '../forme/stile.ts'
import * as C from './catalogo.ts'
import { ErroreBottega } from './errori.ts'
import { cancellaProfilo, risolvi, salvaProfilo } from './profili.ts'
import { CODICE_STILE } from './pacchetto.ts'

type D = Record<string, unknown>
const oggetto = (x: unknown, cosa: string): D => { if (!x || typeof x !== 'object' || Array.isArray(x)) throw new ErroreBottega(`${cosa}: serve un oggetto`, 'BP-0001'); return x as D }
const testo = (x: D, k: string, re?: RegExp): string => {
  const v = x[k]
  if (typeof v !== 'string' || !v.trim() || v.length > 1000 || (re && !re.test(v))) throw new ErroreBottega(`«${k}» non valido`, 'BP-0001')
  return v
}
const intero = (x: D, k: string): number => { const v = x[k]; if (typeof v !== 'number' || !Number.isInteger(v) || v < 0) throw new ErroreBottega(`«${k}» non valido`, 'BP-0001'); return v }
const codice = (x: unknown, cosa: string) => testo(oggetto(x, cosa), 'codice', CODICE_STILE)

/** La scelta della matrioska come arriva dalla pagina: solo le forme giuste, i valori li controlla risolvi(). */
function scelta (x: unknown): Scelta {
  if (x == null) return {}
  const d = oggetto(x, 'scelta'), s: Scelta = {}
  if (d.profilo != null) s.profilo = testo(d, 'profilo')
  if (d.blocchi != null) s.blocchi = Object.fromEntries(Object.entries(oggetto(d.blocchi, 'blocchi')).map(([b, p]) => { if (typeof p !== 'string') throw new ErroreBottega(`profilo del blocco «${b}» non valido`, 'BP-0001'); return [b, p] }))
  if (d.voci != null) s.voci = oggetto(d.voci, 'voci') as Valori
  return s
}

export const AZIONI: Record<string, (ctx: C.Contesto, x: unknown) => unknown> = {
  'bottega.elenco': (ctx) => C.elenco(ctx),
  'bottega.inArrivo': (ctx) => C.inArrivo(ctx),
  'bottega.aggiungi': (ctx, x) => C.aggiungi(ctx, testo(oggetto(x, 'bottega.aggiungi'), 'cartella')),
  'bottega.togli': (ctx, x) => C.togli(ctx, codice(x, 'bottega.togli')),
  'bottega.rimetti': (ctx, x) => C.rimetti(ctx, codice(x, 'bottega.rimetti')),
  'bottega.versione': (ctx, x) => { const d = oggetto(x, 'bottega.versione'); return C.usaVersione(ctx, testo(d, 'codice', CODICE_STILE), intero(d, 'versione')) },
  'bottega.risolvi': (ctx, x) => { const d = oggetto(x, 'bottega.risolvi'); return risolvi(ctx, C.stile(ctx, testo(d, 'codice', CODICE_STILE)), scelta(d.scelta)) },
  'bottega.salvaProfilo': (ctx, x) => {
    const d = oggetto(x, 'bottega.salvaProfilo'), s = C.stile(ctx, testo(d, 'codice', CODICE_STILE))
    const r = salvaProfilo(ctx, s, testo(d, 'nome'), scelta(d.scelta), d.sovrascrivi === true)
    C.registra(ctx, 'profilo.salva', { codice: s.codice, ...r })
    return r
  },
  'bottega.cancellaProfilo': (ctx, x) => {
    const d = oggetto(x, 'bottega.cancellaProfilo'), s = C.stile(ctx, testo(d, 'codice', CODICE_STILE)), nome = testo(d, 'nome')
    const valori = cancellaProfilo(ctx, s, nome)
    C.registra(ctx, 'profilo.cancella', { codice: s.codice, nome, valori })
    return { nome }
  },
}

export function esegui (ctx: C.Contesto, nome: string, dati?: unknown): unknown {
  const a = AZIONI[nome]
  if (!a) throw new ErroreBottega(`Azione sconosciuta: ${nome}`, 'BP-0011')
  return a(ctx, dati)
}
