// La pianta del Luogo: vocabolario chiuso, geometria, luogo d'esempio e modelli del 🎲 (demo approvata da Nico il
// 17/12/2026). Sostanza ripresa dal Codex di prima (docs battle-map e mappe uniche): la pianta è l'unica verità, una
// casella = 1,5 m, piani dall'alto in basso, scala che crea il suo arrivo, acqua come velo. Forme e nomi d'esempio
// inventati.
import type { PuntoM } from '../../../../condiviso/tipi.ts'
import type { ElementoLuogo } from '../../../../condiviso/luogo.ts'

export const METRI_CASELLA = 1.5
export const TIPI_STANZA = ['sala comune', 'cucina', 'dispensa', 'camera', 'stalla', 'cantina', 'ingresso', 'corridoio', 'bottega', 'cappella']
export const COLORI: Record<string, string> = {
  'sala comune': '#f1e6cf', cucina: '#f3dcc9', dispensa: '#e8e1d0', camera: '#e3e9f1', stalla: '#e9e2c4', cantina: '#dcd8cf',
  ingresso: '#f6f2ea', corridoio: '#f6f2ea', bottega: '#efe3d6', cappella: '#ece5f2',
}
export const MATERIALI: Record<string, string> = { terra: '#cdb894', erba: '#b9c48f', pietra: '#c9c4ba', acqua: '#6f9fbf' }
export const PAVIMENTI = ['legno', 'pietra', 'terra', 'erba']
export const STILI: Record<string, Record<string, string>> = {
  rustico: { def: 'legno', cantina: 'terra', stalla: 'terra' },
  cittadino: { def: 'legno', cantina: 'pietra', cucina: 'pietra', stalla: 'terra' },
  ricco: { def: 'pietra', camera: 'legno' },
}
/** Misure dei pezzi in caselle [larghezza, profondità, tondo]. */
export const PEZZI: Record<string, [number, number, boolean?]> = {
  tavolo: [2, 1], sedia: [.5, .5, true], camino: [2, .6], focolare: [1.5, .8], botte: [.6, .6, true], cassa: [.7, .7], letto: [1, 2],
  baule: [1, .6], sgabello: [.5, .5, true], mangiatoia: [2, .6], paglia: [1, 1], bancone: [4, 1], scaffale: [2, .5], altare: [2, 1], panca: [2, .5], leggio: [.6, .6],
}
export const LUCI: Record<string, number> = { candela: 2, lanterna: 3, torcia: 4, camino: 5 }
export const PORTE: Record<string, string> = { aperta: 'Aperta', chiusa: 'Chiusa', chiave: 'Chiusa a chiave', segreta: 'Segreta', varco: 'Varco (arco)', finestra: 'Finestra' }
export const MODELLI = ['Locanda a due piani', 'Torre tonda', 'Cripta', 'Casa piccola']

export interface Piano { id: string; nome: string }
export interface Stato {
  nome: string; larghezza: number; altezza: number; piani: Piano[]; elementi: ElementoLuogo[]; prossimo: number
  stile: string; arredo: number; controlli: 'leggero' | 'severo'; composta: boolean
  richieste: Richiesta[]; aggancio: { lotto: string | null; rot: number; ingressi: Record<string, boolean> }
}
export interface Richiesta { id: string; cosa: string; dove: string; proprieta: string; passo: string; chiede?: Partial<ElementoLuogo>; posa?: Partial<ElementoLuogo> }

