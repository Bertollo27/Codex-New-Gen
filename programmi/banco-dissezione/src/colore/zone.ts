// LE VOCI DELLA FASE COLORE nel fascicolo: il programma controlla ciò che arriva dalla pagina e lo salva (zone nella
// voce «colore», famiglie dei pattern nella voce «famiglie», pieghe della forma nella voce «pieghe»; «pattern» e
// «margini» restano quelle del cantiere, col loro formato).
import { salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import { spacchetta, testoInByte } from './bitset.ts'
import { propostaGruppoValida, type GruppoProposta } from './gruppo.ts'
import { GRUPPI, MATERIALI, type Insieme, type PatternSalvati, type PiegheSalvate, type ZonaColore, type ZoneColore } from './forme.ts'
import { VERSIONE_MARGINI } from './margini.ts'
import { FATTA, VERSIONE_PATTERN } from './pattern.ts'

export const VERSIONE_COLORE = '1'
const MAX_ZONE = 500, MAX_PASSI = 200

const no = (t: string) => new ErroreComune(`Zone del colore: ${t}`, 'BC-0001')
/** una zona del corpo: parole minuscole col trattino basso (testa, braccio_sx, mantello) */
const corpoValido = (c: unknown) => typeof c === 'string' && /^[a-z][a-z0-9_]{0,39}$/.test(c)
const tagValidi = (t: unknown) => Array.isArray(t) && t.length <= 20 && t.every((x) => typeof x === 'string' && x.trim().length > 0 && x.length <= 30)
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
    if (q.corpo !== undefined && !corpoValido(q.corpo)) throw no(`«${q.nome}»: zona del corpo non valida`)
    if (q.gruppo !== undefined && !(GRUPPI as readonly string[]).includes(q.gruppo)) throw no(`«${q.nome}»: gruppo sconosciuto «${q.gruppo}»`)
    if (q.tag !== undefined && !tagValidi(q.tag)) throw no(`«${q.nome}»: tag non validi`)
    return { id: q.id, nome: q.nome.trim(), materiale: q.materiale, ...(q.colore_lab ? { colore_lab: q.colore_lab.map((v) => +v.toFixed(1)) as ZonaColore['colore_lab'] } : {}), nascosta: !!q.nascosta, spenta: !!q.spenta, passi: q.passi, n, facce: q.facce,
      ...(q.corpo ? { corpo: q.corpo } : {}), ...(q.gruppo ? { gruppo: q.gruppo } : {}), ...(q.tag?.length ? { tag: [...new Set(q.tag.map((t) => t.trim()))] } : {}) }
  })
  if (z.applicate !== undefined && (!Array.isArray(z.applicate) || z.applicate.length > 100 || !z.applicate.every((a) => typeof a === 'string' && a.length <= 80))) throw no('automatismi applicati non validi')
  for (const [k, l] of [['confermate', z.confermate], ['corpi_extra', z.corpi_extra]] as const) if (l !== undefined && (!Array.isArray(l) || l.length > 40 || !l.every(corpoValido))) throw no(`${k === 'confermate' ? 'zone confermate' : 'zone in più'} non valide`)
  const insiemi = insiemiValidi(z.insiemi, ids)
  return { formato: 'zone-colore/1', triangoli: z.triangoli, zone, ...(z.applicate?.length ? { applicate: [...new Set(z.applicate)] } : {}),
    ...(z.confermate?.length ? { confermate: [...new Set(z.confermate)] } : {}), ...(z.corpi_extra?.length ? { corpi_extra: [...new Set(z.corpi_extra)] } : {}),
    ...(insiemi.length ? { insiemi } : {}) }
}

/** I gruppi composti: nome, pezzi che esistono, ogni pezzo in un gruppo solo. */
function insiemiValidi (x: unknown, ids: Set<string>): Insieme[] {
  if (x === undefined) return []
  if (!Array.isArray(x) || x.length > 200) throw no('gruppi composti non validi')
  const usati = new Set<string>(), visti = new Set<string>()
  return x.map((g: Insieme, i): Insieme => {
    if (!g || typeof g.id !== 'string' || !/^[a-z0-9-]{1,40}$/.test(g.id) || visti.has(g.id)) throw no(`gruppo composto ${i + 1}: codice non valido o ripetuto`)
    visti.add(g.id)
    if (typeof g.nome !== 'string' || !g.nome.trim() || g.nome.length > 80) throw no(`gruppo composto ${i + 1}: serve un nome (al massimo 80 lettere)`)
    if (!Array.isArray(g.pezzi) || !g.pezzi.length || g.pezzi.length > 500) throw no(`«${g.nome}»: servono dei pezzi`)
    for (const p of g.pezzi) {
      if (typeof p !== 'string' || !ids.has(p)) throw no(`«${g.nome}»: pezzo sconosciuto «${String(p)}»`)
      if (usati.has(p)) throw no(`«${g.nome}»: un pezzo sta già in un altro gruppo`)
      usati.add(p)
    }
    if (g.lavoro !== undefined && (typeof g.lavoro !== 'string' || !/^bd-[0-9a-f]{6,64}-\d{10,16}$/.test(g.lavoro))) throw no(`«${g.nome}»: lavoro del riconoscitore non valido`)
    if (g.tipo !== undefined && (typeof g.tipo !== 'string' || !/^[a-z][a-z0-9_]{0,39}$/.test(g.tipo))) throw no(`«${g.nome}»: tipo non valido`)
    let proposta: GruppoProposta | undefined
    if (g.proposta !== undefined) { try { proposta = propostaGruppoValida(g.proposta) } catch { throw no(`«${g.nome}»: proposta del riconoscitore non valida`) } }
    return { id: g.id, nome: g.nome.trim(), pezzi: [...g.pezzi], ...(g.lavoro ? { lavoro: g.lavoro } : {}), ...(proposta ? { proposta } : {}), ...(g.tipo ? { tipo: g.tipo } : {}) }
  })
}

