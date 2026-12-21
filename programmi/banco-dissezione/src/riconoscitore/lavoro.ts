// IL PONTE COL RICONOSCITORE A ZONE (PRG-0009, programma residente sul PC del master, 127.0.0.1:4520). Il Banco scrive
// le foto del modello nel suo fascicolo (riconoscitore/_zone/<codice>/, info.json per ultimo), chiede il lavoro e,
// quando il riconoscitore ha scritto la risposta (riconoscitore/<codice>.banco.json, voce «zone» zone/1), la controlla
// e la salva nel fascicolo come voce «zone». Solo Node: si prova con un riconoscitore finto.
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { cartella, catena, salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { StatoCatena, VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import type { ZoneRiconoscitore } from '../colore/riconoscitore.ts'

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
