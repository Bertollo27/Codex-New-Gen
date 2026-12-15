// LA LIBRERIA DEI MATERIALI (filiera nuova, Nico 15/12/2026). Un materiale è una SCHEDA (moduli/mondo-3d/materiali/
// <nome>/scheda.json) più una RICETTA procedurale di Blender (blender/materiali/<ricetta>.py): niente immagini di
// partenza. La scheda dice COM'È (assi e valori), e per ogni valore COSA CAMBIA rispetto alla base e DOVE SÌ (i campi
// del luogo e della forma, con le parole del vocabolario unico). Le combinazioni non si catalogano a mano: il loro
// campo d'uso è l'incrocio dei «dove» dei loro valori, meno le esclusioni a coppie. La prova della libreria trova gli
// errori di catalogazione; i campioni cotti (livello 2) confrontano ogni valore con la base; la revisione di Nico
// (livello 3) cambia per sempre la regola del valore. Codici fissi: ms- la scheda, mv- il valore, la combinazione è
// fatta dai codici dei suoi valori.

import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { Errore, type Contesto } from './catalogo.ts'
import { SENZA, vocabolario } from './vocabolario.ts'
import { blender, lanciaBlender } from './cottura.ts'
import type { Cambia, CampoDove, Campione, Combinazione, Copertura, Decisione, Dove, EsitoRevisione, Libreria, ProvaLibreria, Scelta, SchedaMateriale, ValoreMateriale } from '../condiviso.ts'

const LIBRERIA = resolve(import.meta.dirname, '..', 'materiali')
const CAMPIONI = resolve(import.meta.dirname, '..', 'blender', 'campioni.py')
export const CAMPI: CampoDove[] = ['tipo', 'materiale', 'tinta', 'ordine', 'condizione', 'ceto', 'ambiente']
const CAMBIA: Cambia[] = ['colore', 'rilievo leggero', 'rilievo suo', 'ruvidezza', 'lucido', 'strato sopra', 'misura']
const ESITI: EsitoRevisione[] = ['approvato', 'rilievo suo', 'fuori', 'da rivedere']
/** Livello 2, misurate sui campioni delle assi (15/12/2026): rilievo in parti dell'escursione della base (sotto 0,05
 *  non cambia, oltre 1 è un rilievo suo: consumato 0,12, rotto 15), colore in differenza media 0-1 (sotto 0,04 uguale). */
export const SOGLIA = { rilievo: 0.05, colore: 0.04, rilievo_suo: 1 }

// ---------- le schede ----------

let SCHEDE: Map<string, SchedaMateriale> | null = null
function schede(): Map<string, SchedaMateriale> {
  if (SCHEDE) return SCHEDE
  SCHEDE = new Map()
  for (const d of readdirSync(LIBRERIA)) {
    const f = join(LIBRERIA, d, 'scheda.json')
    if (!existsSync(f)) continue
    const s = JSON.parse(readFileSync(f, 'utf8')) as SchedaMateriale
    SCHEDE.set(s.codice, s)
  }
  return SCHEDE
}

const fileRevisione = (ctx: Contesto, s: string) => join(ctx.dati, 'mondo-3d', 'materiali', `${s}.json`)
const cartellaCampioni = (ctx: Contesto, s: string) => join(ctx.dati, 'mondo-3d', 'materiali', s)
function decisioni(ctx: Contesto, s: string): Record<string, Decisione> {
  const f = fileRevisione(ctx, s)
  return existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : {}
}

/** La scheda con le decisioni della revisione già applicate: «rilievo suo» entra in cosa cambia, «fuori» toglie il valore. */
function scheda(ctx: Contesto, codice: unknown): SchedaMateriale {
  const s = typeof codice === 'string' ? schede().get(codice) : undefined
  if (!s) throw new Errore('Materiale sconosciuto')
  const dec = decisioni(ctx, s.codice)
  const v = structuredClone(s)
  for (const a of v.assi) {
    a.valori = a.valori.filter((x) => dec[x.codice]?.esito !== 'fuori')
    for (const x of a.valori) if (dec[x.codice]?.esito === 'rilievo suo' && !x.cambia.includes('rilievo suo')) x.cambia = [...x.cambia.filter((c) => c !== 'rilievo leggero'), 'rilievo suo']
  }
  return v
}

