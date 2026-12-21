// LA BAMBOLA nella fase «1 · Punti» (cantiere: bambola comparativa, Nico 19/12 15:08; donna o uomo, 20/12 01:42). Si
// sceglie la bambola del modello fra quelle portate nel Banco (voce «bambola»), e la si vede accanto al modello nella
// stessa posa del suo scheletro: ogni pezzo girato sul suo osso, i giunti attaccati. Si rimette in posa a ogni ritocco.
import * as THREE from 'three'
import { ditaDaiPunti, puntiManoRif, qManoDaiPunti, stimaMano } from '../bambola/mano.ts'
import { aMondo, leggiRif, posaDaScheletro, puntiBambola, PUNTO_GRUPPO, trasformi, type Rif, type Xyz } from '../bambola/rif.ts'
import type { RigaRiferimento } from '../bambola/riferimenti.ts'
import type { StatoCatena } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'
import { OSSA } from '../scheletro/triangola.ts'
import type { Vista3d } from './vista3d.ts'

type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>

export class PannelloBambola {
  suCatena: (c: StatoCatena[]) => void = () => {}
  /** la bambola del modello è stata letta (lo spezzato può partire) */
  suLetta: () => void = () => {}
  private codice: string | null = null
  private rif: Rif | null = null
  private riposo: Record<string, Xyz> = {}
  private chiave: string | null = null
  private punti: Record<string, Xyz> | null = null
  private daInquadrare = false   // la prima volta che la bambola si vede accanto a un modello, la camera abbraccia tutti e due
  private accanto = localStorage.getItem('banco.bambolaAccanto') !== 'no'
  private gruppo = new THREE.Group()
  private vista: Vista3d; private chiama: Chiama; private $: (id: string) => HTMLElement; private avvisa: (t: string, info?: boolean) => void

  constructor (vista: Vista3d, chiama: Chiama, $: (id: string) => HTMLElement, avvisa: (t: string, info?: boolean) => void) {
    this.vista = vista; this.chiama = chiama; this.$ = $; this.avvisa = avvisa
    this.gruppo.name = 'bambola'; vista.scena.add(this.gruppo)
    $('bPortaBambola').addEventListener('click', () => void this.porta())
    $('bAccanto').addEventListener('click', () => { this.accanto = !this.accanto; localStorage.setItem('banco.bambolaAccanto', this.accanto ? 'si' : 'no'); this.disegna() })
    ;($('sceltaBambola') as HTMLSelectElement).addEventListener('change', (e) => void this.scegli((e.target as HTMLSelectElement).value))
  }

  /** La bambola si vede solo nella fase Punti. */
  set visibile (v: boolean) { this.gruppo.visible = v; this.vista.segnaSporco(); if (v) this.disegna() }

  /** Il modello aperto: la sua bambola (voce «bambola»), o la prima del Banco, che diventa la sua. */
  async carica (codice: string, c: StatoCatena[]) {
    this.codice = codice; this.rif = null; this.chiave = null; this.gruppo.clear(); this.daInquadrare = true
    const elenco = await this.chiama(() => window.banco.azione<RigaRiferimento[]>('banco.riferimenti')) ?? []
    if (codice !== this.codice) return
    let scelta: string | null = null
    if (c.find((x) => x.voce === 'bambola')?.stato !== 'manca') {
      const v = await this.chiama(() => window.banco.azione<{ dati: { rif: string } }>('banco.leggi', { codice, voce: 'bambola' }))
      scelta = v?.dati.rif ?? null
    }
    if (codice !== this.codice) return
    this.elenco(elenco, scelta)
    if (!scelta && elenco.length) { await this.scegli(elenco[0].chiave); return }
    if (scelta) await this.mostra(scelta)
    else this.info('Nessuna bambola nel Banco: portane una con «📥 Porta una bambola…» (file rif-*.json).')
  }

