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
