// LA CAMERA DI OGNI LIVELLO (Nico 15/12/2026): con che inclinazione si guarda e si cuoce l'Atlante, la Zona e il
// Luogo (le BM). Decisioni del flusso delle BM costruite in 3D: camera sempre ORTOGRAFICA, sempre rivolta verso nord
// (sta a sud), inclinazione = elevazione sul piano in gradi (90 = dall'alto). Il master la prova sugli ambienti
// d'esempio e poi la FISSA per la campagna: figure, manichini e luoghi si cuociono a quell'angolo, quindi cambiarla
// dopo vuol dire ricuocere tutto. Sbloccarla resta possibile (il master può tutto), con l'avviso.
// Finché il modulo non entra nel core la camera vale per tutta l'installazione (dati/mondo-3d/camera.json);
// entrando nel core passa nelle regole della campagna.

import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { Errore, type Contesto } from './catalogo.ts'
import { LIVELLI, creaConForme, esiste, vista, grezzo } from './progetti.ts'
import { vocabolario } from './vocabolario.ts'
import type { Camera, Livello, Primitiva, ProgettoVista, Terna, ValoriForma } from '../condiviso.ts'

export const BASE: Record<Livello, number> = { atlante: 70, zona: 80, luogo: 90 }
export const INCLINAZIONE = { min: 30, max: 90, passo: 5 }
const percorso = (ctx: Contesto) => join(ctx.dati, 'mondo-3d', 'camera.json')

interface FileCamera { inclinazione: Record<Livello, number>; fissata: string | null; prove: Partial<Record<Livello, string>> }
const MEMORIA = new Map<string, FileCamera>()

function carica(ctx: Contesto): FileCamera {
  let c = MEMORIA.get(ctx.dati)
  if (!c) {
    c = existsSync(percorso(ctx)) ? JSON.parse(readFileSync(percorso(ctx), 'utf8')) as FileCamera : { inclinazione: { ...BASE }, fissata: null, prove: {} }
    MEMORIA.set(ctx.dati, c)
  }
  return c
}
function scrivi(ctx: Contesto, c: FileCamera) {
  mkdirSync(join(ctx.dati, 'mondo-3d'), { recursive: true })
  writeFileSync(percorso(ctx) + '.tmp', JSON.stringify(c, null, 1))
  renameSync(percorso(ctx) + '.tmp', percorso(ctx))
}

export function camera(ctx: Contesto): Camera {
  const c = carica(ctx)
  return { livelli: LIVELLI.map((l) => ({ livello: l, inclinazione: c.inclinazione[l], base: BASE[l] })), fissata: c.fissata, ...INCLINAZIONE,
    prove: Object.fromEntries(Object.entries(c.prove).filter(([, p]) => p && esiste(ctx, p))) }
}

export function imposta(ctx: Contesto, d: { livello?: unknown; inclinazione?: unknown }): Camera {
  const c = carica(ctx)
  if (c.fissata) throw new Errore('La camera è fissata per la campagna: sbloccala prima di cambiarla')
  const l = d.livello as Livello
  if (!LIVELLI.includes(l)) throw new Errore('Livello: luogo, zona o atlante')
  const i = d.inclinazione
  if (typeof i !== 'number' || !Number.isInteger(i) || i < INCLINAZIONE.min || i > INCLINAZIONE.max || i % INCLINAZIONE.passo) throw new Errore(`Inclinazione: da ${INCLINAZIONE.min} a ${INCLINAZIONE.max} gradi, a passi di ${INCLINAZIONE.passo}`)
  c.inclinazione[l] = i
  scrivi(ctx, c)
  return camera(ctx)
}

export function fissa(ctx: Contesto): Camera {
  const c = carica(ctx)
  if (c.fissata) throw new Errore('La camera è già fissata')
  c.fissata = new Date().toISOString()
  scrivi(ctx, c)
  return camera(ctx)
}

export function sblocca(ctx: Contesto): Camera {
  const c = carica(ctx)
  c.fissata = null
  scrivi(ctx, c)
  return camera(ctx)
}

// ---------- gli ambienti d'esempio, uno per livello ----------

