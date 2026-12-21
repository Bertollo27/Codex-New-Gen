// LE BOZZE: il lavoro a metà che non è ancora una voce (la scelta azzurra non registrata). La pagina la scrive nel
// fascicolo poco dopo ogni cambiamento, così una chiusura improvvisa non la perde; alla riapertura torna. Nico 21/12:
// «non perdere il lavoro se si chiude di botto». Scrittura atomica come tutto il resto (base comune).
import { rmSync } from 'node:fs'
import { join } from 'node:path'
import { esiste, leggiJson, scriviJson } from '../../../comune/src/disco.ts'
import { cartella, leggi, type Contesto } from '../../../comune/src/fascicolo.ts'
import { ErroreComune } from './errori.ts'

const NOME = /^[a-z][a-z0-9_]{0,39}$/
export const MAX_BOZZA = 64 * 1024 * 1024
const file = (ctx: Contesto, codice: string, nome: string) => join(cartella(ctx, codice), 'bozze', `${nome}.json`)

/** Scrive la bozza (o la toglie, con dati null). */
export function salvaBozza (ctx: Contesto, d: { codice: string; nome: unknown; dati: unknown }): { salvata: boolean } {
  leggi(ctx, d.codice)
  if (typeof d.nome !== 'string' || !NOME.test(d.nome)) throw new ErroreComune('Bozza: nome non valido', 'BC-0001')
  const f = file(ctx, d.codice, d.nome)
  if (d.dati == null) { rmSync(f, { force: true }); return { salvata: false } }
  const testo = JSON.stringify(d.dati)
  if (testo.length > MAX_BOZZA) throw new ErroreComune('Bozza: troppo grande', 'BC-0001')
  scriviJson(f, { nome: d.nome, dati: d.dati })
  return { salvata: true }
}

/** La bozza, o null se non c'è (o è rotta: una bozza rotta non blocca, si perde solo lei). */
export function leggiBozza (ctx: Contesto, d: { codice: string; nome: unknown }): unknown {
  leggi(ctx, d.codice)
  if (typeof d.nome !== 'string' || !NOME.test(d.nome)) throw new ErroreComune('Bozza: nome non valido', 'BC-0001')
  const f = file(ctx, d.codice, d.nome)
  if (!esiste(f)) return null
  try { return leggiJson<{ dati: unknown }>(f, 'BC-0008', 'Bozza').dati ?? null } catch { return null }
}
