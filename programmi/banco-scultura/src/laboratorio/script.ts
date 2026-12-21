// IL CASSETTO DEGLI SCRIPT: gli script che servono a Claude per lavorare sul banco col minimo sforzo (analisi dei
// modelli, corpi a masse, intaglio…). Ogni cartella di script ha un script.json che li elenca; il banco li lancia
// solo da lì, col motore giusto (Python o Blender in sottofondo), in una cartella di lavoro sua: niente comandi liberi.
//   <programma>/script/script.json (quelli che viaggiano col banco)   <dati>/script/script.json (aggiunti dopo)
//   ogni lancio: <dati>/lavori/LAV-nnnn/{lancio.json, uscita.txt, …file prodotti}
import { spawn } from 'node:child_process'
import { existsSync, mkdirSync, openSync, readdirSync, closeSync, readFileSync } from 'node:fs'
import { isAbsolute, join, normalize, relative } from 'node:path'
import { leggiJson, scriviJson } from '../../../comune/src/disco.ts'
import type { Contesto } from './archivio.ts'
import { ora, registra } from './archivio.ts'
import { ErroreComune } from './errori.ts'

export interface Script {
  nome: string                       // come lo chiama Claude: «anatomia», «corpo»…
  descrizione: string
  motore: 'python' | 'blender'
  file: string                       // relativo alla cartella dello script.json
  argomenti: string[]                // nomi, in ordine; nei valori «{lavoro}» = la cartella del lancio
  minuti?: number                    // tempo massimo (di base 30)
}
export interface Programmi { python?: string; blender?: string }
export interface Lancio { codice: string; script: string; argomenti: string[]; cartella: string; inizio: string; fine?: string; uscita?: number | null; file?: string[]; coda?: string }

const ARGOMENTO = /^[^\0\n\r]{0,2000}$/

/** Gli script disponibili, dalle cartelle date (prima quelle del programma, poi quelle dei dati). */
export function elenco (cartelleScript: string[]): (Script & { cartella: string })[] {
  const tutti: (Script & { cartella: string })[] = []
  for (const c of cartelleScript) {
    const f = join(c, 'script.json')
    if (!existsSync(f)) continue
    const m = leggiJson<{ script?: Script[] }>(f, 'BS-0014', `Elenco degli script in ${c}`)
    for (const s of m.script ?? []) {
      if (typeof s?.nome !== 'string' || !/^[a-z][a-z0-9-]{0,40}$/.test(s.nome) || (s.motore !== 'python' && s.motore !== 'blender') || typeof s.file !== 'string' || !Array.isArray(s.argomenti)) throw new ErroreComune(`Script descritto male in ${f}`, 'BS-0014')
      const p = normalize(join(c, s.file))
      if (relative(c, p).startsWith('..') || isAbsolute(s.file)) throw new ErroreComune(`Lo script ${s.nome} sta fuori dalla sua cartella`, 'BS-0014')
      const i = tutti.findIndex((x) => x.nome === s.nome)
      if (i >= 0) tutti.splice(i, 1)                              // quello dei dati sostituisce quello del programma
      tutti.push({ ...s, cartella: c })
    }
  }
  return tutti
}

const cartellaLavori = (ctx: Contesto) => join(ctx.dati, 'lavori')
function nuovoCodice (ctx: Contesto) {
  const d = cartellaLavori(ctx), usati = existsSync(d) ? readdirSync(d).filter((x) => /^LAV-\d{4}$/.test(x)).map((x) => Number(x.slice(4))) : []
  return `LAV-${String(Math.max(0, ...usati) + 1).padStart(4, '0')}`
}

/** Prepara un lancio: controlla script e argomenti, crea la cartella; dà il comando da eseguire. */
export function prepara (ctx: Contesto, cartelleScript: string[], prog: Programmi, nome: unknown, argomenti: unknown) {
  const s = elenco(cartelleScript).find((x) => x.nome === nome)
  if (!s) throw new ErroreComune(`Script sconosciuto: ${String(nome)}`, 'BS-0014')
  const exe = s.motore === 'python' ? prog.python : prog.blender
  if (!exe || !existsSync(exe)) throw new ErroreComune(`Manca il programma «${s.motore}» per lo script ${s.nome}: va indicato in impostazioni.json`, 'BS-0015')
  const valori = argomenti == null ? {} : argomenti
  if (typeof valori !== 'object' || Array.isArray(valori)) throw new ErroreComune('Gli argomenti vanno dati per nome', 'BS-0014')
  const codice = nuovoCodice(ctx), cartella = join(cartellaLavori(ctx), codice)
  const args = s.argomenti.map((a) => {
    const v = (valori as Record<string, unknown>)[a]
    const t = v == null ? '' : typeof v === 'string' || typeof v === 'number' ? String(v) : JSON.stringify(v)
    if (!ARGOMENTO.test(t)) throw new ErroreComune(`Argomento «${a}» non valido`, 'BS-0014')
    return t.replaceAll('{lavoro}', cartella)
  })
  const file = join(s.cartella, s.file)
  // Blender: lo script parte da avvio_blender.py della stessa cartella del banco, che gli lascia solo i suoi argomenti
  const riga = s.motore === 'python' ? [file, ...args] : ['--background', '--factory-startup', '--python', join(s.cartella === cartelleScript[0] ? s.cartella : cartelleScript[0], 'avvio_blender.py'), '--', file, ...args]
  mkdirSync(cartella, { recursive: true })
  const l: Lancio = { codice, script: s.nome, argomenti: args, cartella, inizio: ora(ctx) }
  scriviJson(join(cartella, 'lancio.json'), l)
  return { lancio: l, exe, riga, minuti: s.minuti ?? 30 }
}

/** Lancia uno script e aspetta la fine (o il tempo massimo). L'uscita va in uscita.txt; l'esito dice cosa ha prodotto. */
export function lancia (ctx: Contesto, cartelleScript: string[], prog: Programmi, nome: unknown, argomenti: unknown): Promise<Lancio> {
  const { lancio, exe, riga, minuti } = prepara(ctx, cartelleScript, prog, nome, argomenti)
  registra(ctx, 'script.lancia', { codice: lancio.codice, script: lancio.script })
  return new Promise((ok) => {
    const out = openSync(join(lancio.cartella, 'uscita.txt'), 'a')
    const p = spawn(exe, riga, { cwd: lancio.cartella, stdio: ['ignore', out, out], windowsHide: true, env: { ...process.env, PYTHONIOENCODING: 'utf-8', BANCO_LAVORO: lancio.cartella } })
    const tempo = setTimeout(() => p.kill(), minuti * 60_000)
    const fine = (uscita: number | null) => {
      clearTimeout(tempo); closeSync(out)
      const testo = readFileSync(join(lancio.cartella, 'uscita.txt'), 'utf8')
      const l: Lancio = { ...lancio, fine: ora(ctx), uscita, file: readdirSync(lancio.cartella).filter((f) => f !== 'lancio.json' && f !== 'uscita.txt').sort(), coda: testo.slice(-4000) }
      scriviJson(join(lancio.cartella, 'lancio.json'), l); registra(ctx, 'script.fine', { codice: l.codice, uscita })
      ok(l)
    }
    p.on('error', (e) => { closeSync(openSync(join(lancio.cartella, 'uscita.txt'), 'a')); fine(-1); void e })
    p.on('exit', (c) => fine(c))
  })
}
