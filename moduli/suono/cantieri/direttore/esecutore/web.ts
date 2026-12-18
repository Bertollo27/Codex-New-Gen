// L'ORCHESTRA DAL VIVO in Web Audio: carica gli strumenti della libreria (SFZ + indice + FLAC) e suona i piani delle
// note con qualche decimo di anticipo. Catena del totale (E3, regola del ronzio del 17/12/2026): passa-alto 30 Hz,
// UNA sola sala per tutta l'orchestra, limitatore che abbassa senza tagliare l'onda (il taglio gracchia).
import { pianoNota, type NotaDaSuonare, type StrumentoSfz } from './resa.ts'
import { daCucire, prepara, strumentoDa } from './strumento.ts'
import { esegui, musicista, seme, type Musicista } from './musicisti.ts'
import type { Indice } from './sfz.ts'
import { lega, type BattutaDaSuonare } from './legature.ts'
export type { BattutaDaSuonare } from './legature.ts'

interface Caricato { s: StrumentoSfz; buffer: Map<string, AudioBuffer>; m: Musicista; uscita: GainNode; pan: StereoPannerNode }

/** La risposta della sala: rumore che si spegne in 1,6 s (come nella libreria), stereo decorrelato. */
function sala(ctx: BaseAudioContext, durata = 1.6, decad = 0.35): AudioBuffer {
  const n = Math.round(durata * ctx.sampleRate), b = ctx.createBuffer(2, n, ctx.sampleRate), r = seme(1)
  for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); for (let i = 0; i < n; i++) d[i] = r.normale() * Math.exp(-i / ctx.sampleRate / decad) }
  return b
}

export class Orchestra {
  readonly ctx: AudioContext
  private strumenti = new Map<string, Caricato>()
  private ingresso: GainNode
  private r = seme(7)
  private attive = new Set<AudioBufferSourceNode>()
  constructor(ctx = new AudioContext({ latencyHint: 'playback' })) {
    this.ctx = ctx
    const hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = 30
    const asciutto = ctx.createGain(), bagnato = ctx.createGain(), conv = ctx.createConvolver()
    conv.buffer = sala(ctx); bagnato.gain.value = 0.25
    const lim = ctx.createDynamicsCompressor()
    lim.threshold.value = -3; lim.knee.value = 0; lim.ratio.value = 20; lim.attack.value = 0.005; lim.release.value = 0.08
    this.ingresso = ctx.createGain()
    this.ingresso.connect(hp); hp.connect(asciutto); hp.connect(conv); conv.connect(bagnato)
    asciutto.connect(lim); bagnato.connect(lim); lim.connect(ctx.destination)
  }
  /** Carica uno strumento dalla sua cartella servita dal programma (…/<nome>/<nome>.sfz, .json, campioni/). */
  private inCarico = new Map<string, Promise<void>>()
  /** Carica uno strumento una volta sola: chi lo chiede mentre si carica aspetta lo stesso caricamento. */
  carica(url: string, nome: string): Promise<void> {
    if (this.strumenti.has(nome)) return Promise.resolve()
    let p = this.inCarico.get(nome)
    if (!p) { p = this.caricaDavvero(url, nome).finally(() => this.inCarico.delete(nome)); this.inCarico.set(nome, p) }
    return p
  }
  private async caricaDavvero(url: string, nome: string): Promise<void> {
    const [sfz, indice] = await Promise.all([fetch(`${url}/${nome}.sfz`).then((r) => r.text()), fetch(`${url}/${nome}.json`).then((r) => r.json() as Promise<Indice>)])
    const s = strumentoDa(sfz, indice), buffer = new Map<string, AudioBuffer>()
    await Promise.all([...daCucire(s)].map(async ([file, ciclo]) => {
      const b = await this.ctx.decodeAudioData(await (await fetch(`${url}/${s.cartella}${file}`)).arrayBuffer())
      const x = prepara(b.getChannelData(0), ciclo, b.sampleRate)
      const out = this.ctx.createBuffer(1, x.length, b.sampleRate); out.copyToChannel(x as Float32Array<ArrayBuffer>, 0); buffer.set(file, out)
    }))
    const m = musicista(nome, this.r), uscita = this.ctx.createGain(), pan = this.ctx.createStereoPanner()
    pan.pan.value = m.panorama; uscita.connect(pan); pan.connect(this.ingresso)
    this.strumenti.set(nome, { s, buffer, m, uscita, pan })
  }
  caricati(): string[] { return [...this.strumenti.keys()] }
  /** Carica quelli che mancano (gli errori si saltano: quello strumento resta muto). */
  async caricaTutti(url: string, nomi: string[]) { await Promise.all(nomi.filter((n) => !this.strumenti.has(n)).map((n) => this.carica(`${url}/${n}`, n).catch(() => undefined))) }
  /** Muto e solo per strumento: con almeno un solo acceso suonano solo i soli. */
  isola(muti: string[], soli: string[]) {
    for (const nome of this.strumenti.keys()) this.volume(nome, muti.includes(nome) || (soli.length > 0 && !soli.includes(nome)) ? 0 : 1)
  }
  /** Zittisce subito tutte le note già messe in coda. */
  taci() { for (const s of this.attive) { try { s.stop() } catch { /* già ferma */ } } this.attive.clear() }
  volume(nome: string, v: number) { const c = this.strumenti.get(nome); if (c) c.uscita.gain.setTargetAtTime(v, this.ctx.currentTime, 0.05) }
  /** Suona le note (tempi in secondi dall'orologio dell'AudioContext). */
  suona(nome: string, note: NotaDaSuonare[]) {
    const c = this.strumenti.get(nome); if (!c) return
    for (const n of esegui(c.m, note, this.r)) {
      const p = pianoNota(c.s, n), b = c.buffer.get(p.file); if (!b) continue
      for (const s of p.segmenti) {
        const src = this.ctx.createBufferSource(), g = this.ctx.createGain()
        src.buffer = b; src.playbackRate.value = p.rate
        if (s.ciclo) { src.loop = true; src.loopStart = s.ciclo[0]; src.loopEnd = s.ciclo[1] }
        const t0 = Math.max(this.ctx.currentTime, p.inizio + s.da)
        g.gain.setValueAtTime(s.volume[0][1], t0)
        for (const [t, v] of s.volume.slice(1)) g.gain.linearRampToValueAtTime(v, p.inizio + t)
        src.connect(g); g.connect(c.uscita)
        this.attive.add(src); src.onended = () => this.attive.delete(src)
        src.start(t0, s.offset + Math.max(0, t0 - p.inizio - s.da) * p.rate); src.stop(p.inizio + s.a)
      }
    }
  }
}