// ---------- geometria (in caselle) ----------
export const R = (x: number, y: number, w: number, h: number): PuntoM[] => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
export function dentro(p: PuntoM, poli: PuntoM[]) {
  let d = false
  for (let i = 0, j = poli.length - 1; i < poli.length; j = i++) {
    const [xi, yi] = poli[i], [xj, yj] = poli[j]
    if ((yi > p[1]) !== (yj > p[1]) && p[0] < (xj - xi) * (p[1] - yi) / (yj - yi) + xi) d = !d
  }
  return d
}
export function box(e: ElementoLuogo): [number, number, number, number] {
  if (e.punti) { const xs = e.punti.map((p) => p[0]), ys = e.punti.map((p) => p[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] }
  const ruotato = (e.rot ?? 0) % 180 !== 0, w = (ruotato ? e.h : e.w) ?? .8, h = (ruotato ? e.w : e.h) ?? .8
  return [e.x! - w / 2, e.y! - h / 2, e.x! + w / 2, e.y! + h / 2]
}
export const lati = (pts: PuntoM[]) => pts.map((p, i) => [p, pts[(i + 1) % pts.length]] as [PuntoM, PuntoM])
export function vicinoSegmento(p: PuntoM, a: PuntoM, b: PuntoM) {
  const dx = b[0] - a[0], dy = b[1] - a[1], l = dx * dx + dy * dy || 1
  const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l))
  const q: PuntoM = [a[0] + t * dx, a[1] + t * dy]
  return { q, d: Math.hypot(p[0] - q[0], p[1] - q[1]), ang: Math.abs(dx) >= Math.abs(dy) ? 0 : 90 }
}
/** Il punto di muro più vicino (lati delle stanze e muri a snodi del piano), agganciato alla mezza casella. */
export function bordoVicino(S: Stato, piano: string, p: PuntoM, massimo = 1.2) {
  let meglio: { x: number; y: number; ang: number; d: number } | null = null
  for (const e of S.elementi) {
    if (e.piano !== piano || !e.punti || (e.cosa !== 'stanza' && e.cosa !== 'muro')) continue
    const segmenti = e.cosa === 'stanza' ? lati(e.punti) : e.punti.slice(1).map((q, i) => [e.punti![i], q] as [PuntoM, PuntoM])
    for (const [a, b] of segmenti) {
      const v = vicinoSegmento(p, a, b)
      if (v.d <= massimo && (!meglio || v.d < meglio.d)) {
        const x = v.ang === 0 ? Math.round(v.q[0] * 2) / 2 : v.q[0], y = v.ang === 0 ? v.q[1] : Math.round(v.q[1] * 2) / 2
        meglio = { x, y, ang: v.ang, d: v.d }
      }
    }
  }
  return meglio
}
export const metà = (v: number) => Math.round(v * 2) / 2
export const quarto = (v: number) => Math.round(v * 4) / 4

