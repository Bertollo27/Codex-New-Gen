// LA COTTURA (grado 2): il back lancia Blender sul progetto grezzo con la camera del suo livello e tiene il risultato
// (immagini e maschere) in dati/mondo-3d/cotture/<progetto>/. Una cottura per progetto alla volta; l'ultima riuscita
// resta finché la nuova non è finita. Lo script di Blender è moduli/mondo-3d/blender/cuoci.py.
// Blender si trova da NG_BLENDER, poi dal percorso salvato dal master (mondo3d.cottura.blender). Quando il modulo entra
// nel core, il lancio passa dal centralino del nucleo (regola A34) e il manifesto PRG-0001 in installazione/.

import { spawn } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, renameSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { Errore, type Contesto } from './catalogo.ts'
import { grezzo, vista } from './progetti.ts'
import { camera } from './camera.ts'
import { codiceBase } from './vocabolario.ts'
import type { Cottura, Livello } from '../condiviso.ts'

const SCRIPT = resolve(import.meta.dirname, '..', 'blender', 'cuoci.py')
/** Pixel per metro: il Luogo come le BM (100 px/m, 150 px per casella da 1,5 m); gli altri livelli stanno nel lato massimo. */
const PXM: Record<Livello, number> = { luogo: 100, zona: 100, atlante: 100 }
const LATO_MAX = 4096
const CAMPIONI = 48

const cartella = (ctx: Contesto, p: string) => join(ctx.dati, 'mondo-3d', 'cotture', p)
const fileProgrammi = (ctx: Contesto) => join(ctx.dati, 'mondo-3d', 'programmi.json')

interface Stato { stato: 'in corso' | 'fatta' | 'errore'; inizio: string; fine?: string; versione: number; inclinazione: number; errore?: string; registro?: string[] }
const IN_CORSO = new Map<string, Stato>()     // chiave: dati + progetto

function salvato(ctx: Contesto): { blender?: string } {
  return existsSync(fileProgrammi(ctx)) ? JSON.parse(readFileSync(fileProgrammi(ctx), 'utf8')) : {}
}
export function blender(ctx: Contesto): string | null {
  const p = process.env.NG_BLENDER || salvato(ctx).blender
  return p && existsSync(p) ? p : null
}

export function impostaBlender(ctx: Contesto, d: { percorso?: unknown }) {
  const p = String(d.percorso ?? '').trim().replace(/^"|"$/g, '')
  if (!p || !existsSync(p) || statSync(p).isDirectory()) throw new Errore('Blender non è lì: serve il percorso del programma (blender.exe)')
  mkdirSync(join(ctx.dati, 'mondo-3d'), { recursive: true })
  writeFileSync(fileProgrammi(ctx), JSON.stringify({ ...salvato(ctx), blender: p }, null, 1))
  return { blender: p }
}

function leggiStato(ctx: Contesto, p: string): Stato | null {
  const vivo = IN_CORSO.get(ctx.dati + p)
  if (vivo) return vivo
  const f = join(cartella(ctx, p), 'stato.json')
  return existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) as Stato : null
}

/** Com'è la cottura di un progetto: mai fatta, in corso, fatta (con le immagini) o finita in errore. */
export function stato(ctx: Contesto, d: { progetto?: unknown }): Cottura {
  const p = grezzo(ctx, d.progetto)
  const s = leggiStato(ctx, p.codice)
  const fatta = join(cartella(ctx, p.codice), 'ultima', 'dati.json')
  const dati = existsSync(fatta) ? JSON.parse(readFileSync(fatta, 'utf8')) as { strati: string[]; larghezza: number; altezza: number; secondi: number; dispositivo: string; inclinazione: number; versione: number } : null
  return {
    progetto: p.codice, blender: blender(ctx), stato: s?.stato ?? 'mai', inizio: s?.inizio, fine: s?.fine, errore: s?.errore, registro: s?.registro,
    ultima: dati && { strati: dati.strati, larghezza: dati.larghezza, altezza: dati.altezza, secondi: dati.secondi, dispositivo: dati.dispositivo,
      inclinazione: dati.inclinazione, versione: dati.versione, vecchia: dati.versione !== p.versione || dati.inclinazione !== inclinazioneDi(ctx, p.livello) },
  }
}

