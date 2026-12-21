// IL PANNELLO DELLO SCHELETRO: sceglie un punto (clic sul modello o sul nome), lo sposta (maniglia, cursori, fette),
// lo porta al centro del volume (tasto C), lo rimette al punto delle foto, annulla (Ctrl+Z) e approva lo scheletro come
// ufficiale. Ogni ritocco si salva da solo nel fascicolo (voce «scheletro»); nessun conto qui oltre al disegno: il
// centro del volume viene da src/scheletro/sezioni.ts, il salvataggio e la firma dal programma.
import type { StatoCatena } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'
import type { PuntoRitoccato, Scheletro, Xyz } from '../scheletro/forme.ts'
import { eRipeti } from './tasti.ts'
import { Cronologia } from '../../../comune/src/pagina/cronologia.ts'
import { assePunto, centroDelVolume, centroSpessore, normalePalmo } from '../scheletro/sezioni.ts'
import { eMano, NOMI_MANO } from '../scheletro/mano.ts'
import type { Fette } from './fette.ts'
import type { Vista3d } from './vista3d.ts'

export const NOMI: Record<string, string> = {
  cima: 'sommità testa', naso: 'naso', spalla_S: 'spalla sx', spalla_D: 'spalla dx', gomito_S: 'gomito sx', gomito_D: 'gomito dx', polso_S: 'polso sx', polso_D: 'polso dx',
  anca_S: 'anca sx', anca_D: 'anca dx', ginocchio_S: 'ginocchio sx', ginocchio_D: 'ginocchio dx', caviglia_S: 'caviglia sx', caviglia_D: 'caviglia dx', punta_S: 'punta piede sx', punta_D: 'punta piede dx',
  testa: 'testa', collopiede_S: 'collo del piede sx', collopiede_D: 'collo del piede dx', ...NOMI_MANO,
}
const ASSI: [string, number][] = [['Sinistra', 0], ['Su', 1], ['Avanti', 2]]
/** i punti di superficie non vanno al centro del volume */
const DI_SUPERFICIE = /^(naso|cima|punta_|apice_)/
/** palmo e nocche: al centro dello spessore dorso-palmo (nella fetta le dita si fondono) */
const NELLO_SPESSORE = /^(palmo|nocca_)/

type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>

/** Un passo di ritocco dei punti: un punto che torna dov'era, punti aggiunti (da togliere) o tolti (da rimettere). */
type Passo = { k: string; prima: Xyz } | { aggiunti: string[] } | { rimessi: Record<string, PuntoRitoccato> }

const NOMI_ATTREZZI: Record<string, string> = { clic: 'Clic', trascina: 'Trascina', centro: '⊙ Al centro', origine: "All'origine", stima: 'Stimati' }

export class PannelloScheletro {
  private sk: Scheletro | null = null
  private codice: string | null = null
  private scelto: string | null = null
  private storia: Passo[] = []
  /** i passi annullati, da ripetere con Ctrl+Y / Ctrl+Maiusc+Z (Nico 21/12: «oltre all'undo il redo»); un ritocco nuovo li svuota */
  private rifare: Passo[] = []
  private gesto: { k: string; prima: Xyz } | null = null
  private timer = 0
  private ufficiale = false
  /** i tasti valgono solo nella fase Punti */
  attivo = false
  /** la catena è cambiata (dopo un salvataggio o un'approvazione) */
  suCatena: (c: StatoCatena[]) => void = () => {}
  /** il punto scelto è cambiato (per il disegno di riferimento) */
  suScelto: (k: string | null) => void = () => {}
  /** dove «⊙ Al centro» porterebbe il punto scelto (la pallina bianca), ricalcolata quando il punto si ferma */
  private prop: Xyz | null = null
  /** i punti sono cambiati (anche durante un trascinamento): la bambola accanto si rimette in posa */
  suPunti: (punti: Record<string, Xyz> | null) => void = () => {}
  private vista: Vista3d
  private fette: Fette
  private chiama: Chiama
  private $: (id: string) => HTMLElement
  /** la cronologia dei ritocchi (base comune): allineata a storia, voce per voce */
  readonly cron: Cronologia