export const elencoMateriali = () => [...schede().values()].map((s) => ({ codice: s.codice, nome: s.nome, ricetta: s.ricetta }))

// ---------- combinazioni e campo d'uso ----------

/** Le parole ammesse per ogni campo del «dove»: il vocabolario della campagna, più interno/esterno e «nessuna» tinta. */
function parole(ctx: Contesto): Record<CampoDove, string[]> {
  const v = vocabolario(ctx).valori
  const di = (p: string) => v.filter((x) => x.proprieta === p).map((x) => x.nome)
  return { tipo: di('tipo'), materiale: di('materiale'), tinta: ['nessuna', ...di('tinta')], ordine: di('ordine'), condizione: di('condizione'), ceto: di('ceto'), ambiente: ['interno', 'esterno'] }
}

const nomeCombinazione = (s: SchedaMateriale, scelti: ValoreMateriale[]) =>
  [s.nome.toLowerCase(), ...scelti.filter((x) => x.nome !== 'nessuna').map((x) => x.nome)].join(' · ')

function esclusa(s: SchedaMateriale, valori: Record<string, string>): string | null {
  const vale = (r: Record<string, string[]>) => Object.entries(r).every(([a, l]) => l.includes(valori[a]))
  return s.esclusioni.find((e) => vale(e.se) && vale(e.con))?.perche ?? null
}

/** Il campo d'uso: per ogni campo, le parole ammesse da TUTTI i valori (e dalla scheda). Vuoto in un campo = senza uso. */
function campo(ctx: Contesto, s: SchedaMateriale, scelti: ValoreMateriale[]): Dove {
  const tutte = parole(ctx)
  const c: Dove = {}
  for (const k of CAMPI) {
    let l = tutte[k]
    for (const d of [s.dove, ...scelti.map((x) => x.dove)]) if (d[k]) l = l.filter((p) => d[k]!.includes(p))
    c[k] = l
  }
  return c
}

interface Tutte { valide: Combinazione[]; escluse: { nome: string; perche: string }[]; senza_uso: number; tutte: number }
function combinazioni(ctx: Contesto, s: SchedaMateriale): Tutte {
  const r: Tutte = { valide: [], escluse: [], senza_uso: 0, tutte: 0 }
  const giro = (i: number, scelti: ValoreMateriale[]) => {
    if (i < s.assi.length) { for (const x of s.assi[i].valori) giro(i + 1, [...scelti, x]); return }
    r.tutte++
    const valori = Object.fromEntries(s.assi.map((a, j) => [a.nome, scelti[j].nome]))
    const nome = nomeCombinazione(s, scelti)
    const perche = esclusa(s, valori)
    if (perche) { r.escluse.push({ nome, perche }); return }
    const c = campo(ctx, s, scelti)
    if (CAMPI.some((k) => !c[k]!.length)) { r.senza_uso++; return }
    r.valide.push({ codice: `${s.codice}:${scelti.map((x) => x.codice).join('.')}`, nome, valori, campo: c })
  }
  giro(0, [])
  return r
}

// ---------- la prova della libreria ----------

