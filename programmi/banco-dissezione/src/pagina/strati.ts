// LA FASE «2 · STRATI» (cantiere: Nico 19/12 19:36 strati, 23:08 gusci, 20/12 01:38 fase propria, 05:06 cancelli). Dopo
// «✓ Approva il manichino» la pagina misura da sola gli strati del modello dalla bambola montata (conto puro in
// strati/strati.ts) e li divide in gusci; il programma controlla e salva. Qui si vede solo il modello coi colori degli
// strati; ogni strato e ogni guscio si accende e si spegne (si ricorda), così si sbuccia il modello fino al corpo.
// «〰 Curve di livello» (Nico 20/12 02:05): sullo stesso modello una linea ogni passo di distanza dal corpo, dalle distanze
// già salvate negli strati.
import * as THREE from 'three'
import { grigliaBambola } from '../bambola/grossezza.ts'
import type { Rif, Xyz } from '../bambola/rif.ts'
import type { Spezzato } from '../bambola/spezzato.ts'
import { salda, type Superficie } from '../colore/superficie.ts'
import type { Scheletro } from '../scheletro/forme.ts'
import { gusciDaTesto, gusciInTesto, stratiDaTesto, stratiInTesto, type GusciSalvati, type StratiSalvati } from '../strati/forme.ts'
import { distanzaAngoli, FRAMMENTO_CURVE, passoValido, PASSO_CURVE, VERTICE_CURVE } from '../strati/curve.ts'
import { calcolaGusci, COLORE_STRATO, misuraStrati, STRATI, type Gusci, type Strati } from '../strati/strati.ts'
import type { StatoCatena, VoceSalvata } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'
import type { Vista3d } from './vista3d.ts'

type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>
type ConAttesa = <T>(testo: string, f: () => T) => Promise<T>
const stato = (c: StatoCatena[], v: string) => c.find((x) => x.voce === v)
const num = (x: number) => x.toLocaleString('it', { maximumFractionDigits: 1 })