  constructor (vista: Vista3d, fette: Fette, chiama: Chiama, $: (id: string) => HTMLElement) {
    this.vista = vista; this.fette = fette; this.chiama = chiama; this.$ = $
    this.cron = new Cronologia($('cronologiaScheletro'), {
      annulla: () => { if (!this.storia.length) return false; this.annulla(); return true },
      ripeti: () => { if (!this.rifare.length) return false; this.ripeti(); return true },
      togli: (i) => this.togli(i),
    }, { chiave: 'banco.cronologia', nomeAttrezzo: (t) => NOMI_ATTREZZI[t] ?? t })
    vista.suScelta = (k) => this.scegli(k)
    vista.suManiglia = (xyz, fine) => this.sposta(xyz, fine)
    fette.suSposta = (xyz, fine) => this.sposta(xyz, fine)
    $('bCentro').addEventListener('click', () => this.alCentro())
    $('bOrigine').addEventListener('click', () => this.allOrigine())
    $('bUfficiale').addEventListener('click', () => void this.approva())
    document.addEventListener('keydown', (e) => {
      if (!this.attivo || /INPUT|TEXTAREA|SELECT/.test((document.activeElement as HTMLElement)?.tagName ?? '')) return
      if ((e.key === 'c' || e.key === 'C') && !e.ctrlKey && !e.metaKey) this.alCentro()
      if (eRipeti(e)) { e.preventDefault(); this.ripeti() } else if (e.key === 'z' && !e.shiftKey && (e.ctrlKey || e.metaKey)) { e.preventDefault(); this.annulla() }
      if (e.key === 'Escape') this.scegli(null)
    })
  }

  /** Lo scheletro del modello aperto (o null): ufficiale = l'approvazione vale ancora. */
  carica (codice: string | null, sk: Scheletro | null, ufficiale: boolean) {
    if (codice !== this.codice) this.daSalvare = false
    this.codice = codice; this.sk = sk; this.scelto = null; this.storia = []; this.rifare = []; this.cron.svuota(); this.ufficiale = ufficiale
    this.ridisegna()
  }

  /** il nome del punto scelto (per i passi delle zone) */
  get nomeScelto () { return this.scelto }
  private get punto () { return this.sk && this.scelto ? this.sk.punti[this.scelto] : null }

  scegli (k: string | null) { this.scelto = k && this.sk?.punti[k] ? k : null; this.ridisegna(); this.suScelto(this.scelto) }

  /**
   * Un punto che le foto non hanno trovato, scelto dal disegno (Nico 21/12 14:51): resta scelto anche se non c'è, e il
   * primo clic sul modello lo aggiunge lì (segnato a mano). Ctrl+Z lo toglie.
   */
  scegliMancante (k: string) { if (!this.sk || this.sk.punti[k]) { this.scegli(k); return } this.scelto = k; this.ridisegna(); this.suScelto(k) }

  /** il punto scelto non c'è ancora nello scheletro (si aggiunge col clic sul modello) */
  get sceltoMancante () { return !!this.scelto && !!this.sk && !this.sk.punti[this.scelto] }

  /** Lo scheletro com'è ora (per il disegno di riferimento: chi c'è, chi è ritoccato). */
  get scheletro (): Scheletro | null { return this.sk }

  /**
   * Piazza il punto scelto dove hai cliccato sul modello (x, y nella vista, -1..1): al centro del volume lungo il raggio,
   * o sulla superficie per naso, sommità e punte. Ctrl+Z lo riporta dov'era. Torna false se il clic non tocca il modello.
   */
  piazza (x: number, y: number): boolean {
    const k = this.scelto; if (!k || !this.sk) return false
    const c = this.doveAndrebbe(k, x, y)
    if (!c) return false
    this.vista.mostraProposta(null)
    const xyz = c.map((v) => +v.toFixed(4)) as Xyz
    if (!this.sk.punti[k]) {
      this.sk.punti[k] = { xyz, orig: [...xyz], ritoccato: false, viste: [], scarto_cm: 0, segnato: true }
      this.passo({ aggiunti: [k] }, 'clic', `+ ${k}`); this.salvaPresto(); this.ridisegna(); return true
    }
    this.metti(k, xyz, true, 'clic', `${k} col clic`); this.sk.punti[k].segnato = true; return true
  }

