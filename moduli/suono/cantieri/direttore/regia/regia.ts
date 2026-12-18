// LA REGIA DEI CAMBI (F31, Nico 17/12/2026: «la regia che media la mia richiesta di cambiamento di mood e la
// contestualizza facendola avvenire gradualmente; poi un modo di fare un cambio netto con melodie fisse»).
// Segue la SCALA DEI CAMBI del modello del direttore approvato il 15/12 (memoria direttore-gusto):
//   - intensità (tensione) a ogni battuta, a piccoli passi verso quella chiesta;
//   - brano solo a fine sezione, o a fine frase se la sezione è troppo lunga (Pazienza), con PONTE di 2 battute
//     (IV/iv della tonalità di partenza, poi V7 della nuova);
//   - tempo che scivola al massimo del 3% per battuta (DO10);
//   - isteresi: una richiesta uguale a ciò che suona si lascia cadere, una nuova prima del cambio sostituisce la vecchia;
//   - STRAPPO (cambio netto): alla battuta successiva una SIGLA fissa nella tonalità nuova, poi il brano nuovo subito.
// Ogni decisione finisce nel registro (perche) della battuta, anche quelle lasciate cadere.
import { Improvvisatore, LIBRERIA_BRANI, MOOD, type Battuta, type NotaScritta } from '../../compositore/improvvisatore/improvvisatore.ts'

export type Modo = 'graduale' | 'netto'
/** Il carattere della regia (le manopole del direttore, DO4): valori di base, rifinibili. */
export interface Carattere { pazienza: number; passoTensione: number; battutePonte: number; tempoMax: number }
export const CARATTERE_BASE: Carattere = { pazienza: 8, passoTensione: 6, battutePonte: 2, tempoMax: 0.03 }

type Fase = 'suona' | 'avvicina' | 'ponte' | 'assesta'
interface Richiesta { mood: string; tensione: number; modo: Modo; da: number }

const pc = (m: number) => ((m % 12) + 12) % 12
/** La nota con quella classe più vicina al centro della fascia. */
function vicino(classe: number, basso: number, alto: number) {
  const c = (basso + alto) / 2; let m = Math.round(c); while (pc(m) !== pc(classe)) m--; return m + 12 <= alto && Math.abs(m + 12 - c) < Math.abs(m - c) ? m + 12 : m
}

// LE SIGLE DEL CAMBIO NETTO: melodie fisse in gradi della scala nuova (0 = tonica), in battiti. Una per carattere.
interface Voce { strumento: string; note: [number, number, number][]; vel: number; fascia: [number, number]; colpo?: string } // [grado in semitoni, inizio, durata]
interface Sigla { nome: string; voci: Voce[] }
export const SIGLE: Record<string, Sigla> = {
  fanfara: { nome: 'fanfara', voci: [
    { strumento: 'tromba', vel: 112, fascia: [60, 79], note: [[7, 0, 0.5], [7, 0.5, 0.5], [12, 1, 1], [16, 2, 2]] },
    { strumento: 'corno', vel: 100, fascia: [53, 69], note: [[0, 0, 1], [4, 1, 1], [7, 2, 2]] },
    { strumento: 'trombone', vel: 96, fascia: [43, 60], note: [[0, 0, 4]] },
    { strumento: 'gran-cassa', vel: 110, fascia: [0, 127], colpo: 'colpo', note: [[0, 0, 1], [0, 2, 1]] },
    { strumento: 'piatti', vel: 90, fascia: [0, 127], colpo: 'crash-mazza', note: [[0, 2, 2]] },
  ] },
  colpo: { nome: 'colpo cupo', voci: [
    { strumento: 'gran-cassa', vel: 120, fascia: [0, 127], colpo: 'colpo', note: [[0, 0, 2]] },
    { strumento: 'contrabbasso', vel: 110, fascia: [28, 43], note: [[0, 0, 4]] },
    { strumento: 'fagotto', vel: 96, fascia: [41, 57], note: [[0, 0, 1], [1, 1, 1], [0, 2, 2]] },
    { strumento: 'violoncello', vel: 90, fascia: [43, 57], note: [[7, 0.5, 3.5]] },
    { strumento: 'gong', vel: 80, fascia: [0, 127], colpo: 'tam-tam', note: [[0, 0, 4]] },
  ] },
  chiusa: { nome: 'chiusa dolce', voci: [
    { strumento: 'chitarra', vel: 70, fascia: [48, 72], note: [[0, 0, 4], [7, 0.5, 3.5], [12, 1, 3], [16, 1.5, 2.5]] },
    { strumento: 'flauto', vel: 72, fascia: [67, 86], note: [[7, 0, 2], [5, 2, 0.5], [4, 2.5, 1.5]] },
    { strumento: 'violoncello', vel: 64, fascia: [36, 52], note: [[0, 0, 4]] },
  ] },
}
export const SIGLA_DEL_MOOD: Record<string, string> = {
  epico: 'fanfara', festoso: 'fanfara', nobile: 'fanfara', solenne: 'fanfara', allegro: 'fanfara',
  cupo: 'colpo', teso: 'colpo', misterioso: 'colpo',
  sereno: 'chiusa', naturale: 'chiusa', malinconico: 'chiusa', notturno: 'chiusa',
}

