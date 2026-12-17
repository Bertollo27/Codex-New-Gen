// LA PARTITURA DEL COMPOSITORE nel formato comune DO11 (regola di Nico 15/12/2026: la partitura è la base di tutta
// la musica): MusicXML con un rigo per strumento, nome italiano, lettera di prova a ogni sezione, dinamica a ogni
// entrata; accanto il <nome>.direttore.json con tonalità, tempo, forma, sezioni e ruoli con la soglia di tensione.
// Quantizza sulla griglia del brano: ogni metro ha i suoi tick per semiminima (2, o 4 nel 4/4 fitto).
import type { Battuta, NotaScritta } from './improvvisatore/improvvisatore.ts'
import { LIBRERIA_BRANI } from './improvvisatore/improvvisatore.ts'
import type { Clima, Sezione } from './compositore.ts'

const METRO: Record<string, { tempi: number; unita: number; tpq: number; tpb: number }> = {
  '6/8': { tempi: 6, unita: 8, tpq: 2, tpb: 6 }, '3/4': { tempi: 3, unita: 4, tpq: 2, tpb: 6 },
  '4/4': { tempi: 4, unita: 4, tpq: 2, tpb: 8 }, '4/4s': { tempi: 4, unita: 4, tpq: 4, tpb: 16 },
}
const RUOLO: Record<string, string> = {
  melodia: 'melodia', contro: 'controcanto', accordi: 'armonia', arpeggio: 'armonia', gocce: 'armonia', basso: 'basso',
  bordone: 'bordone', lunghe: 'tappeto', tensione: 'tappeto', ostinato: 'ritmo', perc: 'ritmo', accento: 'accento',
}
const PASSI = ['C', 'C', 'D', 'D', 'E', 'F', 'F', 'G', 'G', 'A', 'A', 'B']
const ALTER = [0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0]
const NOMI_IT = ['do', 'do♯', 're', 'mi♭', 'mi', 'fa', 'fa♯', 'sol', 'la♭', 'la', 'si♭', 'si']
// durate scrivibili in quarti, dalla più lunga: intera, minima puntata, minima, semiminima puntata, semiminima, croma puntata, croma, semicroma
const FIGURE: [number, string, boolean][] = [[4, 'whole', false], [3, 'half', true], [2, 'half', false], [1.5, 'quarter', true], [1, 'quarter', false], [0.75, 'eighth', true], [0.5, 'eighth', false], [0.25, '16th', false]]

export const nomeParte = (s: string) => s.replace(/-/g, ' ').replace(/^./, (c) => c.toUpperCase())
export const dinamica = (vel: number) => (vel < 40 ? 'pp' : vel < 60 ? 'p' : vel < 80 ? 'mf' : vel < 100 ? 'f' : 'ff')
const QUINTE: Record<number, number> = { 0: 0, 7: 1, 2: 2, 9: 3, 4: 4, 11: 5, 6: 6, 5: -1, 10: -2, 3: -3, 8: -4, 1: -5 }
/** Le alterazioni in chiave della scala del brano (il minore usa quelle della sua relativa maggiore). */
export function quinte(scala: number[]) { const minore = ((scala[2] - scala[0] + 12) % 12) === 3; return QUINTE[(scala[0] + (minore ? 3 : 0)) % 12] }
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

/** Spezza una durata in tick nelle figure scrivibili (con le legature fra i pezzi). */
export function figure(tick: number, tpq: number): { tick: number; tipo: string; punto: boolean }[] {
  const fuori: { tick: number; tipo: string; punto: boolean }[] = []
  let resto = tick
  while (resto > 0) {
    const f = FIGURE.find(([q]) => q * tpq <= resto && Number.isInteger(q * tpq)) ?? [1 / tpq, tpq === 4 ? '16th' : 'eighth', false]
    const t = Math.round(f[0] * tpq); fuori.push({ tick: t, tipo: f[1], punto: f[2] }); resto -= t
  }
  return fuori
}

interface Evento { t: number; d: number; midi: number[]; vel: number }
/** Le note di uno strumento in una battuta, raggruppate per attacco: ogni accordo dura fino all'attacco dopo. */
function eventi(note: NotaScritta[], tick: number, tpb: number): Evento[] {
  const per = new Map<number, NotaScritta[]>()
  for (const n of note) { const t = Math.min(tpb - 1, Math.max(0, Math.round(n.t / tick))); per.set(t, [...(per.get(t) ?? []), n]) }
  const tt = [...per.keys()].sort((a, b) => a - b)
  return tt.map((t, i) => {
    const nn = per.get(t)!, fine = Math.max(...nn.map((n) => t + Math.max(1, Math.round(n.d / tick))))
    return { t, d: Math.min(fine, tt[i + 1] ?? tpb, tpb) - t, midi: [...new Set(nn.map((n) => n.midi))].sort((a, b) => a - b), vel: Math.max(...nn.map((n) => n.vel)) }
  })
}

function nota(midi: number | null, f: { tick: number; tipo: string; punto: boolean }, accordo: boolean, lega: { fine: boolean; inizio: boolean }): string {
  const altezza = midi === null ? '<rest/>' : `<pitch><step>${PASSI[midi % 12]}</step>${ALTER[midi % 12] ? '<alter>1</alter>' : ''}<octave>${Math.floor(midi / 12) - 1}</octave></pitch>`
  const tie = midi === null ? '' : `${lega.fine ? '<tie type="stop"/>' : ''}${lega.inizio ? '<tie type="start"/>' : ''}`
  const tied = midi === null || (!lega.fine && !lega.inizio) ? '' : `<notations>${lega.fine ? '<tied type="stop"/>' : ''}${lega.inizio ? '<tied type="start"/>' : ''}</notations>`
  return `<note>${accordo ? '<chord/>' : ''}${altezza}<duration>${f.tick}</duration>${tie}<type>${f.tipo}</type>${f.punto ? '<dot/>' : ''}${tied}</note>`
}