  /**
   * Dove andrebbe il punto k col clic in (x, y): sulla superficie per naso, sommità e punte; se no il centro lungo il
   * raggio, poi portato al centro del volume nella fetta (o dello spessore per palmo e nocche), come «⊙ Al centro».
   * Se il clic sfiora il bordo si cerca poco più in là. null se lì non c'è il modello.
   */
  private doveAndrebbe (k: string, x: number, y: number): Xyz | null {
    if (!this.sk) return null
    if (DI_SUPERFICIE.test(k)) return this.vista.colpo(this.inPixel(x, y))?.punto ?? null
    let r: Xyz | null = null
    for (let d = 0; d <= 0.02 && !r; d += 0.005) for (const [dx, dy] of d ? [[0, d], [0, -d], [d, 0], [-d, 0]] : [[0, 0]]) { r = this.vista.centroLungoRaggio(x + dx, y + dy); if (r) break }
    if (!r) return null
    const punti = { ...this.sk.punti, [k]: { ...(this.sk.punti[k] ?? {}), xyz: r } } as Scheletro['punti']
    const n = NELLO_SPESSORE.test(k) ? normalePalmo(punti, k.slice(-2)) : null
    const v = n ? centroSpessore(this.vista.triangoli, r, n) : NELLO_SPESSORE.test(k) ? null : centroDelVolume(this.vista.triangoli, r, assePunto(punti, k))
    return v ?? r
  }

  /** Il mouse fermo sul modello: la pallina bianca mostra dove andrebbe il punto scelto col clic (null = torna la proposta). */
  anteprima (xy: [number, number] | null) {
    if (!this.attivo || !this.scelto || !this.sk) return
    if (!xy) { this.vista.mostraProposta(this.prop); return }
    this.vista.mostraProposta(this.doveAndrebbe(this.scelto, xy[0], xy[1]) ?? this.prop)
  }

  private inPixel (x: number, y: number) { const r = this.vista.tela.getBoundingClientRect(); return { clientX: r.left + (x + 1) / 2 * r.width, clientY: r.top + (1 - y) / 2 * r.height } }

  /** Il centro proposto per il punto scelto (null per i punti di superficie o se non si trova). */
  private calcolaProposta (): Xyz | null {
    const p = this.punto, k = this.scelto
    if (!p || !k || !this.sk || DI_SUPERFICIE.test(k)) return null
    const n = NELLO_SPESSORE.test(k) ? normalePalmo(this.sk.punti, k.slice(-2)) : null
    return n ? centroSpessore(this.vista.triangoli, p.xyz, n) : NELLO_SPESSORE.test(k) ? null : centroDelVolume(this.vista.triangoli, p.xyz, assePunto(this.sk.punti, k))
  }

  private sposta (xyz: Xyz, fine: boolean) {
    const p = this.punto; if (!p || !this.scelto) return
    if (!this.gesto || this.gesto.k !== this.scelto) this.gesto = { k: this.scelto, prima: [...p.xyz] }
    p.xyz = xyz.map((v) => +v.toFixed(4)) as Xyz; p.ritoccato = true
    if (fine) { this.passo(this.gesto, 'trascina', `${this.gesto.k} trascinato`); this.gesto = null; this.salvaPresto() }
    this.ridisegna(!fine)
  }

  private metti (k: string, xyz: Xyz, ritoccato = true, attrezzo = 'clic', nome = `${k} spostato`) {
    const p = this.sk?.punti[k]; if (!p) return
    this.passo({ k, prima: [...p.xyz] }, attrezzo, nome); p.xyz = xyz; p.ritoccato = ritoccato; this.salvaPresto(); this.ridisegna()
  }