/** Salva le zone (anche nessuna: Nico le ha tolte tutte). */
export function salvaZoneColore (ctx: Contesto, d: { codice: string; zone: unknown }): VoceSalvata {
  const z = zoneValide(d.zone)
  return salva(ctx, { codice: d.codice, voce: 'colore', versione: VERSIONE_COLORE, parametri: { zone: z.zone.length }, dati: z })
}

const numeri = (x: unknown, n: number) => Array.isArray(x) && x.length === n && x.every((v) => typeof v === 'number' && Number.isFinite(v))

export function patternValidi (x: unknown): PatternSalvati {
  const p = x as PatternSalvati, no = (t: string) => new ErroreComune(`Pattern: ${t}`, 'BC-0001')
  if (!p || typeof p !== 'object' || p.formato !== 'pattern-banco/1') throw no('formato sconosciuto')
  if (!Number.isInteger(p.triangoli) || p.triangoli < 1 || p.triangoli > 2e7) throw no('numero di triangoli non valido')
  if (!Number.isInteger(p.k) || p.k < 0 || p.k > 64) throw no('numero di famiglie non valido')
  if (!Array.isArray(p.centri) || p.centri.length !== p.k || !p.centri.every((c) => numeri(c, 6)) || !numeri(p.media, 6) || !numeri(p.scala, 6)) throw no('firme non valide')
  if (!Array.isArray(p.voci) || p.voci.length !== p.k || !p.voci.every((v) => v && typeof v.nome === 'string' && v.nome.trim() && v.nome.length <= 80 && (MATERIALI as readonly string[]).includes(v.materiale))) throw no('nomi o materiali non validi')
  let f: Uint8Array
  try { f = testoInByte(String(p.facce), p.triangoli) } catch { throw no('triangoli in una forma sconosciuta') }
  for (let t = 0; t < f.length; t++) if (f[t] !== FATTA && f[t] >= p.k) throw no(`il triangolo ${t} è in una famiglia che non c'è`)
  return { formato: p.formato, triangoli: p.triangoli, k: p.k, centri: p.centri, media: p.media, scala: p.scala, voci: p.voci.map((v) => ({ nome: v.nome.trim(), materiale: v.materiale })), facce: p.facce }
}

export function salvaPattern (ctx: Contesto, d: { codice: string; pattern: unknown }): VoceSalvata {
  const p = patternValidi(d.pattern)
  return salva(ctx, { codice: d.codice, voce: 'famiglie', versione: VERSIONE_PATTERN, parametri: { k: p.k }, dati: p })
}

export function piegheValide (x: unknown): PiegheSalvate {
  const p = x as PiegheSalvate, no = (t: string) => new ErroreComune(`Pieghe: ${t}`, 'BC-0001')
  if (!p || typeof p !== 'object' || p.formato !== 'pieghe-banco/1') throw no('formato sconosciuto')
  if (!Number.isInteger(p.triangoli) || p.triangoli < 1 || p.triangoli > 2e7) throw no('numero di triangoli non valido')
  if (!Number.isInteger(p.punti) || p.punti < 3 || p.punti > p.triangoli * 3) throw no('numero di punti non valido')
  try { testoInByte(String(p.valori), p.punti) } catch { throw no('valori in una forma sconosciuta') }
  return { formato: p.formato, triangoli: p.triangoli, punti: p.punti, valori: p.valori }
}

export function salvaPieghe (ctx: Contesto, d: { codice: string; pieghe: unknown }): VoceSalvata {
  const p = piegheValide(d.pieghe)
  return salva(ctx, { codice: d.codice, voce: 'pieghe', versione: VERSIONE_MARGINI, parametri: { punti: p.punti, giri: 15 }, dati: p })
}
