// LA PELLE nel fascicolo (Node): la pagina la adatta (ha i triangoli del modello), il programma controlla e salva la voce
// «pelle», dietro il cancello «✓ Approva il manichino».
import { salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import { pelleDaTesto, PELLE_DONNA, type PelleSalvata } from './forme.ts'

export const VERSIONE_PELLE = '1'
const PEZZO = /^[a-z]+(_[SD])?$/, NOME = /^[A-Za-z_]{1,40}$/
const numero = (x: unknown, a: number, b: number) => typeof x === 'number' && Number.isFinite(x) && x >= a && x <= b
const valori = (o: unknown, a: number, b: number) => !!o && typeof o === 'object' && !Array.isArray(o) && Object.entries(o).length <= 64 && Object.entries(o).every(([k, v]) => NOME.test(k) && numero(v, a, b))

export function pelleValida (x: unknown): PelleSalvata {
  const p = x as PelleSalvata, no = (t: string) => new ErroreComune(`Pelle: ${t}`, 'BC-0001')
  if (!p || typeof p !== 'object' || p.formato !== 'pelle-banco/1') throw no('formato sconosciuto')
  if (p.pelle !== PELLE_DONNA) throw no(`pelle sconosciuta «${String(p.pelle)}»`)
  if (!Number.isInteger(p.vertici) || p.vertici < 4 || p.vertici > 1e6) throw no('numero di vertici non valido')
  if (!valori(p.cur, -1.5, 1.5) || !valori(p.ric, -1.5, 1.5)) throw no('cursori o ricette non validi')
  if (!p.adatta || typeof p.adatta !== 'object') throw no('grossezza non valida')
  for (const [g, v] of Object.entries(p.adatta)) if (!PEZZO.test(g) || !v || !numero(v.f, 0.5, 1.6) || !(v.sposta == null || (Array.isArray(v.sposta) && v.sposta.length === 3 && v.sposta.every((n) => numero(n, -0.1, 0.1))))) throw no(`grossezza di «${g}» non valida`)
  if (p.contieni !== null && !(p.contieni && numero(p.contieni.margine, 0, 0.02) && numero(p.contieni.smorza, 0.005, 0.1) && numero(p.contieni.gonfia, 0, 0.1))) throw no('regole del disegno non valide')
  if (p.corr !== null) try { pelleDaTesto(p) } catch { throw no('spostamenti in una forma sconosciuta') }
  if (p.esito !== null && !(p.esito && [p.esito.fuoriPrima, p.esito.fuoriDopo, p.esito.punti].every((n) => Number.isInteger(n) && n >= 0 && n <= p.vertici))) throw no('esito non valido')
  return { formato: p.formato, pelle: p.pelle, vertici: p.vertici, cur: p.cur, ric: p.ric, adatta: p.adatta, contieni: p.contieni, corr: p.corr, esito: p.esito }
}

export function salvaPelle (ctx: Contesto, d: { codice: string; pelle: unknown }): VoceSalvata {
  const p = pelleValida(d.pelle)
  return salva(ctx, { codice: d.codice, voce: 'pelle', versione: VERSIONE_PELLE, parametri: { pelle: p.pelle, cur: p.cur, ric: p.ric, contieni: p.contieni }, dati: p })
}
