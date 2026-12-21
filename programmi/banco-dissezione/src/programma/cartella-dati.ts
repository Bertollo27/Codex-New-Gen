// DOVE STANNO I DATI DEL BANCO (Nico 21/12/2026: libreria su D:, non in OneDrive). In ordine: la variabile BANCO_DATI
// (prove), poi «dati» in impostazioni.json nella cartella del programma per l'utente (in %APPDATA%, `app.getPath('userData')`),
// poi Documenti\Banco di Dissezione. Un'impostazione rotta o un percorso non assoluto non ferma il Banco: si usa il passo dopo.
import { existsSync, readFileSync } from 'node:fs'
import { isAbsolute, join } from 'node:path'

export function cartellaDati (env: string | undefined, cartellaUtente: string, documenti: string): string {
  if (env) return env
  const f = join(cartellaUtente, 'impostazioni.json')
  if (existsSync(f)) {
    try { const d = JSON.parse(readFileSync(f, 'utf8'))?.dati; if (typeof d === 'string' && isAbsolute(d)) return d } catch { /* impostazione rotta: Documenti */ }
  }
  return join(documenti, 'Banco di Dissezione')
}
