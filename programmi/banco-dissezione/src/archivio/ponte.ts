// PONTE COL CANTIERE: il «.banco.json» del Banco nel browser (formato banco-analisi/1) entra nel fascicolo e ne esce.
// Le voci importate prendono la versione di calcolo «cantiere»: valgono finché la voce non ha una versione definitiva.
import type { Analisi } from '../../../comune/src/forme.ts'
import { catena, leggi, leggiVoce, salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import { improntaDati } from '../../../comune/src/firme.ts'
import { ErroreComune } from './errori.ts'
import { propostaValida } from '../colore/proposta.ts'

/** Chiave del file .banco.json → voce del fascicolo. L'ordine conta: chi dipende da altri viene dopo. */
export const DAL_CANTIERE: [chiave: string, voce: string][] = [['foto', 'scheletro_foto'], ['pattern', 'pattern'], ['margini', 'margini'], ['zone', 'zone'], ['pezzi', 'pezzi']]
export const VERSIONE_CANTIERE = 'cantiere'

/** Il nome della chiave del Banco nel browser (chiaveDi): il cantiere riconosce i modelli dal nome del file. */
export const chiaveDi = (nome: string) => (nome || 'modello').toLowerCase().replace(/\.[a-z0-9]+$/, '').replace(/[^a-z0-9]+/g, '_').replace(/^_|_$/g, '')

/** La scansione a pezzi (pezzi-proposta/1, dallo studio dei pezzi) entra nella voce «pezzi_proposta». */
export function importaProposta (ctx: Contesto, d: { codice: string; json: Record<string, unknown> }): { importate: string[]; saltate: string[] } {
  const p = propostaValida(d.json), x = leggi(ctx, d.codice)
  if (x.voci.pezzi_proposta?.contenuto === improntaDati(p)) return { importate: [], saltate: ['pezzi_proposta'] }
  salva(ctx, { codice: d.codice, voce: 'pezzi_proposta', versione: VERSIONE_CANTIERE, parametri: { da: 'scansione', programma: p.programma ?? null, firma: p.firma ?? null }, dati: p })
  return { importate: ['pezzi_proposta'], saltate: [] }
}

export function importa (ctx: Contesto, d: { codice: string; json: Record<string, unknown> }): { importate: string[]; saltate: string[] } {
  const j = d.json
  if (j?.formato === 'pezzi-proposta/1') return importaProposta(ctx, d)
  if (j?.formato !== 'banco-analisi/1') throw new ErroreComune('Il file non è un .banco.json del Banco (banco-analisi/1) né una scansione dei pezzi (pezzi-proposta/1)', 'BD-0009')
  const x = leggi(ctx, d.codice)
  const importate: string[] = [], saltate: string[] = []
  for (const [chiave, voce] of DAL_CANTIERE) {
    const v = j[chiave]
    if (v == null) continue
    const st = catena(ctx, d.codice).find((s) => s.voce === voce)
    // il definitivo non si sovrascrive col cantiere, e lo stesso dato non si importa due volte
    if (st?.stato === 'fatto' || x.voci[voce]?.contenuto === improntaDati(v)) { saltate.push(voce); continue }
    salva(ctx, { codice: d.codice, voce, versione: VERSIONE_CANTIERE, parametri: { da: 'cantiere', file_quando: j.quando ?? null }, dati: v })
    importate.push(voce)
  }
  return { importate, saltate }
}

export function esporta (ctx: Contesto, d: { codice: string }): Record<string, unknown> {
  const x = leggi(ctx, d.codice), nome = x.nomi[x.nomi.length - 1]
  const fuori: Record<string, unknown> = { formato: 'banco-analisi/1', modello: nome, chiave: chiaveDi(nome), quando: x.aperto, catena: [] }
  for (const [chiave, voce] of DAL_CANTIERE) {
    if (!x.voci[voce]) continue
    const a: Analisi = leggiVoce(ctx, { codice: d.codice, voce })
    fuori[chiave] = a.dati
  }
  return fuori
}
