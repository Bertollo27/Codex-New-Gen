// «✋ SEGNA A MANO» nella vista (cantiere: Nico 21/12 01:14, la foto a parte era «atroce»): una barretta in alto dice
// quale punto cliccare; trascinare gira il modello, un clic fermo mette il punto al centro del volume lungo il raggio.
// ↶ Indietro, Salta questo, ✓ Fatto (quando sommità della testa e anche ci sono), ✕ esce senza cambiare niente.
// I conti (ordine dei punti, bambola portata sui clic) stanno in src/scheletro/segnati.ts; il salvataggio nel programma.
import * as THREE from 'three'
import type { Xyz } from '../scheletro/forme.ts'
import { OBBLIGATI, prossimo, stimaDaiSegnati, type PuntoSegnato } from '../scheletro/segnati.ts'
import { NOMI } from './scheletro.ts'
import type { Vista3d } from './vista3d.ts'

/** i punti di superficie non si riportano al centro del volume */
const DI_SUPERFICIE = /^(naso|cima|punta_)/
const NOMI_SEGNA: Record<string, string> = { cima: 'sommità della testa', naso: 'naso (centro del viso)' }

/** Il nome da leggere nella barretta: il lato è quello del modello, che guarda verso chi lo segna. */
export function nomeSegna (k: string): string {
  const n = NOMI_SEGNA[k] ?? (NOMI[k] ?? k).replace(/ (sx|dx)$/, '')
  return k.endsWith('_S') ? `${n} SINISTRO del modello (se ti guarda, sta alla tua destra)` : k.endsWith('_D') ? `${n} DESTRO del modello (se ti guarda, sta alla tua sinistra)` : n
}

interface Vivo { fatti: Record<string, Xyz>; saltati: Set<string>; storia: string[]; msg: string }

export class SegnaAMano {
  /** la bambola del modello a riposo (chiave e punti), se c'è: stima i punti non segnati */
  riposo: () => { chiave: string; punti: Record<string, Xyz> } | null = () => null
  /** i punti finiti: il programma li salva come scheletro del modello */
  suFine: (punti: Record<string, PuntoSegnato>, base: number, bambola: string | null) => Promise<void> = async () => {}
  /** si apre o si chiude (la pagina spegne lo scheletro e i suoi tasti mentre si segna) */
  suStato: (aperto: boolean) => void = () => {}
  private vivo: Vivo | null = null
  private segni = new THREE.Group()
  private vista: Vista3d; private $: (id: string) => HTMLElement

  constructor (vista: Vista3d, $: (id: string) => HTMLElement) {
    this.vista = vista; this.$ = $
    this.segni.renderOrder = 1002; vista.scena.add(this.segni)
    $('bSegnaIndietro').addEventListener('click', () => this.indietro())
    $('bSegnaSalta').addEventListener('click', () => this.salta())
    $('bSegnaFatto').addEventListener('click', () => void this.fine())
    $('bSegnaChiudi').addEventListener('click', () => this.chiudi())
    document.addEventListener('keydown', (e) => {
      if (!this.vivo || /INPUT|TEXTAREA|SELECT/.test((document.activeElement as HTMLElement)?.tagName ?? '')) return
      if (e.key === 'Escape') this.chiudi()
      else if (e.key === 'Backspace' || (e.key === 'z' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); this.indietro() }
    })
  }

  get aperto () { return !!this.vivo }

  apri (msg = '') {
    this.vivo = { fatti: {}, saltati: new Set(), storia: [], msg }
    this.vista.segnando = (x, y) => this.clic(x, y)
    this.$('segnaVista').hidden = false; this.suStato(true); this.disegna()
  }

  chiudi () {
    if (!this.vivo) return
    this.vivo = null; this.vista.segnando = null; this.disegnaVuoto(); this.vista.segnaSporco()
    this.$('segnaVista').hidden = true; this.suStato(false)
  }