  private elenco (righe: RigaRiferimento[], scelta: string | null) {
    const sel = this.$('sceltaBambola') as HTMLSelectElement
    sel.replaceChildren(...righe.map((r) => { const o = document.createElement('option'); o.value = r.chiave; o.textContent = `${r.nome} (${r.codice} v${r.versione}, ${r.altezza.toLocaleString('it')} m)`; return o }))
    if (scelta && !righe.some((r) => r.chiave === scelta)) { const o = document.createElement('option'); o.value = scelta; o.textContent = `${scelta} (non più nel Banco)`; sel.append(o) }
    sel.value = scelta ?? righe[0]?.chiave ?? ''; sel.disabled = !righe.length
  }

  private info (t: string) { this.$('infoBambola').textContent = t }

  /** La bambola del modello: voce «bambola» nel fascicolo, poi la si legge e la si mette accanto. */
  private async scegli (chiave: string) {
    const codice = this.codice; if (!codice) return
    const r = await this.chiama(() => window.banco.azione('banco.bambola', { codice, rif: chiave }))
    if (!r || codice !== this.codice) return
    const c = await this.chiama(() => window.banco.azione<StatoCatena[]>('banco.catena', { codice }))
    if (c) this.suCatena(c)
    ;(this.$('sceltaBambola') as HTMLSelectElement).value = chiave
    await this.mostra(chiave)
  }

  private async mostra (chiave: string) {
    const codice = this.codice
    const f = await this.chiama(() => window.banco.azione<{ testo: string }>('banco.riferimento', { rif: chiave }), 'Leggo la bambola…')
    if (!f || codice !== this.codice) return
    try { this.rif = leggiRif(JSON.parse(f.testo)) } catch (e) { this.avvisa((e as Error).message); return }
    this.chiave = chiave; this.riposo = puntiBambola(this.rif); this.costruisci(); this.disegna(); this.suLetta()
    this.info(`${this.rif.nome}: ${this.rif.pezzi.length} pezzi, ${Object.keys(this.rif.gruppi).length} gruppi rigidi, alta ${this.rif.altezza.toLocaleString('it')} m.`)
  }

  private async porta () {
    const r = await this.chiama(() => window.banco.portaBambola(), 'Controllo la bambola…')
    if (!r) return
    this.avvisa(`Bambola ${r.nome} (${r.codice} v${r.versione}) nel Banco.`, true)
    if (this.codice) {
      const elenco = await this.chiama(() => window.banco.azione<RigaRiferimento[]>('banco.riferimenti')) ?? []
      this.elenco(elenco, this.chiave)
      if (!this.chiave) await this.scegli(r.chiave)
    }
  }

  /** La bambola del modello già letta, se c'è. */
  get caricata () { return this.rif }

  /** La bambola del modello a riposo (per «✋ Segna a mano»), se c'è. */
  riferimento () { return this.rif && this.chiave ? { chiave: this.chiave, punti: this.riposo } : null }

  /** La mano (l = '_S' o '_D') della bambola portata sullo scheletro del modello, o null (manca la bambola o il polso). */
  mano (l: string, punti: Record<string, Xyz>) { return this.rif ? stimaMano(this.rif, this.riposo, punti, l) : null }

  /** I punti dello scheletro (o null): la bambola si rimette in posa. */
  posa (punti: Record<string, Xyz> | null) { this.punti = punti; this.disegna() }

