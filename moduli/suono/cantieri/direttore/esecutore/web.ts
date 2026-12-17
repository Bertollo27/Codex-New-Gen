// L'ORCHESTRA DAL VIVO in Web Audio: carica gli strumenti della libreria (SFZ + indice + FLAC) e suona i piani delle
// note con qualche decimo di anticipo. Catena del totale (E3, regola del ronzio del 17/12/2026): passa-alto 30 Hz,
// UNA sola sala per tutta l'orchestra, limitatore che abbassa senza tagliare l'onda (il taglio gracchia).
import { pianoNota, type NotaDaSuonare, type StrumentoSfz } from './resa.ts'
import { daCucire, prepara, strumentoDa } from './strumento.ts'
import { esegui, musicista, seme, type Musicista } from './musicisti.ts'
import type { Indice } from './sfz.ts'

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
  async carica(url: string, nome: string): Promise<void> {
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
        src.start(t0, s.offset + Math.max(0, t0 - p.inizio - s.da) * p.rate); src.stop(p.inizio + s.a)
      }
    }
  }
}

/** Una battuta da suonare: note con tempi in secondi dall'inizio della battuta (dall'improvvisatore). */
export interface BattutaDaSuonare { durata: number; note: { strumento: string; midi: number; t: number; d: number; vel: number; articolazione: NotaDaSuonare['articolazione']; accordo?: number }[] }

/** IL CONCERTO: tiene l'orchestra sempre qualche secondo avanti. Chiede le battute quando servono, carica gli
 *  strumenti che mancano (le loro note aspettano la battuta dopo, mai un buco nel tempo) e le mette in coda. */
export class Concerto {
  private prossima = 0; private attivo = false; private timer: ReturnType<typeof setInterval> | null = null; private chiede = false
  constructor(private o: Orchestra, private url: string, private prossime: (quante: number) => Promise<{ battute: BattutaDaSuonare[]; strumenti: string[] }>, private avanti = 3) {}
  async avvia() {
    await this.o.ctx.resume(); this.attivo = true; this.prossima = this.o.ctx.currentTime + 0.3
    this.timer = setInterval(() => void this.giro(), 250); await this.giro()
  }
  ferma() { this.attivo = false; if (this.timer) clearInterval(this.timer); this.timer = null; void this.o.ctx.suspend() }
  private async giro() {
    if (!this.attivo || this.chiede || this.prossima > this.o.ctx.currentTime + this.avanti) return
    this.chiede = true
    try {
      const { battute, strumenti } = await this.prossime(2)
      const mancano = strumenti.filter((s) => !this.o.caricati().includes(s))
      // gli strumenti nuovi si caricano in parallelo; intanto le loro note di queste battute si saltano
      for (const s of mancano) void this.o.carica(`${this.url}/${s}`, s).catch(() => undefined)
      if (this.prossima < this.o.ctx.currentTime) this.prossima = this.o.ctx.currentTime + 0.1
      for (const b of battute) {
        const per = new Map<string, NotaDaSuonare[]>()
        for (const n of b.note) {
          if (!this.o.caricati().includes(n.strumento)) continue
          const l = per.get(n.strumento) ?? []; l.push({ midi: n.midi, inizio: this.prossima + n.t, durata: n.d, forza: n.vel, articolazione: n.articolazione, accordo: n.accordo }); per.set(n.strumento, l)
        }
        for (const [s, note] of per) this.o.suona(s, note)
        this.prossima += b.durata
      }
    } finally { this.chiede = false }
  }
}
