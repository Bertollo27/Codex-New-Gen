// IL PONTE COL RICONOSCITORE A ZONE (PRG-0009, programma residente sul PC del master, 127.0.0.1:4520). Il Banco scrive
// le foto del modello nel suo fascicolo (riconoscitore/_zone/<codice>/, info.json per ultimo), chiede il lavoro e,
// quando il riconoscitore ha scritto la risposta (riconoscitore/<codice>.banco.json, voce «zone» zone/1), la controlla
// e la salva nel fascicolo come voce «zone». Solo Node: si prova con un riconoscitore finto.
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { cartella, catena, leggiVoce, salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { StatoCatena, VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import type { ZoneRiconoscitore } from '../colore/riconoscitore.ts'
import { propostaValida } from '../colore/proposta.ts'
import type { Scheletro } from '../scheletro/forme.ts'
import { importaProposta } from '../archivio/ponte.ts'
import { propostaGruppoValida, type GruppoProposta } from '../colore/gruppo.ts'

/** Gli angoli delle foto (come il cantiere: 8 attorno) e il lato in pixel. */
export const ANGOLI_ZONE = [0, 45, 90, 135, 180, 225, 270, 315]
export const LATO_ZONE = 1024
export const INDIRIZZO = () => process.env.BANCO_RICONOSCITORE || 'http://127.0.0.1:4520'

/** Le foto dall'officina: per ogni angolo la foto a colori (PNG) e quella a numeri di faccia (uint32 per pixel). */
export interface FotoZone { lato: number; nfacce: number; viste: { angolo: number; col: Uint8Array; id: Uint8Array }[]; facce: Uint8Array }

export const cartellaRic = (ctx: Contesto, codice: string) => join(cartella(ctx, codice), 'riconoscitore')
export const cartellaFoto = (ctx: Contesto, codice: string) => join(cartellaRic(ctx, codice), '_zone', codice)
export const fileRisposta = (ctx: Contesto, codice: string) => join(cartellaRic(ctx, codice), `${codice}.banco.json`)

const byte = (x: unknown) => x instanceof Uint8Array ? x : x instanceof ArrayBuffer ? new Uint8Array(x) : null
const PNG = [0x89, 0x50, 0x4e, 0x47]

/** Ciò che arriva dall'officina viene da un'altra finestra: si controlla la forma prima di scriverlo. */
export function fotoZoneValide (x: unknown): FotoZone {
  const f = x as FotoZone, no = (t: string) => new ErroreComune(`Foto per il riconoscitore: ${t}`, 'BD-0016')
  if (!f || typeof f !== 'object' || !Number.isInteger(f.lato) || f.lato < 64 || f.lato > 4096) throw no('lato non valido')
  if (!Number.isInteger(f.nfacce) || f.nfacce < 1 || f.nfacce > 2e7) throw no('numero di triangoli non valido')
  if (!Array.isArray(f.viste) || !f.viste.length || f.viste.length > 64) throw no('viste mancanti')
  const viste = f.viste.map((v, i) => {
    const col = byte(v?.col), id = byte(v?.id)
    if (!Number.isFinite(v?.angolo) || !col || !id) throw no(`vista ${i + 1} incompleta`)
    if (!PNG.every((b, k) => col[k] === b)) throw no(`vista ${i + 1}: la foto a colori non è un PNG`)
    if (id.byteLength !== f.lato * f.lato * 4) throw no(`vista ${i + 1}: ${id.byteLength} byte di numeri invece di ${f.lato * f.lato * 4}`)
    return { angolo: Math.round(v.angolo), col, id }
  })
  const facce = byte(f.facce)
  if (!facce || facce.byteLength !== f.nfacce * 12) throw no('facce saldate di lunghezza sbagliata')
  return { lato: f.lato, nfacce: f.nfacce, viste, facce }
}

/** Scrive le foto e, per ultimo, info.json: il riconoscitore non legge mai un lavoro a metà. */
export function scriviFotoZone (ctx: Contesto, d: { codice: string; nome: string; foto: unknown }): { cartella: string; nfacce: number } {
  const f = fotoZoneValide(d.foto), dir = cartellaFoto(ctx, d.codice)
  mkdirSync(dir, { recursive: true })
  for (const v of f.viste) { writeFileSync(join(dir, `col_${v.angolo}.png`), v.col); writeFileSync(join(dir, `id_${v.angolo}.bin`), v.id) }
  writeFileSync(join(dir, 'facce.bin'), f.facce)
  const info = { LATO: f.lato, angoli: f.viste.map((v) => v.angolo), nfacce: f.nfacce, chiave: d.codice, modello: d.nome, banco: fileRisposta(ctx, d.codice) }
  writeFileSync(join(dir, 'info.json.tmp'), JSON.stringify(info)); renameSync(join(dir, 'info.json.tmp'), join(dir, 'info.json'))
  return { cartella: dir, nfacce: f.nfacce }
}

/** Il numero di triangoli delle foto già fatte (null se le foto non ci sono). */
export function fotoFatte (ctx: Contesto, codice: string): number | null {
  try { const i = JSON.parse(readFileSync(join(cartellaFoto(ctx, codice), 'info.json'), 'utf8')); return Number.isInteger(i.nfacce) ? i.nfacce : null } catch { return null }
}

/** Chiede il lavoro al riconoscitore. Se non risponde: BD-0018, col testo per Nico. */
export async function chiediLavoro (cartellaLavoro: string, ms = 5000): Promise<void> {
  const no = (t: string) => new ErroreComune(`Il riconoscitore a zone non risponde (${t}): è acceso su questo PC? Poi premi «Riprova».`, 'BD-0018')
  let r: Response
  try { r = await fetch(`${INDIRIZZO()}/lavoro`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ cartella: cartellaLavoro }), signal: AbortSignal.timeout(ms) }) } catch (e) { throw no((e as Error).name === 'TimeoutError' ? `${ms / 1000} s senza risposta` : 'nessuna connessione') }
  if (!r.ok) throw no(`risposta ${r.status}`)
}

