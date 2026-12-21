// IL PANNELLO DEI PATTERN (cantiere: Nico 20/12 04:27-04:33, 06:08): il programma trova da solo le famiglie della
// texture, Nico le corregge (nome, materiale, unisci, dividi con due esempi) e le porta nelle zone una alla volta
// («▶ Prendi la prossima»: la famiglia più grande che resta va nella scelta, la si ritocca e si registra) o tutte
// insieme. I conti stanno in src/colore/pattern.ts; qui gesti e disegno. Salvate da sole nella voce «famiglie».
import { byteInTesto, testoInByte } from '../colore/bitset.ts'
import { MATERIALI, type Materiale, type PatternSalvati } from '../colore/forme.ts'
import { cssLab, type Lab } from '../colore/lab.ts'
import { FATTA, cercaFamiglie, conteggi, descrivi, dividi, famiglieFacce, famigliePunti, firmeAngoli, firmePunti, indovinaMateriale, unisci, type Famiglie } from '../colore/pattern.ts'
import type { StatoCatena } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'
import type { PannelloColore } from './colore.ts'
import { firmeModello } from './colori.ts'
import type { StratiColore } from './vista-colore.ts'
import type { Vista3d } from './vista3d.ts'

const COLORI = [0xe6194b, 0x3cb44b, 0xffe119, 0x4363d8, 0xf58231, 0x911eb4, 0x46f0f0, 0xf032e6, 0xbcf60c, 0xfabebe, 0x008080, 0xe6beff, 0x9a6324, 0xfffac8, 0x800000, 0xaaffc3]
const esadec = (c: number) => `#${c.toString(16).padStart(6, '0')}`
type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>

export class PannelloPattern {
  private f: Famiglie | null = null
  private F: Float32Array | null = null
  private voci: { nome: string; materiale: Materiale }[] = []
  private salvati: PatternSalvati | null = null
  private sel = -1
  private segnate = new Set<number>()
  private taglio: { c: number; esempi: number[] } | null = null
  private mostra = true
  private timer = 0
  suCatena: (c: StatoCatena[]) => void = () => {}
  private colore: PannelloColore
  private strati: StratiColore
  private vista: Vista3d
  private chiama: Chiama
  private $: (id: string) => HTMLElement
  private avvisa: (t: string, info?: boolean) => void

  constructor (colore: PannelloColore, strati: StratiColore, vista: Vista3d, chiama: Chiama, $: (id: string) => HTMLElement, avvisa: (t: string, info?: boolean) => void) {
    this.colore = colore; this.strati = strati; this.vista = vista; this.chiama = chiama; this.$ = $; this.avvisa = avvisa
    colore.suPronta = () => this.pronta()
    colore.suRegistrata = (punti) => this.registrata(punti)
    colore.intercetta = (tri) => this.esempio(tri)
    $('bCercaPattern').addEventListener('click', () => this.cerca())
    $('bProssima').addEventListener('click', () => this.prendi())
    $('bUnisciPattern').addEventListener('click', () => this.unisci())
    $('bPatternZone').addEventListener('click', () => this.tutteZone())
    $('bMostraPattern').addEventListener('click', () => { this.mostra = !this.mostra; this.disegna(); this.pannello() })
    const k = $('famiglieK') as HTMLInputElement; k.addEventListener('input', () => { k.nextElementSibling!.textContent = k.value })
  }

  /** Il modello aperto e le famiglie salvate (le si rimette sui punti quando la superficie è pronta). */
  carica (salvati: PatternSalvati | null) {
    this.f = null; this.F = null; this.voci = []; this.sel = -1; this.segnate.clear(); this.taglio = null; this.mostra = true
    this.salvati = salvati?.formato === 'pattern-banco/1' ? salvati : null
    this.strati.famiglie([]); this.pannello()
  }

  private pronta () {
    const s = this.colore.superficie, p = this.salvati; if (!s) return
    if (p && p.triangoli === s.nt) {
      this.f = { k: p.k, centri: p.centri, media: p.media, scala: p.scala, fam: famigliePunti(s, testoInByte(p.facce, p.triangoli)) }; this.voci = p.voci
      this.disegna(); this.pannello()
    } else this.cerca()   // la prima volta da solo, come nella catena del cantiere
  }

  private firme (): Float32Array {
    const s = this.colore.superficie!
    if (!this.F) { const t0 = performance.now(); this.F = firmePunti(s, firmeModello(this.vista.maglie, s.sald.length, firmeAngoli)); console.info(`Pattern: firme in ${Math.round(performance.now() - t0)} ms`) }
    return this.F
  }

