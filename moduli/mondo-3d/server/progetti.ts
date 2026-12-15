// IL PROGETTO GREZZO: un mondo (o un suo pezzo) fatto di forme base in scala vera, senza texture né animazioni.
// Ogni forma ha un codice fisso fo-XXXX dentro il suo progetto e porta scritte le sue proprietà (codici del
// vocabolario o numeri): tutto il dettaglio che verrà, dai modelli della libreria alla pittura alle animazioni,
// la cottura lo ricava da qui. Il progetto ha un codice fisso p3-XXXX e vive in un file suo
// (dati/mondo-3d/progetti/<codice>.json); un indice in memoria risponde alle letture senza rileggere il disco.
// Ogni modifica è una versione nuova; Annulla torna a quella di prima (fino a 50 passi, in <codice>.storia.json).

import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { Errore, type Contesto } from './catalogo.ts'
import { PROPRIETA, valore } from './vocabolario.ts'
import type { Curva, Forma, FormaVista, Livello, Primitiva, Progetto, ProgettoVista, Terna, ValoriForma, VoceElenco } from '../condiviso.ts'

export const LIVELLI: Livello[] = ['luogo', 'zona', 'atlante']
export const PRIMITIVE: Primitiva[] = ['blocco', 'cilindro', 'piano', 'sfera', 'cono', 'curvo']
const NOME_PRIMITIVA: Record<Primitiva, string> = { blocco: 'Blocco', cilindro: 'Cilindro', piano: 'Piano', sfera: 'Sfera', cono: 'Cono', curvo: 'Muro curvo' }
const STORIA_MAX = 50
const MISURA_MAX = 100_000 // 100 km: oltre, il pezzo va diviso in tasselli
const GRIGIO = '#9a9a9a'

interface Archivio { progetti: Map<string, Progetto>; prossimo: number }
const MEMORIA = new Map<string, Archivio>()
const cartella = (ctx: Contesto) => join(ctx.dati, 'mondo-3d', 'progetti')
const codiceProgetto = (n: number) => `p3-${String(n).padStart(4, '0')}`
const codiceForma = (n: number) => `fo-${String(n).padStart(4, '0')}`

function archivio(ctx: Contesto): Archivio {
  const m = MEMORIA.get(ctx.dati)
  if (m) return m
  const a: Archivio = { progetti: new Map(), prossimo: 1 }
  const c = cartella(ctx)
  if (existsSync(c)) for (const n of readdirSync(c)) {
    if (!/^p3-\d{4,}\.json$/.test(n)) continue
    const p = JSON.parse(readFileSync(join(c, n), 'utf8')) as Progetto
    // forme di prima: la vecchia proprietà «stato» passa alla chiave del suo valore (ordine o condizione)
    for (const f of p.forme) if (typeof f.proprieta.stato === 'string') {
      const chiave = valore(ctx, f.proprieta.stato)?.proprieta
      if (chiave && chiave !== 'stato') f.proprieta[chiave] = f.proprieta.stato
      delete f.proprieta.stato
    }
    a.progetti.set(p.codice, p)
    a.prossimo = Math.max(a.prossimo, Number(p.codice.slice(3)) + 1)
  }
  MEMORIA.set(ctx.dati, a)
  return a
}

function scriviFile(f: string, x: unknown) {
  writeFileSync(f + '.tmp', JSON.stringify(x))
  renameSync(f + '.tmp', f)
}

function progetto(ctx: Contesto, codice: unknown): Progetto {
  const p = typeof codice === 'string' ? archivio(ctx).progetti.get(codice) : undefined
  if (!p) throw new Errore('Progetto sconosciuto')
  return p
}

const storiaDi = (ctx: Contesto, codice: string) => join(cartella(ctx), `${codice}.storia.json`)
function leggiStoria(ctx: Contesto, codice: string): Progetto[] {
  const f = storiaDi(ctx, codice)
  return existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : []
}

/** Salva una versione nuova del progetto, mettendo quella di prima nella storia per Annulla. */
function salva(ctx: Contesto, prima: Progetto | null, dopo: Progetto) {
  mkdirSync(cartella(ctx), { recursive: true })
  if (prima) scriviFile(storiaDi(ctx, dopo.codice), [...leggiStoria(ctx, dopo.codice), prima].slice(-STORIA_MAX))
  scriviFile(join(cartella(ctx), `${dopo.codice}.json`), dopo)
  archivio(ctx).progetti.set(dopo.codice, dopo)
}

