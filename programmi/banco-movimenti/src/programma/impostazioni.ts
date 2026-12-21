// DOVE STANNO DATI E LIBRERIA, come negli altri banchi: la variabile d'ambiente (prove), poi impostazioni.json nella
// cartella del programma per l'utente (%APPDATA%\banco-movimenti), poi i posti di partenza. Un'impostazione rotta o un
// percorso non assoluto non ferma il banco: si usa il passo dopo.
//   impostazioni.json = { "dati": "D:\\NG-3D\\banco-movimenti", "libreria": "D:\\NG-3D\\libreria",
//                         "radici": [ { "nome": "Movimenti", "cartella": "D:\\NG-3D\\movimenti" } ] }
import { existsSync, readFileSync } from 'node:fs'
import { dirname, isAbsolute, join } from 'node:path'
import type { Radice } from '../laboratorio/archivio.ts'

function leggi (cartellaUtente: string): Record<string, unknown> {
  const f = join(cartellaUtente, 'impostazioni.json')
  if (!existsSync(f)) return {}
  try { const d = JSON.parse(readFileSync(f, 'utf8').replace(/^\uFEFF/, '')); return d && typeof d === 'object' ? d : {} } catch { return {} }
}
const assoluto = (x: unknown) => typeof x === 'string' && isAbsolute(x) ? x : undefined

export function cartellaDati (env: string | undefined, cartellaUtente: string, documenti: string): string {
  return env || assoluto(leggi(cartellaUtente).dati) || join(documenti, 'Banco dei movimenti')
}

/** Le cartelle da sfogliare: la libreria dei modelli (quella del banco di scultura), le radici in più delle
 *  impostazioni e in fondo gli effetti d'esempio che viaggiano col banco. */
export function radici (env: string | undefined, cartellaUtente: string, dati: string, esempi: string): Radice[] {
  const imp = leggi(cartellaUtente)
  const out: Radice[] = [{ nome: 'Libreria dei modelli', cartella: env || assoluto(imp.libreria) || join(dirname(dati), 'libreria') }]
  if (Array.isArray(imp.radici)) for (const r of imp.radici.slice(0, 20)) {
    const c = assoluto((r as Record<string, unknown>)?.cartella), n = (r as Record<string, unknown>)?.nome
    if (c) out.push({ nome: typeof n === 'string' && n.trim() ? n.trim().slice(0, 60) : c, cartella: c })
  }
  out.push({ nome: 'Effetti d\'esempio del banco', cartella: esempi })
  return out
}
