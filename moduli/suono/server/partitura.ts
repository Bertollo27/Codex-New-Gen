// LA PARTITURA DI UNA SEZIONE SENTITA (regola di Nico 15/12: la musica si legge in partitura). Le battute dell'
// improvvisatore hanno i tempi in secondi; qui si portano a sedicesimi (o al battito del metro) e si scrive un MusicXML
// con un rigo per strumento, che la card del voto mostra. Lettura semplificata: per ogni strumento una voce sola
// (le note che partono insieme fanno accordo, una nota lunga si accorcia all'attacco successivo). Il rullo della card
// resta la verità esatta.
import type { NotaScritta } from '../cantieri/compositore/improvvisatore/improvvisatore.ts'

interface BattutaVista { n: number; durata: number; metro: string; mood: string; tensione: number; note: (NotaScritta & { tolta?: boolean })[] }

/** quanti sedicesimi in una battuta, e la sua indicazione di tempo */
const METRO: Record<string, { sedicesimi: number; battiti: number; tipo: number }> = { '6/8': { sedicesimi: 12, battiti: 6, tipo: 8 }, '3/4': { sedicesimi: 12, battiti: 3, tipo: 4 }, '4/4': { sedicesimi: 16, battiti: 4, tipo: 4 }, '4/4s': { sedicesimi: 16, battiti: 4, tipo: 4 } }
const FIGURE: [number, string, boolean][] = [[16, 'whole', false], [12, 'half', true], [8, 'half', false], [6, 'quarter', true], [4, 'quarter', false], [3, 'eighth', true], [2, 'eighth', false], [1, '16th', false]]
const NOMI = ['C', 'C', 'D', 'D', 'E', 'F', 'F', 'G', 'G', 'A', 'A', 'B'], DIESIS = [0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0]
const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
const titolo = (s: string) => s.replace(/-/g, ' ').replace(/^./, (c) => c.toUpperCase())

/** Spezza una durata in figure scrivibili (legate fra loro). */
function figure(l: number): [number, string, boolean][] {
  const out: [number, string, boolean][] = []
  while (l > 0) { const f = FIGURE.find(([d]) => d <= l)!; out.push(f); l -= f[0] }
  return out
}
function nota(midi: number | null, f: [number, string, boolean], accordo: boolean, lega: 'start' | 'stop' | 'both' | null) {
  const [d, tipo, punto] = f
  const alt = midi === null ? '<rest/>' : `<pitch><step>${NOMI[midi % 12]}</step>${DIESIS[midi % 12] ? '<alter>1</alter>' : ''}<octave>${Math.floor(midi / 12) - 1}</octave></pitch>`
  const tie = lega === 'both' ? '<tie type="stop"/><tie type="start"/>' : lega ? `<tie type="${lega}"/>` : ''
  const tied = lega === 'both' ? '<notations><tied type="stop"/><tied type="start"/></notations>' : lega ? `<notations><tied type="${lega}"/></notations>` : ''
  return `<note>${accordo ? '<chord/>' : ''}${alt}<duration>${d}</duration>${tie}<voice>1</voice><type>${tipo}</type>${punto ? '<dot/>' : ''}${tied}</note>`
}

/** Il MusicXML della sezione: un rigo per strumento, una battuta per battuta sentita. */
export function partitura(battute: BattutaVista[], nome: string): string {
  const strumenti = [...new Set(battute.flatMap((b) => b.note.filter((n) => !n.tolta).map((n) => n.strumento)))].sort()
  const parti = strumenti.map((s, k) => {
    const tutte = battute.flatMap((b) => b.note.filter((n) => n.strumento === s && !n.tolta).map((n) => n.midi)).sort((a, b) => a - b)
    const basso = (tutte[Math.floor(tutte.length / 2)] ?? 60) < 55
    let metroPrima = '', moodPrima = ''
    const misure = battute.map((b, i) => {
      const M = METRO[b.metro] ?? METRO['4/4'], u = b.durata / M.sedicesimi
      // le note dello strumento portate a sedicesimi e raggruppate per attacco
      const gruppi = new Map<number, { midi: number[]; l: number }>()
      for (const n of b.note) {
        if (n.strumento !== s || n.tolta) continue
        const inizio = Math.max(0, Math.min(M.sedicesimi - 1, Math.round(n.t / u))), l = Math.max(1, Math.round(n.d / u))
        const g = gruppi.get(inizio) ?? { midi: [], l: 0 }
        if (!g.midi.includes(n.midi)) g.midi.push(n.midi)
        g.l = Math.max(g.l, l); gruppi.set(inizio, g)
      }
      const attacchi = [...gruppi.keys()].sort((a, b) => a - b)
      let xml = '', pos = 0
      const pausa = (l: number) => { for (const f of figure(l)) xml += nota(null, f, false, null) }
      attacchi.forEach((t, j) => {
        if (t > pos) pausa(t - pos)
        const g = gruppi.get(t)!, fine = Math.min(attacchi[j + 1] ?? M.sedicesimi, t + g.l, M.sedicesimi), pezzi = figure(fine - t)
        pezzi.forEach((f, p) => {
          const lega = pezzi.length === 1 ? null : p === 0 ? 'start' : p === pezzi.length - 1 ? 'stop' : 'both'
          g.midi.sort((a, b) => a - b).forEach((m, q) => { xml += nota(m, f, q > 0, lega) })
        })
        pos = fine
      })
      if (pos < M.sedicesimi) pausa(M.sedicesimi - pos)
      let attr = ''
      if (i === 0) attr += `<divisions>4</divisions><key><fifths>0</fifths></key>`
      if (b.metro !== metroPrima) attr += `<time><beats>${M.battiti}</beats><beat-type>${M.tipo}</beat-type></time>`
      if (i === 0) attr += basso ? '<clef><sign>F</sign><line>4</line></clef>' : '<clef><sign>G</sign><line>2</line></clef>'
      metroPrima = b.metro
      let dir = ''
      if (k === 0 && b.mood !== moodPrima) {
        const bpm = Math.round(60 / (b.durata / (M.tipo === 8 ? M.battiti / 3 : M.battiti)))
        dir = `<direction placement="above"><direction-type><words>${esc(b.mood)} · tensione ${b.tensione}</words></direction-type><sound tempo="${bpm}"/></direction>`
      }
      moodPrima = b.mood
      return `<measure number="${i + 1}">${attr ? `<attributes>${attr}</attributes>` : ''}${dir}${xml}</measure>`
    })
    return { id: `P${k + 1}`, nome: titolo(s), misure }
  })
  return `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">
<score-partwise version="4.0"><work><work-title>${esc(nome)}</work-title></work><part-list>${parti.map((p) => `<score-part id="${p.id}"><part-name>${esc(p.nome)}</part-name></score-part>`).join('')}</part-list>${parti.map((p) => `<part id="${p.id}">${p.misure.join('')}</part>`).join('')}</score-partwise>`
}