/** Cambia il progetto su una copia: se il cambio non va bene, niente è toccato. */
function modifica(ctx: Contesto, codice: unknown, cambio: (p: Progetto) => void): ProgettoVista {
  const prima = progetto(ctx, codice)
  const dopo: Progetto = structuredClone(prima)
  cambio(dopo)
  dopo.versione = prima.versione + 1
  salva(ctx, prima, dopo)
  return vista(ctx, dopo)
}

// ---------- controlli ----------

const nomePulito = (x: unknown, cosa: string) => {
  const n = typeof x === 'string' ? x.trim().replace(/\s+/g, ' ') : ''
  if (!n || n.length > 80) throw new Errore(`${cosa}: da 1 a 80 caratteri`)
  return n
}
function terna(x: unknown, cosa: string, positiva = false): Terna {
  if (!Array.isArray(x) || x.length !== 3 || !x.every((n) => typeof n === 'number' && Number.isFinite(n))) throw new Errore(`${cosa}: servono tre numeri`)
  if (positiva && !x.every((n) => n > 0 && n <= MISURA_MAX)) throw new Errore(`${cosa}: ogni misura fra 0 e ${MISURA_MAX} m`)
  if (!positiva && !x.every((n) => Math.abs(n) <= MISURA_MAX * 10)) throw new Errore(`${cosa}: troppo lontano`)
  return [x[0], x[1], x[2]]
}
const arrotonda = (t: Terna, passo = 1000): Terna => t.map((n) => Math.round(n * passo) / passo) as Terna // al millimetro
/** Il muro curvo: angolo da 10 a 360 gradi, spessore da 5 cm a metà del diametro più stretto. */
function curva(x: unknown, dim: Terna): Curva {
  const c = x as Partial<Curva> | null
  if (!c || typeof c.angolo !== 'number' || typeof c.spessore !== 'number') throw new Errore('Muro curvo: servono angolo e spessore')
  if (!(c.angolo >= 10 && c.angolo <= 360)) throw new Errore('Muro curvo: angolo fra 10 e 360 gradi')
  if (!(c.spessore >= 0.05 && c.spessore <= Math.min(dim[0], dim[1]) / 2)) throw new Errore('Muro curvo: spessore fra 0,05 m e metà del diametro')
  return { angolo: Math.round(c.angolo * 10) / 10, spessore: Math.round(c.spessore * 1000) / 1000 }
}
const angoli = (t: Terna): Terna => t.map((n) => { const a = ((n % 360) + 360) % 360; return Math.round((a > 180 ? a - 360 : a) * 100) / 100 }) as Terna

function forma(p: Progetto, codice: unknown): Forma {
  const f = p.forme.find((x) => x.codice === codice)
  if (!f) throw new Errore('Forma sconosciuta')
  return f
}

function controllaProprieta(ctx: Contesto, chiave: string, v: unknown): string | number {
  const p = PROPRIETA.find((x) => x.chiave === chiave)
  if (!p) throw new Errore(`Proprietà sconosciuta: ${chiave}`)
  if (p.tipo === 'numero') {
    if (typeof v !== 'number' || !Number.isInteger(v) || v < (p.min ?? -Infinity) || v > (p.max ?? Infinity)) throw new Errore(`${p.nome}: un numero intero da ${p.min} a ${p.max}`)
    return v
  }
  const x = typeof v === 'string' ? valore(ctx, v) : undefined
  if (!x || x.proprieta !== chiave) throw new Errore(`${p.nome}: valore sconosciuto`)
  return x.codice
}

// ---------- letture ----------

/** Il colore del grezzo lo decide il back: la tinta, se no il materiale, se no grigio. */
function colore(ctx: Contesto, f: Forma): string {
  for (const k of ['tinta', 'materiale']) {
    const c = typeof f.proprieta[k] === 'string' ? valore(ctx, f.proprieta[k] as string)?.colore : undefined
    if (c) return c
  }
  return GRIGIO
}

export function vista(ctx: Contesto, p: Progetto): ProgettoVista {
  const { prossima: _, ...resto } = p
  return { ...resto, forme: p.forme.map((f): FormaVista => ({ ...f, colore: colore(ctx, f) })), annullabile: leggiStoria(ctx, p.codice).length > 0 }
}

export function elenco(ctx: Contesto): VoceElenco[] {
  return [...archivio(ctx).progetti.values()].map((p) => ({ codice: p.codice, nome: p.nome, livello: p.livello, forme: p.forme.length }))
    .sort((a, b) => a.codice.localeCompare(b.codice))
}