export class Regia {
  private fase: Fase = 'suona'; private chiesta: Richiesta | null = null; private ponte = 0; private attesa = 0; private n = 0
  private nota: string[] = []
  readonly car: Carattere
  readonly imp: Improvvisatore
  constructor(imp: Improvvisatore, carattere: Partial<Carattere> = {}) { this.imp = imp; this.car = { ...CARATTERE_BASE, ...carattere } }

  /** Il master chiede un mood: graduale (la regia lo porta dentro la musica) o netto (sigla e cambio subito). */
  chiedi(mood: string, opz: { tensione?: number; modo?: Modo } = {}) {
    const m = MOOD[mood]; if (!m) throw new Error(`Mood sconosciuto: ${mood}`)
    const tensione = Math.max(0, Math.min(100, opz.tensione ?? m.tensione)), modo = opz.modo ?? 'graduale', p = this.imp.posizione()
    if (modo === 'graduale' && mood === p.mood && !this.chiesta) {
      this.chiesta = { mood, tensione, modo, da: this.n }; this.fase = 'assesta'
      this.nota.push(`regia: ${m.nome.toLowerCase()} suona già, porto solo la tensione a ${Math.round(tensione)}`); return this.stato()
    }
    if (this.chiesta && this.chiesta.mood !== mood) this.nota.push(`regia: lascio cadere ${MOOD[this.chiesta.mood].nome.toLowerCase()}, ora vale ${m.nome.toLowerCase()}`)
    this.chiesta = { mood, tensione, modo, da: this.n }
    if (modo === 'netto') { this.fase = 'suona'; this.nota.push(`regia: cambio netto a ${m.nome.toLowerCase()} alla prossima battuta, con la ${SIGLE[SIGLA_DEL_MOOD[mood]].nome}`) }
    else if (this.fase !== 'ponte') { this.fase = 'avvicina'; this.attesa = 0; this.nota.push(`regia: ${m.nome.toLowerCase()} chiesto, lo porto dentro piano piano (${this.quando()})`) }
    return this.stato()
  }

  /** Fra quante battute cambia il brano, a dirlo adesso. */
  private quando() {
    const p = this.imp.posizione(), finoSez = p.battuta === 0 ? 0 : p.lunghezza - p.battuta
    if (this.chiesta && MOOD[this.chiesta.mood].brano === p.brano) return 'stesso brano: cambia solo carattere e tensione'
    const finoFrase = (4 - (p.battuta % 4)) % 4, fra = finoSez <= this.car.pazienza ? finoSez : finoFrase
    return `ponte fra ${fra} battute, brano nuovo fra ${fra + this.car.battutePonte}`
  }

  stato() {
    const p = this.imp.posizione()
    return { ...this.imp.stato(), fase: this.fase, chiesto: this.chiesta ? MOOD[this.chiesta.mood].nome : null, modo: this.chiesta?.modo ?? null, tensioneChiesta: this.chiesta?.tensione ?? null, brano_id: p.brano }
  }

  /** La battuta successiva, con le decisioni della regia in testa al registro. */
  battuta(): Battuta {
    this.n++
    const r = this.chiesta, p = this.imp.posizione()
    let fuori: Battuta
    if (r && r.modo === 'netto') fuori = this.strappo(r)
    else if (r && this.fase === 'ponte') fuori = this.battutaPonte(r)
    else {
      if (r) this.avvicina(r, p)
      if (this.fase === 'ponte' && r) fuori = this.battutaPonte(r)
      else { this.scivolaTempo(); fuori = this.imp.battuta() }
    }
    fuori.perche = [...this.nota, ...fuori.perche]; this.nota = []
    return fuori
  }