export class PannelloStrati {
  suCatena: (c: StatoCatena[]) => void = () => {}
  rif: () => Rif | null = () => null
  /** la superficie già pronta della fase Colore, se c'è (si risparmia la saldatura) */
  superficie: () => Superficie | null = () => null
  conAttesa: ConAttesa = async (_t, f) => f()
  private codice: string | null = null
  private letti: string | null = null   // firme di strati e gusci disegnati
  private st: Strati | null = null
  private gu: Gusci | null = null
  private occupato = false
  private attivoOra = false
  /** il modello vero l'ha spento questa fase (e solo allora lo riaccende) */
  private spento = false
  private salvaTimer: ReturnType<typeof setTimeout> | undefined
  private maglia: THREE.Mesh | null = null
  private gruppo = new THREE.Group()
  private curve = localStorage.getItem('banco.curve') === 'si'
  private matCurve = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: VERTICE_CURVE, fragmentShader: FRAMMENTO_CURVE,
    uniforms: { passo: { value: passoValido(Number(localStorage.getItem('banco.passoCurve'))) / 1000 }, sole: { value: new THREE.Vector3(-3, 5, 4).normalize() } } })
  private matBase = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide })
  private vista: Vista3d; private chiama: Chiama; private $: (id: string) => HTMLElement; private avvisa: (t: string, info?: boolean) => void

  constructor (vista: Vista3d, chiama: Chiama, $: (id: string) => HTMLElement, avvisa: (t: string, info?: boolean) => void) {
    this.vista = vista; this.chiama = chiama; this.$ = $; this.avvisa = avvisa
    this.gruppo.name = 'strati'; this.gruppo.visible = false; vista.scena.add(this.gruppo)
    $('bRicalcolaStrati').addEventListener('click', () => void this.calcola(true))
    $('bCurve').addEventListener('click', () => { this.curve = !this.curve; localStorage.setItem('banco.curve', this.curve ? 'si' : 'no'); this.materiale() })
    const sl = $('passoCurve') as HTMLInputElement, et = $('passoCurveEt')
    sl.min = String(PASSO_CURVE.min); sl.max = String(PASSO_CURVE.max); sl.value = String(this.matCurve.uniforms.passo.value * 1000); et.textContent = sl.value + ' mm'
    sl.addEventListener('input', () => { const mm = passoValido(Number(sl.value)); this.matCurve.uniforms.passo.value = mm / 1000; et.textContent = mm + ' mm'; localStorage.setItem('banco.passoCurve', String(mm)); this.vista.segnaSporco() })
    $('listaStrati').addEventListener('change', (e) => {
      const el = e.target as HTMLInputElement, g = this.gu; if (!g) return
      if (el.dataset.strato) for (const u of g.gusci) { if (u.strato === el.dataset.strato) u.acceso = el.checked }
      else if (el.dataset.guscio) g.gusci[+el.dataset.guscio].acceso = el.checked
      else return
      this.indice(); this.elenco(); this.salvaPresto()
    })
  }

  /** La fase Strati: si vede solo il modello coi colori degli strati (il modello vero si spegne sotto). */
  set attivo (on: boolean) {
    this.attivoOra = on; this.gruppo.visible = on && !!this.maglia
    // il modello vero si riaccende solo se l'aveva spento lui (lo spezzato dei pezzi lo spegne per conto suo)
    if (this.gruppo.visible) { for (const m of this.vista.maglie) m.me.visible = false; this.spento = true } else if (this.spento) { for (const m of this.vista.maglie) m.me.visible = true; this.spento = false }
    this.vista.segnaSporco()
  }

  /** Il modello aperto o la catena cambiata: se il cancello del manichino è aperto e gli strati mancano, si misurano. */
  async aggiorna (codice: string | null, c: StatoCatena[]) {
    if (codice !== this.codice) { this.codice = codice; this.svuota() }
    const s = stato(c, 'strati'), g = stato(c, 'gusci')
    this.scrivi(c)
    if (!codice || !s || this.occupato) return
    if (s.stato === 'fatto' && g?.stato === 'fatto') { await this.leggi(codice); return }
    this.svuota()
    if (s.stato === 'cancello' || !this.rif()) return
    await this.calcola(false)
  }

  /** Misura strati e gusci dalla bambola montata e li fa salvare (ricalcola = anche se ci sono già). */
  private async calcola (ricalcola: boolean) {
    const codice = this.codice, r = this.rif(); if (!codice || !r || this.occupato) return
    this.occupato = true
    try {
      const [sp, sk] = await Promise.all([
        this.chiama(() => window.banco.azione<{ dati: Spezzato }>('banco.leggi', { codice, voce: 'spezzato' })),
        this.chiama(() => window.banco.azione<{ dati: Scheletro }>('banco.leggi', { codice, voce: 'scheletro' }))
      ])
      if (!sp || !sk || codice !== this.codice) return
      const P = Object.fromEntries(Object.entries(sk.dati.punti).map(([k, p]) => [k, p.xyz])) as Record<string, Xyz>
      const fatto = await this.conAttesa('Misuro gli strati del modello dalla bambola…', () => {
        const sup = this.superficie() ?? salda(this.vista.triangoli), st = misuraStrati(sup, grigliaBambola(r, sp.dati))
        return { st, gu: calcolaGusci(sup, st, P) }
      })
      if (codice !== this.codice) return
      const a = await this.chiama(() => window.banco.azione<{ voce: VoceSalvata; catena: StatoCatena[] }>('banco.strati', { codice, strati: stratiInTesto(fatto.st) }), 'Salvo gli strati…')
      if (!a || codice !== this.codice) return
      const b = await this.chiama(() => window.banco.azione<{ voce: VoceSalvata; catena: StatoCatena[] }>('banco.gusci', { codice, gusci: gusciInTesto(fatto.gu) }), 'Salvo i gusci…')
      if (!b || codice !== this.codice) return
      this.st = fatto.st; this.gu = fatto.gu; this.letti = `${a.voce.firma}·${b.voce.firma}`; this.disegna()
      if (ricalcola) this.avvisa('Strati e gusci ricalcolati dalla bambola montata.', true)
      this.suCatena(b.catena)
    } finally { this.occupato = false }
  }

  private async leggi (codice: string) {
    const [a, b] = await Promise.all([
      this.chiama(() => window.banco.azione<{ firma: string; dati: StratiSalvati }>('banco.leggi', { codice, voce: 'strati' })),
      this.chiama(() => window.banco.azione<{ firma: string; dati: GusciSalvati }>('banco.leggi', { codice, voce: 'gusci' }))
    ])
    if (!a || !b || codice !== this.codice) return
    const chi = `${a.firma}·${b.firma}`; if (chi === this.letti) return
    if (a.dati.triangoli !== this.vista.triangoli.length / 9) { this.avvisa('Gli strati salvati non tornano col modello aperto: ricalcolali.'); return }
    this.st = stratiDaTesto(a.dati); this.gu = gusciDaTesto(b.dati); this.letti = chi; this.disegna()
  }

  private svuota () {
    clearTimeout(this.salvaTimer); this.st = this.gu = null; this.letti = null
    if (this.maglia) { this.maglia.geometry.dispose(); this.gruppo.remove(this.maglia); this.maglia = null }
    this.attivo = this.attivoOra; this.elenco()
  }

  /** Il modello coi colori dei gusci (tinta dello strato, chiarezza che cambia da un guscio all'altro), solo i triangoli accesi. */
  private disegna () {
    const st = this.st, g = this.gu; if (!st || !g) return
    if (this.maglia) { this.maglia.geometry.dispose(); this.gruppo.remove(this.maglia) }
    const t = this.vista.triangoli, n = t.length / 9, col = new Float32Array(t.length), c = new THREE.Color(), hsl = { h: 0, s: 0, l: 0 }
    const tinte = g.gusci.map((u, i) => { c.setRGB(...COLORE_STRATO[u.strato]); c.getHSL(hsl); c.setHSL(hsl.h + ((i * 0.07) % 0.12) - 0.06, hsl.s, Math.min(0.85, Math.max(0.25, hsl.l + ((i % 5) - 2) * 0.06))); return c.toArray() })
    for (let f = 0; f < n; f++) { const k = tinte[g.guscio[f]]; for (let v = 0; v < 3; v++) col.set(k, f * 9 + v * 3) }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(t, 3)); geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals()
    this.maglia = new THREE.Mesh(geo, this.matBase); this.maglia.raycast = () => {}
    this.gruppo.add(this.maglia); this.indice(); this.materiale(); this.attivo = this.attivoOra; this.elenco()
  }

  /** Colori dei gusci o curve di livello; la distanza per angolo si prepara la prima volta che servono. */
  private materiale () {
    const m = this.maglia, st = this.st, b = this.$('bCurve')
    b.classList.toggle('forte', this.curve); b.setAttribute('aria-pressed', String(this.curve)); (this.$('passoCurve') as HTMLInputElement).disabled = !this.curve
    if (!m || !st) return
    if (this.curve && !m.geometry.getAttribute('dist')) {
      const sup = this.superficie() ?? salda(this.vista.triangoli)
      if (sup.nv !== st.distanze.length) { this.avvisa('Le distanze degli strati non tornano col modello aperto: ricalcola gli strati.'); this.curve = false }
      else m.geometry.setAttribute('dist', new THREE.BufferAttribute(distanzaAngoli(sup.sald, st.distanze), 1))
    }
    m.material = this.curve ? this.matCurve : this.matBase; this.vista.segnaSporco()
  }

  /** Solo i triangoli dei gusci accesi. */
  private indice () {
    const g = this.gu, m = this.maglia; if (!g || !m) return
    const acc = g.gusci.map((u) => u.acceso); let k = 0
    for (let f = 0; f < g.guscio.length; f++) if (acc[g.guscio[f]]) k++
    const ix = new Uint32Array(k * 3); k = 0
    for (let f = 0; f < g.guscio.length; f++) if (acc[g.guscio[f]]) { ix[k++] = f * 3; ix[k++] = f * 3 + 1; ix[k++] = f * 3 + 2 }
    m.geometry.setIndex(new THREE.BufferAttribute(ix, 1)); this.vista.segnaSporco()
  }

  private salvaPresto () {
    clearTimeout(this.salvaTimer)
    const codice = this.codice, g = this.gu; if (!codice || !g) return
    this.salvaTimer = setTimeout(() => void this.chiama(() => window.banco.azione<{ voce: VoceSalvata; catena: StatoCatena[] }>('banco.gusci', { codice, gusci: gusciInTesto(g) })).then((b) => {
      if (b && codice === this.codice && this.letti) this.letti = this.letti.split('·')[0] + '·' + b.voce.firma
    }), 600)
  }

  /** Per strato: interruttore, percentuale, e i suoi gusci uno a uno. */
  private elenco () {
    const lista = this.$('listaStrati'); lista.replaceChildren()
    const st = this.st, g = this.gu; if (!st || !g) return
    for (const s of STRATI) {
      const miei = g.gusci.map((u, i) => ({ u, i })).filter((x) => x.u.strato === s.id); if (!miei.length) continue
      const d = document.createElement('details'), sm = document.createElement('summary'), cb = document.createElement('input'), sw = document.createElement('i')
      cb.type = 'checkbox'; cb.dataset.strato = s.id; cb.checked = miei.some((x) => x.u.acceso); cb.indeterminate = cb.checked && !miei.every((x) => x.u.acceso)
      sw.className = 'campione'; sw.style.background = `rgb(${COLORE_STRATO[s.id].map((v) => Math.round(v * 255)).join(',')})`
      sm.append(cb, sw, ` ${s.nome} · ${num(st.percentuali[s.id] ?? 0)}% · ${miei.length} ${miei.length === 1 ? 'guscio' : 'gusci'}`)
      d.append(sm)
      for (const { u, i } of miei) {
        const l = document.createElement('label'), c2 = document.createElement('input')
        c2.type = 'checkbox'; c2.dataset.guscio = String(i); c2.checked = u.acceso
        l.append(c2, ` ${u.nome} `); const n = document.createElement('small'); n.className = 'tenue'; n.textContent = u.triangoli.toLocaleString('it'); l.append(n); d.append(l)
      }
      lista.append(d)
    }
  }

  private scrivi (c: StatoCatena[]) {
    const s = stato(c, 'strati')
    this.$('infoStrati').textContent = !s ? '' : s.stato === 'cancello' ? 'Gli strati si aprono con «✓ Approva il manichino» (fase Punti).'
      : !this.rif() ? 'Serve la bambola del modello.' : s.stato === 'fatto' ? 'Strati misurati dalla bambola montata: spegni gli strati o i gusci per sbucciare il modello.' : 'Misuro gli strati…'
    ;(this.$('bRicalcolaStrati') as HTMLButtonElement).disabled = !s || s.stato === 'cancello' || !this.rif()
    ;(this.$('bCurve') as HTMLButtonElement).disabled = !s || s.stato === 'cancello'
  }
}