export const leggi = (ctx: Contesto, codice: unknown) => vista(ctx, progetto(ctx, codice))
/** Per la cottura e il glTF: il progetto com'è salvato. */
export const grezzo = (ctx: Contesto, codice: unknown): Progetto => progetto(ctx, codice)

// ---------- progetti ----------

export function crea(ctx: Contesto, d: { nome?: unknown; livello?: unknown }): ProgettoVista {
  const livello = (d.livello ?? 'luogo') as Livello
  if (!LIVELLI.includes(livello)) throw new Errore('Livello: luogo, zona o atlante')
  const a = archivio(ctx)
  const p: Progetto = { codice: codiceProgetto(a.prossimo++), nome: nomePulito(d.nome, 'Nome del progetto'), livello, versione: 1, prossima: 1, forme: [] }
  salva(ctx, null, p)
  return vista(ctx, p)
}

/** Un progetto nuovo già con le sue forme, salvato in un colpo solo (le prove della camera). Ogni forma passa dagli
 *  stessi controlli di quelle aggiunte a mano. */
export function creaConForme(ctx: Contesto, d: { nome: string; livello: Livello }, forme: { primitiva: Primitiva; nome: string; pos: Terna; dim: Terna; rot?: Terna; curva?: Curva; proprieta: ValoriForma }[]): ProgettoVista {
  if (!LIVELLI.includes(d.livello)) throw new Errore('Livello: luogo, zona o atlante')
  const a = archivio(ctx)
  const p: Progetto = { codice: codiceProgetto(a.prossimo), nome: nomePulito(d.nome, 'Nome del progetto'), livello: d.livello, versione: 1, prossima: 1, forme: [] }
  for (const f of forme) {
    if (!PRIMITIVE.includes(f.primitiva)) throw new Errore('Forma base sconosciuta')
    const proprieta: ValoriForma = {}
    for (const [k, v] of Object.entries(f.proprieta)) proprieta[k] = controllaProprieta(ctx, k, v)
    const dim = arrotonda(terna(f.dim, 'Misure', true))
    p.forme.push({ codice: codiceForma(p.prossima++), nome: nomePulito(f.nome, 'Nome della forma'), primitiva: f.primitiva,
      pos: arrotonda(terna(f.pos, 'Posizione')), rot: angoli(terna(f.rot ?? [0, 0, 0], 'Rotazione')), dim,
      ...(f.primitiva === 'curvo' ? { curva: curva(f.curva, dim) } : {}), proprieta })
  }
  a.prossimo++
  salva(ctx, null, p)
  return vista(ctx, p)
}

/** C'è ancora questo progetto? (le prove della camera ricordano il loro codice) */
export const esiste = (ctx: Contesto, codice: string) => archivio(ctx).progetti.has(codice)

export const rinomina = (ctx: Contesto, d: { progetto?: unknown; nome?: unknown }) =>
  modifica(ctx, d.progetto, (p) => { p.nome = nomePulito(d.nome, 'Nome del progetto') })

export function togli(ctx: Contesto, d: { progetto?: unknown }): VoceElenco[] {
  const p = progetto(ctx, d.progetto)
  rmSync(join(cartella(ctx), `${p.codice}.json`), { force: true })
  rmSync(storiaDi(ctx, p.codice), { force: true })
  archivio(ctx).progetti.delete(p.codice)
  return elenco(ctx)
}

export function annulla(ctx: Contesto, d: { progetto?: unknown }): ProgettoVista {
  const p = progetto(ctx, d.progetto)
  const storia = leggiStoria(ctx, p.codice)
  const prima = storia.pop()
  if (!prima) throw new Errore('Niente da annullare')
  scriviFile(storiaDi(ctx, p.codice), storia)
  const tornato: Progetto = { ...prima, versione: p.versione + 1, prossima: Math.max(p.prossima, prima.prossima) } // i codici già dati non si riusano
  scriviFile(join(cartella(ctx), `${p.codice}.json`), tornato)
  archivio(ctx).progetti.set(p.codice, tornato)
  return vista(ctx, tornato)
}

// ---------- forme ----------

const MISURE_BASE: Record<Primitiva, Terna> = { blocco: [1, 1, 1], cilindro: [0.6, 0.6, 1], piano: [4, 4, 0.01], sfera: [1, 1, 1], cono: [1, 1, 1.5], curvo: [6, 6, 2.5] }

