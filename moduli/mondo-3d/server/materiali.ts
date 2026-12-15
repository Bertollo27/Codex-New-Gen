// LA LIBRERIA DEI MATERIALI vista dal modulo (Nico 15/12/2026). Schede, combinazioni, prova, copertura, scelta,
// revisione e campioni misurati stanno nel CORE di NG (azioni materiale.*, specs/012-libreria-materiali, file comune
// dati/librerie.codex): il modulo le usa dal catalogo, senza toccarle. Al modulo restano tre cose:
//  - le schede scritte qui (moduli/mondo-3d/materiali/<nome>/scheda.json) insieme alle loro ricette di Blender
//    (blender/materiali/<ricetta>.py): al primo uso le carica nel core con materiale.salva, con le parole del
//    vocabolario del modulo che il «dove» usa;
//  - la cottura dei campioni con Blender, il cui risultato va nel core con materiale.campioni.registra;
//  - le pagine, che parlano solo con le azioni mondo3d.* (questo file le gira al core).

import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { esegui as core } from '../../../server/azioni/catalogo.ts'
import '../../../server/azioni/materiali.ts'
import { Errore, type Contesto } from './catalogo.ts'
import { vocabolario } from './vocabolario.ts'
import { blender, lanciaBlender } from './cottura.ts'
import type { Campione, Combinazione, Copertura, Decisione, Libreria, Scelta, SchedaMateriale } from '../condiviso.ts'

const LIBRERIA = resolve(import.meta.dirname, '..', 'materiali')
const CAMPIONI = resolve(import.meta.dirname, '..', 'blender', 'campioni.py')
type LibreriaCore = Omit<Libreria, 'campioni'> & { campioni: { elenco: Campione[]; cotti: string | null } }
const chiama = <T>(ctx: Contesto, nome: string, dati?: unknown) => core(ctx, nome, dati) as T

// ---------- le schede del modulo e le parole del vocabolario, nel core ----------

const cartellaCampioni = (ctx: Contesto, s: string) => join(ctx.dati, 'mondo-3d', 'materiali', s)
const CARICATI = new Set<string>()
const PAROLE = new Map<string, Set<string>>()

/** Porta nel core quello che il modulo sa e il core no: le parole nuove del vocabolario (a ogni uso, il master le
 *  aggiunge mentre lavora) e, una volta per avvio, le schede; le decisioni e i campioni che il modulo teneva su file
 *  prima che la libreria passasse nel core entrano lì e i file si cancellano. */
function allinea(ctx: Contesto) {
  const viste = PAROLE.get(ctx.dati) ?? new Set(Object.entries(chiama<Record<string, string[]>>(ctx, 'materiale.parole')).flatMap(([k, l]) => l.map((p) => `${k}:${p}`)))
  PAROLE.set(ctx.dati, viste)
  for (const v of vocabolario(ctx).valori) {
    if (!['tipo', 'materiale', 'tinta', 'ordine', 'condizione', 'ceto'].includes(v.proprieta) || viste.has(`${v.proprieta}:${v.nome}`)) continue
    chiama(ctx, 'materiale.parola', { campo: v.proprieta, parola: v.nome })
    viste.add(`${v.proprieta}:${v.nome}`)
  }
  if (CARICATI.has(ctx.dati)) return
  for (const d of readdirSync(LIBRERIA)) {
    const f = join(LIBRERIA, d, 'scheda.json')
    if (!existsSync(f)) continue
    const s = JSON.parse(readFileSync(f, 'utf8')) as SchedaMateriale
    chiama(ctx, 'materiale.salva', s)
    const vecchie = join(ctx.dati, 'mondo-3d', 'materiali', `${s.codice}.json`)
    if (existsSync(vecchie)) {
      for (const [valore, x] of Object.entries(JSON.parse(readFileSync(vecchie, 'utf8')) as Record<string, Decisione>))
        if (s.assi.some((a) => a.valori.some((v) => v.codice === valore))) chiama(ctx, 'materiale.decidi', { materiale: s.codice, valore, esito: x.esito, nota: x.nota })
      rmSync(vecchie)
    }
    const analisi = join(cartellaCampioni(ctx, s.codice), 'ultimi', 'analisi.json')
    if (existsSync(analisi) && !chiama<LibreriaCore>(ctx, 'materiale.leggi', { materiale: s.codice }).campioni.elenco.length)
      chiama(ctx, 'materiale.campioni.registra', { materiale: s.codice, elenco: JSON.parse(readFileSync(analisi, 'utf8')).campioni })
  }
  CARICATI.add(ctx.dati)
}

// ---------- le azioni del modulo, girate al core ----------

export function elencoMateriali(ctx: Contesto) { allinea(ctx); return chiama<{ codice: string; nome: string; ricetta: string }[]>(ctx, 'materiale.elenco') }

