// LA CRONOLOGIA DELLE AZIONI (Nico 21/12 23:56-23:58, nata nel banco di scultura, PR 308; qui per tutti i banchi):
// le ultime azioni in un piccolo elenco. Clic su una voce = si torna a subito dopo quell'azione (annullando o ripetendo
// quanto serve). «✕» = si toglie solo quell'azione e le successive restano; se le successive toccano le stesse cose la
// ✕ diventa gialla e chiede un secondo clic. In cima una linguetta per strumento con quante azioni ha; scelto uno
// strumento si vedono tutte le sue azioni, da togliere una per una. Sui pulsanti degli strumenti un numerino dice
// quante azioni hanno, e un puntino segna quello dell'ultima. Quante voci si vedono è un'impostazione (localStorage).
// Qui solo l'elenco e l'ordine: annullare, ripetere e togliere li fa il banco (le sue pile restano allineate a queste:
// ogni passo che entra nella sua pila entra qui con `nuova`, ogni annulla/ripeti passa da `annullata`/`rifatta`).

export interface VoceCronologia {
  /** lo strumento che l'ha fatta (chiave del pulsante, es. data-strumento) */
  attrezzo: string
  /** cosa si vede nell'elenco */
  nome: string
  quando: number
  /** che cosa tocca (es. i nomi dei punti): serve per avvisare prima di togliere un'azione vecchia */
  tocca?: string[]
  /** si può togliere da sola (il banco sa farlo) */
  togliibile?: boolean
}

export interface AzioniCronologia {
  /** annulla l'ultima azione (false = non si può) */
  annulla (): boolean
  /** ripete l'ultima annullata (false = non si può) */
  ripeti (): boolean
  /** toglie solo l'azione in posizione i (0 = la più vecchia); le successive restano. true = tolta */
  togli? (i: number): boolean
}

export interface OpzioniCronologia {
  /** chiave dell'impostazione «quante voci» in localStorage (di partenza 10, fra 3 e 30) */
  chiave: string
  /** il nome di uno strumento (di solito il testo del suo pulsante) */
  nomeAttrezzo?: (attrezzo: string) => string
  /** i pulsanti degli strumenti su cui mettere i numerini: attributo che porta la chiave dello strumento */
  pulsanti?: { radice: () => ParentNode | null; attributo: string }
}

const MASSIMO = 60
const ora = (t: number) => new Date(t).toLocaleTimeString('it-IT', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
const esc = (s: string) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!)

/** Le voci successive alla i che toccano le stesse cose (per l'avviso giallo). */
export function conflitti (fatti: VoceCronologia[], i: number): number[] {
  const t = new Set(fatti[i]?.tocca ?? [])
  if (!t.size) return []
  return fatti.flatMap((v, k) => (k > i && v.tocca?.some((x) => t.has(x)) ? [k] : []))
}

export class Cronologia {
  readonly fatti: VoceCronologia[] = []
  readonly disfatti: VoceCronologia[] = []
  private filtro: string | null = null
  private avvisata: VoceCronologia | null = null

  private box: HTMLElement
  private az: AzioniCronologia
  private o: OpzioniCronologia

  constructor (box: HTMLElement, az: AzioniCronologia, o: OpzioniCronologia) {
    this.box = box; this.az = az; this.o = o
    stile()
    box.classList.add('cronologia')
    box.addEventListener('click', (e) => this.clic(e))
    this.disegna()
  }

  get quanteVoci () { return Math.max(3, Math.min(30, Number(globalThis.localStorage?.getItem(this.o.chiave)) || 10)) }
  set quanteVoci (n: number) { globalThis.localStorage?.setItem(this.o.chiave, String(n)); this.disegna() }