  private alCentro () {
    const p = this.punto, k = this.scelto
    if (!p || !k || !this.sk) return
    if (DI_SUPERFICIE.test(k)) { this.avvisa('Questo punto sta sulla superficie: spostalo a mano'); return }
    const n = NELLO_SPESSORE.test(k) ? normalePalmo(this.sk.punti, k.slice(-2)) : null
    const c = n ? centroSpessore(this.vista.triangoli, p.xyz, n) : centroDelVolume(this.vista.triangoli, p.xyz, assePunto(this.sk.punti, k))
    if (!c) { this.avvisa(n ? 'Fra dorso e palmo non trovo il modello (entro 5 cm): porta il punto sulla mano, poi riprova' : NELLO_SPESSORE.test(k) ? 'Per il centro dello spessore servono palmo e nocche di indice, medio e mignolo' : 'Nella fetta non trovo un volume attorno al punto (entro 15 cm)'); return }
    this.metti(k, c, true, 'centro', `${k} al centro`)
  }

  private allOrigine () { const p = this.punto; if (p && this.scelto) this.metti(this.scelto, [...p.orig], false, 'origine', `${this.scelto} all'origine`) }

  /** Punti nuovi (es. la mano stimata dalla bambola): si aggiungono quelli che mancano; Ctrl+Z li toglie. */
  aggiungi (punti: Record<string, Xyz>, stimato: string): number {
    if (!this.sk) return 0
    const nuovi = Object.keys(punti).filter((k) => !this.sk!.punti[k])
    for (const k of nuovi) this.sk.punti[k] = { xyz: [...punti[k]], orig: [...punti[k]], ritoccato: false, viste: [], scarto_cm: 0, stimato }
    if (nuovi.length) { this.passo({ aggiunti: nuovi }, 'stima', nuovi.length === 1 ? `+ ${nuovi[0]} (${stimato})` : `+ ${nuovi.length} punti (${stimato})`); this.salvaPresto(); this.ridisegna() }
    return nuovi.length
  }

  /** I punti dello scheletro (copie), per chi stima altro da loro. */
  get punti (): Record<string, Xyz> | null { return this.sk ? Object.fromEntries(Object.entries(this.sk.punti).map(([k, p]) => [k, [...p.xyz] as Xyz])) : null }

  /** ogni salvataggio dice se è riuscito (la pagina tiene fisso l'avviso finché non riesce) */
  suSalvato: (cosa: string, ok: boolean) => void = () => {}

  /** Ctrl+Z senza più ritocchi in memoria (es. dopo una riapertura): si annulla l'ultimo salvataggio, dallo storico */
  suAnnullaSalvato: () => void = () => {}

  /** Un ritocco nuovo: si può annullare, e le cose annullate prima non si ripetono più. */
  private passo (u: Passo, attrezzo: string, nome: string) {
    this.storia.push(u); this.rifare = []
    this.cron.nuova(attrezzo, nome, { tocca: 'k' in u ? [u.k] : 'aggiunti' in u ? u.aggiunti : [], togliibile: true })
  }

  /**
   * Toglie solo il passo i (Nico 21/12: dalla cronologia, le azioni dopo restano). Uno spostamento: se il punto non è
   * stato più toccato torna dov'era; se è stato toccato dopo resta dove l'hanno messo le azioni successive (il loro
   * «annulla» ora porta a prima di questo). Punti aggiunti: si tolgono solo se nessuna azione dopo li tocca.
   */
  private togli (i: number): boolean {
    const u = this.storia[i]; if (!u || !this.sk) return false
    const dopo = this.storia.slice(i + 1)
    if ('aggiunti' in u) {
      if (dopo.some((x) => 'k' in x && u.aggiunti.includes(x.k))) { this.avvisa('Prima togli le azioni dopo su questi punti, poi questa'); return false }
      for (const k of u.aggiunti) delete this.sk.punti[k]
      if (this.scelto && !this.sk.punti[this.scelto]) this.scelto = null
    } else if ('k' in u) {
      const j = dopo.findIndex((x) => 'k' in x && x.k === u.k)
      if (j >= 0) (dopo[j] as { k: string; prima: Xyz }).prima = u.prima
      else { const p = this.sk.punti[u.k]; if (p) { p.xyz = u.prima; p.ritoccato = p.xyz.some((v, n) => Math.abs(v - p.orig[n]) > 1e-4) } }
    } else return false
    this.storia.splice(i, 1); this.rifare = []
    this.salvaPresto(); this.ridisegna(); return true
  }