  private costruisci () {
    this.gruppo.clear(); const r = this.rif; if (!r) return
    const mat = new THREE.MeshStandardMaterial({ color: 0xe0793a, roughness: 0.7, transparent: true, opacity: 0.45, depthWrite: false })
    const corpo = new THREE.Group(); corpo.name = 'corpo'; this.gruppo.add(corpo)
    for (const [g, x] of Object.entries(r.gruppi)) {
      const o = new THREE.Group(); o.name = g
      for (const p of r.pezzi.filter((p) => p.gruppo === g)) {
        const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(p.pos, 3)); geo.setIndex(new THREE.BufferAttribute(p.idx, 1)); geo.computeVertexNormals()
        const m = new THREE.Mesh(geo, mat); m.name = p.nome; m.position.set(-x.perno[0], -x.perno[1], -x.perno[2]); m.raycast = () => {}; o.add(m)
      }
      corpo.add(o)
    }
    const ossa = new THREE.Group(); ossa.name = 'ossa'; this.gruppo.add(ossa)
  }

  private disegna () {
    const r = this.rif, corpo = this.gruppo.getObjectByName('corpo'), ossa = this.gruppo.getObjectByName('ossa')
    this.$('bAccanto').classList.toggle('forte', this.accanto)
    if (!r || !corpo || !ossa) return
    corpo.visible = ossa.visible = this.accanto; this.vista.segnaSporco()
    if (!this.accanto) return
    // la posa dello scheletro (servono anche e spalle; senza, a riposo)
    const M = this.punti && ['anca_S', 'anca_D', 'spalla_S', 'spalla_D'].every((k) => this.punti![k]) ? this.punti : null
    const q = posaDaScheletro(r, this.riposo, M), H: Record<string, Record<string, Xyz> | null> = {}
    // la mano: se lo scheletro ha i punti della mano, il palmo si gira sui suoi punti
    for (const l of ['_S', '_D']) { H[l] = M ? puntiManoRif(r, l) : null; const qm = M && H[l] && qManoDaiPunti(H[l]!, M, l); if (qm) q['mano' + l] = qm }
    const T = trasformi(r, q)
    for (const o of corpo.children) {
      o.position.copy(T[o.name].pos); o.quaternion.copy(T[o.name].q)
      const x = r.gruppi[o.name]; for (const m of o.children) { m.position.set(-x.perno[0], -x.perno[1], -x.perno[2]); m.quaternion.identity() }
    }
    // le dita sui punti della mano: i punti del modello si riportano nella mano della bambola (dal palmo, in scala)
    for (const l of ['_S', '_D']) {
      const h = H[l], g = corpo.getObjectByName('mano' + l), pm = M?.['palmo' + l], nm = M?.['nocca_medio' + l]
      if (!M || !h || !g || !pm || !nm || !h['palmo' + l] || !h['nocca_medio' + l]) continue
      const qi = T['mano' + l].q.clone().invert(), V = (a: Xyz) => new THREE.Vector3().fromArray(a)
      const s = V(nm).distanceTo(V(pm)) / Math.max(1e-6, V(h['nocca_medio' + l]).distanceTo(V(h['palmo' + l])))
      const F = ditaDaiPunti(r, l, M, (X) => V(X).sub(V(pm)).applyQuaternion(qi).multiplyScalar(1 / s).add(V(h['palmo' + l])))
      for (const m of g.children) { const f = F[m.name]; if (f) { m.quaternion.copy(f.q); m.position.copy(f.p) } }
    }
    const P = Object.fromEntries(Object.entries(this.riposo).map(([k, v]) => [k, aMondo(r, T, PUNTO_GRUPPO[k], v).toArray() as Xyz]))
    for (const c of ossa.children) { const m = c as THREE.Mesh; m.geometry.dispose() }
    ossa.clear()
    const sfera = new THREE.SphereGeometry(0.014, 12, 8)
    for (const [k, v] of Object.entries(P)) { const m = new THREE.Mesh(sfera, new THREE.MeshBasicMaterial({ color: k.endsWith('_S') ? 0x2a9d8f : k.endsWith('_D') ? 0xe76f51 : 0xf2c14e })); m.position.fromArray(v); m.raycast = () => {}; ossa.add(m) }
    const pos: number[] = []; for (const [a, b] of OSSA) if (P[a] && P[b]) pos.push(...P[a], ...P[b])
    const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); ossa.add(new THREE.LineSegments(lg, new THREE.LineBasicMaterial({ color: 0x00c8ff })))
    // accanto al modello (a destra guardandolo di fronte), piedi alla sua quota, stessa profondità
    this.gruppo.position.set(0, 0, 0); this.gruppo.updateMatrixWorld(true)
    const bm = this.vista.box, bb = new THREE.Box3().setFromObject(corpo)
    if (!bm.isEmpty()) this.gruppo.position.set(bm.max.x + 0.25 - bb.min.x, bm.min.y - bb.min.y, (bm.min.z + bm.max.z) / 2 - (bb.min.z + bb.max.z) / 2)
    if (this.daInquadrare && this.gruppo.visible && !bm.isEmpty()) {
      this.daInquadrare = false; this.gruppo.updateMatrixWorld(true)
      this.vista.inquadra(bm.clone().union(new THREE.Box3().setFromObject(corpo)))
    }
  }
}
