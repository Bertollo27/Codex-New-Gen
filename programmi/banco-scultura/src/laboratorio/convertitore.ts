// IL CONVERTITORE (Nico 21/12 17:58): ogni file 3D che entra nel banco diventa il NOSTRO formato, .glb, salvato accanto
// all'originale (che resta com'è, non si tocca mai). Da lì in poi tavolo, libreria, anteprime e Bottega usano solo il .glb.
// Converte il Blender del banco («blender» in impostazioni.json), senza finestra, con script/converti.py.
// Si converte una volta sola: <cartella>/_conversioni.json ricorda per ogni originale il .glb fatto e com'era l'originale
// (dimensione e data); se l'originale cambia si riconverte. Un .glb con lo stesso nome che il banco NON ha fatto si usa
// così com'è e non si sovrascrive mai.
// Senza Blender: .glb .gltf .obj .stl si aprono lo stesso (la pagina li sa leggere), gli altri danno BS-0019.
import { existsSync, readFileSync, renameSync, rmSync, statSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { basename, dirname, extname, join } from 'node:path'
import { scriviJson } from '../../../comune/src/disco.ts'
import { registra, type Contesto } from './archivio.ts'
import { ErroreComune } from './errori.ts'

export const NOSTRO = '.glb'
/** Quello che il banco prende: il nostro formato e tutto ciò che il Blender 4.5 apre senza estensioni aggiunte. */
export const FORMATI = ['.glb', '.gltf', '.obj', '.stl', '.blend', '.fbx', '.dae', '.ply', '.abc', '.usd', '.usda', '.usdc', '.usdz'] as const
/** Quelli che la pagina sa leggere anche senza convertirli (se Blender manca o la conversione fallisce). */
export const APRE_DA_SOLO = ['.glb', '.gltf', '.obj', '.stl']
export const REGISTRO = '_conversioni.json'
export type Converti = (origine: string, destinazione: string) => Promise<void>

export const formato = (f: string) => (FORMATI as readonly string[]).includes(extname(f).toLowerCase())
const priorita = (f: string) => (FORMATI as readonly string[]).indexOf(extname(f).toLowerCase())
/** Di uno stesso modello in più formati (x.blend, x.fbx, x.glb) si tiene uno solo: il nostro se c'è, sennò il più fedele. */
export function unoPerModello (nomi: string[]): string[] {
  const scelti = new Map<string, string>()
  for (const n of nomi) {
    const k = basename(n, extname(n)).toLowerCase(), g = scelti.get(k)
    if (!g || priorita(n) < priorita(g)) scelti.set(k, n)
  }
  return nomi.filter((n) => scelti.get(basename(n, extname(n)).toLowerCase()) === n)
}

interface Voce { glb: string; dimensione: number; modificato: number; quando: string }
const leggiRegistro = (c: string): Record<string, Voce> => {
  try { const r = JSON.parse(readFileSync(join(c, REGISTRO), 'utf8')); return r && typeof r === 'object' ? r : {} } catch { return {} }
}
const impronta = (f: string) => { const s = statSync(f); return { dimensione: s.size, modificato: Math.round(s.mtimeMs) } }
const inCorso = new Map<string, Promise<string>>()

/** Il file nel nostro formato: lo stesso se è già .glb, sennò il .glb accanto (convertito ora se manca o è vecchio). */
export function nostro (ctx: Contesto, file: string): Promise<string> {
  const e = extname(file).toLowerCase()
  if (e === NOSTRO) return Promise.resolve(file)
  const c = dirname(file), dst = join(c, basename(file, extname(file)) + NOSTRO)
  const reg = leggiRegistro(c), voce = reg[basename(file)], imp = impronta(file)
  if (existsSync(dst)) {
    if (!voce) return Promise.resolve(dst)                          // un .glb nostro di prima o di qualcun altro: si usa, non si tocca
    if (voce.dimensione === imp.dimensione && voce.modificato === imp.modificato) return Promise.resolve(dst)
  }
  const gia = inCorso.get(dst)
  if (gia) return gia
  const p = (async () => {
    const tmp = dst + '.in-conversione'
    try {
      if (!ctx.converti) throw new ErroreComune('Convertitore non disponibile', 'BS-0019')
      const t = Date.now()
      await ctx.converti(file, tmp)
      if (!existsSync(tmp) || statSync(tmp).size === 0) throw new ErroreComune(`La conversione di ${basename(file)} non ha prodotto il .glb`, 'BS-0019')
      renameSync(tmp, dst)
      scriviJson(join(c, REGISTRO), { ...leggiRegistro(c), [basename(file)]: { glb: basename(dst), ...imp, quando: new Date().toISOString() } })
      registra(ctx, 'converti', { origine: file, glb: dst, ms: Date.now() - t })
      return dst
    } catch (err) {
      rmSync(tmp, { force: true })
      if (APRE_DA_SOLO.includes(e)) return file                    // la pagina lo apre lo stesso
      if (err instanceof ErroreComune) throw err
      throw new ErroreComune(`Non riesco a convertire ${basename(file)}: ${(err as Error)?.message ?? err}`, 'BS-0019')
    } finally { inCorso.delete(dst) }
  })()
  inCorso.set(dst, p)
  return p
}

/** Il convertitore vero: Blender senza finestra, con lo script converti.py del banco. Dieci minuti al massimo. */
export function conBlender (blender: () => string | undefined, cartellaScript: string): Converti {
  return (origine, destinazione) => new Promise((ok, no) => {
    const exe = blender()
    if (!exe || !existsSync(exe)) { no(new ErroreComune('Per aprire questo formato serve Blender: «blender» in impostazioni.json', 'BS-0019')); return }
    const riga = ['--background', '--factory-startup', '--python', join(cartellaScript, 'avvio_blender.py'), '--', join(cartellaScript, 'converti.py'), origine, destinazione]
    let uscita = ''
    const p = spawn(exe, riga, { stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } })
    const tieni = (b: Buffer) => { uscita = (uscita + b.toString()).slice(-2000) }
    p.stdout.on('data', tieni); p.stderr.on('data', tieni)
    const tempo = setTimeout(() => p.kill(), 10 * 60 * 1000)
    p.on('error', (e) => { clearTimeout(tempo); no(e) })
    p.on('close', (n) => {
      clearTimeout(tempo)
      if (n === 0) ok()
      else no(new ErroreComune(`Blender non ha convertito ${basename(origine)} (uscita ${n}): ${uscita.split('\n').filter((r) => /error|errore/i.test(r)).slice(-2).join(' ') || uscita.slice(-200)}`, 'BS-0019'))
    })
  })
}