/** Controlla la voce «zone» del riconoscitore: formato, lunghezza uguale ai triangoli del modello, etichette 0-3. */
export function zoneValide (x: unknown, nfacce: number): ZoneRiconoscitore {
  const z = x as ZoneRiconoscitore, no = (t: string) => new ErroreComune(`Risposta del riconoscitore: ${t}`, 'BD-0019')
  if (!z || typeof z !== 'object' || z.formato !== 'zone/1') throw no('formato sconosciuto')
  if (!z.programma || typeof z.programma.codice !== 'string' || typeof z.programma.versione !== 'string') throw no('programma mancante')
  if (typeof z.impronta !== 'string' || typeof z.lab !== 'string') throw no('impronta o etichette mancanti')
  const lab = Buffer.from(z.lab, 'base64')
  if (lab.length !== nfacce || z.facce !== nfacce) throw no(`etichette per ${lab.length} triangoli, il modello ne ha ${nfacce}: rifai le foto`)
  for (let i = 0; i < lab.length; i++) if (lab[i] > 3) throw no(`etichetta ${lab[i]} sconosciuta al triangolo ${i}`)
  return z
}

/** La risposta, se il riconoscitore l'ha scritta (null se non ancora). */
export function leggiRisposta (ctx: Contesto, codice: string, nfacce: number): ZoneRiconoscitore | null {
  const p = fileRisposta(ctx, codice)
  if (!existsSync(p)) return null
  let j: { zone?: unknown }
  try { j = JSON.parse(readFileSync(p, 'utf8')) } catch { return null }   // il riconoscitore lo sostituisce in un colpo: illeggibile = non ancora
  return j?.zone == null ? null : zoneValide(j.zone, nfacce)
}

