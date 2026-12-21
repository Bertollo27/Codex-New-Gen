// LO SPEZZATO nella fase «1 · Punti» (cantiere: Nico 19/12 19:29-19:36, cancelli 20/12 05:06): con lo scheletro ufficiale
// il programma monta da solo la bambola DENTRO il modello (voce «spezzato»), qui la si vede (👁 Spezzato) e Nico approva
// il manichino (✓ Approva il manichino), che apre strati, gusci e pelle. Nessun conto qui: lo spezzato lo calcola il
// programma, la pagina mette ogni pezzo con la matrice salvata.
import * as THREE from 'three'
import type { Rif } from '../bambola/rif.ts'
import type { Spezzato } from '../bambola/spezzato.ts'
import type { StatoCatena, VoceSalvata } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'
import type { Vista3d } from './vista3d.ts'

type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>
const stato = (c: StatoCatena[], v: string) => c.find((x) => x.voce === v)

export class PannelloSpezzato {
  suCatena: (c: StatoCatena[]) => void = () => {}
  /** la bambola del modello già letta (dal pannello della bambola) */
  rif: () => Rif | null = () => null
  private codice: string | null = null
  private mostrato: string | null = null   // firma dello spezzato disegnato
  private occupato = false
  private acceso = localStorage.getItem('banco.spezzatoAcceso') !== 'no'
  private gruppo = new THREE.Group()
  private vista: Vista3d; private chiama: Chiama; private $: (id: string) => HTMLElement; private avvisa: (t: string, info?: boolean) => void

  constructor (vista: Vista3d, chiama: Chiama, $: (id: string) => HTMLElement, avvisa: (t: string, info?: boolean) => void) {
    this.vista = vista; this.chiama = chiama; this.$ = $; this.avvisa = avvisa
    this.gruppo.name = 'spezzato'; vista.scena.add(this.gruppo)
    $('bSpezzato').addEventListener('click', () => { this.acceso = !this.acceso; localStorage.setItem('banco.spezzatoAcceso', this.acceso ? 'si' : 'no'); this.disegnaStato() })
    $('bManichino').addEventListener('click', () => void this.approva())
    this.disegnaStato()
  }

  set visibile (v: boolean) { this.gruppo.visible = v; this.vista.segnaSporco() }

  /** Il modello aperto o la catena cambiata: se il cancello è aperto e lo spezzato manca o è da rifare, il programma lo monta. */
  async aggiorna (codice: string | null, c: StatoCatena[]) {
    if (codice !== this.codice) { this.codice = codice; this.mostrato = null; this.svuota() }
    this.scrivi(c)
    const s = stato(c, 'spezzato'); if (!codice || !s || this.occupato) return
    if (s.stato === 'fatto') { await this.leggi(codice); return }
    this.svuota(); this.mostrato = null
    if (s.stato === 'cancello' || !this.rif()) return
    this.occupato = true
    let r: { voce: VoceSalvata; catena: StatoCatena[] } | null
    try { r = await this.chiama(() => window.banco.azione<{ voce: VoceSalvata; catena: StatoCatena[] }>('banco.spezzato', { codice }), 'Monto la bambola dentro il modello…') } finally { this.occupato = false }
    if (r && codice === this.codice) this.suCatena(r.catena)   // la catena nuova torna qui e lo spezzato si legge
  }

  private async leggi (codice: string) {
    const v = await this.chiama(() => window.banco.azione<{ firma: string; dati: Spezzato }>('banco.leggi', { codice, voce: 'spezzato' }))
    const r = this.rif(); if (!v || !r || codice !== this.codice) return
    const chi = `${v.firma}·${r.codice}-v${r.versione}`; if (chi === this.mostrato) return
    this.mostrato = chi; this.costruisci(r, v.dati)
  }

  private svuota () { for (const o of this.gruppo.children) o.traverse((m) => { const me = m as THREE.Mesh; if (me.isMesh) me.geometry.dispose() }); this.gruppo.clear(); this.vista.segnaSporco() }

  /** Ogni gruppo della bambola con la sua matrice: perno nel mondo · rotazione · scala · (dal perno a riposo). */
  private costruisci (r: Rif, s: Spezzato) {
    this.svuota()
    // dentro il modello: si vede attraverso (come ai raggi X), sotto le linee dello scheletro
    const mat = new THREE.MeshStandardMaterial({ color: 0x4fb3c8, roughness: 0.6, transparent: true, opacity: 0.4, depthWrite: false, depthTest: false })
    for (const [g, x] of Object.entries(s.gruppi)) {
      const o = new THREE.Group(); o.name = g; o.matrixAutoUpdate = false
      const S = new THREE.Matrix4().setFromMatrix3(new THREE.Matrix3().fromArray(x.S).transpose())
      o.matrix.compose(new THREE.Vector3().fromArray(x.pos), new THREE.Quaternion().fromArray(x.q), new THREE.Vector3(1, 1, 1)).multiply(S).multiply(new THREE.Matrix4().makeTranslation(-r.gruppi[g].perno[0], -r.gruppi[g].perno[1], -r.gruppi[g].perno[2]))
      for (const p of r.pezzi.filter((p) => p.gruppo === g)) {
        const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(p.pos, 3)); geo.setIndex(new THREE.BufferAttribute(p.idx, 1)); geo.computeVertexNormals()
        const m = new THREE.Mesh(geo, mat); m.raycast = () => {}; m.renderOrder = 5; o.add(m)
      }
      this.gruppo.add(o)
    }
    this.disegnaStato()
  }

  private scrivi (c: StatoCatena[]) {
    const s = stato(c, 'spezzato'), a = stato(c, 'strati')
    this.$('infoSpezzato').textContent = !s ? '' : s.stato === 'fatto' ? (a?.stato === 'cancello' ? 'Bambola montata dentro il modello. Controllala e approva il manichino: si aprono strati, gusci e pelle.' : '✓ Manichino approvato.')
      : s.stato === 'cancello' ? 'Lo spezzato parte da solo quando lo scheletro è ufficiale.' : !this.rif() ? 'Serve una bambola.' : 'Monto la bambola dentro il modello…'
    ;(this.$('bManichino') as HTMLButtonElement).disabled = s?.stato !== 'fatto' || a?.stato !== 'cancello'
  }

  private disegnaStato () {
    this.$('bSpezzato').classList.toggle('forte', this.acceso)
    for (const o of this.gruppo.children) o.visible = this.acceso
    this.vista.segnaSporco()
  }

  private async approva () {
    const codice = this.codice; if (!codice) return
    const c = await this.chiama(() => window.banco.azione<StatoCatena[]>('banco.approva', { codice, approvazione: 'manichino' }))
    if (!c || codice !== this.codice) return
    this.suCatena(c); this.avvisa('Manichino approvato: si aprono strati, gusci e pelle. Un ritocco dello scheletro lo riporta da approvare.', true)
  }
}