  /** Applica un passo e dà quello che lo disfa (annullare e ripetere sono la stessa cosa al contrario). */
  private applica (u: Passo): Passo | null {
    if (!this.sk) return null
    if ('aggiunti' in u) {
      const tolti: Record<string, PuntoRitoccato> = {}
      for (const k of u.aggiunti) if (this.sk.punti[k]) { tolti[k] = this.sk.punti[k]; delete this.sk.punti[k] }
      if (this.scelto && !this.sk.punti[this.scelto]) this.scelto = null
      return { rimessi: tolti }
    }
    if ('rimessi' in u) { for (const [k, p] of Object.entries(u.rimessi)) this.sk.punti[k] = p; return { aggiunti: Object.keys(u.rimessi) } }
    const p = this.sk.punti[u.k]; if (!p) return null
    const inverso: Passo = { k: u.k, prima: [...p.xyz] }
    p.xyz = u.prima; p.ritoccato = p.xyz.some((v, i) => Math.abs(v - p.orig[i]) > 1e-4)
    return inverso
  }

  private annulla () {
    if (!this.storia.length && this.sk) { this.suAnnullaSalvato(); return }
    const u = this.storia.pop(); if (!u) return
    const inv = this.applica(u); if (inv) this.rifare.push(inv)
    this.cron.annullata()
    this.salvaPresto(); this.ridisegna()
  }

  /** ↷ Ripeti: prima i passi annullati in memoria, poi l'ultimo «Annulla» salvato (dallo storico sul disco). */
  ripeti () {
    if (!this.rifare.length) { if (this.sk) this.suRipetiSalvato(); return }
    const u = this.rifare.pop()!
    const inv = this.applica(u); if (inv) this.storia.push(inv)
    this.cron.rifatta()
    this.salvaPresto(); this.ridisegna()
  }

  /** Ctrl+Y senza più passi in memoria: si ripete l'ultimo annulla salvato, dallo storico */
  suRipetiSalvato: () => void = () => {}

  /** Salva un secondo dopo l'ultimo ritocco (o subito, se serve prima di approvare). */
  /** c'è un ritocco non ancora sul disco (in attesa del salvataggio o salvataggio fallito) */
  daSalvare = false
  private salvaPresto () { clearTimeout(this.timer); this.daSalvare = true; this.ufficiale = false; this.timer = window.setTimeout(() => void this.salva(), 1000) }

  async salva (): Promise<boolean> {
    clearTimeout(this.timer)
    if (!this.codice || !this.sk) return false
    const codice = this.codice, scheletro = this.sk
    const r = await this.chiama(() => window.banco.azione<{ scartati?: string[] }>('banco.scheletro', { codice, scheletro }))
    this.suSalvato('punti dello scheletro', !!r)
    if (!r) return false
    if (codice === this.codice) this.daSalvare = false
    if (r.scartati?.length) this.avvisa(`Salvato, ma senza ${r.scartati.join(', ')}: coordinate non valide, rimettili col clic`)
    const c = await this.chiama(() => window.banco.azione<StatoCatena[]>('banco.catena', { codice }))
    if (c && codice === this.codice) this.suCatena(c)
    return true
  }

  private async approva () {
    if (!this.codice || !(await this.salva())) return
    const codice = this.codice, c = await this.chiama(() => window.banco.azione<StatoCatena[]>('banco.approva', { codice, approvazione: 'scheletro_ufficiale' }))
    if (!c) return
    this.ufficiale = true; this.suCatena(c); this.ridisegna()
    this.avvisa('Scheletro ufficiale: si apre il cancello della bambola. Un ritocco lo riporta a bozza.', true)
  }

  private avvisa (t: string, info = false) { const a = this.$('avviso'); a.textContent = t; a.hidden = false; a.classList.toggle('info', info); setTimeout(() => { a.hidden = true }, 5000) }

