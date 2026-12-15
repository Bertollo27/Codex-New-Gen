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
import { codiceBase, SENZA, valore, vocabolario } from './vocabolario.ts'
import { scegli, schedaPer } from './materiali.ts'
import { sagomaPer, type Luogo } from './sagome.ts'
import type { Cottura, FormaVista, Livello } from '../condiviso.ts'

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

// le superfici del luogo: il disegno segue il mondo e continua da una forma all'altra; tutto il resto è un oggetto e il disegno segue il pezzo
/** I muri si cuociono tagliati a 2,2 m dal piede, come nelle piante: a 80° il muro intero copre quello che gli sta
 *  davanti. La cima tagliata è una sezione (nodi.sezione). */
const TAGLIO = 2.2
const LUOGO = ['pavimento', 'muro', 'tetto', 'scala', 'terreno', 'strada', 'mare', 'fiume', 'lago', 'palude']

/** Il lavoro per Blender: le forme con colore e strato, la camera del livello, la misura dell'immagine. */
export function lavoro(ctx: Contesto, codice: string, uscita: string) {
  const p = vista(ctx, grezzo(ctx, codice))
  if (!p.forme.length) throw new Errore('Il progetto è vuoto: niente da cuocere')
  const tetto = codiceBase('tipo', 'tetto'), muro = codiceBase('tipo', 'muro')
  const tetti = p.forme.filter((f) => f.proprieta.tipo === tetto)
  // al chiuso se almeno metà della sua pianta sta sotto un tetto più alto (rettangoli in pianta, senza rotazione)
  const sotto = (f: FormaVista, t: FormaVista) => [0, 1].reduce((a, i) =>
    a * Math.max(0, Math.min(f.pos[i] + f.dim[i] / 2, t.pos[i] + t.dim[i] / 2) - Math.max(f.pos[i] - f.dim[i] / 2, t.pos[i] - t.dim[i] / 2)), 1)
  const interno = (f: FormaVista) => tetti.reduce((a, t) => a + (f.pos[2] < t.pos[2] ? sotto(f, t) : 0), 0) >= f.dim[0] * f.dim[1] / 2
  const nomiDi = (f: FormaVista): Record<string, string | undefined> => Object.fromEntries(Object.entries(f.proprieta).map(([k, v]) => [k, typeof v === 'string' ? valore(ctx, v)?.nome : undefined]))
  /** Il materiale della libreria per la forma: la scheda dal tipo e dal materiale, la combinazione dal luogo. Per i pezzi
   *  di una sagoma con un altro materiale (i cuscini di stoffa di una sedia di legno) il materiale si cambia per nome. */
  const materialeDi = (f: FormaVista, altro?: string, ruolo = '') => {
    const nomi: Record<string, string | undefined> = { ...nomiDi(f), ...(altro ? { materiale: altro } : {}) }
    const ms = schedaPer(ctx, nomi.tipo, nomi.materiale)
    if (!ms) return undefined
    const luogo = { ...SENZA, tinta: 'nessuna', ...Object.fromEntries(['tipo', 'materiale', 'tinta', 'ordine', 'condizione', 'ceto'].filter((k) => nomi[k]).map((k) => [k, nomi[k]])), ambiente: interno(f) ? 'interno' : 'esterno' }
    const s = scegli(ctx, { materiale: ms.codice, luogo, gruppo: p.codice + JSON.stringify(luogo), forma: f.codice + ruolo })
    return s ? { ricetta: ms.ricetta, combinazione: s.combinazione.codice, valori: s.combinazione.valori, seme: s.seme, oggetto: !LUOGO.includes(nomi.tipo!) } : undefined
  }
  const colori = vocabolario(ctx).valori.filter((v) => v.proprieta === 'materiale')
  /** La sagoma dell'oggetto (server/sagome.ts), con il materiale (se no il colore) di ogni ruolo dei suoi pezzi. */
  const sagomaDi = (f: FormaVista) => {
    const nomi = nomiDi(f)
    const s = sagomaPer(nomi.tipo, { ...SENZA, ...Object.fromEntries(['ordine', 'condizione', 'ceto'].filter((k) => nomi[k]).map((k) => [k, nomi[k]!])) } as Luogo, f.codice, f.primitiva === 'cilindro')
    if (!s) return undefined
    const parti = Object.fromEntries(Object.entries(s.parti).map(([ruolo, m]) => [ruolo, { materiale: materialeDi(f, m, ruolo), colore: colori.find((v) => v.nome === m)?.colore ?? (/^#[0-9a-f]{6}$/.test(m) ? m : f.colore) }]))
    return { ricetta: s.ricetta, valori: s.valori, seme: s.seme, parti }
  }
  return {
    progetto: p.codice, versione: p.versione, inclinazione: inclinazioneDi(ctx, p.livello), pxm: PXM[p.livello], lato_max: LATO_MAX,
    campioni: CAMPIONI, uscita,
    forme: p.forme.map((f, i) => ({ id: i + 1, codice: f.codice, nome: f.nome, primitiva: f.primitiva, pos: f.pos, rot: f.rot, dim: f.dim, ...(f.curva ? { curva: f.curva } : {}),
      colore: f.colore, strato: f.proprieta.tipo === tetto ? 'tetto' : 'base', materiale: materialeDi(f),
      ...(f.proprieta.tipo === muro && f.dim[2] > TAGLIO ? { taglio: TAGLIO } : {}), ...((s) => s ? { sagoma: s } : {})(sagomaDi(f)) })),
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
  lanciaBlender(prog, SCRIPT, join(nuova, 'lavoro.json'), s.registro!, (ok, errore) =>
    finisci(ok && existsSync(join(nuova, 'dati.json')) ? { stato: 'fatta' } : { stato: 'errore', errore: errore ?? 'Blender non ha scritto dati.json' }))
  return stato(ctx, { progetto: p.codice })
}

/** Lancia uno script di Blender sul suo lavoro, tiene le ultime 40 righe nel registro e chiama «fine» una volta sola. */
export function lanciaBlender(prog: string, script: string, lavoro: string, registro: string[], fine: (ok: boolean, errore?: string) => void) {
  let finito = false
  const una = (ok: boolean, errore?: string) => { if (!finito) { finito = true; fine(ok, errore) } }
  const figlio = spawn(prog, ['-b', '--factory-startup', '-P', script, '--', lavoro], { windowsHide: true })
  const righe = (x: Buffer) => { for (const r of x.toString().split(/\r?\n/)) if (r.trim()) { registro.push(r.trim()); if (registro.length > 40) registro.shift() } }
  figlio.stdout.on('data', righe)
  figlio.stderr.on('data', righe)
  figlio.on('error', (e) => una(false, `Blender non parte: ${e.message}`))
  figlio.on('close', (c) => una(c === 0, c === 0 ? undefined : `Blender si è fermato (codice ${c}): ${registro.filter((r) => /^\w*(Error|Exception)\b.*:|Errore/.test(r)).at(-1) ?? 'vedi il registro'}`))
}

/** Un file dell'ultima cottura (per la pagina): solo i nomi che la cottura produce. */
export function fileCottura(ctx: Contesto, progetto: string, nome: string): string | null {
  if (!/^p3-\d{4}$/.test(progetto) || !/^(colore|tetto|forme|profondita)\.png$|^dati\.json$/.test(nome)) return null
  const f = join(cartella(ctx, progetto), 'ultima', nome)
  return existsSync(f) ? f : null
}
