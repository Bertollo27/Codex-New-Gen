// GLI EFFETTI GRAFICI che il banco mostra: un file «<nome>.effetto.json» (formato effetto-ng/1) con un piano e uno
// shader. Il piano sta a terra (cerchi, onde, nebbie viste dall'alto) o in piedi verso chi guarda (fuoco, aure); lo
// shader riceve il tempo, l'intensità, i colori e i parametri del file. Davanti allo shader la pagina mette un
// preludio fisso (rumore, fbm): così il file resta corto e tutti gli effetti parlano la stessa lingua.
// Qui solo il controllo del file: il disegno sta nella pagina (src/pagina/effetti.ts).
import { readFileSync, statSync } from 'node:fs'
import { ErroreComune } from './errori.ts'
import * as PA from './particelle.ts'

export const FORMATO = 'effetto-ng/1'
export const ESTENSIONE = '.effetto.json'
export const ESTENSIONI = [ESTENSIONE, '.particelle.json'] as const
export const FORME = ['terra', 'lato'] as const
export type Forma = typeof FORME[number]
export const MAX_BYTE = 256 * 1024

export interface Parametro { valore: number; min: number; max: number; nome?: string }
export interface Effetto {
  formato: typeof FORMATO
  nome: string
  descrizione?: string
  forma: Forma
  misura: [number, number]            // larghezza e altezza del piano, in metri
  ciclo: number                       // secondi dopo cui l'effetto si ripete (per la barra del tempo)
  fusione: 'somma' | 'normale'        // somma = luce che si aggiunge (fuoco, magia); normale = velo (fumo, nebbia)
  colori: Record<string, string>      // uniformi vec3 (#rrggbb), nome che comincia con «u»
  parametri: Record<string, Parametro> // uniformi float con cursore; uIntensita c'è sempre
  frammento: string                   // corpo GLSL: deve scrivere gl_FragColor (vUv 0..1, uTempo in secondi)
  credito?: string
}

const UNIFORME = /^u[A-Z][A-Za-z0-9]{0,30}$/
const COLORE = /^#[0-9a-fA-F]{6}$/
const sbaglio = (cosa: string) => new ErroreComune(`Effetto non valido: ${cosa}`, 'MV-0004')
const num = (x: unknown, min: number, max: number, cosa: string) => { if (typeof x !== 'number' || !Number.isFinite(x) || x < min || x > max) throw sbaglio(cosa); return x }

/** Controlla un effetto letto da file (o mandato dalla porta). Ritorna l'effetto pulito, coi valori di partenza. */
export function controlla (x: unknown): Effetto {
  if (!x || typeof x !== 'object' || Array.isArray(x)) throw sbaglio('non è un oggetto')
  const o = x as Record<string, unknown>
  if (o.formato !== FORMATO) throw sbaglio(`il formato deve essere «${FORMATO}»`)
  if (typeof o.nome !== 'string' || !o.nome.trim() || o.nome.length > 120) throw sbaglio('manca il nome')
  const forma = (o.forma ?? 'terra') as Forma
  if (!FORME.includes(forma)) throw sbaglio(`forma «${String(o.forma)}» (vale terra o lato)`)
  const m = o.misura ?? [2, 2]
  if (!Array.isArray(m) || m.length !== 2) throw sbaglio('misura: servono larghezza e altezza in metri')
  const misura: [number, number] = [num(m[0], 0.05, 100, 'larghezza'), num(m[1], 0.05, 100, 'altezza')]
  const ciclo = num(o.ciclo ?? 3, 0.1, 120, 'ciclo (secondi)')
  const fusione = o.fusione ?? 'somma'
  if (fusione !== 'somma' && fusione !== 'normale') throw sbaglio('fusione (somma o normale)')
  const colori: Record<string, string> = {}
  for (const [k, v] of Object.entries((o.colori ?? {}) as Record<string, unknown>)) {
    if (!UNIFORME.test(k) || typeof v !== 'string' || !COLORE.test(v)) throw sbaglio(`colore ${k}`)
    colori[k] = v
  }
  if (Object.keys(colori).length > 8) throw sbaglio('al massimo 8 colori')
  const parametri: Record<string, Parametro> = { uIntensita: { valore: 1, min: 0, max: 2, nome: 'Intensità' } }
  for (const [k, v] of Object.entries((o.parametri ?? {}) as Record<string, unknown>)) {
    if (!UNIFORME.test(k) || !v || typeof v !== 'object') throw sbaglio(`parametro ${k}`)
    const p = v as Record<string, unknown>
    const min = num(p.min ?? 0, -1e4, 1e4, `${k}.min`), max = num(p.max ?? 1, min, 1e4, `${k}.max`)
    parametri[k] = { valore: num(p.valore ?? min, min, max, `${k}.valore`), min, max, ...(typeof p.nome === 'string' ? { nome: p.nome.slice(0, 40) } : {}) }
  }
  if (Object.keys(parametri).length > 9) throw sbaglio('al massimo 8 parametri oltre all\'intensità')
  for (const k of Object.keys(colori)) if (k in parametri) throw sbaglio(`${k} è sia colore sia parametro`)
  if (typeof o.frammento !== 'string' || !o.frammento.includes('gl_FragColor') || o.frammento.length > 60_000) throw sbaglio('il frammento GLSL deve scrivere gl_FragColor')
  return {
    formato: FORMATO, nome: o.nome.trim(), ...(typeof o.descrizione === 'string' ? { descrizione: o.descrizione.slice(0, 600) } : {}),
    forma, misura, ciclo, fusione, colori, parametri, frammento: o.frammento,
    ...(typeof o.credito === 'string' && o.credito.trim() ? { credito: o.credito.slice(0, 300) } : {}),
  }
}

/** Legge e controlla un file .effetto.json (shader) o .particelle.json (particelle): lo dice il «formato». */
export function leggi (file: string): Effetto | PA.Particelle {
  let s: number
  try { s = statSync(file).size } catch { throw new ErroreComune(`L'effetto non c'è: ${file}`, 'MV-0003') }
  if (s > MAX_BYTE) throw sbaglio('file troppo grande (massimo 256 kB)')
  let x: unknown
  try { x = JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, '')) } catch (e) { throw sbaglio(`non si legge: ${(e as Error).message}`) }
  return (x as { formato?: unknown })?.formato === PA.FORMATO ? PA.controlla(x) : controlla(x)
}