export function salvaZoneRic (ctx: Contesto, codice: string, z: ZoneRiconoscitore): VoceSalvata {
  const { lab, facce, programma, impronta, conta, quando, formato } = z
  return salva(ctx, { codice, voce: 'zone', versione: `ric-${programma.versione}`, parametri: { programma: programma.codice, impronta }, dati: { formato, lab, facce, programma, impronta, conta: conta ?? null, quando: quando ?? null } })
}

export type StatoRic = { stato: 'fatto' | 'in corso'; catena: StatoCatena[]; nota?: string }

/**
 * Un passo del giro «pelle e vestito»: se la voce c'è già, fatto; se il riconoscitore ha risposto, si salva; se no
 * (e «avvia») si fanno le foto che mancano e si chiede il lavoro. «foto» fa le foto nell'officina, solo quando servono.
 */
export async function pelleVestito (ctx: Contesto, d: { codice: string; nome: string; avvia: boolean; foto: () => Promise<unknown> }): Promise<StatoRic> {
  const fine = (stato: StatoRic['stato'], nota?: string): StatoRic => ({ stato, catena: catena(ctx, d.codice), ...(nota ? { nota } : {}) })
  if (catena(ctx, d.codice).find((s) => s.voce === 'zone')?.stato === 'fatto') return fine('fatto')
  let n = fotoFatte(ctx, d.codice)
  const z = n == null ? null : leggiRisposta(ctx, d.codice, n)
  if (z) { salvaZoneRic(ctx, d.codice, z); return fine('fatto') }
  if (!d.avvia) return fine('in corso')
  if (n == null) n = scriviFotoZone(ctx, { codice: d.codice, nome: d.nome, foto: await d.foto() }).nfacce
  await chiediLavoro(cartellaFoto(ctx, d.codice))
  return fine('in corso', `foto pronte (${n.toLocaleString('it')} triangoli), il riconoscitore lavora`)
}

// 🧠 COMPLETA (lavoro completa/1 del riconoscitore): il campione (un byte per triangolo) in una cartella nuova accanto
// alle foto, info.json per ultimo; il riconoscitore risponde nella stessa cartella con copertura.bin e fatto.json.
export const cartellaCompleta = (ctx: Contesto, codice: string, lavoro: string) => join(cartellaRic(ctx, codice), '_completa', lavoro)
const LAVORO = /^bd-[0-9a-f]{6,64}-\d{10,16}$/

export async function chiediCompleta (ctx: Contesto, d: { codice: string; nome: string; campione: unknown; foto: () => Promise<unknown> }): Promise<{ lavoro: string; campione: number }> {
  if (typeof d.campione !== 'string') throw new ErroreComune('Completa: campione mancante', 'BC-0001')
  let n = fotoFatte(ctx, d.codice)
  if (n == null) n = scriviFotoZone(ctx, { codice: d.codice, nome: d.nome, foto: await d.foto() }).nfacce
  const c = Buffer.from(d.campione, 'base64')
  if (c.length !== n) throw new ErroreComune(`Completa: il campione è per ${c.length} triangoli, le foto per ${n}`, 'BC-0001')
  let quanti = 0; for (let i = 0; i < c.length; i++) if (c[i]) { c[i] = 1; quanti++ }
  if (!quanti) throw new ErroreComune('Completa: la scelta azzurra è vuota, scegli prima un pezzo della cosa', 'BC-0001')
  const lavoro = `${d.codice}-${Date.now()}`, dir = cartellaCompleta(ctx, d.codice, lavoro)
  mkdirSync(dir, { recursive: true }); writeFileSync(join(dir, 'campione.bin'), c)
  const info = { tipo: 'completa', formato: 'completa/1', chiave: d.codice, modello: d.nome, nfacce: n, campione: quanti, foto: `_zone/${d.codice}` }
  writeFileSync(join(dir, 'info.json.tmp'), JSON.stringify(info)); renameSync(join(dir, 'info.json.tmp'), join(dir, 'info.json'))
  await chiediLavoro(dir)
  return { lavoro, campione: quanti }
}