type Ricetta = { primitiva: Primitiva; nome: string; pos: Terna; dim: Terna; rot?: Terna; p: Record<string, string | number> }
const B = (nome: string, pos: Terna, dim: Terna, p: Ricetta['p'], rot?: Terna): Ricetta => ({ primitiva: 'blocco', nome, pos, dim, p, rot })
const C = (nome: string, pos: Terna, dim: Terna, p: Ricetta['p'], rot?: Terna): Ricetta => ({ primitiva: 'cilindro', nome, pos, dim, p, rot })
const P = (nome: string, pos: Terna, dim: Terna, p: Ricetta['p']): Ricetta => ({ primitiva: 'piano', nome, pos, dim, p })
const S = (nome: string, pos: Terna, dim: Terna, p: Ricetta['p']): Ricetta => ({ primitiva: 'sfera', nome, pos, dim, p })
const K = (nome: string, pos: Terna, dim: Terna, p: Ricetta['p']): Ricetta => ({ primitiva: 'cono', nome, pos, dim, p })

function osteria(): Ricetta[] {
  const r: Ricetta[] = [
    B('Pavimento', [0, 0, -0.05], [12, 9, 0.1], { tipo: 'pavimento', materiale: 'pietra' }),
    B('Muro nord', [0, 4.35, 1.25], [12, 0.3, 2.5], { tipo: 'muro', materiale: 'intonaco' }),
    B('Muro ovest', [-5.85, 0, 1.25], [0.3, 9, 2.5], { tipo: 'muro', materiale: 'intonaco' }),
    B('Muro est', [5.85, 0, 1.25], [0.3, 9, 2.5], { tipo: 'muro', materiale: 'mattoni' }),
    B('Muro sud, ovest della porta', [-3.4, -4.35, 1.25], [5.2, 0.3, 2.5], { tipo: 'muro', materiale: 'intonaco' }),
    B('Muro sud, est della porta', [3.4, -4.35, 1.25], [5.2, 0.3, 2.5], { tipo: 'muro', materiale: 'intonaco' }),
    B('Porta', [0, -4.35, 1.05], [1.6, 0.12, 2.1], { tipo: 'porta', materiale: 'legno scuro', uso: 'aprire' }),
    B('Bancone', [3.5, 2.5, 0.55], [3, 0.7, 1.1], { tipo: 'tavolo', materiale: 'legno scuro', uso: 'appoggiare' }),
    B('Camino', [-4.9, 2.5, 0.9], [1.2, 1.4, 1.8], { tipo: 'camino', materiale: 'pietra', animazione: 'fiamma', suono: 'fuoco che scoppietta' }),
    C('Botte', [5, 3.6, 0.5], [0.7, 0.7, 1], { tipo: 'botte', materiale: 'legno scuro', dettaglio: 2 }),
    C('Botte', [5, 2.8, 0.5], [0.7, 0.7, 1], { tipo: 'botte', materiale: 'legno scuro', dettaglio: 2 }),
    P('Tappeto', [-1.5, -1.8, 0.01], [3, 2, 0.01], { tipo: 'pavimento', materiale: 'stoffa', tinta: 'rosso' }),
  ]
  for (const [i, [x, y]] of ([[-2, -1], [1, -1.5], [-1.5, -3]] as [number, number][]).entries()) {
    r.push(C(`Tavolo ${i + 1}`, [x, y, 0.4], [1.2, 1.2, 0.8], { tipo: 'tavolo', materiale: 'legno chiaro', ordine: i === 1 ? 'in disordine' : 'curato', uso: 'appoggiare' }))
    for (const a of [0, 120, 240]) {
      const rad = (a * Math.PI) / 180
      r.push(B(`Sgabello del tavolo ${i + 1}`, [x + Math.cos(rad) * 0.95, y + Math.sin(rad) * 0.95, 0.23], [0.4, 0.4, 0.46], { tipo: 'sgabello', materiale: 'legno chiaro', uso: 'sedersi', dettaglio: 1 }, [0, 0, a]))
    }
  }
  return r
}

