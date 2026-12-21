// LE ZONE DEL COLORE nel fascicolo: il programma controlla ciò che arriva dalla pagina e lo salva come voce «colore».
import { salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import { spacchetta } from './bitset.ts'
import { MATERIALI, type ZonaColore, type ZoneColore } from './forme.ts'

export const VERSIONE_COLORE = '1'
const MAX_ZONE = 500, MAX_PASSI = 200

const no = (t: string) => new ErroreComune(`Zone del colore: ${t}`, 'BC-0001')
const lab = (x: unknown) => Array.isArray(x) && x.length === 3 && x.every((v) => typeof v === 'number' && Number.isFinite(v))

export function zoneValide (x: unknown): ZoneColore {
  const z = x as ZoneColore
  if (!z || typeof z !== 'object' || z.formato !== 'zone-colore/1') throw no('formato sconosciuto')
  if (!Number.isInteger(z.triangoli) || z.triangoli < 1 || z.triangoli > 2e7) throw no('numero di triangoli non valido')
  if (!Array.isArray(z.zone) || z.zone.length > MAX_ZONE) throw no('elenco non valido')
  const ids = new Set<string>()
  const zone = z.zone.map((q: ZonaColore, i): ZonaColore => {
    if (!q || typeof q.id !== 'string' || !/^[a-z0-9-]{1,40}$/.test(q.id) || ids.has(q.id)) throw no(`zona ${i + 1}: codice non valido o ripetuto`)
    ids.add(q.id)
    if (typeof q.nome !== 'string' || !q.nome.trim() || q.nome.length > 80) throw no(`zona ${i + 1}: serve un nome (al massimo 80 lettere)`)
    if (!(MATERIALI as readonly string[]).includes(q.materiale)) throw no(`«${q.nome}»: materiale sconosciuto «${q.materiale}»`)
    if (q.colore_lab !== undefined && !lab(q.colore_lab)) throw no(`«${q.nome}»: colore non valido`)
    if (!Array.isArray(q.passi) || q.passi.length > MAX_PASSI || !q.passi.every((p) => p && typeof p === 'object' && !Array.isArray(p))) throw no(`«${q.nome}»: passi non validi`)
    let f: Uint8Array
    try { f = spacchetta(String(q.facce), z.triangoli) } catch { throw no(`«${q.nome}»: triangoli in una forma sconosciuta`) }
    let n = 0; for (let t = 0; t < f.length; t++) n += f[t]
    if (!n) throw no(`«${q.nome}» è vuota`)
    return { id: q.id, nome: q.nome.trim(), materiale: q.materiale, ...(q.colore_lab ? { colore_lab: q.colore_lab.map((v) => +v.toFixed(1)) as ZonaColore['colore_lab'] } : {}), nascosta: !!q.nascosta, spenta: !!q.spenta, passi: q.passi, n, facce: q.facce }
  })
  return { formato: 'zone-colore/1', triangoli: z.triangoli, zone }
}

/** Salva le zone (anche nessuna: Nico le ha tolte tutte). */
export function salvaZoneColore (ctx: Contesto, d: { codice: string; zone: unknown }): VoceSalvata {
  const z = zoneValide(d.zone)
  return salva(ctx, { codice: d.codice, voce: 'colore', versione: VERSIONE_COLORE, parametri: { zone: z.zone.length }, dati: z })
}