/** IL CONCERTO: tiene l'orchestra sempre qualche secondo avanti. Chiede le battute quando servono, carica gli
 *  strumenti che serviranno prima che suonino (brano in corso e mood chiesto) e mette le battute in coda. */
export class Concerto {
  private prossima = 0; private attivo = false; private timer: ReturnType<typeof setInterval> | null = null; private chiede = false
  /** quando comincia ogni battuta messa in coda (orologio dell'AudioContext) e il suo numero */
  private coda: { t: number; n: number; strumenti: string[] }[] = []
  /** Diagnosi dei buchi: note saltate perché lo strumento si stava caricando, volte in cui la coda era in ritardo
   *  (la battuta è partita dopo il suo posto) e il ritardo più lungo in secondi. */
  private fine = new Map<string, number>()
  readonly diagnosi = { saltate: 0, perStrumento: {} as Record<string, number>, ritardi: 0, buco: 0 }
  constructor(private o: Orchestra, private url: string, private prossime: (quante: number) => Promise<{ battute: BattutaDaSuonare[]; strumenti: string[]; daCaricare?: string[] }>, private avanti = 4) {}
  async avvia() {
    await this.o.ctx.resume(); this.attivo = true; this.prossima = this.o.ctx.currentTime + 0.3
    this.timer = setInterval(() => void this.giro(), 250); await this.giro()
  }
  /** Il numero della battuta che si sente adesso (null se nessuna è ancora suonata). */
  inAscolto(): number | null {
    const ora = this.o.ctx.currentTime
    let n: number | null = null
    for (const x of this.coda) if (x.t <= ora) n = x.n; else break
    return n
  }
  /** Gli strumenti che suonano nella battuta che si sente adesso. */
  inUso(): string[] {
    const ora = this.o.ctx.currentTime
    let s: string[] = []
    for (const x of this.coda) if (x.t <= ora) s = x.strumenti; else break
    return s
  }
  get suona() { return this.attivo }
  ferma() { this.attivo = false; if (this.timer) clearInterval(this.timer); this.timer = null; void this.o.ctx.suspend() }
  /** Comincia a caricare gli strumenti che serviranno presto (brano in corso e mood chiesto), prima che suonino. */
  precarica(nomi: string[]) { for (const s of nomi) void this.o.carica(`${this.url}/${s}`, s).catch(() => undefined) }
  private async giro() {
    if (!this.attivo || this.chiede || this.prossima > this.o.ctx.currentTime + this.avanti) return
    this.chiede = true
    try {
      const { battute, strumenti, daCaricare } = await this.prossime(2)
      if (daCaricare) this.precarica(daCaricare)
      const mancano = strumenti.filter((s) => !this.o.caricati().includes(s))
      if (mancano.length) {
        // regola delle micropause (Nico 18/12/2026): uno strumento nuovo non perde le sue prime note. All'avvio si
        // aspetta tutto il caricamento; dopo, si aspetta finché la coda ha margine (0,8 s di riserva), poi si salta.
        const tutti = Promise.all(mancano.map((s) => this.o.carica(`${this.url}/${s}`, s).catch(() => undefined)))
        const margine = this.coda.length === 0 ? Infinity : (this.prossima - this.o.ctx.currentTime - 0.8) * 1000
        if (margine > 0) await Promise.race([tutti, new Promise((ok) => setTimeout(ok, Math.min(margine, 30000)))])
        if (this.coda.length === 0) this.prossima = this.o.ctx.currentTime + 0.3
      }
      if (this.prossima < this.o.ctx.currentTime) { this.diagnosi.ritardi++; this.fine.clear(); this.diagnosi.buco = Math.max(this.diagnosi.buco, this.o.ctx.currentTime + 0.1 - this.prossima); this.prossima = this.o.ctx.currentTime + 0.1 }
      for (const b of battute) {
        const per = new Map<string, NotaDaSuonare[]>()
        for (const n of lega(b, this.prossima, this.fine)) {
          if (!this.o.caricati().includes(n.strumento)) { this.diagnosi.saltate++; this.diagnosi.perStrumento[n.strumento] = (this.diagnosi.perStrumento[n.strumento] ?? 0) + 1; continue }
          const l = per.get(n.strumento) ?? []; l.push(n); per.set(n.strumento, l)
        }
        for (const [s, note] of per) this.o.suona(s, note)
        if (b.n !== undefined) { this.coda.push({ t: this.prossima, n: b.n, strumenti: [...per.keys()] }); if (this.coda.length > 64) this.coda.shift() }
        this.prossima += b.durata
      }
    } finally { this.chiede = false }
  }
}