/** Gli errori di catalogazione, i rilievi che la ricetta non sa ancora fare (Da fare) e gli avvisi dei campioni. */
export function prova(ctx: Contesto, s: SchedaMateriale, tutte = combinazioni(ctx, s)): ProvaLibreria {
  const errori: string[] = [], dafare: string[] = [], avvisi: string[] = []
  const tuttePar = parole(ctx)
  const controllaDove = (d: Dove, chi: string) => {
    for (const [k, l] of Object.entries(d)) {
      if (!CAMPI.includes(k as CampoDove)) { errori.push(`${chi}: il campo «${k}» non esiste`); continue }
      for (const p of l) if (!tuttePar[k as CampoDove].includes(p)) errori.push(`${chi}: «${p}» non è una parola di ${k}`)
    }
  }
  controllaDove(s.dove, s.nome)
  const codici = new Set<string>()
  for (const a of s.assi) {
    if (a.valori.filter((x) => x.base).length !== 1) errori.push(`Asse ${a.nome}: serve un solo valore di base`)
    for (const x of a.valori) {
      const chi = `${a.nome} «${x.nome}»`
      if (codici.has(x.codice)) errori.push(`${chi}: codice ${x.codice} doppio`)
      codici.add(x.codice)
      if (!x.base && !x.cambia.length) errori.push(`${chi}: non dice cosa cambia rispetto alla base`)
      for (const c of x.cambia) if (!CAMBIA.includes(c)) errori.push(`${chi}: «${c}» non è una voce di cosa cambia`)
      controllaDove(x.dove, chi)
      if (x.cambia.includes('rilievo suo') && !(s.sa_fare[a.nome] ?? []).includes(x.nome)) dafare.push(`${chi}: vuole un rilievo suo e la ricetta non lo sa ancora fare`)
      if (!tutte.valide.some((c) => c.valori[a.nome] === x.nome)) errori.push(`${chi}: nessuna combinazione valida lo usa (dove o esclusioni troppo stretti)`)
    }
  }
  for (const e of s.esclusioni) for (const r of [e.se, e.con]) for (const [a, l] of Object.entries(r)) {
    const asse = s.assi.find((x) => x.nome === a)
    if (!asse) errori.push(`Esclusione «${e.perche}»: l'asse ${a} non esiste`)
    else for (const v of l) if (!asse.valori.some((x) => x.nome === v)) errori.push(`Esclusione «${e.perche}»: ${a} «${v}» non esiste`)
  }
  const base = Object.fromEntries(s.assi.map((a) => [a.nome, a.valori.find((x) => x.base)?.nome]))
  if (!tutte.valide.some((c) => s.assi.every((a) => c.valori[a.nome] === base[a.nome]))) errori.push('La combinazione di base (tutti i valori di base) non è valida')
  for (const c of leggiCampioni(ctx, s.codice).elenco) {
    const asse = s.assi.find((a) => a.nome === c.asse)
    const x = asse?.valori.find((v) => v.nome === c.valore)
    if (!x || c.rilievo === undefined || c.colore === undefined) continue
    const chi = `${c.asse} «${c.valore}»`
    const dice = x.cambia.some((k) => k.startsWith('rilievo') || k === 'misura')   // la misura sposta le fughe: rilievo e colore
    if (!dice && c.rilievo > SOGLIA.rilievo) avvisi.push(`${chi}: il campione cambia il rilievo (${c.rilievo.toFixed(2)}) ma la scheda non lo dice`)
    if (dice && !x.cambia.includes('misura') && c.rilievo < SOGLIA.rilievo) avvisi.push(`${chi}: la scheda dice che cambia il rilievo ma il campione ha il rilievo della base`)
    if (x.cambia.includes('rilievo leggero') && !x.cambia.includes('rilievo suo') && c.rilievo > SOGLIA.rilievo_suo) avvisi.push(`${chi}: il rilievo cambia molto (${c.rilievo.toFixed(2)}): chiede un rilievo suo?`)
    const colore = x.cambia.some((k) => k === 'colore' || k === 'strato sopra' || k === 'misura')
    if (!colore && c.colore > SOGLIA.colore) avvisi.push(`${chi}: il campione cambia il colore (${c.colore.toFixed(2)}) ma la scheda non lo dice`)
    if (colore && c.colore < SOGLIA.colore) avvisi.push(`${chi}: la scheda dice che cambia il colore ma il campione è uguale alla base`)
  }
  return { errori, dafare, avvisi }
}

export function libreria(ctx: Contesto, d: { materiale?: unknown }): Libreria {
  const s = scheda(ctx, d.materiale)
  const t = combinazioni(ctx, s)
  return {
    scheda: s,
    combinazioni: { tutte: t.tutte, escluse: t.escluse, senza_uso: t.senza_uso, valide: t.valide.length },
    prova: prova(ctx, s, t), decisioni: decisioni(ctx, s.codice), campioni: leggiCampioni(ctx, s.codice),
  }
}

export function elencoCombinazioni(ctx: Contesto, d: { materiale?: unknown }): Combinazione[] {
  return combinazioni(ctx, scheda(ctx, d.materiale)).valide
}

// ---------- copertura per uso ----------

