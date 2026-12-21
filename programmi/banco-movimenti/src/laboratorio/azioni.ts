// LE AZIONI DEL BANCO DEI MOVIMENTI (porta unica fra la pagina e il programma, e la stessa per Claude dalla porta):
// ogni dato in ingresso si controlla qui, prima di toccare il disco. Spazi di nomi: «tavolo.» e «libreria.».
import { oggetto, type Dati } from '../../../comune/src/azioni.ts'
import type { Contesto } from './archivio.ts'
import { ErroreComune } from './errori.ts'
import * as L from './libreria.ts'
import * as T from './tavolo.ts'

const tav = (d: Dati) => T.codiceTavolo(d.tavolo)

export const SPAZI_PAGINA = /^(tavolo|libreria)\.[A-Za-z]+$/
export const AZIONI: Record<string, (ctx: Contesto, x: unknown) => unknown> = {
  'tavolo.elenco': (ctx) => T.tavoli(ctx).map((c) => { const t = T.leggi(ctx, c); return { codice: c, ...(t.nome ? { nome: t.nome } : {}), elementi: t.elementi.length } }),
  'tavolo.leggi': (ctx, x) => T.leggi(ctx, tav(oggetto(x, 'tavolo.leggi'))),
  'tavolo.nuovo': (ctx, x) => { const d = x == null ? {} : oggetto(x, 'tavolo.nuovo'); return T.nuovo(ctx, d.nome, d.cartellino) },
  'tavolo.nome': (ctx, x) => { const d = oggetto(x, 'tavolo.nome'); return T.nomina(ctx, tav(d), d.nome) },
  'tavolo.cartellino': (ctx, x) => { const d = oggetto(x, 'tavolo.cartellino'); return T.cartellino(ctx, tav(d), d.cartellino) },
  'tavolo.metti': (ctx, x) => { const d = oggetto(x, 'tavolo.metti'); return T.metti(ctx, tav(d), d.file, { nome: d.nome, clip: d.clip, nota: d.nota }) },
  'tavolo.cambia': (ctx, x) => { const d = oggetto(x, 'tavolo.cambia'); return T.cambia(ctx, tav(d), d.elemento, d) },
  'tavolo.togli': (ctx, x) => { const d = oggetto(x, 'tavolo.togli'); return T.togli(ctx, tav(d), d.elemento) },
  'tavolo.velocita': (ctx, x) => { const d = oggetto(x, 'tavolo.velocita'); return T.velocita(ctx, tav(d), d.velocita) },
  'tavolo.file': (ctx, x) => { const d = oggetto(x, 'tavolo.file'); return T.file(ctx, tav(d), d.elemento) },
  'libreria.sfoglia': (ctx) => L.sfoglia(ctx),
  'libreria.anteprima': (ctx, x) => { const d = oggetto(x, 'libreria.anteprima'); return L.anteprima(ctx, d.radice, d.cartella) },
  'libreria.metti': (ctx, x) => { const d = oggetto(x, 'libreria.metti'); return T.metti(ctx, tav(d), L.fileVero(ctx, d.radice, d.cartella, d.nome), { nome: d.nomeElemento }) },
}

/** Le azioni che non cambiano nulla: dopo le altre, le schede aperte si rileggono. */
export const SOLO_LETTURA = new Set(['tavolo.elenco', 'tavolo.leggi', 'tavolo.file', 'libreria.sfoglia', 'libreria.anteprima'])

export function esegui (ctx: Contesto, nome: string, dati: unknown): unknown {
  const f = AZIONI[nome]
  if (!f) throw new ErroreComune(`Azione sconosciuta: ${nome}`, 'BC-0009')
  return f(ctx, dati)
}
