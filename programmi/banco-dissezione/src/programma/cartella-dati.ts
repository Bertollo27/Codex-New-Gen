// DOVE STANNO I DATI DEL BANCO (Nico 21/12/2026: libreria su D:, non in OneDrive). In ordine: la variabile BANCO_DATI
// (prove), poi «dati» in impostazioni.json nella cartella del programma per l'utente (in %APPDATA%, `app.getPath('userData')`),
// poi Documenti\Banco di Dissezione. Un'impostazione rotta o un percorso non assoluto non ferma il Banco: si usa il passo dopo.
// Guasto visto sul banco scultura (pc2 21-22/12): riaperto dall'aggiornamento (WMI, cartella di lavoro System32) è
// partito su Documenti, vuoto, con impostazioni.json giusto. Quindi: il BOM si toglie, la lettura riprova per 1,5 s, e
// da dove vengono i dati si scrive a ogni avvio in <userData>/avvio.log.
import { appendFileSync, existsSync, readFileSync } from 'node:fs'
import { isAbsolute, join } from 'node:path'

export interface Dati { dati: string; origine: string }

const aspetta = (ms: number) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms)

export function cartellaDatiSpiegata (env: string | undefined, cartellaUtente: string, documenti: string, riprovaMs = 1500): Dati {
  if (env) return { dati: env, origine: 'variabile BANCO_DATI' }
  const f = join(cartellaUtente, 'impostazioni.json')
  if (existsSync(f)) {
    let motivo = ''
    for (let t0 = Date.now(); ;) {
      try {
        const d = JSON.parse(readFileSync(f, 'utf8').replace(/^\uFEFF/, ''))?.dati
        if (typeof d === 'string' && isAbsolute(d)) return { dati: d, origine: f }
        motivo = '«dati» mancante o non assoluto'; break // il file si legge: riprovare non cambia niente
      } catch (e) { motivo = e instanceof Error ? e.message : String(e) }
      if (Date.now() - t0 >= riprovaMs) break
      aspetta(100)
    }
    return { dati: join(documenti, 'Banco di Dissezione'), origine: `Documenti: ${f} non usabile (${motivo})` }
  }
  return { dati: join(documenti, 'Banco di Dissezione'), origine: `Documenti: ${f} non c'è` }
}

export const cartellaDati = (env: string | undefined, cartellaUtente: string, documenti: string): string => cartellaDatiSpiegata(env, cartellaUtente, documenti).dati

/** Una riga per avvio in <userData>/avvio.log: versione, userData, cartella di lavoro, argomenti, dati e da dove. */
export function scriviAvvio (cartellaUtente: string, versione: string, d: Dati): void {
  try {
    appendFileSync(join(cartellaUtente, 'avvio.log'), `${new Date().toISOString().slice(0, 19)} v${versione} userData=${cartellaUtente} cwd=${process.cwd()} argv=${JSON.stringify(process.argv.slice(1))} dati=${d.dati} da ${d.origine}\n`)
  } catch { /* il diario non ferma l'avvio */ }
}
