// GLI STRATI E I GUSCI nel fascicolo (Node): la pagina misura (ha i triangoli del modello e la bambola), il programma
// controlla e salva. Voci «strati» e «gusci», dietro il cancello «✓ Approva il manichino».
import { salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import { gusciDaTesto, stratiDaTesto, type GusciSalvati, type StratiSalvati } from './forme.ts'
import { STRATI } from './strati.ts'

export const VERSIONE_STRATI = '1'
const IDS: string[] = STRATI.map((s) => s.id)
const intero = (x: unknown, a: number, b: number) => Number.isInteger(x) && (x as number) >= a && (x as number) <= b
const nome = (x: unknown) => typeof x === 'string' && x.trim().length > 0 && x.length <= 120

export function stratiValidi (x: unknown): StratiSalvati {
  const s = x as StratiSalvati, no = (t: string) => new ErroreComune(`Strati: ${t}`, 'BC-0001')
  if (!s || typeof s !== 'object' || s.formato !== 'strati-banco/1') throw no('formato sconosciuto')
  if (!intero(s.triangoli, 1, 2e7) || !intero(s.punti, 3, s.triangoli * 3)) throw no('numeri di triangoli o punti non validi')
  if (!Array.isArray(s.gruppi) || s.gruppi.length > 254 || !s.gruppi.every(nome)) throw no('gruppi non validi')
  try { const t = stratiDaTesto(s); for (const z of t.zone) if (z !== 255 && z >= s.gruppi.length) throw new Error() } catch { throw no('dati in una forma sconosciuta') }
  const pc = (o: unknown) => !!o && typeof o === 'object' && Object.entries(o).every(([k, v]) => IDS.includes(k) && typeof v === 'number' && v >= 0 && v <= 100)
  if (!pc(s.percentuali) || !s.per_pezzo || typeof s.per_pezzo !== 'object' || !Object.entries(s.per_pezzo).every(([g, o]) => s.gruppi.includes(g) && pc(o))) throw no('percentuali non valide')
  return { formato: s.formato, triangoli: s.triangoli, punti: s.punti, strati: s.strati, distanze: s.distanze, zone: s.zone, gruppi: s.gruppi, percentuali: s.percentuali, per_pezzo: s.per_pezzo }
}

export function gusciValidi (x: unknown): GusciSalvati {
  const g = x as GusciSalvati, no = (t: string) => new ErroreComune(`Gusci: ${t}`, 'BC-0001')
  if (!g || typeof g !== 'object' || g.formato !== 'gusci-banco/1') throw no('formato sconosciuto')
  if (!intero(g.triangoli, 1, 2e7) || !Array.isArray(g.gusci) || g.gusci.length < 1 || g.gusci.length > 65535) throw no('numeri non validi')
  for (const u of g.gusci) if (!u || !nome(u.nome) || !IDS.includes(u.strato) || !(u.zona === null || nome(u.zona)) || !intero(u.triangoli, 1, g.triangoli) || typeof u.acceso !== 'boolean') throw no(`guscio «${String(u?.nome)}» non valido`)
  try { gusciDaTesto(g) } catch { throw no('dati in una forma sconosciuta') }
  return { formato: g.formato, triangoli: g.triangoli, guscio: g.guscio, gusci: g.gusci.map((u) => ({ nome: u.nome.trim(), strato: u.strato, zona: u.zona, triangoli: u.triangoli, ...(u.frammenti ? { frammenti: true } : {}), acceso: u.acceso })) }
}

export function salvaStrati (ctx: Contesto, d: { codice: string; strati: unknown }): VoceSalvata {
  const s = stratiValidi(d.strati)
  return salva(ctx, { codice: d.codice, voce: 'strati', versione: VERSIONE_STRATI, parametri: { soglie: STRATI.map((x) => x.max === Infinity ? null : x.max) }, dati: s })
}
export function salvaGusci (ctx: Contesto, d: { codice: string; gusci: unknown }): VoceSalvata {
  const g = gusciValidi(d.gusci)
  return salva(ctx, { codice: d.codice, voce: 'gusci', versione: VERSIONE_STRATI, parametri: { minimo: 600 }, dati: g })
}