/** Le sezioni scritte dal compositore → un MusicXML (partwise) con un rigo per strumento. */
export function musicXml(sezioni: Sezione[], titolo: string): string {
  const M = METRO[sezioni[0].metro] ?? METRO['4/4'], br = LIBRERIA_BRANI.find((b) => b.id === sezioni[0].brano)
  const battute = sezioni.flatMap((s) => s.battute.map((b, i) => ({ b, lettera: i === 0 ? s.sezione : null })))
  const strumenti = [...new Set(battute.flatMap(({ b }) => b.note.map((n) => n.strumento)))]
  const bpm = Math.round(60 / (battute[0].b.durata / M.tpb * M.tpq))
  const parti = strumenti.map((s, i) => `<score-part id="P${i + 1}"><part-name>${esc(nomeParte(s))}</part-name></score-part>`).join('')
  const corpo = strumenti.map((s, i) => {
    let dinPrima = ''
    const misure = battute.map(({ b, lettera }, k) => {
      const tick = b.durata / M.tpb, ev = eventi(b.note.filter((n) => n.strumento === s), tick, M.tpb)
      let x = `<measure number="${k + 1}">`
      if (k === 0) x += `<attributes><divisions>${M.tpq}</divisions><key><fifths>${br ? quinte(br.scala) : 0}</fifths></key><time><beats>${M.tempi}</beats><beat-type>${M.unita}</beat-type></time><clef><sign>${ev.some((e) => e.midi[0] < 55) ? 'F' : 'G'}</sign><line>${ev.some((e) => e.midi[0] < 55) ? 4 : 2}</line></clef></attributes>`
      if (k === 0 && i === 0) x += `<direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit><per-minute>${bpm}</per-minute></metronome></direction-type><sound tempo="${bpm}"/></direction>`
      if (lettera && i === 0) x += `<direction placement="above"><direction-type><rehearsal>${esc(lettera)}</rehearsal></direction-type></direction>`
      let pos = 0
      const pausa = (fino: number) => { for (const f of figure(fino - pos, M.tpq)) x += nota(null, f, false, { fine: false, inizio: false }); pos = fino }
      for (const e of ev) {
        if (e.t > pos) pausa(e.t)
        const din = dinamica(e.vel)
        if (din !== dinPrima) { x += `<direction placement="below"><direction-type><dynamics><${din}/></dynamics></direction-type></direction>`; dinPrima = din }
        const ff = figure(e.d, M.tpq)
        ff.forEach((f, j) => e.midi.forEach((m, q) => { x += nota(m, f, q > 0, { fine: j > 0, inizio: j < ff.length - 1 }) }))
        pos = e.t + e.d
      }
      if (pos < M.tpb) pausa(M.tpb)
      return x + '</measure>'
    }).join('')
    return `<part id="P${i + 1}">${misure}</part>`
  }).join('')
  return `<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">\n<score-partwise version="4.0"><work><work-title>${esc(titolo)}</work-title></work><identification><creator type="composer">Compositore di NG</creator><rights>CC0</rights></identification><part-list>${parti}</part-list>${corpo}</score-partwise>\n`
}

/** Il foglio del direttore accanto alla partitura (formato DO11). */
export function foglioDirettore(sezioni: Sezione[], clima: Clima) {
  const s0 = sezioni[0], br = LIBRERIA_BRANI.find((b) => b.id === s0.brano)!, M = METRO[s0.metro] ?? METRO['4/4']
  const modo = ((br.scala[2] - br.scala[0] + 12) % 12) === 3 ? 'minore' : 'maggiore'
  const bpm = Math.round(60 / (s0.battute[0].durata / M.tpb * M.tpq))
  const nomeAcc = (b: Battuta[]) => br.sezioni[b[0].sezione]?.acc.trim().split(/\s+/) ?? []
  const ruoli = new Map<string, { parte: string; nome: string; ruolo: string; strumento: string; strumento_nome: string; soglia: number; suona: boolean }>()
  for (const s of sezioni) for (const l of s.strati) if (!ruoli.has(l.nome)) {
    ruoli.set(l.nome, { parte: l.nome, nome: nomeParte(l.nome), ruolo: RUOLO[l.ruolo] ?? 'armonia', strumento: l.strumento, strumento_nome: nomeParte(l.strumento), soglia: l.soglia, suona: l.soglia <= clima.tensione })
  }
  return {
    tonalita: `${NOMI_IT[br.scala[0]]} ${modo}`, modo, bpm, metro: s0.metro.replace('s', ''),
    sezioni: sezioni.map((s) => { const acc = nomeAcc(s.battute); return { nome: s.sezione, battute: s.battute.length, cadenze: acc.slice(-2) } }),
    forma: sezioni.map((s) => s.sezione).join(' '),
    dinamiche: [...new Set(sezioni.flatMap((s) => s.battute.flatMap((b) => b.note.map((n) => dinamica(n.vel)))))],
    colore: clima.colore, mood: s0.mood, ruoli: [...ruoli.values()],
  }
}