export function aggiungiForma(ctx: Contesto, d: { progetto?: unknown; primitiva?: unknown; pos?: unknown; dim?: unknown; nome?: unknown }) {
  const primitiva = d.primitiva as Primitiva
  if (!PRIMITIVE.includes(primitiva)) throw new Errore('Forma base sconosciuta')
  let codice = ''
  const v = modifica(ctx, d.progetto, (p) => {
    const dim = d.dim === undefined ? MISURE_BASE[primitiva] : arrotonda(terna(d.dim, 'Misure', true))
    // di base la forma nasce appoggiata a terra nel punto chiesto (o al centro)
    const pos = d.pos === undefined ? [0, 0, primitiva === 'piano' ? 0 : dim[2] / 2] as Terna : arrotonda(terna(d.pos, 'Posizione'))
    codice = codiceForma(p.prossima++)
    p.forme.push({ codice, nome: d.nome === undefined ? `${NOME_PRIMITIVA[primitiva]} ${codice.slice(3).replace(/^0+/, '')}` : nomePulito(d.nome, 'Nome della forma'),
      primitiva, pos, rot: [0, 0, 0], dim, ...(primitiva === 'curvo' ? { curva: curva({ angolo: 90, spessore: 0.5 }, dim) } : {}), proprieta: {} })
  })
  return { progetto: v, forma: codice }
}

export const cambiaForma = (ctx: Contesto, d: { progetto?: unknown; forma?: unknown; nome?: unknown; pos?: unknown; rot?: unknown; dim?: unknown; curva?: unknown }) =>
  modifica(ctx, d.progetto, (p) => {
    const f = forma(p, d.forma)
    if (d.nome !== undefined) f.nome = nomePulito(d.nome, 'Nome della forma')
    if (d.pos !== undefined) f.pos = arrotonda(terna(d.pos, 'Posizione'))
    if (d.rot !== undefined) f.rot = angoli(terna(d.rot, 'Rotazione'))
    if (d.dim !== undefined) f.dim = arrotonda(terna(d.dim, 'Misure', true))
    if (f.curva) f.curva = curva(d.curva ?? f.curva, f.dim)
    else if (d.curva !== undefined) throw new Errore('Angolo e spessore solo sul muro curvo')
  })

/** Scrive o toglie (null) le proprietà di una o più forme insieme. */
export const proprieta = (ctx: Contesto, d: { progetto?: unknown; forme?: unknown; proprieta?: unknown }) =>
  modifica(ctx, d.progetto, (p) => {
    if (!Array.isArray(d.forme) || !d.forme.length) throw new Errore('Quali forme?')
    if (!d.proprieta || typeof d.proprieta !== 'object') throw new Errore('Quali proprietà?')
    const scritte: ValoriForma = {}, tolte: string[] = []
    for (const [k, v] of Object.entries(d.proprieta)) { if (v === null) { if (!PROPRIETA.some((x) => x.chiave === k)) throw new Errore(`Proprietà sconosciuta: ${k}`); tolte.push(k) } else scritte[k] = controllaProprieta(ctx, k, v) }
    for (const c of d.forme) {
      const f = forma(p, c)
      for (const k of tolte) delete f.proprieta[k]
      Object.assign(f.proprieta, scritte)
    }
  })

export function duplicaForma(ctx: Contesto, d: { progetto?: unknown; forma?: unknown }) {
  let codice = ''
  const v = modifica(ctx, d.progetto, (p) => {
    const f = forma(p, d.forma)
    codice = codiceForma(p.prossima++)
    // la copia nasce accanto, spostata verso est di quanto è larga
    p.forme.push({ ...structuredClone(f), codice, nome: `${f.nome} (copia)`.slice(0, 80), pos: arrotonda([f.pos[0] + f.dim[0] + 0.5, f.pos[1], f.pos[2]]) })
  })
  return { progetto: v, forma: codice }
}

export const togliForme = (ctx: Contesto, d: { progetto?: unknown; forme?: unknown }) =>
  modifica(ctx, d.progetto, (p) => {
    if (!Array.isArray(d.forme) || !d.forme.length) throw new Errore('Quali forme?')
    for (const c of d.forme) forma(p, c)
    p.forme = p.forme.filter((f) => !(d.forme as unknown[]).includes(f.codice))
  })

/** Per le prove: dimentica la memoria (come un riavvio). */
export function dimenticaProgetti() { MEMORIA.clear() }
