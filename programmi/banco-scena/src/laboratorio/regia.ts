// LA REGIA DELLE SCENE: ogni scheda ha la sua scena (ricetta, seme, cursori) salvata su disco, e al più una
// generazione in corso. Un cambio mentre si genera ferma la generazione vecchia e parte la nuova; una scena già fatta
// (fatto.json nella sua cartella) si rimostra subito senza chiamare il motore.
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { leggiJson, scriviJson } from '../../../comune/src/disco.ts'
import { ErroreComune } from './errori.ts'
import { cartellaGenerazione, dentro, ferma, genera, ricetta, semeNuovo, type Evento, type Lavoro, type Motore, type Ricetta } from './motore.ts'

export interface Contesto { dati: string; motore: () => Motore; adesso?: () => string }
export interface Scena { chiave: string; nome: string; ricetta: Ricetta }
export interface Fatto { formato: 'scena-banco/1'; ricetta: Ricetta; pezzi: { nome: string; n: number; glb: string }[]; avvisi?: string[]; json?: string; secondi: number; quando: string }
export type Notizia =
  | { tipo: 'inizio'; chiave: string; ricetta: Ricetta; giaFatta: boolean }
  | { tipo: 'pezzo'; chiave: string; ricetta: Ricetta; nome: string; n: number; glb: string }
  | { tipo: 'fine'; chiave: string; ricetta: Ricetta; pezzi: number; secondi: number; giaFatta: boolean }
  | { tipo: 'errore'; chiave: string; ricetta: Ricetta; messaggio: string }
  | { tipo: 'avviso'; chiave: string; ricetta: Ricetta; testo: string }

export const RICETTA_DI_PARTENZA = 'angolo'
const NOMI: Record<string, string> = { angolo: 'Angolo di stanza' }
const chiaveValida = (c: unknown) => typeof c === 'string' && /^[a-z0-9-]{1,50}$/.test(c) ? c : ''
const fileScena = (ctx: Contesto, chiave: string) => join(ctx.dati, 'schede', `${chiave}.json`)

/** La scena di una scheda; se è nuova nasce dalla ricetta di partenza, lusso a metà e un seme a caso. */
export function scena (ctx: Contesto, chiave: unknown): Scena {
  const c = chiaveValida(chiave); if (!c) throw new ErroreComune('Scheda non valida', 'SC-0002')
  const f = fileScena(ctx, c)
  if (existsSync(f)) {
    try { const s = leggiJson<Scena>(f, 'SC-0002', 'scheda'); return { chiave: c, nome: s.nome, ricetta: ricetta(s.ricetta) } } catch { /* rotta: si rifà */ }
  }
  const id = c.replace(/-\d+$/, '') || RICETTA_DI_PARTENZA
  const s: Scena = { chiave: c, nome: NOMI[id] ?? id, ricetta: { id, seme: semeNuovo(0), lusso: 0.5 } }
  scriviJson(f, s); return s
}

/** Cambia i cursori della scena (lusso e gli altri) e/o il seme; ritorna la ricetta nuova. */
export function cambia (ctx: Contesto, chiave: unknown, d: unknown): Scena {
  const s = scena(ctx, chiave), x = (d && typeof d === 'object' ? d : {}) as Record<string, unknown>
  const cursori = { ...(s.ricetta.cursori ?? {}), ...((x.cursori && typeof x.cursori === 'object') ? x.cursori as Record<string, number> : {}) }
  const lusso = x.lusso ?? s.ricetta.lusso
  const seme = x.seme === 'nuovo' ? semeNuovo(s.ricetta.seme) : x.seme ?? s.ricetta.seme
  // scelte del pannello: null (o il valore automatico, che la pagina manda come null) toglie la scelta
  const scelte: Record<string, unknown> = { ...(s.ricetta.scelte ?? {}) }
  if (x.scelte && typeof x.scelte === 'object') for (const [k, v] of Object.entries(x.scelte as Record<string, unknown>)) { if (v === null) delete scelte[k]; else scelte[k] = v }
  s.ricetta = ricetta({ id: s.ricetta.id, seme, lusso, cursori, scelte })
  scriviJson(fileScena(ctx, s.chiave), s); return s
}

export function nuovaChiave (ctx: Contesto, id = RICETTA_DI_PARTENZA): string {
  for (let n = 1; ; n++) { const c = n === 1 ? id : `${id}-${n}`; if (!existsSync(fileScena(ctx, c))) return c }
}

export function rinomina (ctx: Contesto, chiave: string, nome: string) {
  const s = scena(ctx, chiave); s.nome = String(nome).trim().slice(0, 60) || s.nome; scriviJson(fileScena(ctx, s.chiave), s)
}

const inCorso = new Map<string, Lavoro>()

/** Genera (o rimostra) la scena della scheda. Le notizie arrivano a chi chiama; una generazione più vecchia della
 *  stessa scheda viene fermata e le sue notizie non arrivano più. */
