// LE AZIONI DEL BANCO DELLA SCENA (porta unica fra la pagina e il programma): ogni dato in ingresso si controlla qui.
//   scena.leggi  { chiave }                         → { scena, pannello }
//   scena.cambia { chiave, lusso?, seme?, cursori? } → scena (e parte la generazione; seme:"nuovo" = rigenera)
//   scena.genera { chiave, anteprima? }             → la scena com'è (rimostrata o rigenerata); anteprima: true
//                                                     all'apertura mostra intanto una scena già pronta
//   scena.glb    { file }                           → byte del glb (solo dentro la cartella del banco)
import { oggetto } from '../../../comune/src/azioni.ts'
import { ErroreComune } from './errori.ts'
import { leggiPannello, type Pannello } from './pannello.ts'
import * as R from './regia.ts'

export const SPAZI_PAGINA = /^scena\.[a-z]+$/
export interface Ambiente { ctx: R.Contesto; regole: () => string; avvisa: (n: R.Notizia) => void }

export function esegui (a: Ambiente, nome: string, x: unknown): unknown {
  switch (nome) {
    case 'scena.leggi': { const d = oggetto(x, nome); return { scena: R.scena(a.ctx, d.chiave), pannello: leggiPannello(a.regole()) as Pannello } }
    case 'scena.cambia': { const d = oggetto(x, nome); const s = R.cambia(a.ctx, d.chiave, d); R.generaScena(a.ctx, s.chiave, a.avvisa); return s }
    case 'scena.genera': { const d = oggetto(x, nome); const s = R.scena(a.ctx, d.chiave); if (d.anteprima === true) R.anteprima(a.ctx, s.chiave, a.avvisa); R.generaScena(a.ctx, s.chiave, a.avvisa); return s }
    case 'scena.glb': { const d = oggetto(x, nome); return R.leggiGlb(a.ctx, d.file) }
    default: throw new ErroreComune(`Azione sconosciuta: ${nome}`, 'BC-0009')
  }
}