/** Quante combinazioni valide servono ogni incrocio di due campi (di base ceto × condizione); 0 = buco da riempire. */
export function copertura(ctx: Contesto, d: { materiale?: unknown; righe?: unknown; colonne?: unknown }): Copertura {
  const s = scheda(ctx, d.materiale)
  const righe = (d.righe ?? 'ceto') as CampoDove, colonne = (d.colonne ?? 'condizione') as CampoDove
  if (!CAMPI.includes(righe) || !CAMPI.includes(colonne) || righe === colonne) throw new Errore('Copertura: due campi diversi del dove')
  const p = parole(ctx)
  const vr = s.dove[righe] ?? p[righe], vc = s.dove[colonne] ?? p[colonne]
  const valide = combinazioni(ctx, s).valide
  const conta = vr.map((r) => vc.map((c) => valide.filter((x) => x.campo[righe]!.includes(r) && x.campo[colonne]!.includes(c)).length))
  const piatte = conta.flat()
  return { righe, colonne, valori_righe: vr, valori_colonne: vc, conta, celle: piatte.length, buchi: piatte.filter((n) => !n).length }
}

// ---------- scelta e alternanza ----------

const hash = (t: string) => { let h = 2166136261; for (const c of t) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619) } return h >>> 0 }

/** Il materiale di una forma in un luogo: tra le combinazioni valide per tutti i campi del luogo ne sceglie una
 *  fissa per quel gruppo di forme (stesso progetto e stesse proprietà: il pavimento della stanza è tutto uguale) e
 *  alterna la versione A/B/C della ricetta per forma, così due stanze uguali non si ripetono. */
export function scegli(ctx: Contesto, d: { materiale?: unknown; luogo?: unknown; gruppo?: unknown; forma?: unknown }): Scelta | null {
  const s = scheda(ctx, d.materiale)
  const l = (d.luogo && typeof d.luogo === 'object' ? d.luogo : {}) as Partial<Record<CampoDove, string>>
  const luogo: Partial<Record<CampoDove, string>> = { tinta: 'nessuna', ...Object.fromEntries(Object.entries(SENZA)), ambiente: 'interno', ...l }
  const tra = combinazioni(ctx, s).valide.filter((c) => CAMPI.every((k) => !luogo[k] || c.campo[k]!.includes(luogo[k]!)))
  if (!tra.length) return null
  const combinazione = tra[hash(String(d.gruppo ?? '')) % tra.length]
  const seme = hash(String(d.forma ?? '')) % 3
  return { combinazione, versione: (['A', 'B', 'C'] as const)[seme], seme, tra: tra.length }
}

/** Per la cottura: la prima scheda il cui «dove» accetta tipo e materiale della forma. */
export function schedaPer(tipo: string | undefined, materiale: string | undefined): SchedaMateriale | null {
  for (const s of schede().values()) if (tipo && materiale && s.dove.tipo?.includes(tipo) && s.dove.materiale?.includes(materiale)) return s
  return null
}

// ---------- revisione (livello 3) ----------

export function decidi(ctx: Contesto, d: { materiale?: unknown; valore?: unknown; esito?: unknown; nota?: unknown }): Libreria {
  const s = schede().get(String(d.materiale))
  if (!s) throw new Errore('Materiale sconosciuto')
  if (!s.assi.some((a) => a.valori.some((x) => x.codice === d.valore))) throw new Errore('Valore sconosciuto')
  if (!ESITI.includes(d.esito as EsitoRevisione)) throw new Errore(`Esito: ${ESITI.join(', ')}`)
  const dec = decisioni(ctx, s.codice)
  if (d.esito === 'da rivedere') delete dec[String(d.valore)]
  else dec[String(d.valore)] = { esito: d.esito as EsitoRevisione, nota: typeof d.nota === 'string' ? d.nota.trim().slice(0, 500) : '', quando: new Date().toISOString() }
  mkdirSync(join(ctx.dati, 'mondo-3d', 'materiali'), { recursive: true })
  const f = fileRevisione(ctx, s.codice)
  writeFileSync(f + '.tmp', JSON.stringify(dec, null, 1))
  renameSync(f + '.tmp', f)
  return libreria(ctx, { materiale: s.codice })
}