  private cerca () {
    const s = this.colore.superficie; if (!s) return
    const k = Number((this.$('famiglieK') as HTMLInputElement).value), t0 = performance.now()
    this.f = cercaFamiglie(s, this.firme(), k); this.sel = -1; this.segnate.clear(); this.mostra = true
    this.voci = this.f.centri.map((c, i) => ({ nome: `${descrivi(c).split(',')[0]} ${i + 1}`, materiale: indovinaMateriale(c) as Materiale }))
    console.info(`Pattern: ${k} famiglie in ${Math.round(performance.now() - t0)} ms`)
    this.disegna(); this.salvaPresto(); this.pannello()
    this.avvisa(`${k} famiglie di pattern. Clic sul quadratino colorato per vederne una sola, «▶» per prenderla.`, true)
  }

  private disegna () {
    const s = this.colore.superficie, f = this.f
    this.colore.famiglie(f?.fam ?? null)   // i margini seguono le famiglie
    if (!s || !f || !this.mostra) { this.strati.famiglie([]); return }
    const ft = famiglieFacce(s, f.fam), maschere = Array.from({ length: f.k }, () => new Uint8Array(s.nt))
    for (let t = 0; t < s.nt; t++) if (ft[t] !== FATTA) maschere[ft[t]][t] = 1
    this.strati.famiglie(maschere.map((m, c) => ({ facce: m, colore: this.sel < 0 || this.sel === c ? COLORI[c % COLORI.length] : 0x555555 })).filter((_, c) => this.sel < 0 || this.sel === c))
  }

  /** La famiglia c (o la più grande che resta) nella scelta azzurra, con nome e materiale proposti. */
  private prendi (c?: number) {
    const f = this.f; if (!f) return
    const n = conteggi(f); if (c == null) { c = -1; for (let i = 0; i < f.k; i++) if (n[i] && (c < 0 || n[i] > n[c])) c = i }
    if (c < 0) { this.avvisa('Tutte le famiglie sono già nelle zone.', true); return }
    const punti = new Uint8Array(f.fam.length); for (let v = 0; v < punti.length; v++) if (f.fam[v] === c) punti[v] = 1
    this.colore.mettiInScelta(punti, { nome: this.voci[c].nome, materiale: this.voci[c].materiale, passi: [{ azione: 'pattern', famiglia: c, firma: f.centri[c].map((x) => +x.toFixed(1)) }], seme: f.centri[c].slice(0, 3) as Lab })
    this.mostra = false; this.disegna(); this.pannello()
    this.avvisa(`«${this.voci[c].nome}» nella scelta (${n[c].toLocaleString('it')} punti). Ritocca con pennello, gomma o Cola, poi «✓ Registra».`, true)
  }

  /** I punti di una zona appena registrata escono dalle famiglie. */
  private registrata (punti: Uint8Array) {
    const f = this.f; if (!f) return
    for (let v = 0; v < punti.length; v++) if (punti[v]) f.fam[v] = FATTA
    const resto = conteggi(f).reduce((a, b) => a + b, 0)
    this.mostra = true; this.disegna(); this.salvaPresto(); this.pannello()
    if (!resto) this.avvisa('Tutto il modello è diviso in zone.', true)
  }

  private unisci () {
    const f = this.f; if (!f || this.segnate.size < 2) { this.avvisa('Segna almeno due famiglie (☐) da unire.'); return }
    const tenute = unisci(f, [...this.segnate]); this.voci = tenute.map((c) => this.voci[c]); this.segnate.clear(); this.sel = -1
    this.disegna(); this.salvaPresto(); this.pannello()
  }

  /** Dividi: due clic sul modello dentro la famiglia, uno per ogni cosa diversa. */
  private esempio (tri: number): boolean {
    const t = this.taglio, s = this.colore.superficie, f = this.f
    if (!t || !s || !f) return false
    const v = s.sald[tri * 3]
    if (f.fam[v] !== t.c) { this.avvisa('Clicca dentro la famiglia da dividere (quella colorata).'); return true }
    t.esempi.push(v)
    if (t.esempi.length < 2) { this.avvisa('Primo esempio preso. Ora un clic sull\'altra cosa della stessa famiglia.', true); return true }
    const n = dividi(f, this.firme(), t.c, t.esempi[0], t.esempi[1])
    if (!n) { f.k--; f.centri.pop(); t.esempi = []; this.pannello(); this.avvisa('I due esempi si somigliano troppo: clicca su due cose più diverse della stessa famiglia.'); return true }
    this.voci.push({ nome: `${this.voci[t.c].nome} (b)`, materiale: this.voci[t.c].materiale }); this.taglio = null; this.sel = -1
    this.disegna(); this.salvaPresto(); this.pannello(); this.avvisa(`Famiglia divisa: ${n.toLocaleString('it')} punti nella nuova.`, true)
    return true
  }