const inclinazioneDi = (ctx: Contesto, l: Livello) => camera(ctx).livelli.find((x) => x.livello === l)!.inclinazione

/** Il lavoro per Blender: le forme con colore e strato, la camera del livello, la misura dell'immagine. */
export function lavoro(ctx: Contesto, codice: string, uscita: string) {
  const p = vista(ctx, grezzo(ctx, codice))
  if (!p.forme.length) throw new Errore('Il progetto è vuoto: niente da cuocere')
  const tetto = codiceBase('tipo', 'tetto')
  return {
    progetto: p.codice, versione: p.versione, inclinazione: inclinazioneDi(ctx, p.livello), pxm: PXM[p.livello], lato_max: LATO_MAX,
    campioni: CAMPIONI, uscita,
    forme: p.forme.map((f, i) => ({ id: i + 1, codice: f.codice, nome: f.nome, primitiva: f.primitiva, pos: f.pos, rot: f.rot, dim: f.dim,
      colore: f.colore, strato: f.proprieta.tipo === tetto ? 'tetto' : 'base' })),
  }
}

/** Avvia la cottura e risponde subito; la pagina chiede lo stato finché non è finita. */
export function cuoci(ctx: Contesto, d: { progetto?: unknown }): Cottura {
  const p = grezzo(ctx, d.progetto)
  const prog = blender(ctx)
  if (!prog) throw new Errore('Blender non trovato: indica dove sta blender.exe')
  if (IN_CORSO.has(ctx.dati + p.codice)) throw new Errore('Questo progetto sta già cuocendo')
  const base = cartella(ctx, p.codice)
  const nuova = join(base, 'nuova')
  rmSync(nuova, { recursive: true, force: true })
  mkdirSync(nuova, { recursive: true })
  const l = lavoro(ctx, p.codice, nuova)
  writeFileSync(join(nuova, 'lavoro.json'), JSON.stringify(l))
  const s: Stato = { stato: 'in corso', inizio: new Date().toISOString(), versione: p.versione, inclinazione: l.inclinazione, registro: [] }
  const chiave = ctx.dati + p.codice
  IN_CORSO.set(chiave, s)
  const finisci = (esito: Partial<Stato>) => {
    Object.assign(s, esito, { fine: new Date().toISOString() })
    if (s.stato === 'fatta') {
      const dati = JSON.parse(readFileSync(join(nuova, 'dati.json'), 'utf8'))
      writeFileSync(join(nuova, 'dati.json'), JSON.stringify({ ...dati, versione: l.versione, progetto: l.progetto }, null, 1))
      rmSync(join(base, 'ultima'), { recursive: true, force: true })
      renameSync(nuova, join(base, 'ultima'))
    }
    writeFileSync(join(base, 'stato.json'), JSON.stringify(s, null, 1))
    IN_CORSO.delete(chiave)
  }
  const figlio = spawn(prog, ['-b', '--factory-startup', '-P', SCRIPT, '--', join(nuova, 'lavoro.json')], { windowsHide: true })
  const righe = (x: Buffer) => { for (const r of x.toString().split(/\r?\n/)) if (r.trim()) { s.registro!.push(r.trim()); if (s.registro!.length > 40) s.registro!.shift() } }
  figlio.stdout.on('data', righe)
  figlio.stderr.on('data', righe)
  figlio.on('error', (e) => finisci({ stato: 'errore', errore: `Blender non parte: ${e.message}` }))
  figlio.on('close', (c) => {
    if (!IN_CORSO.has(chiave)) return
    const ok = c === 0 && existsSync(join(nuova, 'dati.json'))
    finisci(ok ? { stato: 'fatta' } : { stato: 'errore', errore: `Blender si è fermato (codice ${c}): ${s.registro!.filter((r) => /^\w*(Error|Exception)\b.*:|Errore/.test(r)).at(-1) ?? 'vedi il registro'}` })
  })
  return stato(ctx, { progetto: p.codice })
}

/** Un file dell'ultima cottura (per la pagina): solo i nomi che la cottura produce. */
export function fileCottura(ctx: Contesto, progetto: string, nome: string): string | null {
  if (!/^p3-\d{4}$/.test(progetto) || !/^(colore|tetto|forme|profondita)\.png$|^dati\.json$/.test(nome)) return null
  const f = join(cartella(ctx, progetto), 'ultima', nome)
  return existsSync(f) ? f : null
}