/** L'esito di un lavoro Completa: copertura null se non ancora, se no base64 (un byte per triangolo). */
export function esitoCompleta (ctx: Contesto, d: { codice: string; lavoro: unknown }): { copertura: string | null } {
  if (typeof d.lavoro !== 'string' || !LAVORO.test(d.lavoro) || !d.lavoro.startsWith(d.codice + '-')) throw new ErroreComune('Completa: lavoro sconosciuto', 'BC-0001')
  const dir = cartellaCompleta(ctx, d.codice, d.lavoro)
  let fatto: { errore?: unknown }
  try { fatto = JSON.parse(readFileSync(join(dir, 'fatto.json'), 'utf8')) } catch { return { copertura: null } }   // non ancora (o a metà)
  if (fatto?.errore) throw new ErroreComune(`Il riconoscitore non è riuscito a completare: ${String(fatto.errore).slice(0, 300)}`, 'BD-0020')
  const n = JSON.parse(readFileSync(join(dir, 'info.json'), 'utf8')).nfacce
  let cop: Buffer
  try { cop = readFileSync(join(dir, 'copertura.bin')) } catch { throw new ErroreComune('Risposta del riconoscitore: manca copertura.bin', 'BD-0019') }
  if (cop.length !== n) throw new ErroreComune(`Risposta del riconoscitore: copertura per ${cop.length} triangoli invece di ${n}`, 'BD-0019')
  for (let i = 0; i < cop.length; i++) if (cop[i] > 100 && cop[i] !== 255) throw new ErroreComune(`Risposta del riconoscitore: copertura ${cop[i]} al triangolo ${i}`, 'BD-0019')
  return { copertura: cop.toString('base64') }
}

// 🔍 SCANSIONE A PEZZI (lavoro scansione/1 del riconoscitore, Nico 21/12 06:45: «scansionato a pezzi l'intero modello»).
// Il Banco scrive solo info.json (il riconoscitore legge da sé il .glb nella libreria, nell'ordine dei triangoli del
// Banco) in una cartella nuova; il riconoscitore risponde nella stessa cartella con <codice>.pezzi_proposta.json e, per
// ultimo, fatto.json. La proposta entra nella voce «pezzi_proposta». Un lavoro lasciato a metà (riconoscitore spento)
// resta lì: il riconoscitore lo prende da solo quando si accende, il Banco non ne chiede un altro per 30 minuti.
export const cartellaScansioni = (ctx: Contesto, codice: string) => join(cartellaRic(ctx, codice), '_scansione')
export const ATTESA_SCANSIONE = 30 * 60_000

export type StatoScansione = { stato: 'fatto' | 'in corso' | 'ferma'; catena: StatoCatena[]; lavoro?: string; nota?: string }

/** L'ultimo lavoro di scansione del modello (la cartella più nuova), o null. */
function ultimaScansione (ctx: Contesto, codice: string): { lavoro: string; dir: string; ms: number } | null {
  const base = cartellaScansioni(ctx, codice)
  if (!existsSync(base)) return null
  const re = new RegExp(`^${codice}-(\\d{10,16})$`)
  let meglio: { lavoro: string; dir: string; ms: number } | null = null
  for (const n of readdirSync(base)) { const m = re.exec(n); if (m && (!meglio || +m[1] > meglio.ms)) meglio = { lavoro: n, dir: join(base, n), ms: +m[1] } }
  return meglio
}

/**
 * Lo scheletro del modello per il riconoscitore (campo facoltativo «scheletro» di scansione/1, chiesto dal thread del
 * riconoscitore il 22/12 per ricavare le zone del corpo dalle ossa invece che dai riquadri fissi). Spazio «banco»: le
 * coordinate della scena del file glTF (Y in alto) moltiplicate per la scala del Banco, cioè ×0,01 se il modello è
 * alto più di 20 unità, ×0,001 se più di 200, altrimenti ×1 (src/modello/carica.ts). Senza scheletro, niente campo.
 */