/** Il materiale come lo dà il core, più lo stato della cottura dei campioni, che è del modulo. */
export function libreria(ctx: Contesto, d: { materiale?: unknown }): Libreria {
  allinea(ctx)
  const l = chiama<LibreriaCore>(ctx, 'materiale.leggi', { materiale: d.materiale })
  return { ...l, campioni: { ...statoCampioni(ctx, l.scheda.codice), elenco: l.campioni.elenco } }
}
export function elencoCombinazioni(ctx: Contesto, d: { materiale?: unknown }) { allinea(ctx); return chiama<Combinazione[]>(ctx, 'materiale.combinazioni', { materiale: d.materiale }) }
export function copertura(ctx: Contesto, d: { materiale?: unknown; righe?: unknown; colonne?: unknown }) { allinea(ctx); return chiama<Copertura>(ctx, 'materiale.copertura', d) }
export function scegli(ctx: Contesto, d: { materiale?: unknown; luogo?: unknown; gruppo?: unknown; forma?: unknown }) { allinea(ctx); return chiama<Scelta | null>(ctx, 'materiale.scegli', d) }
export function decidi(ctx: Contesto, d: { materiale?: unknown; valore?: unknown; esito?: unknown; nota?: unknown }): Libreria {
  allinea(ctx); chiama(ctx, 'materiale.decidi', d)
  return libreria(ctx, d)
}
/** Per la cottura: la scheda che accetta tipo e materiale della forma. */
export function schedaPer(ctx: Contesto, tipo: string | undefined, materiale: string | undefined): SchedaMateriale | null {
  if (!tipo || !materiale) return null
  allinea(ctx)
  return chiama<SchedaMateriale | null>(ctx, 'materiale.per', { tipo, materiale })
}

// ---------- campioni: la cottura con Blender ----------

interface StatoCampioni { stato: 'in corso' | 'fatti' | 'errore'; errore?: string; fine?: string }
const IN_CORSO = new Map<string, StatoCampioni>()

function statoCampioni(ctx: Contesto, s: string): Omit<Libreria['campioni'], 'elenco'> {
  const f = join(cartellaCampioni(ctx, s), 'stato.json')
  const st = IN_CORSO.get(ctx.dati + s) ?? (existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) as StatoCampioni : null)
  return { stato: st?.stato ?? 'mai', errore: st?.errore, fine: st?.fine }
}

/** Cuoce con Blender il lavoro che dice il core (un campione per valore) e, finito, gli registra cosa ha misurato. */
export function cuociCampioni(ctx: Contesto, d: { materiale?: unknown }): Libreria {
  allinea(ctx)
  const s = chiama<LibreriaCore>(ctx, 'materiale.leggi', { materiale: d.materiale }).scheda.codice
  const prog = blender(ctx)
  if (!prog) throw new Errore('Blender non trovato: indica dove sta blender.exe')
  const chiave = ctx.dati + s
  if (IN_CORSO.has(chiave)) throw new Errore('I campioni di questo materiale stanno già cuocendo')
  const c = cartellaCampioni(ctx, s)
  const nuovi = join(c, 'nuovi')
  rmSync(nuovi, { recursive: true, force: true })
  mkdirSync(nuovi, { recursive: true })
  writeFileSync(join(nuovi, 'lavoro.json'), JSON.stringify({ ...chiama<object>(ctx, 'materiale.campioni.lavoro', { materiale: s }), uscita: nuovi }))
  const st: StatoCampioni = { stato: 'in corso' }
  IN_CORSO.set(chiave, st)
  lanciaBlender(prog, CAMPIONI, join(nuovi, 'lavoro.json'), [], (ok, errore) => {
    Object.assign(st, { fine: new Date().toISOString() }, ok && existsSync(join(nuovi, 'analisi.json')) ? { stato: 'fatti' } : { stato: 'errore', errore: errore ?? 'analisi mancante' })
    if (st.stato === 'fatti') {
      rmSync(join(c, 'ultimi'), { recursive: true, force: true }); renameSync(nuovi, join(c, 'ultimi'))
      chiama(ctx, 'materiale.campioni.registra', { materiale: s, elenco: JSON.parse(readFileSync(join(c, 'ultimi', 'analisi.json'), 'utf8')).campioni })
    }
    writeFileSync(join(c, 'stato.json'), JSON.stringify(st, null, 1))
    IN_CORSO.delete(chiave)
  })
  return libreria(ctx, { materiale: s })
}

/** Un'immagine dei campioni (per la pagina): solo nomi fatti dalla cottura dei campioni. */
export function fileCampione(ctx: Contesto, materiale: string, nome: string): string | null {
  if (!/^ms-\d{4}$/.test(materiale) || !/^[a-z0-9-]+\.png$/.test(nome)) return null
  const f = join(cartellaCampioni(ctx, materiale), 'ultimi', nome)
  return existsSync(f) ? f : null
}