  /** Un'azione nuova: entra in cima e le azioni annullate non si possono più ripetere. */
  nuova (attrezzo: string, nome: string, extra: { tocca?: string[]; togliibile?: boolean } = {}) {
    this.fatti.push({ attrezzo, nome, quando: Date.now(), ...extra })
    if (this.fatti.length > MASSIMO) this.fatti.shift()
    this.disfatti.length = 0; this.avvisata = null; this.disegna()
  }
  /** Il banco ha annullato l'ultima (da tasto o pulsante). */
  annullata () { const v = this.fatti.pop(); if (v) this.disfatti.push(v); this.disegna() }
  /** Il banco ha ripetuto l'ultima annullata. */
  rifatta () { const v = this.disfatti.pop(); if (v) this.fatti.push(v); this.disegna() }
  /** Il banco ha ripetuto un'azione che qui non c'era (es. dallo storico sul disco): niente più da ripetere qui. */
  svuota () { this.fatti.length = 0; this.disfatti.length = 0; this.avvisata = null; this.disegna() }

  /** Torna a subito dopo la voce i delle fatte (annullando quelle dopo). */
  tornaA (i: number) { while (this.fatti.length - 1 > i && this.az.annulla()) { /* indietro fino a lì */ } }
  /** Rifà le annullate fino alla k-esima (0 = la prossima). */
  rifaiFinoA (k: number) { for (let i = 0; i <= k && this.az.ripeti(); i++) { /* avanti fino a lì */ } }

  /** Toglie solo la voce i: se le successive toccano le stesse cose al primo clic avvisa (false), al secondo toglie. */
  togli (i: number, forza = false): boolean {
    const v = this.fatti[i]
    if (!v?.togliibile || !this.az.togli) return false
    if (!forza && this.avvisata !== v && conflitti(this.fatti, i).length) { this.avvisata = v; this.disegna(); return false }
    if (!this.az.togli(i)) return false
    this.fatti.splice(i, 1); this.disfatti.length = 0; this.avvisata = null; this.disegna(); return true
  }

  private nome (t: string) { return this.o.nomeAttrezzo?.(t) ?? t }

  private indicatori () {
    const p = this.o.pulsanti, r = p?.radice(); if (!p || !r) return
    const conta = new Map<string, number>(); for (const v of this.fatti) conta.set(v.attrezzo, (conta.get(v.attrezzo) ?? 0) + 1)
    for (const b of r.querySelectorAll<HTMLElement>(`[${p.attributo}]`)) {
      const n = conta.get(b.getAttribute(p.attributo)!) ?? 0
      if (n) b.dataset.azioni = String(n); else delete b.dataset.azioni
      b.classList.toggle('ultima-azione', this.fatti.at(-1)?.attrezzo === b.getAttribute(p.attributo))
    }
  }

  private bottone (v: VoceCronologia, i: number) {
    if (!v.togliibile || !this.az.togli) return ''
    const g = this.avvisata === v
    return `<button type="button" class="via${g ? ' avviso' : ''}" data-togli="${i}" title="${g ? 'Le azioni dopo toccano le stesse cose: clic di nuovo per toglierla lo stesso' : 'Togli solo questa azione, le altre restano'}">✕</button>`
  }