  // L'AVVICINAMENTO: la tensione va verso quella chiesta a piccoli passi; il brano cambia solo a fine sezione
  // (o a fine frase se la sezione è troppo lunga), passando dal ponte.
  private avvicina(r: Richiesta, p: ReturnType<Improvvisatore['posizione']>) {
    const passo = this.car.passoTensione, t = p.tensione, verso = r.tensione - t
    if (Math.abs(verso) > 0.5) this.imp.tieni(t + Math.sign(verso) * Math.min(passo, Math.abs(verso)))
    const stessoBrano = MOOD[r.mood].brano === p.brano
    if (stessoBrano) {
      if (p.mood !== r.mood && p.battuta % 4 === 0) { const f = this.imp.battito(); this.imp.imposta(r.mood, this.imp.posizione().tensione); this.imp.fattoreTempo *= this.imp.battito() / f; this.nota.push(`regia: carattere ${MOOD[r.mood].nome.toLowerCase()} da inizio frase, stesso brano`) }
      if (this.imp.posizione().mood === r.mood && Math.abs(r.tensione - this.imp.posizione().tensione) <= 0.5) this.chiuso()
      return
    }
    this.attesa++
    const fineSez = p.battuta === 0 && this.attesa > 1, fineFrase = p.battuta % 4 === 0 && p.battuta > 0 && this.attesa > 1
    const restano = p.battuta === 0 ? p.lunghezza : p.lunghezza - p.battuta
    if (fineSez || (fineFrase && restano > this.car.pazienza - this.attesa)) {
      this.fase = 'ponte'; this.ponte = 0
      this.nota.push(`regia: ${fineSez ? 'fine sezione' : 'fine frase (la sezione era lunga)'}, ponte di ${this.car.battutePonte} battute verso ${MOOD[r.mood].nome.toLowerCase()}`)
    }
  }

  // IL PONTE: IV (iv se minore) della tonalità di partenza, poi V7 della nuova; il tempo scivola verso quello nuovo.
  private battutaPonte(r: Richiesta): Battuta {
    const p = this.imp.posizione(), nuovo = LIBRERIA_BRANI.find((b) => b.id === MOOD[r.mood].brano)!, tonN = nuovo.scala[0]
    const ultima = this.ponte >= this.car.battutePonte - 1
    const radice = ultima ? pc(tonN + 7) : pc(p.tonica + 5), terza = ultima ? 4 : p.minore ? 3 : 4
    const classi = [radice, pc(radice + terza), pc(radice + 7), ...(ultima ? [pc(radice + 10)] : [])]
    const verso = this.imp.battito(MOOD[r.mood], nuovo, r.tensione, 1), ora = this.imp.battito(), limite = this.car.tempoMax
    const battito = Math.max(ora * (1 - limite), Math.min(ora * (1 + limite), verso)); this.imp.fattoreTempo *= ora / battito
    const battiti = p.battiti, dur = battiti * battito, t = p.tensione + (r.tensione - p.tensione) * ((this.ponte + 1) / (this.car.battutePonte + 1))
    this.imp.tieni(t)
    const vel = (x: number) => Math.max(1, Math.min(127, Math.round(x * (0.55 + 0.5 * t / 100) * 127)))
    const note: NotaScritta[] = [], cap = this.imp.cap
    const metti = (strumento: string, classe: number, fascia: [number, number], inizio: number, durata: number, v: number) => {
      const S = cap[strumento]; if (!S || S.tipo === 'colpi') return
      let m = vicino(classe, Math.max(fascia[0], S.basso), Math.min(fascia[1], S.alto)); while (m < S.basso) m += 12; while (m > S.alto) m -= 12
      note.push({ strumento, midi: m, t: inizio * battito, d: durata * battito, vel: vel(v), articolazione: 'legato', strato: 'ponte' })
    }
    const basso = p.suonano.find((s) => ['basso', 'bordone'].includes(s.ruolo))?.strumento ?? 'violoncello'
    metti(cap[basso] ? basso : 'violoncello', classi[0], [33, 50], 0, battiti, 0.75)
    metti('viola', classi[2], [55, 67], 0, battiti, 0.6)
    metti('violino', classi[1], [64, 79], 0, ultima ? battiti / 2 : battiti, 0.62)
    if (ultima) { metti('violino', pc(tonN + 11), [64, 81], battiti / 2, battiti / 2, 0.66); metti('viola', classi[3], [55, 70], battiti / 2, battiti / 2, 0.58) }
    if (t > 50) metti('corno', classi[0], [48, 62], 0, battiti, 0.6)
    const mel = p.suonano.find((s) => s.ruolo === 'melodia')?.strumento
    if (mel && cap[mel] && cap[mel].tipo !== 'colpi') metti(mel, ultima ? pc(tonN + 2) : classi[1], [62, 84], 0, battiti * 0.9, 0.55)
    const insieme = new Map<number, number>(); for (const n of note) insieme.set(n.t, (insieme.get(n.t) ?? 0) + 1)
    for (const n of note) n.accordo = insieme.get(n.t)
    const perche = [`ponte ${this.ponte + 1}/${this.car.battutePonte}: ${ultima ? 'dominante della tonalità nuova' : p.minore ? 'iv della tonalità di partenza' : 'IV della tonalità di partenza'}, tensione ${Math.round(t)}`]
    this.ponte++
    if (this.ponte >= this.car.battutePonte) {
      const f = this.imp.battito(); this.imp.vaiA(r.mood, t); this.imp.fattoreTempo = 1; this.imp.fattoreTempo = Math.max(0.8, Math.min(1.25, this.imp.battito() / f))
      this.fase = 'assesta'; perche.push(`regia: entra «${nuovo.nome}»`)
    }
    return { durata: dur, brano: p.brano, sezione: 'ponte', indice: this.ponte - 1, note, perche }
  }