  /** Il punto al centro del volume sotto il clic; se il clic sfiora il bordo, si cerca poco più in là. */
  private clic (x: number, y: number) {
    const V = this.vivo, k = V && prossimo(V.fatti, V.saltati); if (!V || !k) return
    let X: Xyz | null = null
    for (let d = 0; d <= 0.04 && !X; d += 0.008) for (const [dx, dy] of d ? [[0, d], [0, -d], [d, 0], [-d, 0]] : [[0, 0]]) { X = this.vista.centroLungoRaggio(x + dx, y + dy); if (X) break }
    if (!X) { V.msg = 'Lì non c\'è il modello: clicca sul corpo.'; this.disegna(); return }
    V.fatti[k] = X; V.storia.push(k); this.disegna()
  }

  private indietro () {
    const V = this.vivo, k = V?.storia.pop(); if (!V || !k) return
    if (k in V.fatti) delete V.fatti[k]; else V.saltati.delete(k)
    this.disegna()
  }

  private salta () { const V = this.vivo, k = V && prossimo(V.fatti, V.saltati); if (V && k && !OBBLIGATI.includes(k)) { V.saltati.add(k); V.storia.push(k); this.disegna() } }

  private async fine () {
    const V = this.vivo; if (!V || OBBLIGATI.some((k) => !V.fatti[k])) return
    const r = this.riposo(), st = stimaDaiSegnati(V.fatti, r?.punti ?? null), base = this.vista.angolo()
    // i punti stimati dalla bambola vanno al centro del volume lungo il raggio, se lì c'è il modello e non è lontano
    for (const k of st.stimati) {
      if (DI_SUPERFICIE.test(k)) continue
      const p = st.punti[k], Y = this.vista.centroLungoRaggio(...this.vista.proietta(p.xyz))
      if (Y && Math.hypot(Y[0] - p.xyz[0], Y[1] - p.xyz[1], Y[2] - p.xyz[2]) < 0.25 * st.scala) p.xyz = Y.map((v) => +v.toFixed(4)) as Xyz
    }
    this.chiudi()
    await this.suFine(st.punti, base, r?.chiave ?? null)
  }

  private disegnaVuoto () { for (const m of this.segni.children) { const me = m as THREE.Mesh; me.geometry.dispose(); (me.material as THREE.Material).dispose() } this.segni.clear() }

  private disegna () {
    const V = this.vivo; if (!V) return
    this.disegnaVuoto()
    const b = this.vista.box, raggio = b.isEmpty() ? 0.015 : (b.max.y - b.min.y) * 0.009
    for (const [k, X] of Object.entries(V.fatti)) {
      const m = new THREE.Mesh(new THREE.SphereGeometry(raggio, 16, 12), new THREE.MeshBasicMaterial({ color: k.endsWith('_S') ? 0x2a9d8f : k.endsWith('_D') ? 0xe76f51 : 0xf2c14e, depthTest: false, transparent: true }))
      m.position.fromArray(X); m.renderOrder = 1002; m.raycast = () => {}; this.segni.add(m)
    }
    const k = prossimo(V.fatti, V.saltati), mancano = OBBLIGATI.filter((x) => !V.fatti[x]).length
    const msg = this.$('segnaMsg'); msg.replaceChildren()
    if (V.msg) msg.append(V.msg + ' ')
    if (k) { const b = document.createElement('b'); b.textContent = nomeSegna(k); msg.append('Clic sul modello: ', b, '. Trascina per girare.') } else msg.append('Tutti i punti segnati.')
    if (!mancano) msg.append(' «✓ Fatto» quando vuoi.')
    ;(this.$('bSegnaSalta') as HTMLButtonElement).disabled = !k || OBBLIGATI.includes(k)
    ;(this.$('bSegnaFatto') as HTMLButtonElement).disabled = mancano > 0
    ;(this.$('bSegnaIndietro') as HTMLButtonElement).disabled = !V.storia.length
    V.msg = ''; this.vista.segnaSporco()
  }
}