  disegna () {
    this.indicatori()
    const n = this.quanteVoci, strumenti = [...new Set(this.fatti.map((v) => v.attrezzo))]
    if (this.filtro && !strumenti.includes(this.filtro)) this.filtro = null
    const linguette = strumenti.length > 1 || this.filtro
      ? `<div class="filtri"><button type="button" data-filtro="" aria-pressed="${!this.filtro}">Tutte</button>${strumenti.map((t) => `<button type="button" data-filtro="${esc(t)}" aria-pressed="${this.filtro === t}">${esc(this.nome(t))} <b>${this.fatti.filter((v) => v.attrezzo === t).length}</b></button>`).join('')}</div>`
      : ''
    if (this.filtro) {
      const qui = this.fatti.map((v, k) => [v, k] as const).filter(([v]) => v.attrezzo === this.filtro)
      this.box.innerHTML = `<small>Azioni con ${esc(this.nome(this.filtro))}</small>` + linguette
        + qui.map(([v, k]) => `<div class="voce" title="${esc(ora(v.quando))}"><span>${k + 1}. ${esc(v.nome)} <i>${esc(ora(v.quando))}</i></span>${this.bottone(v, k)}</div>`).join('')
      return
    }
    const vf = this.fatti.slice(-n), vd = [...this.disfatti].reverse().slice(0, Math.max(0, n - vf.length))
    this.box.innerHTML = '<small>Ultime azioni</small>' + linguette + (!vf.length && !vd.length ? '<p class="vuota">Ancora niente</p>' : '')
      + vf.map((v, j) => { const k = this.fatti.length - vf.length + j; return `<div class="voce${k === this.fatti.length - 1 ? ' qui' : ''}" data-f="${k}" title="${esc(ora(v.quando))} · clic: torna a subito dopo questa azione"><span>${esc(v.nome)}</span>${this.bottone(v, k)}</div>` }).join('')
      + vd.map((v, j) => `<div class="voce annullata" data-d="${j}" title="Annullata · clic: rifalla (con quelle prima)"><span>${esc(v.nome)}</span></div>`).join('')
  }

  private clic (e: Event) {
    const t = e.target as HTMLElement
    const f = t.closest<HTMLElement>('[data-filtro]')
    if (f) { this.filtro = f.dataset.filtro || null; this.disegna(); return }
    const via = t.closest<HTMLElement>('[data-togli]')
    if (via) { const i = Number(via.dataset.togli); this.togli(i, this.avvisata === this.fatti[i]); return }
    const v = t.closest<HTMLElement>('.voce'); if (!v || this.filtro) return
    if (v.dataset.f != null) this.tornaA(Number(v.dataset.f))
    if (v.dataset.d != null) this.rifaiFinoA(Number(v.dataset.d))
  }
}

let stileMesso = false
function stile () {
  if (stileMesso || typeof document === 'undefined') return
  stileMesso = true
  // foglio costruito da codice (adoptedStyleSheets): la regola di sicurezza delle pagine (style-src 'self') non blocca
  // questo, mentre un <style> scritto dentro la pagina sarebbe scartato
  const s = new CSSStyleSheet()
  s.replaceSync(`
.cronologia{display:flex;flex-direction:column;gap:2px;font-size:12px;user-select:none}
.cronologia>small{opacity:.7}
.cronologia .filtri{display:flex;flex-wrap:wrap;gap:3px;margin:2px 0}
.cronologia .filtri button{font-size:11px;padding:1px 6px}
.cronologia .filtri button[aria-pressed=true]{outline:1px solid currentColor}
.cronologia .voce{display:flex;justify-content:space-between;align-items:center;gap:4px;padding:2px 6px;border-radius:4px;cursor:pointer;background:rgba(255,255,255,.04)}
.cronologia .voce:hover{background:rgba(255,255,255,.1)}
.cronologia .voce.qui{border-left:3px solid currentColor}
.cronologia .voce.annullata{opacity:.45;font-style:italic}
.cronologia .voce i{opacity:.6;font-size:10px}
.cronologia .via{font-size:11px;padding:0 5px;line-height:16px}
.cronologia .via.avviso{background:#d6a64a;color:#15171c}
.cronologia .vuota{opacity:.5;margin:2px 0}
[data-azioni]{position:relative}
[data-azioni]::after{content:attr(data-azioni);position:absolute;top:-5px;right:-5px;min-width:14px;height:14px;border-radius:7px;background:#3d6fb6;color:#fff;font-size:9px;line-height:14px;text-align:center;padding:0 2px}
.ultima-azione::before{content:'';position:absolute;bottom:-3px;left:50%;width:5px;height:5px;margin-left:-2px;border-radius:50%;background:#d6a64a}
.ultima-azione{position:relative}`)
  document.adoptedStyleSheets = [...document.adoptedStyleSheets, s]
}
