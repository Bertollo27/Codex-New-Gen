// LA LIBRERIA da sfogliare (Nico 21/12: «riprendi la libreria dal banco scultura»): le stesse cartelle su D: del banco
// di scultura (D:\NG-3D\libreria\{originali,studio}\<tipo>\<modello>\, con gli archetipi animabili in
// originali\corpi-e-anatomia\base-0\animabili), più le altre radici di impostazioni.json (movimenti, effetti…).
// Qui il banco SOLO LEGGE: non scrive schede né anteprime nella libreria (quelle le fa il banco di scultura); se
// un'anteprima _anteprima.webp c'è già, la mostra.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative, sep } from 'node:path'
import type { Contesto } from './archivio.ts'
import { ErroreComune } from './errori.ts'
import { tipoDi, type Tipo } from './tavolo.ts'

export const ANTEPRIMA = '_anteprima.webp'
const PROFONDITA = 6
const MAX_VOCI = 4000

export interface FileVoce { nome: string; tipo: Tipo }
export interface VoceLibreria {
  radice: number            // quale radice (indice in ctx.radici)
  cartella: string          // relativa alla radice, con le barre / ('' = la radice stessa)
  nome: string              // il percorso leggibile: «originali · corpi-e-anatomia · base-0 · animabili»
  file: FileVoce[]
  anteprima: boolean
}
export interface Sfogliata { radici: { nome: string; cartella: string; esiste: boolean }[]; voci: VoceLibreria[]; troncata: boolean }

const sottocartelle = (c: string) => {
  try { return readdirSync(c, { withFileTypes: true }).filter((e) => (e.isDirectory() || e.isSymbolicLink()) && !e.name.startsWith('.') && !e.name.startsWith('_') && e.name !== 'node_modules').map((e) => e.name).sort((a, b) => a.localeCompare(b, 'it')) } catch { return [] }
}
const fileIn = (c: string): FileVoce[] => {
  try {
    return readdirSync(c, { withFileTypes: true }).filter((e) => e.isFile()).map((e) => ({ nome: e.name, tipo: tipoDi(e.name) }))
      .filter((f): f is FileVoce => !!f.tipo).sort((a, b) => a.nome.localeCompare(b.nome, 'it'))
  } catch { return [] }
}

/** Tutte le cartelle con dentro modelli o effetti, radice per radice. */
export function sfoglia (ctx: Contesto): Sfogliata {
  const out: Sfogliata = { radici: [], voci: [], troncata: false }
  ctx.radici.forEach((r, i) => {
    const esiste = existsSync(r.cartella)
    out.radici.push({ nome: r.nome, cartella: r.cartella, esiste })
    if (!esiste) return
    const giro = (d: string, livello: number) => {
      if (out.voci.length >= MAX_VOCI) { out.troncata = true; return }
      const ff = fileIn(d)
      if (ff.length) {
        const rel = relative(r.cartella, d).split(sep).join('/')
        out.voci.push({ radice: i, cartella: rel, nome: rel ? rel.split('/').join(' · ') : r.nome, file: ff, anteprima: existsSync(join(d, ANTEPRIMA)) })
      }
      if (livello < PROFONDITA) for (const s of sottocartelle(d)) giro(join(d, s), livello + 1)
    }
    giro(r.cartella, 0)
  })
  return out
}

/** Dalla coppia (radice, cartella relativa) alla cartella vera, sempre dentro la radice. */
export function cartellaVera (ctx: Contesto, radice: unknown, rel: unknown): string {
  if (typeof radice !== 'number' || !Number.isInteger(radice) || !ctx.radici[radice]) throw new ErroreComune('Radice della libreria sconosciuta', 'MV-0005')
  if (typeof rel !== 'string' || rel.length > 600 || (rel && rel.split(/[\\/]/).some((p) => !p || p === '..' || p === '.'))) throw new ErroreComune('Cartella della libreria non valida', 'MV-0005')
  const c = rel ? join(ctx.radici[radice].cartella, ...rel.split(/[\\/]/)) : ctx.radici[radice].cartella
  if (!existsSync(c) || !statSync(c).isDirectory()) throw new ErroreComune(`Cartella della libreria che non c'è: ${rel}`, 'MV-0005')
  return c
}

/** Il percorso assoluto di un file della libreria (per metterlo sul tavolo). */
export function fileVero (ctx: Contesto, radice: unknown, rel: unknown, nome: unknown): string {
  const c = cartellaVera(ctx, radice, rel)
  if (typeof nome !== 'string' || !nome || /[\\/]/.test(nome) || !tipoDi(nome) || !existsSync(join(c, nome))) throw new ErroreComune('File della libreria non valido', 'MV-0005')
  return join(c, nome)
}

/** L'anteprima già fatta (dal banco di scultura), o null. */
export function anteprima (ctx: Contesto, radice: unknown, rel: unknown): Uint8Array | null {
  const f = join(cartellaVera(ctx, radice, rel), ANTEPRIMA)
  return existsSync(f) ? new Uint8Array(readFileSync(f)) : null
}
