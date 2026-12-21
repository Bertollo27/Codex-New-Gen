// Salva la voce «misure» (pezzi-misure/1) nel fascicolo, dopo averla controllata. Le calcola la pagina quando la
// divisione dei pezzi è finita (o con «🗂 Salva a livelli»): dipendono dalle zone del colore e dallo scheletro.
import { salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { misureValide } from './misure.ts'

export const VERSIONE_MISURE = '1'

export function salvaMisure (ctx: Contesto, d: { codice: string; misure: unknown }): VoceSalvata {
  const m = misureValide(d.misure)
  return salva(ctx, { codice: d.codice, voce: 'misure', versione: VERSIONE_MISURE, parametri: { pezzi: m.pezzi.length, riferimento: m.riferimento[0]?.nome ?? null }, dati: m })
}
