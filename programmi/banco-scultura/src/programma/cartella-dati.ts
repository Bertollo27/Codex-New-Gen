// DOVE STANNO I DATI DEL BANCO DI SCULTURA, come nel Banco di Dissezione: la variabile SCULTURA_DATI (prove), poi
// «dati» in impostazioni.json nella cartella del programma per l'utente (%APPDATA%\banco-scultura), poi
// Documenti\Banco di scultura. Un'impostazione rotta o un percorso non assoluto non ferma il banco: si usa il passo dopo.
import { existsSync, readFileSync } from 'node:fs'
import { isAbsolute, join } from 'node:path'

export function cartellaDati (env: string | undefined, cartellaUtente: string, documenti: string): string {
  if (env) return env
  const f = join(cartellaUtente, 'impostazioni.json')
  if (existsSync(f)) {
    try { const d = JSON.parse(readFileSync(f, 'utf8'))?.dati; if (typeof d === 'string' && isAbsolute(d)) return d } catch { /* impostazione rotta: Documenti */ }
  }
  return join(documenti, 'Banco di scultura')
}

/** Gli altri programmi che il banco usa per gli script (Python, Blender): «python» e «blender» in impostazioni.json. */
export function programmi (cartellaUtente: string): { python?: string; blender?: string } {
  const f = join(cartellaUtente, 'impostazioni.json')
  if (!existsSync(f)) return {}
  try {
    const d = JSON.parse(readFileSync(f, 'utf8')), r: { python?: string; blender?: string } = {}
    if (typeof d?.python === 'string' && isAbsolute(d.python)) r.python = d.python
    if (typeof d?.blender === 'string' && isAbsolute(d.blender)) r.blender = d.blender
    return r
  } catch { return {} }
}
