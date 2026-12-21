// LO SCHELETRO SEGNATO A MANO nel fascicolo (solo Node): controlla ciò che arriva dalla pagina e lo salva come voce
// «scheletro_foto» (stesso formato delle foto: i punti cliccati hanno «segnato», gli altri «stimato: dalla bambola»).
import { salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import type { ScheletroFoto, Xyz } from './forme.ts'
import { OBBLIGATI, quattro, TUTTI, type PuntoSegnato } from './segnati.ts'
import { VERSIONE } from './triangola.ts'

const xyz = (x: unknown): x is Xyz => Array.isArray(x) && x.length === 3 && x.every((v) => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) < 1e4)

/** Controlla lo scheletro segnato che arriva dalla pagina e lo salva come voce «scheletro_foto» (metodo «segnato»). */
export function salvaSegnato (ctx: Contesto, d: { codice: string; nome: string; base: number; bambola: string | null; punti: unknown }): { scheletro: ScheletroFoto; voce: VoceSalvata } {
  const p = d.punti as Record<string, PuntoSegnato>, punti: Record<string, PuntoSegnato> = {}
  if (!p || typeof p !== 'object') throw new ErroreComune('Scheletro segnato: serve «punti»', 'BC-0001')
  for (const [k, x] of Object.entries(p)) {
    if (!TUTTI.includes(k) || !x || !xyz(x.xyz)) throw new ErroreComune(`Scheletro segnato: punto «${k}» non valido`, 'BC-0001')
    punti[k] = { xyz: quattro(x.xyz), viste: [], scarto_cm: 0, ...(x.segnato === true ? { segnato: true } : { stimato: 'dalla bambola' }) }
  }
  const segnati = Object.keys(punti).filter((k) => punti[k].segnato).sort()
  const mancano = OBBLIGATI.filter((k) => !punti[k]?.segnato)
  if (mancano.length) throw new ErroreComune(`Scheletro segnato: mancano ${mancano.join(', ')} (sommità della testa e anche si segnano sempre)`, 'BD-0022')
  const scheletro: ScheletroFoto = { modello: d.nome, metodo: `segnato a mano (davanti a ${d.base}°): ${segnati.length} clic al centro del volume lungo il raggio, ${Object.keys(punti).length - segnati.length} punti dalla bambola${d.bambola ? ' ' + d.bambola : ''} portata sui clic`, base: d.base, punti }
  const voce = salva(ctx, { codice: d.codice, voce: 'scheletro_foto', versione: VERSIONE, parametri: { metodo: 'segnato', base: d.base, segnati, bambola: d.bambola }, dati: scheletro })
  return { scheletro, voce }
}