export function generaScena (ctx: Contesto, chiave: string, avvisa: (n: Notizia) => void): void {
  const s = scena(ctx, chiave), r = s.ricetta, cartella = cartellaGenerazione(ctx.dati, r)
  const vecchio = inCorso.get(chiave); if (vecchio) { ferma(vecchio); inCorso.delete(chiave) }
  const fatto = join(cartella, 'fatto.json')
  if (existsSync(fatto)) {
    try {
      const f = JSON.parse(readFileSync(fatto, 'utf8')) as Fatto
      if (f.pezzi.every((p) => existsSync(p.glb))) {
        avvisa({ tipo: 'inizio', chiave, ricetta: r, giaFatta: true })
        for (const p of f.pezzi) avvisa({ tipo: 'pezzo', chiave, ricetta: r, ...p })
        for (const testo of f.avvisi ?? []) avvisa({ tipo: 'avviso', chiave, ricetta: r, testo })
        avvisa({ tipo: 'fine', chiave, ricetta: r, pezzi: f.pezzi.length, secondi: f.secondi, giaFatta: true })
        return
      }
    } catch { /* rotto: si rigenera */ }
  }
  const t0 = Date.now(), pezzi: Fatto['pezzi'] = [], avvisi: string[] = []
  let json: string | undefined
  let l: Lavoro
  const vivo = () => inCorso.get(chiave) === l
  try {
    l = genera(ctx.motore(), r, cartella, (e: Evento) => {
      if (!vivo()) return
      if (e.evento === 'pezzo') {
        if (!dentro(cartella, e.glb) || !existsSync(e.glb)) return
        const i = pezzi.findIndex((p) => p.nome === e.nome && p.n === e.n); const p = { nome: e.nome, n: e.n, glb: e.glb }
        if (i >= 0) pezzi[i] = p; else pezzi.push(p)
        avvisa({ tipo: 'pezzo', chiave, ricetta: r, ...p })
      } else if (e.evento === 'avviso') {
        avvisi.push(e.testo); avvisa({ tipo: 'avviso', chiave, ricetta: r, testo: e.testo })
      } else json = e.json
    }, join(ctx.dati, 'cache-motore'))
  } catch (x) {
    avvisa({ tipo: 'errore', chiave, ricetta: r, messaggio: (x as Error).message }); return
  }
  inCorso.set(chiave, l)
  avvisa({ tipo: 'inizio', chiave, ricetta: r, giaFatta: false })
  void l.finito.then((esito) => {
    if (!vivo()) return
    inCorso.delete(chiave)
    if (l.fermato) return
    const secondi = Math.round((Date.now() - t0) / 100) / 10
    if (!esito.ok || !pezzi.length) {
      try { writeFileSync(join(cartella, 'errore.txt'), esito.coda + '\n') } catch { /* la cartella può mancare se il motore non è partito */ }
      avvisa({ tipo: 'errore', chiave, ricetta: r, messaggio: messaggioErrore(esito, pezzi.map((p) => p.nome), join(cartella, 'errore.txt')) }); return
    }
    const f: Fatto = { formato: 'scena-banco/1', ricetta: r, pezzi, ...(avvisi.length ? { avvisi } : {}), ...(json ? { json } : {}), secondi, quando: ctx.adesso?.() ?? new Date().toISOString() }
    scriviJson(join(cartella, 'fatto.json'), f)
    avvisa({ tipo: 'fine', chiave, ricetta: r, pezzi: pezzi.length, secondi, giaFatta: false })
  })
}

/** L'avviso per il master quando il motore si ferma: dove (dopo quali pezzi), il perché in una riga, il file col resto. */
export function messaggioErrore (esito: { codice: number | null; coda: string }, fatti: string[], file: string): string {
  const righe = esito.coda.split('\n').map((x) => x.trim()).filter(Boolean)
  // la riga del perché: l'ultima che sembra un errore Python (XxxError: …), altrimenti l'ultima
  const perche = [...righe].reverse().find((x) => /^[A-Za-z_.]*(Error|Exception)\b|^Non parte:/.test(x)) ?? righe.at(-1) ?? ''
  const dove = fatti.length ? `dopo ${[...new Set(fatti)].join(', ')}` : 'prima del primo pezzo'
  return [`Il motore si è fermato ${dove}${esito.codice != null ? ` (codice ${esito.codice})` : ''}.`, perche, `Dettagli: ${file}`].filter(Boolean).join('\n')
}

export function fermaTutto () { for (const l of inCorso.values()) ferma(l); inCorso.clear() }
export function fermaScheda (chiave: string) { const l = inCorso.get(chiave); if (l) { ferma(l); inCorso.delete(chiave) } }

/** I byte di un glb della scena, solo se sta nella cartella dei dati del banco. */
export function leggiGlb (ctx: Contesto, file: unknown): Uint8Array {
  if (typeof file !== 'string' || !file.toLowerCase().endsWith('.glb') || !dentro(ctx.dati, file) || !existsSync(file)) {
    throw new ErroreComune('File della scena mancante o fuori dalla cartella del banco', 'SC-0004')
  }
  return readFileSync(file)
}