// ---------- il luogo d'esempio (inventato) ----------
export function esempio(): Stato {
  const el: ElementoLuogo[] = [
    { id: 's-sala', cosa: 'stanza', piano: 'terra', punti: R(1, 1, 11, 8), tipo: 'sala comune', nome: 'Sala comune' },
    { id: 's-cuc', cosa: 'stanza', piano: 'terra', punti: R(12, 1, 6, 5), tipo: 'cucina', nome: 'Cucina' },
    { id: 's-disp', cosa: 'stanza', piano: 'terra', punti: R(12, 6, 6, 3), tipo: 'dispensa', nome: 'Dispensa' },
    { id: 's-ingr', cosa: 'stanza', piano: 'terra', punti: R(1, 9, 7, 4), tipo: 'ingresso', nome: 'Ingresso' },
    { id: 's-stal', cosa: 'stanza', piano: 'terra', punti: R(8, 9, 10, 4), tipo: 'stalla', nome: 'Stalla' },
    { id: 'p1', cosa: 'porta', piano: 'terra', x: 4.5, y: 13, ang: 0, tipo: 'chiusa' },
    { id: 'p2', cosa: 'porta', piano: 'terra', x: 4.5, y: 9, ang: 0, tipo: 'varco' },
    { id: 'p3', cosa: 'porta', piano: 'terra', x: 12, y: 3.5, ang: 90, tipo: 'aperta' },
    { id: 'p4', cosa: 'porta', piano: 'terra', x: 15.5, y: 6, ang: 0, tipo: 'chiusa' },
    { id: 'p5', cosa: 'porta', piano: 'terra', x: 8, y: 11.5, ang: 90, tipo: 'chiusa' },
    { id: 'p6', cosa: 'porta', piano: 'terra', x: 18, y: 11.5, ang: 90, tipo: 'chiusa', legame: 'r3' },
    { id: 'f1', cosa: 'porta', piano: 'terra', x: 6.5, y: 1, ang: 0, tipo: 'finestra' },
    { id: 'f2', cosa: 'porta', piano: 'terra', x: 1, y: 5, ang: 90, tipo: 'finestra' },
    { id: 'f3', cosa: 'porta', piano: 'terra', x: 18, y: 3.5, ang: 90, tipo: 'finestra' },
    { id: 'o-banc', cosa: 'oggetto', piano: 'terra', x: 9.5, y: 7.5, w: 4, h: 1, rot: 0, tipo: 'bancone', grado: 'fuso', mano: true },
    { id: 'sc1', cosa: 'passaggio', piano: 'terra', x: 2, y: 11, tipo: 'scala', verso: 'su' },
    { id: 'sc1b', cosa: 'passaggio', piano: 'primo', x: 2, y: 11, tipo: 'scala', verso: 'giu' },
    { id: 'bo1', cosa: 'passaggio', piano: 'terra', x: 16.5, y: 7.5, tipo: 'botola', verso: 'giu', nascosto: true, cd: 14, legame: 'r1' },
    { id: 'bo1b', cosa: 'passaggio', piano: 'cantina', x: 16.5, y: 7.5, tipo: 'scala', verso: 'su' },
    { id: 'l1', cosa: 'luce', piano: 'terra', x: 4.5, y: 11, tipo: 'lanterna', raggio: 3 },
    { id: 'n1', cosa: 'nota', piano: 'terra', x: 9, y: 5, testo: 'Il mercante siede sempre qui, spalle al muro.', num: 1 },
    { id: 's-corr', cosa: 'stanza', piano: 'primo', punti: [[1, 6], [18, 6], [18, 9], [4, 9], [4, 13], [1, 13]], tipo: 'corridoio', nome: 'Corridoio' },
    { id: 's-c1', cosa: 'stanza', piano: 'primo', punti: R(1, 1, 6, 5), tipo: 'camera', nome: 'Camera 1' },
    { id: 's-c2', cosa: 'stanza', piano: 'primo', punti: R(7, 1, 5, 5), tipo: 'camera', nome: 'Camera 2' },
    { id: 's-c3', cosa: 'stanza', piano: 'primo', punti: R(12, 1, 6, 5), tipo: 'camera', nome: 'Camera 3' },
    { id: 'p7', cosa: 'porta', piano: 'primo', x: 4, y: 6, ang: 0, tipo: 'chiusa' },
    { id: 'p8', cosa: 'porta', piano: 'primo', x: 9.5, y: 6, ang: 0, tipo: 'chiusa' },
    { id: 'p9', cosa: 'porta', piano: 'primo', x: 15, y: 6, ang: 0, tipo: 'chiusa' },
    { id: 'l2', cosa: 'luce', piano: 'primo', x: 9, y: 7.5, tipo: 'candela', raggio: 2 },
    { id: 's-can1', cosa: 'stanza', piano: 'cantina', punti: R(4, 1, 8, 8), tipo: 'cantina', nome: 'Cantina vecchia' },
    { id: 's-can2', cosa: 'stanza', piano: 'cantina', punti: R(12, 1, 6, 8), tipo: 'cantina', nome: 'Cantina' },
    { id: 'p10', cosa: 'porta', piano: 'cantina', x: 12, y: 4.5, ang: 90, tipo: 'aperta' },
    { id: 't-acq', cosa: 'terreno', piano: 'cantina', punti: R(5, 5, 4, 3.5), materiale: 'acqua' },
    { id: 'l3', cosa: 'luce', piano: 'cantina', x: 15, y: 3, tipo: 'torcia', raggio: 4 },
    { id: 'n2', cosa: 'nota', piano: 'cantina', x: 7, y: 6.5, testo: 'Acqua alla caviglia: terreno difficile. Sul fondo, una chiave arrugginita (Percezione CD 12).', num: 2 },
  ]
  return {
    nome: 'Locanda al guado', larghezza: 20, altezza: 15, prossimo: 1, stile: 'rustico', arredo: 1, controlli: 'leggero', composta: false,
    piani: [{ id: 'primo', nome: 'Primo piano' }, { id: 'terra', nome: 'Piano terra' }, { id: 'cantina', nome: 'Cantina' }], elementi: el,
    richieste: [
      { id: 'r1', cosa: 'Botola nascosta verso la cantina', dove: 'Dispensa', proprieta: 'nascosta · Percezione CD 14', passo: 'Passo 2 · Il rumore sotto i piedi', chiede: { nascosto: true } },
      { id: 'r2', cosa: 'Cassa chiusa a chiave', dove: 'camera', proprieta: 'stati chiusa/aperta · serve la chiave del mugnaio', passo: 'Passo 3 · La chiave', posa: { tipo: 'cassa', grado: 'stati', stati: 'chiusa, aperta' } },
      { id: 'r3', cosa: 'Porta sul retro verso il fiume', dove: 'Stalla', proprieta: 'chiusa a chiave', passo: 'Passo 4 · La fuga', chiede: { tipo: 'chiave' } },
      { id: 'r4', cosa: 'Letto dove dorme il mercante', dove: '', proprieta: 'stati occupato/vuoto', passo: "Passo 1 · L'ospite", posa: { tipo: 'letto', grado: 'stati', stati: 'occupato, vuoto' } },
    ],
    aggancio: { lotto: null, rot: 0, ingressi: { p1: true, p6: true } },
  }
}