/** IL RIASCOLTO di una sezione già suonata (card del voto): stesse battute, dalla battuta scelta, anche a ciclo; muto e
 *  solo per strumento con Orchestra.isola. Mentre riascolta il concerto dal vivo va fermato. */
export class Riascolto {
  private timer: ReturnType<typeof setInterval> | null = null
  private inizi: { t: number; i: number; durata: number }[] = []
  private i = 0; private prossima = 0; private fine = new Map<string, number>()
  private da = 0; private a = 0; private ciclo = false
  constructor(private o: Orchestra, private url: string, private battute: BattutaDaSuonare[]) {}
  /** Le battute cambiate (una nota corretta): valgono dal prossimo giro di coda. */
  aggiorna(battute: BattutaDaSuonare[]) { this.battute = battute }
  async suona(da = 0, a = this.battute.length - 1, ciclo = false) {
    this.ferma()
    await this.o.caricaTutti(this.url, [...new Set(this.battute.flatMap((b) => b.note.map((n) => n.strumento)))])
    await this.o.ctx.resume()
    this.da = Math.max(0, da); this.a = Math.min(this.battute.length - 1, Math.max(this.da, a)); this.ciclo = ciclo
    this.i = this.da; this.prossima = this.o.ctx.currentTime + 0.15; this.inizi = []
    this.timer = setInterval(() => this.giro(), 200); this.giro()
  }
  get attivo() { return this.timer !== null }
  ferma() { if (this.timer) clearInterval(this.timer); this.timer = null; this.o.taci(); this.inizi = [] }
  /** Dove siamo: indice della battuta (da 0) e frazione già suonata; null se fermo o finito. */
  posizione(): { battuta: number; frazione: number } | null {
    const ora = this.o.ctx.currentTime
    let p: { battuta: number; frazione: number } | null = null
    for (const x of this.inizi) if (x.t <= ora) p = { battuta: x.i, frazione: Math.min(1, (ora - x.t) / x.durata) }; else break
    if (p && p.frazione >= 1 && !this.timer) return null
    return p
  }
  private giro() {
    while (this.timer && this.prossima < this.o.ctx.currentTime + 2) {
      if (this.i > this.a) {
        if (!this.ciclo) { const fine = this.prossima - this.o.ctx.currentTime; clearInterval(this.timer!); this.timer = null; setTimeout(() => { this.inizi = [] }, Math.max(0, fine * 1000)); return }
        this.i = this.da
      }
      const b = this.battute[this.i], per = new Map<string, NotaDaSuonare[]>()
      if (this.i === this.da) this.fine.clear()
      for (const n of lega(b, this.prossima, this.fine)) { const l = per.get(n.strumento) ?? []; l.push(n); per.set(n.strumento, l) }
      for (const [s, note] of per) this.o.suona(s, note)
      this.inizi.push({ t: this.prossima, i: this.i, durata: b.durata }); if (this.inizi.length > 32) this.inizi.shift()
      this.prossima += b.durata; this.i++
    }
  }
}