// ---------- campioni (livello 2) ----------

interface StatoCampioni { stato: 'in corso' | 'fatti' | 'errore'; errore?: string; fine?: string }
const IN_CORSO = new Map<string, StatoCampioni>()

function leggiCampioni(ctx: Contesto, s: string): Libreria['campioni'] {
  const vivo = IN_CORSO.get(ctx.dati + s)
  const c = cartellaCampioni(ctx, s)
  const st = vivo ?? (existsSync(join(c, 'stato.json')) ? JSON.parse(readFileSync(join(c, 'stato.json'), 'utf8')) as StatoCampioni : null)
  const elenco: Campione[] = existsSync(join(c, 'ultimi', 'analisi.json')) ? JSON.parse(readFileSync(join(c, 'ultimi', 'analisi.json'), 'utf8')).campioni : []
  return { stato: st?.stato ?? 'mai', errore: st?.errore, fine: st?.fine, elenco }
}

/** Il campione di ogni valore: la combinazione valida più vicina alla base che lo contiene (meno valori cambiati). */
export function lavoroCampioni(ctx: Contesto, s: SchedaMateriale, uscita: string) {
  const valide = combinazioni(ctx, s).valide
  const base = Object.fromEntries(s.assi.map((a) => [a.nome, a.valori.find((x) => x.base)!.nome]))
  const lontana = (c: Combinazione) => s.assi.filter((a) => c.valori[a.nome] !== base[a.nome]).length
  const campioni = [{ asse: '', valore: 'base', combinazione: valide.find((c) => lontana(c) === 0)! }]
  for (const a of s.assi) for (const x of a.valori) {
    if (x.base) continue
    const c = valide.filter((v) => v.valori[a.nome] === x.nome).sort((p, q) => lontana(p) - lontana(q) || p.codice.localeCompare(q.codice))[0]
    if (c) campioni.push({ asse: a.nome, valore: x.nome, combinazione: c })
  }
  return { ricetta: s.ricetta, uscita, campioni: campioni.map((c) => ({ asse: c.asse, valore: c.valore, combinazione: c.combinazione.codice, valori: c.combinazione.valori })) }
}

export function cuociCampioni(ctx: Contesto, d: { materiale?: unknown }): Libreria {
  const s = scheda(ctx, d.materiale)
  const prog = blender(ctx)
  if (!prog) throw new Errore('Blender non trovato: indica dove sta blender.exe')
  const chiave = ctx.dati + s.codice
  if (IN_CORSO.has(chiave)) throw new Errore('I campioni di questo materiale stanno già cuocendo')
  const c = cartellaCampioni(ctx, s.codice)
  const nuovi = join(c, 'nuovi')
  rmSync(nuovi, { recursive: true, force: true })
  mkdirSync(nuovi, { recursive: true })
  writeFileSync(join(nuovi, 'lavoro.json'), JSON.stringify(lavoroCampioni(ctx, s, nuovi)))
  const st: StatoCampioni = { stato: 'in corso' }
  IN_CORSO.set(chiave, st)
  lanciaBlender(prog, CAMPIONI, join(nuovi, 'lavoro.json'), [], (ok, errore) => {
    Object.assign(st, { fine: new Date().toISOString() }, ok && existsSync(join(nuovi, 'analisi.json')) ? { stato: 'fatti' } : { stato: 'errore', errore: errore ?? 'analisi mancante' })
    if (st.stato === 'fatti') { rmSync(join(c, 'ultimi'), { recursive: true, force: true }); renameSync(nuovi, join(c, 'ultimi')) }
    writeFileSync(join(c, 'stato.json'), JSON.stringify(st, null, 1))
    IN_CORSO.delete(chiave)
  })
  return libreria(ctx, { materiale: s.codice })
}

/** Un'immagine dei campioni (per la pagina): solo nomi fatti dalla cottura dei campioni. */
export function fileCampione(ctx: Contesto, materiale: string, nome: string): string | null {
  if (!/^ms-\d{4}$/.test(materiale) || !/^[a-z0-9-]+\.png$/.test(nome)) return null
  const f = join(cartellaCampioni(ctx, materiale), 'ultimi', nome)
  return existsSync(f) ? f : null
}