export function scheletroPerScansione (ctx: Contesto, codice: string): { scheletro?: { spazio: 'banco'; punti: Record<string, [number, number, number]> } } {
  let s: Scheletro
  try { s = leggiVoce(ctx, { codice, voce: 'scheletro' }).dati as Scheletro } catch { return {} }
  const punti: Record<string, [number, number, number]> = {}
  for (const [nome, p] of Object.entries(s?.punti ?? {})) {
    const x = p?.xyz
    if (Array.isArray(x) && x.length === 3 && x.every((v) => Number.isFinite(v))) punti[nome] = [+x[0].toFixed(5), +x[1].toFixed(5), +x[2].toFixed(5)]
  }
  return Object.keys(punti).length ? { scheletro: { spazio: 'banco', punti } } : {}
}

/**
 * Un passo della scansione: voce già nel fascicolo → fatto; risposta arrivata → si controlla e si salva; lavoro in
 * corso → in corso; se no (e «avvia») si scrive il lavoro e lo si chiede. Un riconoscitore spento non blocca: il lavoro
 * aspetta nella cartella. Un errore del riconoscitore ferma la scansione col suo testo (si riprova con «avvia»).
 */
export async function scansione (ctx: Contesto, d: { codice: string; modello: string; nfacce: unknown; avvia: boolean; adesso?: number }): Promise<StatoScansione> {
  const fine = (stato: StatoScansione['stato'], extra: Partial<StatoScansione> = {}): StatoScansione => ({ stato, catena: catena(ctx, d.codice), ...extra })
  if (!Number.isInteger(d.nfacce) || (d.nfacce as number) < 1 || (d.nfacce as number) > 2e7) throw new ErroreComune('Scansione: numero di triangoli non valido', 'BC-0001')
  const n = d.nfacce as number, adesso = d.adesso ?? Date.now()
  if (catena(ctx, d.codice).find((s) => s.voce === 'pezzi_proposta')?.stato !== 'manca' && !d.avvia) return fine('fatto')
  const u = ultimaScansione(ctx, d.codice)
  if (u) {
    let fatto: { errore?: unknown } | null = null
    try { fatto = JSON.parse(readFileSync(join(u.dir, 'fatto.json'), 'utf8')) } catch { /* non ancora */ }
    if (fatto && !fatto.errore) {
      let p: unknown
      try { p = JSON.parse(readFileSync(join(u.dir, `${d.codice}.pezzi_proposta.json`), 'utf8')) } catch { throw new ErroreComune('Risposta del riconoscitore: manca la proposta dei pezzi', 'BD-0019') }
      const q = propostaValida(p)
      if (q.facce !== n) throw new ErroreComune(`Risposta del riconoscitore: proposta per ${q.facce} triangoli, il modello ne ha ${n}`, 'BD-0019')
      const r = importaProposta(ctx, { codice: d.codice, json: q as unknown as Record<string, unknown> })
      if (r.importate.length || !d.avvia) return fine('fatto', { lavoro: u.lavoro })
    } else if (fatto?.errore && !d.avvia) return fine('ferma', { lavoro: u.lavoro, nota: `il riconoscitore non è riuscito: ${String(fatto.errore).slice(0, 300)}` })
    else if (!fatto && adesso - u.ms < ATTESA_SCANSIONE) return fine('in corso', { lavoro: u.lavoro, nota: 'il riconoscitore lavora' })
  }
  if (!d.avvia) return fine(u ? 'ferma' : 'in corso', u ? { lavoro: u.lavoro, nota: 'il riconoscitore non ha risposto in 30 minuti' } : {})
  const lavoro = `${d.codice}-${adesso}`, dir = join(cartellaScansioni(ctx, d.codice), lavoro)
  mkdirSync(dir, { recursive: true })
  const info = { tipo: 'scansione', formato: 'scansione/1', chiave: d.codice, modello: d.modello, nfacce: n, ...scheletroPerScansione(ctx, d.codice) }
  writeFileSync(join(dir, 'info.json.tmp'), JSON.stringify(info)); renameSync(join(dir, 'info.json.tmp'), join(dir, 'info.json'))
  try { await chiediLavoro(dir) } catch { return fine('in corso', { lavoro, nota: 'il riconoscitore non risponde: il lavoro aspetta che si accenda' }) }
  return fine('in corso', { lavoro, nota: 'il riconoscitore lavora' })
}