  private ridisegna (soloVista = false) {
    const sk = this.sk, p = this.punto
    this.vista.mostraScheletro(sk?.punti ?? null, this.scelto)
    if (!soloVista) { this.prop = this.calcolaProposta(); this.vista.mostraProposta(this.prop) } else this.vista.mostraProposta(null)
    this.suPunti(sk ? Object.fromEntries(Object.entries(sk.punti).map(([k, x]) => [k, x.xyz])) : null)
    this.fette.mostra(p && sk && this.scelto ? { c: p.xyz, asse: assePunto(sk.punti, this.scelto), altri: Object.entries(sk.punti).filter(([k]) => k !== this.scelto).map(([k, x]) => [NOMI[k] ?? k, x.xyz]) } : null)
    if (soloVista) { this.cursori(); return }
    const lista = this.$('puntiScheletro'), tutti = Object.entries(sk?.punti ?? {})
    const bottone = ([k, x]: [string, Scheletro['punti'][string]]) => {
      const b = document.createElement('button'); b.type = 'button'
      b.textContent = (x.scarto_cm > 6 ? '⚠ ' : x.ritoccato ? '✎ ' : '') + (NOMI[k] ?? k)
      b.title = x.stimato ? `stimato ${x.stimato}` : x.segnato ? 'segnato a mano' : `da ${x.viste.length} foto, scarto ${x.scarto_cm.toLocaleString('it')} cm`
      b.classList.toggle('scelto', k === this.scelto); b.addEventListener('click', () => this.scegli(k === this.scelto ? null : k))
      return b
    }
    const mani = (['_S', '_D'] as const).map((l) => tutti.filter(([k]) => eMano(k) && k.endsWith(l))).filter((m) => m.length).map((m) => {
      const d = document.createElement('details'), t = document.createElement('summary'), l = m[0][0].slice(-2)
      t.textContent = `Mano ${l === '_S' ? 'sx' : 'dx'} (${m.length} punti)`; d.open = !!this.scelto && eMano(this.scelto) && this.scelto.endsWith(l)
      d.append(t, ...m.map(bottone)); return d
    })
    lista.replaceChildren(...tutti.filter(([k]) => !eMano(k)).map(bottone), ...mani)
    const scheda = this.$('schedaPunto'); scheda.hidden = !p
    this.$('statoScheletro').textContent = !sk ? '' : this.ufficiale ? '✓ ufficiale' : 'bozza: i ritocchi si salvano da soli'
    ;(this.$('bUfficiale') as HTMLButtonElement).disabled = !sk || this.ufficiale
    if (!p || !this.scelto) return
    this.$('nomePunto').textContent = NOMI[this.scelto] ?? this.scelto
    const bc = this.$('bCentro') as HTMLButtonElement, dist = this.prop ? Math.hypot(...this.prop.map((v, i) => v - p.xyz[i])) * 100 : null
    bc.disabled = !this.prop
    bc.textContent = DI_SUPERFICIE.test(this.scelto) ? '⊙ Sta sulla superficie: spostalo a mano' : dist === null ? '⊙ Al centro del volume: non trovato' : `⊙ Al centro del volume · ${dist.toLocaleString('it', { maximumFractionDigits: 1 })} cm (C)`
    const cur = this.$('cursoriPunto')
    cur.replaceChildren(...ASSI.map(([nome, i]) => {
      const l = document.createElement('label'), r = document.createElement('input'), v = document.createElement('span')
      r.type = 'range'; r.min = '-20'; r.max = '20'; r.step = '0.1'; r.dataset.asse = String(i)
      r.addEventListener('input', () => { const q = this.punto; if (!q) return; const x = [...q.xyz] as Xyz; x[i] = +(q.orig[i] + Number(r.value) / 100).toFixed(4); this.sposta(x, false) })
      r.addEventListener('change', () => { const q = this.punto; if (q) this.sposta(q.xyz, true) })
      r.addEventListener('wheel', (e) => { e.preventDefault(); r.value = String(Math.max(-20, Math.min(20, Number(r.value) + (e.deltaY < 0 ? 1 : -1) * (e.shiftKey ? 1 : 0.1)))); r.dispatchEvent(new Event('input')); r.dispatchEvent(new Event('change')) }, { passive: false })
      l.append(nome, r, v); return l
    }))
    this.cursori()
  }

  private cursori () {
    const p = this.punto; if (!p) return
    this.$('cursoriPunto').querySelectorAll('input').forEach((r) => { const i = Number(r.dataset.asse), cm = +((p.xyz[i] - p.orig[i]) * 100).toFixed(1) + 0; r.value = String(cm); r.nextElementSibling!.textContent = cm.toLocaleString('it') + ' cm' })
  }
}