function villaggio(): Ricetta[] {
  const r: Ricetta[] = [
    P('Prato', [0, 0, 0], [160, 160, 0.01], { materiale: 'erba' }),
    P('Strada', [0, 0, 0.02], [160, 6, 0.01], { materiale: 'terra battuta' }),
    P('Fiume', [55, 0, 0.03], [10, 160, 0.01], { materiale: 'acqua', animazione: 'acqua che scorre', suono: 'acqua' }),
    B('Ponte', [55, 0, 0.6], [14, 5, 0.4], { materiale: 'legno scuro', uso: 'salire' }),
  ]
  const case_: [number, number, number][] = [[-50, 14, 0], [-30, 15, 0], [-10, 16, 0], [12, 14, 0], [-42, -15, 0], [-18, -16, 0], [8, -15, 0], [28, -17, 90]]
  for (const [i, [x, y, rz]] of case_.entries()) {
    r.push(B(`Casa ${i + 1}`, [x, y, 2], [10, 7, 4], { tipo: 'muro', materiale: i % 3 ? 'intonaco' : 'pietra' }, [0, 0, rz]))
    r.push(B(`Tetto della casa ${i + 1}`, [x, y, 4.6], [10.6, 7.6, 1.2], { tipo: 'tetto', materiale: i % 2 ? 'paglia' : 'tegole' }, [0, 0, rz]))
  }
  for (const [i, [x, y]] of ([[-65, 40], [-55, 48], [-40, 45], [30, 45], [40, 38], [70, 30], [72, -40], [-60, -45], [-70, -30], [20, -50]] as [number, number][]).entries()) {
    r.push(C(`Tronco ${i + 1}`, [x, y, 1.5], [0.5, 0.5, 3], { tipo: 'albero', materiale: 'legno scuro', dettaglio: 1 }))
    r.push(S(`Chioma ${i + 1}`, [x, y, 5], [5, 5, 4.5], { tipo: 'albero', materiale: 'erba', tinta: 'verde', animazione: 'foglie al vento' }))
  }
  return r
}

function regione(): Ricetta[] {
  const r: Ricetta[] = [
    P('Mare', [0, 0, 0], [60000, 40000, 0.01], { materiale: 'acqua' }),
    B('Terraferma', [-8000, 0, 10], [44000, 40000, 20], { materiale: 'erba' }),
    P('Fiume', [-6000, 0, 21], [600, 40000, 0.01], { materiale: 'acqua' }),
    P('Strada costiera', [8000, 0, 21], [200, 40000, 0.01], { materiale: 'terra battuta' }),
  ]
  for (const [i, [x, y, h]] of ([[-24000, 12000, 2500], [-20000, 16000, 3200], [-26000, 6000, 2000], [-18000, 10000, 1800]] as [number, number, number][]).entries())
    r.push(K(`Montagna ${i + 1}`, [x, y, 20 + h / 2], [7000, 7000, h], { tipo: 'roccia', materiale: 'pietra' }))
  for (const [i, [x, y]] of ([[-14000, -12000], [-20000, -8000], [-10000, -15000]] as [number, number][]).entries())
    r.push(S(`Foresta ${i + 1}`, [x, y, 120], [7000, 5000, 400], { tipo: 'albero', materiale: 'erba', tinta: 'verde' }))
  r.push(B('Città portuale', [11000, 2000, 120], [2000, 1600, 200], { materiale: 'mattoni' }))
  r.push(B('Villaggio', [-6000, -6000, 60], [700, 600, 80], { materiale: 'intonaco' }))
  return r
}

const RICETTE: Record<Livello, { nome: string; forme: () => Ricetta[] }> = {
  luogo: { nome: 'Prova della camera · Luogo (osteria)', forme: osteria },
  zona: { nome: 'Prova della camera · Zona (villaggio)', forme: villaggio },
  atlante: { nome: 'Prova della camera · Atlante (regione)', forme: regione },
}

/** L'ambiente d'esempio di un livello: lo crea la prima volta, poi riapre sempre lo stesso. */
export function prova(ctx: Contesto, d: { livello?: unknown }): ProgettoVista {
  const l = d.livello as Livello
  if (!LIVELLI.includes(l)) throw new Errore('Livello: luogo, zona o atlante')
  const c = carica(ctx)
  const gia = c.prove[l]
  if (gia && esiste(ctx, gia)) return vista(ctx, grezzo(ctx, gia))
  // le proprietà delle ricette sono scritte per nome: si traducono nei codici del vocabolario (un nome rinominato dal master si salta)
  const valori = vocabolario(ctx).valori
  const codice = (k: string, v: string | number) => typeof v === 'number' ? v : valori.find((x) => x.proprieta === k && x.nome === v)?.codice
  const forme = RICETTE[l].forme().map((f) => ({ primitiva: f.primitiva, nome: f.nome, pos: f.pos, dim: f.dim, rot: f.rot,
    proprieta: Object.fromEntries(Object.entries(f.p).map(([k, v]) => [k, codice(k, v)]).filter(([, v]) => v !== undefined)) as ValoriForma }))
  const p = creaConForme(ctx, { nome: RICETTE[l].nome, livello: l }, forme)
  c.prove[l] = p.codice
  scrivi(ctx, c)
  return p
}

/** Per le prove: dimentica la memoria (come un riavvio). */
export function dimenticaCamera() { MEMORIA.clear() }
