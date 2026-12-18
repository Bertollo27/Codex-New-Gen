// LA MUSICA DAL VIVO nel back del modulo: la libreria degli strumenti (cartella SFZ sul PC del master), le capacità
// che servono all'improvvisatore e l'improvvisatore stesso, uno per il master. La pagina chiede le battute qualche
// secondo prima di suonarle; il mood scelto cambia il brano al primo inizio di sezione e la tensione subito.
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, resolve, sep } from 'node:path'
import { leggiSfz, type Indice } from '../cantieri/direttore/esecutore/sfz.ts'
import { Improvvisatore, LIBRERIA_BRANI, MANCANO, MOOD, STRUMENTO, type Capacita } from '../cantieri/compositore/improvvisatore/improvvisatore.ts'
import { Regia, SIGLE, SIGLA_DEL_MOOD, type Modo } from '../cantieri/direttore/regia/regia.ts'
import { Errore, type Contesto } from './catalogo.ts'
import { annota, annotaRichiesta, type BattutaDiario } from './valuta.ts'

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

// GLI STRUMENTI USABILI (Nico 17/12/2026): il master spegne gli strumenti che non vuole sentire; l'improvvisatore
// scrive solo per quelli accesi. La scelta resta sul PC in <dati>/suono/strumenti-usabili.json.
const fileUsabili = (ctx: Contesto) => join(ctx.dati, 'suono', 'strumenti-usabili.json')
function spenti(ctx: Contesto): string[] {
  try { return (JSON.parse(readFileSync(fileUsabili(ctx), 'utf8')) as { spenti?: string[] }).spenti ?? [] } catch { return [] }
}
/** Le capacità che l'improvvisatore vede: lo stesso oggetto per tutta la sua vita, aggiornato quando si accende o spegne. */
let usabili: Record<string, Capacita> = {}
function aggiornaUsabili(ctx: Contesto) {
  const tutte = libreria(ctx).cap, via = new Set(spenti(ctx))
  for (const k of Object.keys(usabili)) delete usabili[k]
  for (const [k, v] of Object.entries(tutte)) if (!via.has(k)) usabili[k] = v
}
export function strumenti(ctx: Contesto) {
  const via = new Set(spenti(ctx))
  return libreria(ctx).voci.map((v) => ({ ...v, usabile: !via.has(v.nome) }))
}
export function usabile(ctx: Contesto, x: Record<string, unknown>) {
  const nome = String(x.strumento ?? '')
  if (!libreria(ctx).cap[nome]) throw new Errore(`Strumento sconosciuto: ${nome}`)
  const via = new Set(spenti(ctx)); if (x.usabile === false) via.add(nome); else via.delete(nome)
  mkdirSync(join(ctx.dati, 'suono'), { recursive: true })
  writeFileSync(fileUsabili(ctx), JSON.stringify({ spenti: [...via].sort() }, null, 1))
  aggiornaUsabili(ctx)
  return strumenti(ctx)
}

// L'improvvisatore suona, la regia media le richieste del master (graduale o netto) e decide quando cambiare.
let regia: Regia | null = null
const improvvisatore = (ctx: Contesto) => {
  if (!regia) { usabili = {}; aggiornaUsabili(ctx); regia = new Regia(new Improvvisatore(usabili, Date.now() % 100000)) }
  return regia
}

/** Gli strumenti che un mood può far suonare (strati e voci del suo brano, la sua sigla), fra quelli usabili: la pagina
 *  li carica prima che servano, così uno strumento nuovo non perde le prime note (micropause, Nico 18/12/2026). */
export function strumentiDelMood(mood: string): string[] {
  const m = MOOD[mood]; if (!m) return []
  const b = LIBRERIA_BRANI.find((x) => x.id === m.brano), nomi = new Set<string>()
  for (const l of b?.strati ?? []) for (const k of [l.str, ...Object.keys(l.voci ?? {})]) nomi.add(STRUMENTO[k] ?? k)
  for (const v of SIGLE[SIGLA_DEL_MOOD[mood]]?.voci ?? []) nomi.add(v.strumento)
  return [...nomi].filter((n) => usabili[n]).sort()
}
const codiceDi = (nome: string | null) => Object.keys(MOOD).find((k) => MOOD[k].nome === nome) ?? null
function daCaricare(r: Regia) {
  const st = r.stato(), ora = codiceDi(st.mood), dopo = codiceDi(st.chiesto)
  return [...new Set([...(ora ? strumentiDelMood(ora) : []), ...(dopo ? strumentiDelMood(dopo) : [])])]
}

export function moods() { return { mood: Object.entries(MOOD).map(([codice, m]) => ({ codice, nome: m.nome, tensione: m.tensione })), mancano: MANCANO } }
export function imposta(ctx: Contesto, x: Record<string, unknown>) {
  const mood = String(x.mood ?? ''), t = x.tensione === undefined || x.tensione === null ? undefined : Math.max(0, Math.min(100, Number(x.tensione)))
  const modo: Modo = x.modo === 'netto' ? 'netto' : 'graduale'
  if (!MOOD[mood]) throw new Errore(`Mood sconosciuto: ${mood}`)
  const r = improvvisatore(ctx), s = r.chiedi(mood, { tensione: t, modo })
  annotaRichiesta({ mood, tensione: t ?? null, modo })
  return { ...s, daCaricare: daCaricare(r) }
}
export function riparti(ctx: Contesto) { regia = null; return improvvisatore(ctx).stato() }
/** Le prossime battute (da 1 a 8), con gli strumenti che servono per suonarle. */
/** Ogni battuta ha il suo numero (n): la pagina lo usa per dire quale battuta si sente quando si vota. */
export function battute(ctx: Contesto, x: Record<string, unknown>): { battute: BattutaDiario[]; strumenti: string[]; daCaricare: string[]; stato: ReturnType<Regia['stato']> } {
  const n = Math.max(1, Math.min(8, Number(x.quante ?? 1))), i = improvvisatore(ctx)
  const b = Array.from({ length: n }, () => annota(i.battuta(), i.stato()))
  return { battute: b, strumenti: [...new Set(b.flatMap((y) => y.note.map((z) => z.strumento)))], daCaricare: daCaricare(i), stato: i.stato() }
}
