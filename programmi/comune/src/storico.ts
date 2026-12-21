// LO STORICO DEI FILE (Nico 21/12: annullare le modifiche e non perdere il lavoro): prima di sostituire un file se ne
// tiene la versione di prima in una cartella a parte (000001.json, 000002.json…, le ultime `quante`), solo se cambia
// qualcosa. «Annulla» rimette l'ultima e la toglie dallo storico; la versione che annulla va fra quelle da RIPETERE
// (Nico 21/12 23:49: «oltre all'undo ci deve essere il redo»), in <storico>/ripeti/. «Ripeti» la rimette; un salvataggio
// nuovo svuota le versioni da ripetere (come in ogni programma). Serve alle voci del fascicolo e a ogni programma che
// salva file JSON suoi (la Bottega: catalogo e profili). Scritture atomiche come tutto il resto.
import { copyFileSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { esiste, leggiJson, scriviJson } from './disco.ts'
import { ErroreComune } from './errori.ts'

/** Quante versioni precedenti si tengono, di norma. */
export const STORICO = 20

/** Le versioni nello storico, dalla più vecchia alla più nuova. */
export const versioni = (dir: string): string[] => (esiste(dir) ? readdirSync(dir) : []).filter((n) => /^\d{6}\.json$/.test(n)).sort()

/** Quante versioni precedenti si possono ancora riprendere. */
export const quanteVersioni = (dir: string): number => versioni(dir).length

/** La cartella delle versioni da ripetere, dentro lo storico. */
export const cartellaRipeti = (dir: string) => join(dir, 'ripeti')

/** Quante versioni annullate si possono ripetere. */
export const quanteDaRipetere = (dir: string): number => quanteVersioni(cartellaRipeti(dir))

/** Un salvataggio nuovo: le versioni annullate non si ripetono più. */
export function svuotaRipeti (dir: string): void { rmSync(cartellaRipeti(dir), { recursive: true, force: true }) }

/**
 * Il file com'è adesso va nello storico (prima di essere sostituito); le più vecchie oltre `quante` si tolgono.
 * Di norma è un salvataggio nuovo e svuota le versioni da ripetere; il ripeti stesso passa `tieniRipeti`.
 */
export function nelloStorico (file: string, dir: string, quante = STORICO, tieniRipeti = false): void {
  if (!tieniRipeti) svuotaRipeti(dir)
  if (!esiste(file)) return
  const n = versioni(dir), dopo = n.length ? Number(n[n.length - 1].slice(0, 6)) + 1 : 1
  mkdirSync(dir, { recursive: true }); copyFileSync(file, join(dir, `${String(dopo % 1e6).padStart(6, '0')}.json`))
  for (const vecchio of versioni(dir).slice(0, -quante)) rmSync(join(dir, vecchio), { force: true })
}

/** Scrive `dati` nel file; la versione di prima va nello storico solo se il contenuto cambia. */
export function scriviConStorico (file: string, dati: unknown, dir: string, quante = STORICO): { cambiato: boolean } {
  const nuovo = JSON.stringify(dati)
  let prima: string | null = null
  if (esiste(file)) try { prima = readFileSync(file, 'utf8') } catch { prima = null }
  if (prima === nuovo) return { cambiato: false }
  nelloStorico(file, dir, quante)
  scriviJson(file, dati)
  return { cambiato: true }
}

/** La versione più recente dello storico (senza toglierla), o null. */
export function ultimaVersione (dir: string): string | null { const n = versioni(dir); return n.length ? join(dir, n[n.length - 1]) : null }

/**
 * ↶ ANNULLA un file: torna la versione salvata prima dell'ultima e lo storico si accorcia di una. Dà i dati ripresi.
 * BC-0013 se non c'è niente da riprendere, BC-0008 se la copia è rotta (e allora non tocca niente).
 */
export function annullaFile<T = unknown> (file: string, dir: string, cosa = 'File'): T {
  const f = ultimaVersione(dir)
  if (!f) throw new ErroreComune(`${cosa}: niente da annullare`, 'BC-0013')
  const dati = leggiJson<T>(f, 'BC-0008', `Storico di ${cosa}`)
  // la versione di adesso si potrà ripetere
  nelloStorico(file, cartellaRipeti(dir), STORICO, true)
  rimetti(f, file)
  return dati
}

/**
 * ↷ RIPETI un file: torna la versione che l'ultimo «Annulla» aveva tolto; quella di adesso torna nello storico (si può
 * di nuovo annullare). BC-0013 se non c'è niente da ripetere, BC-0008 se la copia è rotta (e allora non tocca niente).
 */
export function ripetiFile<T = unknown> (file: string, dir: string, cosa = 'File'): T {
  const f = ultimaVersione(cartellaRipeti(dir))
  if (!f) throw new ErroreComune(`${cosa}: niente da ripetere`, 'BC-0013')
  const dati = leggiJson<T>(f, 'BC-0008', `Storico di ${cosa}`)
  nelloStorico(file, dir, STORICO, true)
  rimetti(f, file)
  return dati
}

/** La copia `da` prende il posto di `file` (in modo atomico) ed esce dalla sua cartella. */
function rimetti (da: string, file: string) {
  mkdirSync(dirname(file), { recursive: true })
  const tmp = `${file}.${process.pid}.tmp`
  copyFileSync(da, tmp); renameSync(tmp, file)
  rmSync(da, { force: true })
}