  private tutteZone () {
    const s = this.colore.superficie, f = this.f; if (!s || !f) return
    const ft = famiglieFacce(s, f.fam); let fatte = 0
    for (let c = 0; c < f.k; c++) {
      const m = new Uint8Array(s.nt); let n = 0; for (let t = 0; t < s.nt; t++) if (ft[t] === c) { m[t] = 1; n++ }
      if (!n) continue
      this.colore.aggiungiZona({ nome: this.voci[c].nome, materiale: this.voci[c].materiale, facce: m, passi: [{ azione: 'pattern', famiglia: c, firma: f.centri[c].map((x) => +x.toFixed(1)) }], colore_lab: f.centri[c].slice(0, 3) as Lab }); fatte++
    }
    f.fam.fill(FATTA); this.disegna(); this.salvaPresto(); this.pannello(); this.avvisa(`${fatte} zone registrate dalle famiglie.`, true)
  }

  private salvaPresto () { clearTimeout(this.timer); this.timer = window.setTimeout(() => void this.salva(), 800) }

  private async salva () {
    const s = this.colore.superficie, f = this.f, codice = this.colore.modello; if (!s || !f || !codice) return
    const pattern: PatternSalvati = { formato: 'pattern-banco/1', triangoli: s.nt, k: f.k, centri: f.centri.map((c) => c.map((x) => +x.toFixed(3))), media: f.media, scala: f.scala, voci: this.voci, facce: byteInTesto(famiglieFacce(s, f.fam)) }
    if (!(await this.chiama(() => window.banco.azione('banco.famiglie', { codice, pattern })))) return
    const c = await this.chiama(() => window.banco.azione<StatoCatena[]>('banco.catena', { codice }))
    if (c && codice === this.colore.modello) this.suCatena(c)
  }

  private pannello () {
    const f = this.f, $ = this.$
    for (const id of ['bProssima', 'bUnisciPattern', 'bPatternZone', 'bMostraPattern']) $(id).hidden = !f
    $('bMostraPattern').classList.toggle('forte', this.mostra); $('bCercaPattern').classList.toggle('forte', !f)
    $('notaTaglio').hidden = !this.taglio; if (this.taglio) $('notaTaglio').textContent = `Dividi «${this.voci[this.taglio.c].nome}»: clic su una cosa, poi sull'altra (${this.taglio.esempi.length}/2).`
    const ul = $('famiglie'); if (!f) { ul.replaceChildren(); return }
    const n = conteggi(f), tot = n.reduce((a, b) => a + b, 0) || 1
    ul.replaceChildren(...this.voci.map((v, c) => {
      const li = document.createElement('li'); li.classList.toggle('scelta', this.sel === c)
      const segna = document.createElement('input'); segna.type = 'checkbox'; segna.title = 'Segna per unire'; segna.checked = this.segnate.has(c); segna.addEventListener('change', () => { if (segna.checked) this.segnate.add(c); else this.segnate.delete(c) })
      const q = document.createElement('button'); q.type = 'button'; q.className = 'quadratino'; q.title = 'Mostra solo questa famiglia'; q.style.background = esadec(COLORI[c % COLORI.length]); q.addEventListener('click', () => { this.sel = this.sel === c ? -1 : c; this.mostra = true; this.disegna(); this.pannello() })
      const medio = document.createElement('i'); medio.title = 'colore medio'; medio.style.background = cssLab(f.centri[c].slice(0, 3) as Lab)
      const nome = document.createElement('input'); nome.type = 'text'; nome.value = v.nome; nome.addEventListener('change', () => { const t = nome.value.trim(); if (t) { v.nome = t; this.salvaPresto() } else nome.value = v.nome })
      const mat = document.createElement('select'); mat.replaceChildren(...MATERIALI.map((m) => new Option(m, m, false, m === v.materiale))); mat.addEventListener('change', () => { v.materiale = mat.value as Materiale; this.salvaPresto() })
      const pc = document.createElement('small'); pc.textContent = `${Math.round(n[c] / tot * 100)}%`; pc.title = descrivi(f.centri[c])
      const b = (t: string, tit: string, fn: () => void, off = false) => { const x = document.createElement('button'); x.type = 'button'; x.textContent = t; x.title = tit; x.disabled = off; x.addEventListener('click', fn); return x }
      const tasti = document.createElement('span'); tasti.className = 'tasti'
      tasti.append(mat, pc, b('▶', 'Prendi questa famiglia nella scelta azzurra', () => this.prendi(c), !n[c]), b('✂', 'Dividi questa famiglia con due esempi', () => { this.taglio = { c, esempi: [] }; this.sel = c; this.mostra = true; this.disegna(); this.pannello() }, !n[c]))
      li.append(segna, q, medio, nome, tasti); return li
    }))
  }
}

