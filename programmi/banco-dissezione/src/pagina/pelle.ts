// LA PELLE ANATOMICA nella fase «2 · Strati» (cantiere: Nico 19/12 19:53-21:24, 20/12 01:44, 05:06). Dopo «✓ Approva il
// manichino» la pagina adatta da sola la pelle al modello (cursori, poi «tieni nel disegno») e il programma la salva (voce
// «pelle»). Qui la si vede sopra il modello, si muovono ricette e cursori (dal vivo mentre si trascina; al rilascio la pelle
// si rimette nel disegno e si salva) e si rifà l'adattamento. I conti stanno in pelle/pelle.ts.
import * as THREE from 'three'
import type { Xyz } from '../bambola/rif.ts'
import type { StatoCatena, VoceSalvata } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'
import { pelleDaTesto, pelleInTesto, PELLE_DONNA, type PelleSalvata } from '../pelle/forme.ts'
import { adattaCursori, adattaPelle, contieniPelle, CONTIENI, CURSORI_FERMI, leggiPelle, posaPelle, statoVuoto, type Pelle, type StatoPelle } from '../pelle/pelle.ts'
import type { Scheletro } from '../scheletro/forme.ts'
import type { Vista3d } from './vista3d.ts'

type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>
type ConAttesa = <T>(testo: string, f: () => T) => Promise<T>
const stato = (c: StatoCatena[], v: string) => c.find((x) => x.voce === v)
const num = (x: number, d = 0) => x.toLocaleString('it', { maximumFractionDigits: d, minimumFractionDigits: d })
const nome = (k: string) => k.replace(/_/g, ' ')

export class PannelloPelle {
  suCatena: (c: StatoCatena[]) => void = () => {}
  conAttesa: ConAttesa = async (_t, f) => f()
  private pelle: Pelle | null = null
  private caricando: Promise<Pelle | null> | null = null
  private codice: string | null = null
  private M: Record<string, Xyz> | null = null
  private st: StatoPelle | null = null
  private esito: PelleSalvata['esito'] = null
  private letta: string | null = null
  private occupato = false
  private attivoOra = false
  private accesa = localStorage.getItem('banco.pelleAccesa') !== 'no'
  private aperta = false   // il cancello è aperto (manichino approvato)
  private maglia: THREE.Mesh | null = null
  private vista: Vista3d; private chiama: Chiama; private $: (id: string) => HTMLElement; private avvisa: (t: string, info?: boolean) => void

  constructor (vista: Vista3d, chiama: Chiama, $: (id: string) => HTMLElement, avvisa: (t: string, info?: boolean) => void) {
    this.vista = vista; this.chiama = chiama; this.$ = $; this.avvisa = avvisa
    $('bPelle').addEventListener('click', () => { this.accesa = !this.accesa; localStorage.setItem('banco.pelleAccesa', this.accesa ? 'si' : 'no'); this.mostra() })
    $('bAdattaCursori').addEventListener('click', () => void this.adatta('cursori'))
    $('bAdattaPezzi').addEventListener('click', () => void this.adatta('pezzi'))
    $('bContieni').addEventListener('click', () => void this.contieni(true))
    for (const id of ['ricettePelle', 'cursoriPelle']) {
      // trascinando la pelle si muove dal vivo (senza il disegno); al rilascio torna nel disegno e si salva
      $(id).addEventListener('input', (e) => { const el = e.target as HTMLInputElement; if (!this.cambia(el)) return; this.st!.corr = null; this.disegna() })
      $(id).addEventListener('change', (e) => { if (this.cambia(e.target as HTMLInputElement)) void this.contieni(false) })
    }
  }

  set attivo (on: boolean) { this.attivoOra = on; this.mostra() }

  /** Il modello aperto o la catena cambiata: approvato il manichino, la pelle si adatta da sola se manca. */
  async aggiorna (codice: string | null, c: StatoCatena[]) {
    if (codice !== this.codice) { this.codice = codice; this.svuota() }
    const s = stato(c, 'pelle'); this.aperta = !!s && s.stato !== 'cancello'
    if (!codice || !s || this.occupato) { this.scrivi(); return }
    if (s.stato === 'cancello') { this.svuota(); return }
    const p = await this.carica(); if (!p || codice !== this.codice) return
    if (!await this.scheletro(codice)) return
    if (s.stato === 'fatto') { await this.leggi(codice); return }
    this.st = null; this.letta = null
    await this.adatta('cursori', true)
  }

