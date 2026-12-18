// L'IMPROVVISATORE (cantiere Compositore, passo F27): scrive la musica battuta per battuta mentre suona. Riprende il
// compositore della demo «Musica dal vivo a spartiti» del 13/12/2026 (quello che Nico preferiva): brani originali scritti
// a sezioni (accordi + melodia), strati con un ruolo (melodia, accordi, basso, arpeggio, bordone, controcanto, ostinato,
// gocce, note lunghe, tensione, accenti, percussioni) e una soglia d'intensità; a ogni sezione ogni strato sceglie una
// variazione (abbellimenti, ritmo, ottava, dialogo fra due voci, pattern), senza ripetere sempre la stessa.
// Il MOOD sceglie brano, tensione, tempo e quanto variare; la tensione accende gli strati sopra la loro soglia.
// Gli strumenti sono quelli veri della libreria (SFZ): STRUMENTO traduce i nomi della demo e dice cosa manca.
import BRANI from './brani.json' with { type: 'json' }

export interface StratoBrano { id: string; ruolo: string; str: string; soglia: number; pan?: number; pat?: string[]; fill?: string; voci?: Record<string, number>; riposo?: number; vol?: number; reg?: [number, number]; ogni?: number; fine?: boolean; colpo?: string }
export interface Brano { id: string; nome: string; carattere: string; metro: string; tpm: number; scala: number[]; sezioni: Record<string, { acc: string; mel: string }>; forme: string[]; strati: StratoBrano[] }
/** Quello che l'improvvisatore sa degli strumenti della libreria. */
export interface Capacita { basso: number; alto: number; tipo: 'tenuto' | 'spegne' | 'colpi'; colpi?: Record<string, { tasto?: number; note?: number[] }> }
/** Una nota scritta: tempi in secondi dall'inizio della battuta. */
export interface NotaScritta { strumento: string; midi: number; t: number; d: number; vel: number; articolazione: 'legato' | 'staccato' | 'normale'; accordo?: number; strato: string }
export interface Battuta { durata: number; brano: string; sezione: string; indice: number; note: NotaScritta[]; perche: string[] }

export const LIBRERIA_BRANI = (BRANI as { brani: Brano[] }).brani

// I NOMI DELLA DEMO → gli strumenti della libreria (Iowa + VCSL). A destra di «//» ciò che manca davvero.
export const STRUMENTO: Record<string, string> = {
  violini: 'violino', violino: 'violino', violinipizz: 'violino-pizz', violinitrem: 'violino', viole: 'viola', salterioarco: 'viola',
  celli: 'violoncello', cellispic: 'violoncello', cellitrem: 'violoncello', cellipizz: 'violoncello-pizz', contrabbasso: 'contrabbasso',
  flauto: 'flauto', flautodolce: 'flauto', zufolo: 'flauto', ocarina: 'flauto-contralto', // flauto dolce, zufolo, ocarina
  oboe: 'oboe', clarinetto: 'clarinetto', fagotto: 'fagotto', corno: 'corno', tromba: 'tromba', trombone: 'trombone', tuba: 'tuba',
  liuto: 'chitarra', arpa: 'chitarra', arpaceltica: 'chitarra', salterio: 'chitarra', // liuto, arpa, salterio
  clavicembalo: 'pianoforte', pianoforte: 'pianoforte', organo: 'clarinetto-basso', // clavicembalo, organo
  coroO: 'viola', coroM: 'violoncello', coroA: 'viola', voce: 'flauto-contralto', // coro, voce
  campane: 'campanelli', campanelle: 'campanelli', cornice: 'tamburo-a-cornice', darbuka: 'darbuka', tamburello: 'tamburello',
  sonagli: 'tamburello', rullante: 'rullante', grancassa: 'gran-cassa', timpani: 'timpani', piatti: 'piatti', gong: 'gong',
  legnetti: 'legni', triangolo: 'triangolo', cimbalini: 'crotali',
}
export const MANCANO = ['liuto', 'arpa', 'salterio', 'flauto dolce', 'ocarina', 'clavicembalo', 'organo', 'coro', 'voce']
// le lettere dei ritmi della demo → i colpi di ogni percussione della libreria
const LETTERE: Record<string, Record<string, string>> = {
  'tamburo-a-cornice': { B: 'grande', S: 'grande-smorzato', A: 'piccolo', M: 'grande-mano' },
  tamburello: { C: 'colpo', X: 'scosso', R: 'rullo-dita', S: 'colpo' },
  darbuka: { D: 'colpo-1', T: 'colpo-2', K: 'colpo-3', S: 'colpo-4' },
  rullante: { C: 'colpo', R: 'rullo', S: 'colpo-senza-cordiera' },
  'gran-cassa': { C: 'colpo', B: 'colpo', R: 'rullo', Z: 'crescendo' },
  piatti: { C: 'crash-mazza', Z: 'rullo-mazza', P: 'ride-campana' },
  gong: { C: 'tam-tam' }, triangolo: { C: 'colpo', R: 'rullo' }, legni: { C: 'wood-block', K: 'claves', S: 'wood-block' },
}