// 🧩 PROPOSTE SUL GRUPPO (lavoro gruppo/1, concordato col riconoscitore il 21/12): il Banco scrive gruppo.bin (un byte
// per triangolo, 1 = nel gruppo) e per ultimo info.json; il riconoscitore fotografa solo il gruppo e risponde con
// <codice>.gruppo.json (gruppo-proposta/1) e, per ultimo, fatto.json. Un riconoscitore spento non blocca: il lavoro aspetta.
export const cartellaGruppi = (ctx: Contesto, codice: string) => join(cartellaRic(ctx, codice), '_gruppo')

export async function chiediGruppo (ctx: Contesto, d: { codice: string; modello: string; nome: unknown; gruppo: unknown; nfacce: unknown; adesso?: number }): Promise<{ lavoro: string; nota?: string }> {
  if (!Number.isInteger(d.nfacce) || (d.nfacce as number) < 1 || (d.nfacce as number) > 2e7) throw new ErroreComune('Gruppo: numero di triangoli non valido', 'BC-0001')
  if (typeof d.nome !== 'string' || !d.nome.trim() || d.nome.length > 80) throw new ErroreComune('Gruppo: serve un nome', 'BC-0001')
  if (typeof d.gruppo !== 'string') throw new ErroreComune('Gruppo: triangoli mancanti', 'BC-0001')
  const n = d.nfacce as number, g = Buffer.from(d.gruppo, 'base64')
  if (g.length !== n) throw new ErroreComune(`Gruppo: ${g.length} triangoli invece di ${n}`, 'BC-0001')
  let quanti = 0; for (let i = 0; i < g.length; i++) if (g[i]) { g[i] = 1; quanti++ }
  if (!quanti) throw new ErroreComune('Gruppo: è vuoto', 'BC-0001')
  const lavoro = `${d.codice}-${d.adesso ?? Date.now()}`, dir = join(cartellaGruppi(ctx, d.codice), lavoro)
  mkdirSync(dir, { recursive: true }); writeFileSync(join(dir, 'gruppo.bin'), g)
  const info = { tipo: 'gruppo', formato: 'gruppo/1', chiave: d.codice, modello: d.modello, nfacce: n, nome: d.nome.trim() }
  writeFileSync(join(dir, 'info.json.tmp'), JSON.stringify(info)); renameSync(join(dir, 'info.json.tmp'), join(dir, 'info.json'))
  try { await chiediLavoro(dir) } catch { return { lavoro, nota: 'il riconoscitore non risponde: il lavoro aspetta che si accenda' } }
  return { lavoro }
}

/** L'esito di un lavoro gruppo/1: null se non ancora; se no la proposta controllata. */
export function esitoGruppo (ctx: Contesto, d: { codice: string; lavoro: unknown }): { proposta: GruppoProposta | null } {
  if (typeof d.lavoro !== 'string' || !LAVORO.test(d.lavoro) || !d.lavoro.startsWith(d.codice + '-')) throw new ErroreComune('Gruppo: lavoro sconosciuto', 'BC-0001')
  const dir = join(cartellaGruppi(ctx, d.codice), d.lavoro)
  let fatto: { errore?: unknown }
  try { fatto = JSON.parse(readFileSync(join(dir, 'fatto.json'), 'utf8')) } catch { return { proposta: null } }
  if (fatto?.errore) throw new ErroreComune(`Il riconoscitore non è riuscito a guardare il gruppo: ${String(fatto.errore).slice(0, 300)}`, 'BD-0020')
  let p: unknown
  try { p = JSON.parse(readFileSync(join(dir, `${d.codice}.gruppo.json`), 'utf8')) } catch { throw new ErroreComune('Risposta del riconoscitore: manca la proposta sul gruppo', 'BD-0019') }
  return { proposta: propostaGruppoValida(p) }
}