  private async carica (): Promise<Pelle | null> {
    if (this.pelle) return this.pelle
    this.caricando ??= (async () => {
      try { const r = await fetch('corpi/pelle-mh-donna.json'); this.pelle = leggiPelle(await r.json()); this.ricette(); return this.pelle } catch (e) { this.avvisa(`La pelle anatomica non si riesce a leggere: ${(e as Error).message}`); return null } finally { this.caricando = null }
    })()
    return this.caricando
  }

  private async scheletro (codice: string) {
    const sk = await this.chiama(() => window.banco.azione<{ dati: Scheletro }>('banco.leggi', { codice, voce: 'scheletro' }))
    if (!sk || codice !== this.codice) return false
    this.M = Object.fromEntries(Object.entries(sk.dati.punti).map(([k, p]) => [k, p.xyz])) as Record<string, Xyz>
    return true
  }

  private async leggi (codice: string) {
    const v = await this.chiama(() => window.banco.azione<{ firma: string; dati: PelleSalvata }>('banco.leggi', { codice, voce: 'pelle' }))
    if (!v || codice !== this.codice || v.firma === this.letta) return
    if (v.dati.vertici !== this.pelle?.n) { this.avvisa('La pelle salvata non torna con quella del programma: rifai l\'adattamento.'); return }
    this.st = pelleDaTesto(v.dati); this.esito = v.dati.esito; this.letta = v.firma; this.valori(); this.disegna()
  }

  /** ⚖ Adatta coi cursori (o per pezzi), poi tieni nel disegno, poi salva. */
  private async adatta (come: 'cursori' | 'pezzi', daSolo = false) {
    const p = this.pelle, M = this.M, codice = this.codice; if (!p || !M || !codice || this.occupato) return
    this.occupato = true
    try {
      const TM = this.vista.triangoli
      const st = await this.conAttesa(come === 'cursori' ? 'Adatto la pelle al modello coi cursori…' : 'Adatto la pelle al modello pezzo per pezzo…', () => {
        if (come === 'cursori') return adattaCursori(p, M, statoVuoto(), TM).stato
        const s: StatoPelle = { cur: { ...this.st?.cur }, ric: { ...this.st?.ric }, adatta: {}, corr: null }
        s.adatta = Object.fromEntries(Object.entries(adattaPelle(p, M, s, TM)).map(([g, x]) => [g, { f: x.f, sposta: x.sposta ?? null }])); return s
      })
      if (codice !== this.codice) return
      this.st = st; this.valori()
    } finally { this.occupato = false }
    await this.contieni(!daSolo)
  }

  /** ⛶ Tieni nel disegno (Nico 20/12 01:44: la pelle non esce MAI dal disegno), poi salva. */
  private async contieni (avvisa: boolean) {
    const p = this.pelle, M = this.M, codice = this.codice, st = this.st; if (!p || !M || !codice || !st || this.occupato) return
    this.occupato = true
    try {
      const e = await this.conAttesa('Tengo la pelle nel disegno…', () => contieniPelle(p, M, st, this.vista.triangoli))
      if (codice !== this.codice || st !== this.st) return
      st.corr = e.corr; this.esito = { fuoriPrima: e.primaFuori, fuoriDopo: e.dopoFuori, punti: e.punti }; this.disegna()
      const r = await this.chiama(() => window.banco.azione<{ voce: VoceSalvata; catena: StatoCatena[] }>('banco.pelle', { codice, pelle: pelleInTesto(PELLE_DONNA, p.n, st, CONTIENI, this.esito) }), 'Salvo la pelle…')
      if (!r || codice !== this.codice) return
      this.letta = r.voce.firma
      if (avvisa) this.avvisa(`Pelle nel disegno: punti fuori ${num(100 * e.primaFuori / e.punti, 1)}% → ${num(100 * e.dopoFuori / e.punti, 1)}%.`, true)
      this.suCatena(r.catena)
    } finally { this.occupato = false }
  }

  /** Un cursore o una ricetta mossi: il valore entra nello stato (true se c'era da cambiare). */
  private cambia (el: HTMLInputElement): boolean {
    const st = this.st; if (!st || this.occupato || (!el.dataset.cursore && !el.dataset.ricetta)) return false
    const v = +el.value; if (el.dataset.cursore) st.cur[el.dataset.cursore] = v; else st.ric[el.dataset.ricetta!] = v
    const out = el.parentElement?.querySelector('span'); if (out) out.textContent = num(v, 2)
    return true
  }