// I MOOD (la parola che il master sceglie): brano per luogo, tensione, tempo, varietà. Dai «UMORI» della demo.
export const MOOD_BRANO = (b: string) => LIBRERIA_BRANI.find((x) => x.id === b)
export interface Mood { nome: string; brano: string; tensione: number; tempo: number; varia: number }
export const MOOD: Record<string, Mood> = {
  allegro: { nome: 'Allegro', brano: 'taverna', tensione: 45, tempo: 1.06, varia: 1.2 },
  festoso: { nome: 'Festoso', brano: 'mercato', tensione: 60, tempo: 1.04, varia: 1.3 },
  sereno: { nome: 'Sereno', brano: 'viaggio', tensione: 30, tempo: 1, varia: 0.9 },
  naturale: { nome: 'Nella natura', brano: 'foresta', tensione: 30, tempo: 1, varia: 1 },
  malinconico: { nome: 'Malinconico', brano: 'ballata', tensione: 25, tempo: 0.9, varia: 0.7 },
  notturno: { nome: 'Notturno', brano: 'notte', tensione: 25, tempo: 0.92, varia: 0.8 },
  misterioso: { nome: 'Misterioso', brano: 'foresta', tensione: 50, tempo: 0.95, varia: 1 },
  solenne: { nome: 'Solenne', brano: 'tempio', tensione: 40, tempo: 0.92, varia: 0.7 },
  nobile: { nome: 'Nobile', brano: 'corte', tensione: 50, tempo: 1, varia: 1 },
  cupo: { nome: 'Cupo', brano: 'cripta', tensione: 55, tempo: 0.9, varia: 0.9 },
  teso: { nome: 'Teso', brano: 'pericolo', tensione: 70, tempo: 1, varia: 0.9 },
  epico: { nome: 'Epico', brano: 'pericolo', tensione: 90, tempo: 1.03, varia: 1.1 },
}