  // LO STRAPPO: sigla fissa nella tonalità nuova, poi il brano nuovo dall'inizio, tensione piena, tempo suo.
  private strappo(r: Richiesta): Battuta {
    const nuovo = LIBRERIA_BRANI.find((b) => b.id === MOOD[r.mood].brano)!, ton = nuovo.scala[0], sigla = SIGLE[SIGLA_DEL_MOOD[r.mood] ?? 'chiusa']
    const battito = Math.min(0.75, Math.max(0.4, this.imp.battito(MOOD[r.mood], nuovo, r.tensione, 1)))
    const note: NotaScritta[] = [], cap = this.imp.cap, minore = pc(nuovo.scala[2] - ton) === 3
    for (const v of sigla.voci) {
      const S = cap[v.strumento]; if (!S) continue
      const base = vicino(ton, v.fascia[0], v.fascia[1] - Math.max(...v.note.map((x) => x[0])))
      for (const [grado, inizio, durata] of v.note) {
        let midi: number
        if (S.tipo === 'colpi') { const c = S.colpi?.[v.colpo ?? 'colpo']; const k = c?.tasto ?? c?.note?.[0]; if (k === undefined) continue; midi = k }
        else { const g = minore && grado % 12 === 4 ? grado - 1 : grado; midi = base + g; while (midi < S.basso) midi += 12; while (midi > S.alto) midi -= 12 }
        // le note che chiudono la sigla suonano dentro l'inizio del brano: niente micropausa nel passaggio (Nico 18/12/2026)
        note.push({ strumento: v.strumento, midi, t: inizio * battito, d: durata * battito * (inizio + durata >= 4 ? 1.1 : 0.95), vel: Math.round(v.vel * (0.7 + 0.3 * r.tensione / 100)), articolazione: durata <= 0.5 ? 'staccato' : 'normale', strato: 'sigla' })
      }
    }
    this.imp.vaiA(r.mood, r.tensione); this.imp.fattoreTempo = 1
    this.chiuso()
    return { durata: 4 * battito, brano: nuovo.id, sezione: 'sigla', indice: 0, note, perche: [`sigla «${sigla.nome}» in ${minore ? 'minore' : 'maggiore'}, poi «${nuovo.nome}» da capo`] }
  }

  // Dopo il cambio il tempo torna al suo al massimo del 3% per battuta (la tensione la porta avvicina()).
  private scivolaTempo() {
    const f = this.imp.fattoreTempo, l = this.car.tempoMax
    if (Math.abs(f - 1) > 1e-3) this.imp.fattoreTempo = f > 1 ? Math.max(1, f / (1 + l)) : Math.min(1, f * (1 + l)); else this.imp.fattoreTempo = 1
  }
  private chiuso() { this.chiesta = null; this.fase = 'suona'; this.attesa = 0 }
}
