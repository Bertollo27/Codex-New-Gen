// LE PARTICELLE (formato particelle-ng/1): scintille, fumo, faville, polvere magica. Il disegno lo fa three.quarks
// (MIT, https://github.com/Alchemist0823/three.quarks) nella pagina; qui solo il controllo del file, in una lingua
// nostra corta e leggibile, che la pagina traduce nei parametri di three.quarks (src/pagina/particelle.ts).
import { ErroreComune } from './errori.ts'

export const FORMATO = 'particelle-ng/1'
export const FORME = ['punto', 'cono', 'sfera', 'cerchio'] as const

export interface Particelle {
  formato: typeof FORMATO
  nome: string
  descrizione?: string
  durata: number                         // secondi del giro dell'emettitore (si ripete)
  forma: { tipo: typeof FORME[number]; raggio: number; angolo: number }   // angolo del cono in gradi
  altezza: number                         // da che altezza partono, in metri
  vita: [number, number]                  // secondi
  velocita: [number, number]              // metri al secondo
  misura: [number, number]                // metri
  colore: [string, string]                // colore di partenza (a caso fra i due)
  emissione: number                       // particelle al secondo
  scoppi: { t: number; quante: number }[] // scoppi una tantum nel giro
  coloreNelTempo?: [number, string, number][]   // [posizione 0-1, #colore, opacità 0-1]
  misuraNelTempo?: [number, number][]           // [posizione 0-1, fattore]
  gravita: number                         // m/s² verso il basso (negativa = salgono)
  rumore: number                          // 0 = nessuno
  fusione: 'somma' | 'normale'
  credito?: string
}

const sbaglio = (cosa: string) => new ErroreComune(`Particelle non valide: ${cosa}`, 'MV-0004')
const num = (x: unknown, min: number, max: number, cosa: string) => { if (typeof x !== 'number' || !Number.isFinite(x) || x < min || x > max) throw sbaglio(cosa); return x }
const COLORE = /^#[0-9a-fA-F]{6}$/
const coppia = (x: unknown, d: [number, number], min: number, max: number, cosa: string): [number, number] => {
  const v = x ?? d
  if (typeof v === 'number') return [num(v, min, max, cosa), v]
  if (!Array.isArray(v) || v.length !== 2) throw sbaglio(`${cosa}: un numero o [minimo, massimo]`)
  const a = num(v[0], min, max, cosa), b = num(v[1], a, max, cosa); return [a, b]
}

export function controlla (x: unknown): Particelle {
  if (!x || typeof x !== 'object' || Array.isArray(x)) throw sbaglio('non è un oggetto')
  const o = x as Record<string, unknown>
  if (o.formato !== FORMATO) throw sbaglio(`il formato deve essere «${FORMATO}»`)
  if (typeof o.nome !== 'string' || !o.nome.trim() || o.nome.length > 120) throw sbaglio('manca il nome')
  const f = (o.forma ?? {}) as Record<string, unknown>
  const tipo = (f.tipo ?? 'punto') as typeof FORME[number]
  if (!FORME.includes(tipo)) throw sbaglio(`forma «${String(f.tipo)}» (punto, cono, sfera o cerchio)`)
  const c = o.colore ?? ['#ffffff', '#ffffff']
  const colore = (typeof c === 'string' ? [c, c] : c) as unknown[]
  if (!Array.isArray(colore) || colore.length !== 2 || !colore.every((k) => typeof k === 'string' && COLORE.test(k))) throw sbaglio('colore: #rrggbb o due colori')
  const scoppi = Array.isArray(o.scoppi) ? o.scoppi.slice(0, 20).map((s, i) => { const q = (s ?? {}) as Record<string, unknown>; return { t: num(q.t ?? 0, 0, 600, `scoppio ${i + 1}.t`), quante: num(q.quante, 1, 2000, `scoppio ${i + 1}.quante`) } }) : []
  const emissione = num(o.emissione ?? 20, 0, 2000, 'emissione (al secondo)')
  if (!emissione && !scoppi.length) throw sbaglio('né emissione né scoppi: non uscirebbe niente')
  const tempo = (k: string, pezzo: (v: unknown[]) => unknown[]) => {
    const v = o[k]; if (v == null) return undefined
    if (!Array.isArray(v) || v.length < 2 || v.length > 8) throw sbaglio(`${k}: da 2 a 8 tappe`)
    return v.map((t) => { if (!Array.isArray(t)) throw sbaglio(`${k}: ogni tappa è una lista`); return pezzo(t) })
  }
  const coloreNelTempo = tempo('coloreNelTempo', (t) => [num(t[0], 0, 1, 'coloreNelTempo.posizione'), (() => { if (typeof t[1] !== 'string' || !COLORE.test(t[1])) throw sbaglio('coloreNelTempo.colore'); return t[1] })(), num(t[2] ?? 1, 0, 1, 'coloreNelTempo.opacità')]) as Particelle['coloreNelTempo']
  const misuraNelTempo = tempo('misuraNelTempo', (t) => [num(t[0], 0, 1, 'misuraNelTempo.posizione'), num(t[1], 0, 20, 'misuraNelTempo.fattore')]) as Particelle['misuraNelTempo']
  const fusione = o.fusione ?? 'somma'
  if (fusione !== 'somma' && fusione !== 'normale') throw sbaglio('fusione (somma o normale)')
  return {
    formato: FORMATO, nome: o.nome.trim(), ...(typeof o.descrizione === 'string' ? { descrizione: o.descrizione.slice(0, 600) } : {}),
    durata: num(o.durata ?? 2, 0.1, 60, 'durata'),
    forma: { tipo, raggio: num(f.raggio ?? 0.1, 0, 50, 'forma.raggio'), angolo: num(f.angolo ?? 20, 0, 90, 'forma.angolo') },
    altezza: num(o.altezza ?? 0, -10, 50, 'altezza'),
    vita: coppia(o.vita, [1, 1.5], 0.02, 60, 'vita'), velocita: coppia(o.velocita, [0.5, 1], 0, 100, 'velocità'), misura: coppia(o.misura, [0.05, 0.1], 0.001, 20, 'misura'),
    colore: colore as [string, string], emissione, scoppi,
    ...(coloreNelTempo ? { coloreNelTempo } : {}), ...(misuraNelTempo ? { misuraNelTempo } : {}),
    gravita: num(o.gravita ?? 0, -100, 100, 'gravità'), rumore: num(o.rumore ?? 0, 0, 10, 'rumore'), fusione,
    ...(typeof o.credito === 'string' && o.credito.trim() ? { credito: o.credito.slice(0, 300) } : {}),
  }
}