export const METRI: Record<string, { tpb: number; beat: number }> = { '6/8': { tpb: 6, beat: 3 }, '3/4': { tpb: 6, beat: 2 }, '4/4': { tpb: 8, beat: 2 }, '4/4s': { tpb: 16, beat: 4 } }
const REG: Record<string, [number, number]> = { bordone: [36, 50], basso: [36, 52], accordi: [55, 69], arpeggio: [50, 81], gocce: [74, 93], contro: [60, 76], lunghe: [48, 62], tensione: [67, 84], ostinato: [45, 57] }
const pc = (m: number) => ((m % 12) + 12) % 12
const NOME: Record<string, number> = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }
interface Accordo { nome: string; r: number; pcs: number[] }
function accordo(s: string): Accordo {
  const m = /^([A-G])([#b]?)(m?)$/.exec(s); if (!m) return { nome: s, r: 0, pcs: [0, 4, 7] }
  const r = pc(NOME[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0)); return { nome: s, r, pcs: [r, pc(r + (m[3] ? 3 : 4)), pc(r + 7)] }
}
const midiDi = (s: string): number | null => {
  const m = /^([A-G])([#b]?)(-?\d)$/.exec(s); if (!m) return null
  return 12 * (Number(m[3]) + 1) + NOME[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0)
}
interface N_ { t: number; d: number; m: number; v: number; o?: number; c?: string; s?: string }
const N = (t: number, d: number, m: number, v: number, o = 0): N_ => ({ t, d, m, v, o })
const voci = (pcs: number[], lo: number, hi: number) => { const o: number[] = []; for (let m = lo; m <= hi; m++) if (pcs.includes(pc(m))) o.push(m); return o }
const radice = (c: Accordo, lo: number) => { let m = lo; while (pc(m) !== c.r) m++; return m }
const gradino = (m: number, dir: number, scala: number[]) => { let k = 0; do { m += dir; k++ } while (!scala.includes(pc(m)) && k < 12); return m }
const cacheBattute = new Map<string, N_[][]>()
function battute(s: string): N_[][] {
  const c = cacheBattute.get(s); if (c) return c
  const r = String(s || '').split('|').map((b) => { let t = 0; const o: N_[] = []; b.trim().split(/\s+/).filter(Boolean).forEach((x) => { const [n, d] = x.split(':'); const dd = Number(d) || 1; if (n !== 'r') { const m = midiDi(n); if (m !== null) o.push({ t, d: dd, m, v: 0.6 }) } t += dd }); return o })
  cacheBattute.set(s, r); return r
}
function semplifica(n: N_[], passo: number, tpb: number) { const k = n.filter((x) => x.t % passo === 0); k.forEach((x, i) => (x.d = (k[i + 1] ? k[i + 1].t : tpb) - x.t)); return k }

export class Improvvisatore {
  private a: number
  readonly cap: Record<string, Capacita>
  private br!: Brano; private forma: string[] = []; private iS = 0; private iB = 0; private giro = 1; private tempo = 1
  private var: Record<string, Variazione> = {}; private storia: Record<string, string[]> = {}; private rip: Record<string, number> = {}
  private acceso: Record<string, boolean> = {}; private contaSez = 0
  /** Scrive tutti gli strati, senza guardare la soglia: la tensione la applica chi suona, strato per strato. */
  tutti = false
  private mood: Mood = MOOD.sereno; private tensione = 30; private prossimoBrano: string | null = null
  /** Per la regia dei cambi: moltiplica il tempo (lo fa scivolare verso 1 battuta dopo battuta). */
  fattoreTempo = 1
  constructor(cap: Record<string, Capacita>, seme = 13) { this.a = seme >>> 0 || 1; this.cap = cap; this.inizia(this.mood.brano) }
  private rnd() { let a = this.a; a ^= a << 13; a ^= a >>> 17; a ^= a << 5; this.a = a >>> 0; return (this.a % 1e9) / 1e9 }
  private scegli<T>(x: T[]): T { return x[Math.floor(this.rnd() * x.length)] }
  private pesato(p: Record<string, number>) { const t = Object.values(p).reduce((s, v) => s + v, 0); let r = this.rnd() * t; for (const [k, v] of Object.entries(p)) { r -= v; if (r <= 0) return k } return Object.keys(p)[0] }
  private inizia(id: string) {
    this.br = LIBRERIA_BRANI.find((b) => b.id === id) ?? LIBRERIA_BRANI[0]
    this.forma = this.scegli(this.br.forme).split(/\s+/); this.iS = 0; this.iB = 0; this.giro = 1; this.var = {}; this.storia = {}; this.rip = {}; this.contaSez = 0
  }
  /** Il master sceglie il mood (e se vuole la tensione): il brano cambia a fine sezione, la tensione subito. */
  imposta(mood: string, tensione?: number) {
    const m = MOOD[mood]; if (!m) throw new Error(`Mood sconosciuto: ${mood}`)
    this.mood = m; this.tensione = tensione ?? m.tensione
    if (m.brano !== this.br.id) this.prossimoBrano = m.brano
  }
  /** Per la regia: solo la tensione, senza toccare mood né brano. */
  tieni(tensione: number) { this.tensione = Math.max(0, Math.min(100, tensione)) }
  /** Per la regia: cambia mood e brano SUBITO, dall'inizio di una sezione (dopo il ponte o la sigla). */
  vaiA(mood: string, tensione: number) {
    const m = MOOD[mood]; if (!m) throw new Error(`Mood sconosciuto: ${mood}`)
    this.mood = m; this.tensione = tensione; this.prossimoBrano = null; if (m.brano !== this.br.id) this.inizia(m.brano); else { this.iB = 0 }
  }
  /** Per la regia: quanto dura un battito (s) a questa tensione, col fattore di tempo della regia. */
  battito(mood = this.mood, brano = this.br, tensione = this.tensione, fattore = this.fattoreTempo) {
    const M = METRI[brano.metro]; return (60 / (brano.tpm * (brano === this.br ? this.tempo : 1) * mood.tempo * (1 + 0.05 * tensione / 100) * fattore)) * M.beat
  }
  /** Per la regia: dove siamo nel brano e chi suona. */
  posizione() {
    const br = this.br, sez = this.forma[this.iS], lun = br.sezioni[sez].acc.trim().split(/\s+/).length, M = METRI[br.metro]
    return {
      brano: br.id, metro: br.metro, battiti: M.tpb / M.beat, battuta: this.iB, lunghezza: lun, tonica: br.scala[0], minore: pc(br.scala[2] - br.scala[0]) === 3,
      mood: Object.keys(MOOD).find((k) => MOOD[k] === this.mood) ?? 'sereno', tensione: this.tensione,
      suonano: br.strati.filter((l) => this.acceso[l.id]).map((l) => ({ ruolo: l.ruolo, strumento: STRUMENTO[this.var[l.id]?.voce ?? l.str] ?? l.str })),
    }
  }
  stato() { return { mood: this.mood.nome, brano: this.br.nome, sezione: this.forma[this.iS], battuta: this.iB, tensione: this.tensione } }
  /** Il brano in corso, con le soglie dei suoi strati. */
  branoInCorso(): Brano { return this.br }
  /** Vero quando la prossima battuta apre una sezione nuova. */
  aInizioSezione(): boolean { return this.iB === 0 }
  /** Quante battute ha la sezione in corso. */
  battuteDellaSezione(): number { return this.br.sezioni[this.forma[this.iS]].acc.trim().split(/\s+/).length }
  private reg(l: StratoBrano, ruolo: string, str: string): [number, number] {
    const r = l.reg ?? REG[ruolo] ?? [55, 72], S = this.cap[str]; if (!S || S.tipo === 'colpi') return r
    let [lo, hi] = r; while (hi > S.alto + 2) { lo -= 12; hi -= 12 } while (lo < S.basso - 2) { lo += 12; hi += 12 } return [lo, hi]
  }
  private sceglieVar(l: StratoBrano, k: number): Variazione {
    const P = (x: number) => Math.min(1, x * k), v: Variazione = { firma: '' }
    if (l.ruolo === 'melodia') {
      v.voce = l.voci ? this.pesato(l.voci) : l.str
      const altre = l.voci ? Object.fromEntries(Object.entries(l.voci).filter(([q]) => q !== v.voce)) : {}
      v.voce2 = Object.keys(altre).length ? this.pesato(altre) : v.voce
      v.orn = this.rnd() < P(0.55); v.rit = this.rnd() < P(0.4); v.ott = this.rnd() < P(0.22) ? (this.rnd() < 0.5 ? 12 : -12) : 0; v.dialogo = this.rnd() < P(0.35)
      v.desc = `melodia: ${STRUMENTO[v.voce] ?? v.voce}${v.dialogo && v.voce2 !== v.voce ? `, risponde ${STRUMENTO[v.voce2] ?? v.voce2}` : ''}${v.orn ? ', abbellimenti' : ''}${v.rit ? ', ritmo variato' : ''}${v.ott ? (v.ott > 0 ? ", un'ottava sopra" : ", un'ottava sotto") : ''}`
    } else {
      const pats = l.pat?.length ? l.pat : ['']; v.pat = k < 0.05 ? pats[0] : this.scegli(pats); v.fill = this.rnd() < P(0.5); v.riposo = !!l.riposo && this.rnd() < P(l.riposo)
      if (v.riposo) v.desc = `${l.id} in pausa per questa sezione`; else if (pats.length > 1) v.desc = `${l.id}: ${l.ruolo === 'perc' ? `ritmo ${pats.indexOf(v.pat) + 1}` : v.pat}`
    }
    v.firma = JSON.stringify([v.voce, v.voce2, v.orn, v.rit, v.ott, v.dialogo, v.pat, v.riposo]); return v
  }
  /** La battuta successiva. */
  battuta(): Battuta {
    const perche: string[] = []
    if (this.iB === 0 && this.prossimoBrano) { this.inizia(this.prossimoBrano); this.prossimoBrano = null; perche.push(`mood ${this.mood.nome.toLowerCase()} → «${this.br.nome}»`) }
    const br = this.br, sez = this.forma[this.iS], ACC = br.sezioni[sez].acc.trim().split(/\s+/).map(accordo), lun = ACC.length, M = METRI[br.metro]
    if (this.iB === 0) {
      this.contaSez++; this.rip[sez] = (this.rip[sez] ?? 0) + 1
      perche.push(`giro ${this.giro}, sezione ${sez} (ordine ${this.forma.join(' ')})`)
      for (const l of br.strati) {
        const k = this.mood.varia * (1 + 0.15 * Math.min(4, this.rip[sez] - 1)); let v: Variazione, prova = 0; const h = this.storia[l.id] ?? []
        do { v = this.sceglieVar(l, k); prova++ } while (prova < 4 && h.length >= 2 && h.slice(-2).every((x) => x === v.firma))
        this.storia[l.id] = [...h, v.firma].slice(-3); this.var[l.id] = v; if (v.desc) perche.push(v.desc)
      }
    }
    const I = this.tensione / 100
    const tick = 60 / (br.tpm * this.tempo * this.mood.tempo * (1 + 0.05 * I) * this.fattoreTempo), dur = M.tpb * tick
    const note: NotaScritta[] = []
    for (const l of br.strati) {
      const v = this.var[l.id] ?? { firma: '' }, prima = this.acceso[l.id] ?? false
      const vuole = !v.riposo && (this.tutti || (prima ? this.tensione >= l.soglia - 4 : this.tensione >= l.soglia))
      if (vuole !== prima) perche.push(`${l.id} ${vuole ? 'entra' : 'esce'}`)
      this.acceso[l.id] = vuole; if (!vuole) continue
      const c: Ctx = { bar: this.iB, lun, ch: ACC[this.iB], nx: ACC[(this.iB + 1) % lun], I, br, sez, ultima: this.iB === lun - 1, k: Math.max(0.2, this.mood.varia), M }
      let ns: N_[] = []
      try { ns = this.gen(l.ruolo, c, l, v, STRUMENTO[l.str] ?? l.str) } catch { ns = [] }
      const vol = l.vol ?? 1
      for (const n of ns) {
        const strumento = STRUMENTO[n.s ?? l.str] ?? (n.s ?? l.str), S = this.cap[strumento]; if (!S) continue
        let midi = n.m
        if (n.c !== undefined) { const t = colpoDi(S, strumento, n.c, n.m); if (t === null) continue; midi = t }
        else { while (midi < S.basso) midi += 12; while (midi > S.alto) midi -= 12 }
        const vv = Math.min(1, n.v * (0.9 + this.rnd() * 0.2) * (0.75 + 0.3 * I) * vol)
        const art = l.ruolo === 'perc' || l.ruolo === 'accento' ? 'normale' : n.d <= 1 && M.tpb >= 8 ? 'staccato' : 'legato'
        // le note legate durano tutto il loro valore (il 5% tolto lasciava una micropausa a ogni battuta, Nico 18/12/2026)
        note.push({ strumento, midi, t: n.t * tick + (n.o ?? 0), d: n.d * tick * (art === 'legato' ? 1 : 0.95), vel: Math.max(1, Math.round(vv * 127)), articolazione: art, strato: l.id })
      }
    }
    // gli accordi: quante note dello stesso strato partono insieme
    const insieme = new Map<string, number>(); for (const n of note) { const k = `${n.strato}|${n.t.toFixed(3)}`; insieme.set(k, (insieme.get(k) ?? 0) + 1) }
    for (const n of note) n.accordo = insieme.get(`${n.strato}|${n.t.toFixed(3)}`)
    const fuori: Battuta = { durata: dur, brano: br.id, sezione: sez, indice: this.iB, note, perche }
    this.iB++
    if (this.iB >= lun) { this.iB = 0; this.iS++; if (this.iS >= this.forma.length) { this.iS = 0; this.nuovaForma() } }
    return fuori
  }
  private nuovaForma() { let f: string[]; let k = 0; do { f = this.scegli(this.br.forme).split(/\s+/); k++ } while (this.br.forme.length > 1 && f.join() === this.forma.join() && k < 5); this.forma = f; this.giro++; this.tempo = 1 + (this.rnd() - 0.5) * 0.06 }

  private gen(ruolo: string, c: Ctx, l: StratoBrano, v: Variazione, str: string): N_[] {
    const T = c.M.tpb, beat = c.M.beat, metro = c.br.metro
    switch (ruolo) {
      case 'melodia': {
        const src = battute(c.br.sezioni[c.sez].mel); let n = (src[c.bar % src.length] ?? []).map((x) => ({ ...x, v: 0.6 + 0.35 * c.I }))
        const h = metro === '4/4s' ? 2 : 1
        if (c.I < 0.4) n = semplifica(n, beat * (metro === '4/4s' ? 2 : 1), T)
        if (v.rit) n = this.ritmo(n, h)
        if (v.orn && c.I >= 0.3) n = this.abbellisci(n, h, c.br.scala, c.k)
        const s = v.dialogo && c.bar >= c.lun / 2 ? v.voce2 : v.voce
        n.forEach((x) => { x.m += v.ott ?? 0; x.s = s }); return n
      }
      case 'contro': {
        const src = battute(c.br.sezioni[c.sez].mel)[c.bar % battute(c.br.sezioni[c.sez].mel).length] ?? [], [lo, hi] = this.reg(l, 'contro', str), o: N_[] = [], passo = beat * (metro === '6/8' ? 1 : 2)
        for (let t = 0; t < T; t += passo) { const sopra = src.find((x) => x.t <= t && x.t + x.d > t); const cand = voci(c.ch.pcs, lo, hi).filter((m) => !sopra || (m < sopra.m - 2 && m > sopra.m - 10)); const m = cand.length ? cand[cand.length - 1] : voci(c.ch.pcs, lo, hi)[1]; if (m) o.push(N(t, passo, m, 0.5)) }
        return o
      }
      case 'bordone': { const [lo] = this.reg(l, 'bordone', str), b = radice(c.ch, lo); return v.pat === 'quinta' ? [N(0, T, b, 0.55), N(0, T, b + 7, 0.42)] : [N(0, T, b, 0.6)] }
      case 'basso': {
        const [lo] = this.reg(l, 'basso', str), b = radice(c.ch, lo), q = b + 7, mid = Math.floor(T / 2 / beat) * beat || beat
        if (v.pat === 'radice') return [N(0, beat, b, 0.8)]
        if (v.pat === 'ottave') return [N(0, beat, b, 0.8), N(mid, beat, b + 12, 0.6)]
        if (v.pat === 'camminata') { const nx = radice(c.nx, lo), st = [b, b + pc(c.ch.pcs[1] - c.ch.r), q, gradino(nx, nx > b ? -1 : 1, c.br.scala)]; const o: N_[] = []; for (let t = 0, i = 0; t < T; t += beat, i++) o.push(N(t, beat * 0.9, st[i % st.length], i ? 0.6 : 0.8)); return o }
        return [N(0, beat, b, 0.8), N(mid, beat, q, 0.65)]
      }
      case 'arpeggio': {
        const [lo, hi] = this.reg(l, 'arpeggio', str), a = voci(c.ch.pcs, lo, hi), o: N_[] = []; if (!a.length) return o; const step = metro === '4/4s' ? 2 : 1
        if (v.pat === 'lento' || c.I < 0.2) { for (let t = 0, i = 0; t < T; t += beat, i++) o.push(N(t, beat * 1.5, a[[0, 2, 4, 2][i % 4]] ?? a[0], 0.5)); return o }
        const seq = v.pat === 'salita' ? [0, 1, 2, 3, 4, 5, 6, 7] : v.pat === 'spezzato' ? [0, 2, 1, 3, 2, 4, 3, 5] : [0, 1, 2, 3, 4, 3, 2, 1]
        for (let t = 0, i = 0; t < T; t += step, i++) o.push(N(t, step * 1.5, a[seq[i % 8]] ?? a[a.length - 1], i % 4 === 0 ? 0.58 : 0.48)); return o
      }
      case 'ostinato': {
        const [lo] = this.reg(l, 'ostinato', str), b = radice(c.ch, lo), o: N_[] = [], acc = [0, 3, 6, 8, 11, 14], passo = c.I < 0.55 ? 2 : 1
        for (let t = 0; t < T; t += passo) { let m = b; if (v.pat === 'ottave' && t % 4 === 2) m = b + 12; if (v.pat === 'frigio' && (t === 6 || t === 14)) m = b + 1; o.push(N(t, 1, m, acc.includes(t) ? 0.85 : 0.5)) }
        return o
      }
      case 'gocce': { const [lo, hi] = this.reg(l, 'gocce', str), a = voci(c.br.scala, lo, hi), o: N_[] = [], k = 1 + Math.floor(this.rnd() * 3); for (let i = 0; i < k; i++) o.push(N(Math.floor(this.rnd() * T), 4, this.scegli(a), 0.32)); return o }
      case 'lunghe': { if (c.bar % 2) return []; const [lo] = this.reg(l, 'lunghe', str), b = radice(c.ch, lo); return [N(0, T, b, 0.55), N(T / 2, T, b + 7, 0.5)] }
      case 'tensione': { const [lo] = this.reg(l, 'tensione', str), b = radice(c.ch, lo); return [N(0, T, b + 7, 0.4), N(0, T, b + 8, 0.32)] }
      case 'accento': {
        if (l.fine ? c.bar !== c.lun - 1 : c.bar !== 0) return []; if (l.ogni && this.contaSez % l.ogni) return []
        const S = this.cap[str]; if (S && S.tipo !== 'colpi') { const [lo] = this.reg(l, 'lunghe', str); return [N(0, T, radice(c.ch, Math.max(lo, S.basso)), 0.7)] }
        return [{ t: 0, d: 1, m: radice(c.ch, 36), v: 0.8, o: 0, c: l.colpo === 'crescendo' ? 'Z' : 'C' }]
      }
      case 'perc': { const s = c.ultima && v.fill && l.fill ? l.fill : v.pat ?? ''; const o: N_[] = []; for (let t = 0; t < Math.min(s.length, T); t++) { const ch = s[t]; if (ch === '.' || ch === ' ') continue; o.push({ t, d: 1, m: radice(c.ch, 36), v: ch === ch.toUpperCase() ? 0.9 : 0.5, o: 0, c: ch.toUpperCase() }) } return o }
      default: { // accordi
        const [lo, hi] = this.reg(l, 'accordi', str), vv = voci(c.ch.pcs, lo, hi).slice(0, 3), o: N_[] = [], b = radice(c.ch, lo - 12), bt: number[] = []; for (let t = 0; t < T; t += beat) bt.push(t)
        const strum = (t: number, d: number, vel: number) => vv.forEach((m, i) => o.push(N(t, d, m, vel, i * 0.013)))
        if (v.pat === 'tappeto') { vv.forEach((m) => o.push(N(0, T, m, 0.42))); return o }
        if (v.pat === 'battiti') { bt.forEach((t, i) => strum(t, beat, i ? 0.45 : 0.6)); return o }
        if (v.pat === 'levare') { bt.forEach((t) => strum(t + beat / 2, beat / 2, 0.45)); return o }
        if (v.pat === 'arpeggio') { const a = voci(c.ch.pcs, lo - 5, hi + 7); for (let t = 0; t < T; t++) o.push(N(t, 1.4, a[[0, 2, 4, 5, 4, 2, 1, 3][t % 8]] ?? a[0], t ? 0.5 : 0.7)); return o }
        o.push(N(0, beat, b, 0.7)); bt.slice(1).forEach((t) => strum(t, beat, 0.5)); return o
      }
    }
  }
  private ritmo(n: N_[], h: number) {
    for (let i = 0; i + 1 < n.length; i++) {
      const a = n[i], b = n[i + 1]; if (b.t !== a.t + a.d) continue; const s = a.d + b.d
      if (s === 3 * h && a.d === 2 * h) { a.d = h; b.t = a.t + h; b.d = 2 * h; i++ } else if (s === 4 * h && a.d === 3 * h) { a.d = 2 * h; b.t = a.t + 2 * h; b.d = 2 * h; i++ } else if (s === 4 * h && a.d === 2 * h && this.rnd() < 0.5) { a.d = 3 * h; b.t = a.t + 3 * h; b.d = h; i++ }
    }
    return n
  }
  private abbellisci(n: N_[], h: number, scala: number[], p: number) {
    const o: N_[] = []
    n.forEach((x, i) => {
      const y = n[i + 1]
      if (y && x.d >= 2 * h && [3, 4].includes(Math.abs(y.m - x.m)) && this.rnd() < 0.7 * p) { const dir = Math.sign(y.m - x.m); o.push({ ...x, d: x.d - h }); o.push({ ...x, t: x.t + x.d - h, d: h, m: gradino(x.m, dir, scala), v: x.v * 0.85 }) }
      else if (x.d >= 3 * h && this.rnd() < 0.5 * p) { o.push({ ...x, d: x.d - h }); o.push({ ...x, t: x.t + x.d - h, d: h / 2, m: gradino(x.m, 1, scala), v: x.v * 0.8 }); o.push({ ...x, t: x.t + x.d - h / 2, d: h / 2, v: x.v * 0.85 }) }
      else o.push(x)
    })
    return o
  }
}
interface Variazione { firma: string; voce?: string; voce2?: string; orn?: boolean; rit?: boolean; ott?: number; dialogo?: boolean; pat?: string; fill?: boolean; riposo?: boolean; desc?: string }
interface Ctx { bar: number; lun: number; ch: Accordo; nx: Accordo; I: number; br: Brano; sez: string; ultima: boolean; k: number; M: { tpb: number; beat: number } }

/** Il tasto di un colpo: lettera della demo → colpo della percussione; le percussioni intonate (timpani) suonano la radice. */
function colpoDi(S: Capacita, strumento: string, lettera: string, radiceM: number): number | null {
  if (S.tipo !== 'colpi' || !S.colpi) return radiceM
  const nome = LETTERE[strumento]?.[lettera] ?? Object.keys(S.colpi)[0]
  const c = S.colpi[nome] ?? Object.values(S.colpi)[0]
  if (c.tasto !== undefined) return c.tasto
  if (c.note?.length) { let m = radiceM; while (m < c.note[0]) m += 12; while (m > c.note[c.note.length - 1]) m -= 12; return c.note.reduce((p, q) => Math.abs(q - m) < Math.abs(p - m) ? q : p) }
  return null
}
