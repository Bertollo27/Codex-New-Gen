// LE REGOLE DELLA RESA DI UNA NOTA (portate dal motore della libreria, strumento.py e rassegna.py del 16-17/12/2026,
// dopo gli ascolti di Nico): dato uno strumento SFZ e una nota da suonare, il PIANO della nota, cioè quali pezzi del
// campione suonare, a che velocità e con che volume. Il piano è puro dato: lo suona Web Audio dal vivo (web.ts) o il
// rendering fuori linea delle prove (fuori-linea.ts), con lo stesso risultato.
//  R1 forza → fascia di velocità dell'SFZ (pp, mf, ff); si sceglie la regione della nota e della fascia.
//  R2 intonazione fine: tune della regione (corpo della nota); sotto 0,35 s si usa l'intonazione dell'ATTACCO
//     (le note corte suonano solo l'inizio del campione, che in molti strumenti parte calante).
//  R3 tenuto: il corpo gira in ciclo fra «pieno» e «fine tenuta» finché la nota dura, poi parte la CODA VERA del
//     campione (da fine tenuta), incrociata in 10 ms: 0,8 s di coda, 0,25 s se la nota seguente è legata.
//  R4 legato in entrata: la nota parte dal suo attacco già avviato (punto «attacco») con 30 ms di salita, senza riattacco.
//  R5 staccato: metà della durata scritta, poi la nota finisce davvero: piena fino a +40 ms, spenta a +160 ms.
//  R6 strumenti che si spengono (piano, pizzicati, percussioni intonate): il campione dall'inizio, smorzato in 0,25 s
//     alla fine della durata (la coda vera si sente durante la nota).
//  R7 colpi: il campione intero, una volta; le alternanze (seq) girano da sole.
//  R8 livello: volume della regione (livello del registro vero) e, negli accordi, 1/√n per nota.
import type { Indice, NotaIndice, Regione } from './sfz.ts'

export type Forza = 'pp' | 'mf' | 'ff'
export type Articolazione = 'legato' | 'staccato' | 'normale'
export interface StrumentoSfz { nome: string; tipo: Indice['tipo']; sr: number; regioni: Regione[]; note: Record<string, NotaIndice> }
export interface NotaDaSuonare {
  midi: number; inizio: number; durata: number // secondi
  forza: Forza | number // pp/mf/ff o velocità 1-127
  articolazione?: Articolazione; legatoIn?: boolean; legatoOut?: boolean; accordo?: number // quante note suonano insieme
}
/** Un pezzo di campione: da «offset» (s nel file), dal secondo «da» della nota, finché serve; volume a punti [t, g]. */
export interface Segmento { offset: number; da: number; a: number; ciclo: [number, number] | null; volume: [number, number][] }
export interface PianoNota { file: string; inizio: number; rate: number; segmenti: Segmento[]; fine: number }

const VEL: Record<Forza, number> = { pp: 32, mf: 72, ff: 112 }
const contatori = new Map<string, number>()

/** R1: la regione per nota e velocità; con le alternanze, la successiva del giro. */
export function scegliRegione(s: StrumentoSfz, midi: number, vel: number): Regione {
  let cand = s.regioni.filter((r) => midi >= r.basso && midi <= r.alto && vel >= r.velMin && vel <= r.velMax)
  if (!cand.length) cand = s.regioni.filter((r) => midi >= r.basso && midi <= r.alto)
  if (!cand.length) {
    // fuori estensione: la regione più vicina (la nota si sposta d'ottava prima, nel compositore)
    const d = Math.min(...s.regioni.map((r) => Math.min(Math.abs(midi - r.basso), Math.abs(midi - r.alto))))
    cand = s.regioni.filter((r) => Math.min(Math.abs(midi - r.basso), Math.abs(midi - r.alto)) === d)
  }
  const giro = cand[0].giro
  if (giro > 1) {
    const k = `${s.nome}|${midi}|${cand[0].velMin}`, n = ((contatori.get(k) ?? 0) % giro) + 1; contatori.set(k, n)
    return cand.find((r) => r.posto === n) ?? cand[0]
  }
  return cand[0]
}

const forzaDi = (vel: number): Forza => (vel <= 48 ? 'pp' : vel <= 96 ? 'mf' : 'ff')
const spegni = (t0: number, t1: number, passi = 8): [number, number][] =>
  Array.from({ length: passi + 1 }, (_, i) => [t0 + (t1 - t0) * i / passi, (1 - i / passi) ** 2] as [number, number])

export function pianoNota(s: StrumentoSfz, n: NotaDaSuonare): PianoNota {
  const vel = typeof n.forza === 'number' ? n.forza : VEL[n.forza]
  const r = scegliRegione(s, n.midi, vel)
  const info = s.note[`${forzaDi(r.velMin)}|${r.centro}`]
  const art = n.articolazione ?? 'normale'
  const dur = n.durata * (art === 'staccato' ? 0.5 : 1)
  // R2: nell'indice i cent sono lo scarto misurato; la correzione è il contrario
  const cent = dur < 0.35 && info ? -info.cent_attacco : r.tune
  const rate = 2 ** ((n.midi - r.centro) / 12 + cent / 1200)
  const g = 10 ** (r.volume / 20) / Math.sqrt(Math.max(1, n.accordo ?? 1)) // R8
  const sr = s.sr, base = { file: r.file, inizio: n.inizio, rate }
  // i tempi del file scorrono «rate» volte più in fretta: un pezzo lungo L secondi nel file dura L/rate secondi
  if (s.tipo === 'colpi' || r.ciclo === 'one_shot') return { ...base, segmenti: [{ offset: 0, da: 0, a: 30, ciclo: null, volume: [[0, g]] }], fine: 30 }
  if (s.tipo === 'spegne' || r.ciclo === 'no_loop' || !info) {
    const coda = 0.25 // R6
    return { ...base, segmenti: [{ offset: 0, da: 0, a: dur + coda, ciclo: null, volume: [[0, g], ...spegni(dur, dur + coda).map(([t, v]) => [t, v * g] as [number, number])] }], fine: dur + coda }
  }
  const ciclo: [number, number] = [info.pieno / sr, info.fine_tenuta / sr]
  const offset = n.legatoIn && art !== 'staccato' ? info.attacco / sr : 0 // R4
  const salita: [number, number][] = n.legatoIn && art !== 'staccato' ? [[0, 0], [0.03, g]] : [[0, g]]
  if (art === 'staccato') { // R5
    const a1 = dur + 0.04, a2 = dur + 0.16
    return { ...base, segmenti: [{ offset, da: 0, a: a2, ciclo, volume: [...salita, [a1, g], ...spegni(a1, a2).map(([t, v]) => [t, v * g] as [number, number])] }], fine: a2 }
  }
  // R3: corpo in ciclo, poi la coda vera
  const lc = n.legatoOut ? 0.25 : 0.8, cf = 0.01
  const kc = Math.min(0.3, lc * 0.8)
  const corpo: Segmento = { offset, da: 0, a: dur + cf, ciclo, volume: [...salita, [dur, g], [dur + cf, 0]] }
  const coda: Segmento = { offset: info.fine_tenuta / sr, da: dur, a: dur + lc, ciclo: null, volume: [[dur, 0], [dur + cf, g], [dur + lc - kc, g], [dur + lc, 0]] }
  return { ...base, segmenti: [corpo, coda], fine: dur + lc }
}
