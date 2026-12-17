// LA MUSICA DAL VIVO nel back del modulo: la libreria degli strumenti (cartella SFZ sul PC del master), le capacità
// che servono all'improvvisatore e l'improvvisatore stesso, uno per il master. La pagina chiede le battute qualche
// secondo prima di suonarle; il mood scelto cambia il brano al primo inizio di sezione e la tensione subito.
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { join, resolve, sep } from 'node:path'
import { leggiSfz, type Indice } from '../cantieri/direttore/esecutore/sfz.ts'
import { Improvvisatore, MANCANO, MOOD, type Battuta, type Capacita } from '../cantieri/compositore/improvvisatore/improvvisatore.ts'
import { Regia, type Modo } from '../cantieri/direttore/regia/regia.ts'
import { Errore, type Contesto } from './catalogo.ts'

/** Dove sta la libreria: SUONO_LIBRERIA, altrimenti <dati>/suono/libreria-sfz. */
export const cartellaLibreria = (ctx: Contesto) => resolve(process.env.SUONO_LIBRERIA ?? join(ctx.dati, 'suono', 'libreria-sfz'))

export interface VoceStrumento { nome: string; titolo: string; tipo: Indice['tipo']; note: number; credito: string }
let capacita: { cartella: string; cap: Record<string, Capacita>; voci: VoceStrumento[] } | null = null
export function libreria(ctx: Contesto) {
  const cartella = cartellaLibreria(ctx)
  if (capacita?.cartella === cartella) return capacita
  if (!existsSync(cartella)) throw new Errore(`Non trovo la libreria degli strumenti in ${cartella}`)
  const cap: Record<string, Capacita> = {}, voci: VoceStrumento[] = []
  for (const nome of readdirSync(cartella).sort()) {
    const sfz = join(cartella, nome, `${nome}.sfz`), js = join(cartella, nome, `${nome}.json`)
    if (!existsSync(sfz) || !existsSync(js)) continue
    const indice = JSON.parse(readFileSync(js, 'utf8')) as Indice, { regioni, credito } = leggiSfz(readFileSync(sfz, 'utf8'))
    if (!regioni.length) continue
    const ks = regioni.flatMap((r) => [r.basso, r.alto])
    cap[nome] = { basso: Math.min(...ks), alto: Math.max(...ks), tipo: indice.tipo, colpi: indice.colpi as Capacita['colpi'] }
    voci.push({ nome, titolo: indice.titolo ?? nome, tipo: indice.tipo, note: regioni.length, credito })
  }
  capacita = { cartella, cap, voci }; return capacita
}
/** Un file della libreria per la pagina (solo dentro la cartella della libreria). */
export function fileLibreria(ctx: Contesto, percorso: string): string | null {
  const base = cartellaLibreria(ctx), f = resolve(base, '.' + sep + percorso)
  return f.startsWith(base + sep) && existsSync(f) ? f : null
}

// L'improvvisatore suona, la regia media le richieste del master (graduale o netto) e decide quando cambiare.
let regia: Regia | null = null
const improvvisatore = (ctx: Contesto) => (regia ??= new Regia(new Improvvisatore(libreria(ctx).cap, Date.now() % 100000)))

export function moods() { return { mood: Object.entries(MOOD).map(([codice, m]) => ({ codice, nome: m.nome, tensione: m.tensione })), mancano: MANCANO } }
export function imposta(ctx: Contesto, x: Record<string, unknown>) {
  const mood = String(x.mood ?? ''), t = x.tensione === undefined || x.tensione === null ? undefined : Math.max(0, Math.min(100, Number(x.tensione)))
  const modo: Modo = x.modo === 'netto' ? 'netto' : 'graduale'
  if (!MOOD[mood]) throw new Errore(`Mood sconosciuto: ${mood}`)
  return improvvisatore(ctx).chiedi(mood, { tensione: t, modo })
}
export function riparti(ctx: Contesto) { regia = null; return improvvisatore(ctx).stato() }
/** Le prossime battute (da 1 a 8), con gli strumenti che servono per suonarle. */
export function battute(ctx: Contesto, x: Record<string, unknown>): { battute: Battuta[]; strumenti: string[]; stato: ReturnType<Regia['stato']> } {
  const n = Math.max(1, Math.min(8, Number(x.quante ?? 1))), i = improvvisatore(ctx)
  const b = Array.from({ length: n }, () => i.battuta())
  return { battute: b, strumenti: [...new Set(b.flatMap((y) => y.note.map((z) => z.strumento)))], stato: i.stato() }
}