/** Un modello del 🎲 «Proponi da un modello»: tutto proposto, il master ritocca quello che vuole. */
export function modello(S: Stato, m: string) {
  if (m === 'Locanda a due piani') { const e = esempio(); S.piani = e.piani; S.elementi = e.elementi; return }
  const el: ElementoLuogo[] = []
  const ad = (o: Omit<ElementoLuogo, 'id'>) => el.push({ ...o, id: `${o.cosa}-${S.prossimo++}`, auto: true })
  let piani: Piano[] = [{ id: 'terra', nome: 'Piano terra' }]
  if (m === 'Torre tonda') {
    piani = [{ id: 'alto', nome: 'Primo piano' }, { id: 'terra', nome: 'Piano terra' }]
    const pts: PuntoM[] = [...Array(12)].map((_, i) => [metà(10 + 5.5 * Math.cos(i / 12 * 2 * Math.PI)), metà(7.5 + 5.5 * Math.sin(i / 12 * 2 * Math.PI))])
    ad({ cosa: 'stanza', piano: 'terra', punti: pts, tipo: 'bottega', nome: 'Sala della torre' }); ad({ cosa: 'stanza', piano: 'alto', punti: pts, tipo: 'camera', nome: 'Stanza in cima' })
    ad({ cosa: 'porta', piano: 'terra', x: 10, y: 13, ang: 0, tipo: 'chiusa' })
    ad({ cosa: 'passaggio', piano: 'terra', x: 12.5, y: 8, tipo: 'scala', verso: 'su' }); ad({ cosa: 'passaggio', piano: 'alto', x: 12.5, y: 8, tipo: 'scala', verso: 'giu' })
    ad({ cosa: 'luce', piano: 'terra', x: 9, y: 7, tipo: 'torcia', raggio: 4 })
  } else if (m === 'Cripta') {
    piani = [{ id: 'terra', nome: 'Piano terra' }, { id: 'sotto', nome: 'Cripta' }]
    ad({ cosa: 'stanza', piano: 'terra', punti: R(7, 4, 6, 6), tipo: 'cappella', nome: 'Cappella' }); ad({ cosa: 'porta', piano: 'terra', x: 10, y: 10, ang: 0, tipo: 'chiusa' })
    ad({ cosa: 'passaggio', piano: 'terra', x: 10.5, y: 5.5, tipo: 'botola', verso: 'giu', nascosto: true, cd: 15 }); ad({ cosa: 'passaggio', piano: 'sotto', x: 10.5, y: 5.5, tipo: 'scala', verso: 'su' })
    ad({ cosa: 'stanza', piano: 'sotto', punti: R(3, 2, 14, 4), tipo: 'corridoio', nome: 'Galleria' }); ad({ cosa: 'stanza', piano: 'sotto', punti: R(3, 6, 6, 7), tipo: 'cantina', nome: 'Ossario' })
    ad({ cosa: 'stanza', piano: 'sotto', punti: R(11, 6, 6, 7), tipo: 'cappella', nome: 'Tomba' })
    ad({ cosa: 'porta', piano: 'sotto', x: 6, y: 6, ang: 0, tipo: 'varco' }); ad({ cosa: 'porta', piano: 'sotto', x: 14, y: 6, ang: 0, tipo: 'segreta', cd: 16 })
    ad({ cosa: 'luce', piano: 'terra', x: 10, y: 5, tipo: 'candela', raggio: 2 })
  } else if (m === 'Casa piccola') {
    ad({ cosa: 'stanza', piano: 'terra', punti: R(5, 4, 6, 6), tipo: 'cucina', nome: 'Cucina' }); ad({ cosa: 'stanza', piano: 'terra', punti: R(11, 4, 4, 6), tipo: 'camera', nome: 'Camera' })
    ad({ cosa: 'porta', piano: 'terra', x: 8, y: 10, ang: 0, tipo: 'chiusa' }); ad({ cosa: 'porta', piano: 'terra', x: 11, y: 7, ang: 90, tipo: 'chiusa' })
    ad({ cosa: 'porta', piano: 'terra', x: 5, y: 7, ang: 90, tipo: 'finestra' })
  } else return false
  S.piani = piani; S.elementi = el
  return true
}