  private svuota () {
    this.st = null; this.M = null; this.letta = null; this.esito = null
    if (this.maglia) { this.maglia.geometry.dispose(); this.vista.scena.remove(this.maglia); this.maglia = null }
    this.scrivi(); this.vista.segnaSporco()
  }

  private disegna () {
    const p = this.pelle, M = this.M, st = this.st; if (!p || !M || !st) return
    const { pos, nor } = posaPelle(p, M, st)
    if (!this.maglia) {
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); geo.setIndex(new THREE.BufferAttribute(p.idx, 1))
      this.maglia = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0xd9a38a, roughness: 0.75, transparent: true, opacity: 0.55, depthWrite: false, side: THREE.DoubleSide }))
      this.maglia.name = 'pelle'; this.maglia.renderOrder = 950; this.maglia.raycast = () => {}; this.vista.scena.add(this.maglia)
    } else {
      const g = this.maglia.geometry; (g.getAttribute('position') as THREE.BufferAttribute).copyArray(pos).needsUpdate = true; (g.getAttribute('normal') as THREE.BufferAttribute).copyArray(nor).needsUpdate = true; g.computeBoundingSphere()
    }
    this.mostra(); this.scrivi()
  }

  private mostra () {
    if (this.maglia) this.maglia.visible = this.attivoOra && this.accesa
    this.$('bPelle').classList.toggle('forte', this.accesa); this.vista.segnaSporco()
  }

  /** I cursori delle ricette e quelli di base (questi in un riquadro chiuso), una volta per pelle. */
  private ricette () {
    const p = this.pelle; if (!p) return
    const riga = (dato: 'ricetta' | 'cursore', k: string, fermo: boolean) => {
      const l = document.createElement('label'), i = document.createElement('input'), s = document.createElement('span')
      l.className = 'cursore'; l.append(nome(k) + ' '); i.type = 'range'; i.min = '-1.5'; i.max = '1.5'; i.step = '0.05'; i.value = '0'; i.dataset[dato] = k
      if (fermo) { i.disabled = true; l.title = 'Le lunghezze le dà lo scheletro del modello' }
      s.textContent = '0'; l.append(i, s); return l
    }
    this.$('ricettePelle').replaceChildren(...Object.keys(p.ricette).map((k) => riga('ricetta', k, false)))
    this.$('cursoriPelle').replaceChildren(...p.cursori.map((k) => riga('cursore', k, CURSORI_FERMI.includes(k))))
  }

  /** I cursori mostrano lo stato della pelle. */
  private valori () {
    const st = this.st; if (!st) return
    for (const i of this.$('ricettePelle').querySelectorAll<HTMLInputElement>('input')) { const v = st.ric[i.dataset.ricetta!] ?? 0; i.value = String(v); i.nextElementSibling!.textContent = num(v, 2) }
    for (const i of this.$('cursoriPelle').querySelectorAll<HTMLInputElement>('input')) { const v = st.cur[i.dataset.cursore!] ?? 0; i.value = String(v); i.nextElementSibling!.textContent = num(v, 2) }
  }

  private scrivi () {
    const e = this.esito, pronti = this.aperta && !!this.st
    this.$('infoPelle').textContent = !this.aperta ? 'La pelle si apre con «✓ Approva il manichino» (fase Punti).'
      : !this.st ? 'Adatto la pelle al modello…'
        : e ? `Pelle nel disegno: punti fuori ${num(100 * e.fuoriPrima / Math.max(1, e.punti), 1)}% → ${num(100 * e.fuoriDopo / Math.max(1, e.punti), 1)}%. Ricette e cursori la cambiano; al rilascio torna nel disegno.` : 'Pelle adattata.'
    for (const id of ['bAdattaCursori', 'bAdattaPezzi', 'bContieni']) (this.$(id) as HTMLButtonElement).disabled = !pronti
    for (const id of ['ricettePelle', 'cursoriPelle']) for (const i of this.$(id).querySelectorAll<HTMLInputElement>('input')) if (!CURSORI_FERMI.includes(i.dataset.cursore ?? '')) i.disabled = !pronti
  }
}
