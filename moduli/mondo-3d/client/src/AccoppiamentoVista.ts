// LA VISTA 3D DELL'ACCOPPIAMENTO: disegna il modello ad argilla, i punti e le ossa dello scheletro, e raccoglie i gesti.
// Non decide niente: il punto dal clic, il centro del volume e ogni spostamento li calcola il back (o la sua simulazione);
// qui arrivano già pronti. Assi del modello: y in alto (glTF), il personaggio guarda verso +z.
// Scelte di Nico tenute dalla demo del Banco: argilla di base, pallini a grandezza fissa sullo schermo (il punto scelto
// magenta e più grande), linee e punti sempre tutti, maniglia sul punto scelto, telecamera WASD (Q/E gira, R/F su e giù),
// rotella più veloce, disegno solo quando qualcosa cambia.

import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { TransformControls } from 'three/addons/controls/TransformControls.js'
import type { GeometriaModello, Scheletro, Terna } from '../../forme/accoppiamento.ts'

export interface Raggio { origine: Terna; verso: Terna }
type Vista = 'libera' | 'fronte' | 'lato' | 'alto'

export class AccoppiamentoVista {
  private scena = new THREE.Scene()
  private camera = new THREE.PerspectiveCamera(40, 1, 0.01, 200)
  private orto = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 200)
  private vista: Vista = 'libera'
  private disegno: THREE.WebGLRenderer
  private orbita: OrbitControls
  private gizmo: TransformControls
  private maniglia = new THREE.Object3D()
  private modello: THREE.Mesh | null = null
  private punti = new THREE.Group()
  private ossa = new THREE.Group()
  private segniNote = new THREE.Group()
  private scelto: string | null = null
  private osservatore: ResizeObserver
  private chiesto = false
  private tasti = new Set<string>()
  private premuto: { x: number; y: number } | null = null
  private trascino = false
  /** la scatola della vista ritagliata (fase Mani): fuori il modello non si disegna */
  private taglio: { centro: Terna; mezzo: number } | null = null
  private piani: THREE.Plane[] = []
  /** clic sul modello (senza trascinare): il raggio, per il back */
  onClic: (r: Raggio) => void = () => {}
  /** la maniglia si muove (gesto in corso) e si lascia (fine) */
  onManiglia: (xyz: Terna, fine: boolean) => void = () => {}

  constructor(private contenitore: HTMLElement) {
    this.disegno = new THREE.WebGLRenderer({ antialias: true })
    this.disegno.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    contenitore.appendChild(this.disegno.domElement)
    this.scena.background = new THREE.Color('#1b1715')
    this.scena.add(new THREE.HemisphereLight('#fff6e8', '#3a332c', 1.5))
    const luce = new THREE.DirectionalLight('#ffffff', 1.6)
    luce.position.set(2, 4, 5)
    this.scena.add(luce, this.punti, this.ossa, this.segniNote, this.maniglia)
    this.camera.position.set(0, 1, 4)
    this.orbita = new OrbitControls(this.camera, this.disegno.domElement)
    this.orbita.zoomSpeed = 2.5
    this.orbita.addEventListener('change', () => this.disegna())
    this.gizmo = new TransformControls(this.camera, this.disegno.domElement)
    this.gizmo.setMode('translate')
    this.gizmo.setSize(0.8)
    this.gizmo.addEventListener('dragging-changed', (e) => {
      this.orbita.enabled = !e.value
      this.trascino = !!e.value
      if (!e.value) this.onManiglia(this.maniglia.position.toArray().map((v) => +v.toFixed(4)) as Terna, true)
    })
    this.gizmo.addEventListener('objectChange', () => this.onManiglia(this.maniglia.position.toArray().map((v) => +v.toFixed(4)) as Terna, false))
    this.gizmo.addEventListener('change', () => this.disegna())
    this.scena.add(this.gizmo.getHelper())
    const tela = this.disegno.domElement
    tela.addEventListener('pointerdown', (e) => { this.premuto = { x: e.clientX, y: e.clientY } })
    tela.addEventListener('pointerup', (e) => {
      const p = this.premuto
      this.premuto = null
      if (!p || this.trascino || Math.hypot(e.clientX - p.x, e.clientY - p.y) > 4 || e.button !== 0) return
      this.onClic(this.raggio(e))
    })
    tela.tabIndex = 0
    tela.addEventListener('keydown', (e) => { if (/^[wasdqerf]$/i.test(e.key) && !e.ctrlKey && !e.metaKey) { this.tasti.add(e.key.toLowerCase()); this.muovi() } })
    tela.addEventListener('keyup', (e) => this.tasti.delete(e.key.toLowerCase()))
    tela.addEventListener('blur', () => this.tasti.clear())
    this.osservatore = new ResizeObserver(() => this.adatta())
    this.osservatore.observe(contenitore)
    this.adatta()
  }

  private get cam() { return this.vista === 'libera' ? this.camera : this.orto }

  private raggio(e: PointerEvent): Raggio {
    const r = this.disegno.domElement.getBoundingClientRect(), rc = new THREE.Raycaster()
    rc.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1), this.cam)
    return { origine: rc.ray.origin.toArray() as Terna, verso: rc.ray.direction.toArray() as Terna }
  }

  /** telecamera WASD (Nico 19/12): W/S avanti e indietro, A/D di lato, Q/E gira, R/F su e giù */
  private muovi() {
    if (!this.tasti.size || this.vista !== 'libera') return
    const passo = 0.025, c = this.camera, t = this.orbita.target, avanti = t.clone().sub(c.position).setY(0).normalize(), lato = new THREE.Vector3().crossVectors(avanti, c.up).normalize()
    const sp = new THREE.Vector3()
    if (this.tasti.has('w')) sp.addScaledVector(avanti, passo)
    if (this.tasti.has('s')) sp.addScaledVector(avanti, -passo)
    if (this.tasti.has('d')) sp.addScaledVector(lato, passo)
    if (this.tasti.has('a')) sp.addScaledVector(lato, -passo)
    if (this.tasti.has('r')) sp.y += passo
    if (this.tasti.has('f')) sp.y -= passo
    c.position.add(sp); t.add(sp)
    const giro = (this.tasti.has('q') ? 1 : 0) - (this.tasti.has('e') ? 1 : 0)
    if (giro) { const d = c.position.clone().sub(t).applyAxisAngle(new THREE.Vector3(0, 1, 0), giro * 0.03); c.position.copy(t).add(d) }
    this.orbita.update()
    this.disegna()
    requestAnimationFrame(() => this.muovi())
  }

  private adatta() {
    const w = Math.max(1, this.contenitore.clientWidth), h = Math.max(1, this.contenitore.clientHeight)
    this.disegno.setSize(w, h)
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
    this.inquadraOrto()
    this.disegna()
  }

  /** chiede un disegno: uno solo al prossimo fotogramma */
  disegna() {
    if (this.chiesto) return
    this.chiesto = true
    requestAnimationFrame(() => {
      this.chiesto = false
      this.pallineFisse()
      this.disegno.render(this.scena, this.cam)
    })
  }

  /** pallini a grandezza fissa sullo schermo (Nico 19/12 17:39): 7 px, il punto scelto 13 px */
  private pallineFisse() {
    const h = this.contenitore.clientHeight || 1, cam = this.cam
    for (const o of [...this.punti.children, ...this.segniNote.children]) {
      const px = o.userData.px as number
      const d = cam instanceof THREE.PerspectiveCamera ? o.position.distanceTo(cam.position) * 2 * Math.tan(cam.fov * Math.PI / 360) : (cam.top - cam.bottom) / cam.zoom
      o.scale.setScalar(px * d / h)
    }
  }

  /** il modello: solo forma, ad argilla */
  modelloDa(g: GeometriaModello) {
    if (this.modello) { this.scena.remove(this.modello); this.modello.geometry.dispose() }
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.BufferAttribute(g.pos, 3))
    geo.setIndex(new THREE.BufferAttribute(g.idx, 1))
    geo.computeVertexNormals()
    this.modello = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: '#b9b2a6', roughness: 0.9, side: THREE.DoubleSide, transparent: true, clippingPlanes: this.piani }))
    this.scena.add(this.modello)
    this.inquadra()
  }

  /** modello pieno o velato (per vedere i punti dentro) */
  velo(velato: boolean) {
    if (!this.modello) return
    const m = this.modello.material as THREE.MeshStandardMaterial
    m.opacity = velato ? 0.35 : 1
    m.depthWrite = !velato
    this.disegna()
  }

  inquadra() {
    if (!this.modello) return
    const b = new THREE.Box3().setFromObject(this.modello), c = b.getCenter(new THREE.Vector3()), r = b.getSize(new THREE.Vector3()).length() / 2
    this.orbita.target.copy(c)
    this.camera.position.copy(c).add(new THREE.Vector3(0.35, 0.15, 1).normalize().multiplyScalar(r / Math.sin(this.camera.fov * Math.PI / 360) * 0.9))
    this.orbita.update()
    this.inquadraOrto()
    this.disegna()
  }

  /** le viste della Verifica: Fronte, Lato sx, Alto (ortografiche) o libera */
  scegliVista(v: Vista) { this.vista = v; this.orbita.enabled = v === 'libera'; this.inquadraOrto(); this.gizmo.camera = this.cam; this.disegna() }

  private inquadraOrto() {
    if (!this.modello) return
    const b = this.taglio ? new THREE.Box3().setFromCenterAndSize(new THREE.Vector3(...this.taglio.centro), new THREE.Vector3().setScalar(this.taglio.mezzo * 2)) : new THREE.Box3().setFromObject(this.modello)
    const c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3())
    const w = this.contenitore.clientWidth || 1, h = this.contenitore.clientHeight || 1, a = w / h, m = Math.max(s.x, s.y, s.z) * 0.6
    Object.assign(this.orto, { left: -m * a, right: m * a, top: m, bottom: -m })
    const d = m * 4
    if (this.vista === 'fronte') { this.orto.position.set(c.x, c.y, c.z + d); this.orto.up.set(0, 1, 0) }
    else if (this.vista === 'lato') { this.orto.position.set(c.x + d, c.y, c.z); this.orto.up.set(0, 1, 0) } // lato sinistro del personaggio = +x
    else if (this.vista === 'alto') { this.orto.position.set(c.x, c.y + d, c.z); this.orto.up.set(0, 0, -1) }
    this.orto.lookAt(c)
    this.orto.updateProjectionMatrix()
  }

  /** lo scheletro: punti e ossa, il punto scelto con la maniglia */
  scheletroDa(sk: Scheletro | null, scelto: string | null, visibile: boolean) {
    this.punti.clear(); this.ossa.clear(); this.scelto = scelto
    if (sk && visibile) {
      const palla = new THREE.SphereGeometry(0.5, 16, 10)
      for (const [k, x] of Object.entries(sk.punti)) {
        const sc = k === scelto
        const m = new THREE.Mesh(palla, new THREE.MeshBasicMaterial({ color: sc ? '#ff2bd6' : x.ritoccato ? '#ffd166' : '#ff4d6d', depthTest: false, transparent: true, opacity: sc ? 1 : 0.85 }))
        m.position.fromArray(x.xyz); m.renderOrder = 10; m.userData.px = sc ? 13 : /^(palmo|nocca_|giunto|apice_)/.test(k) ? 5 : 7 // i punti della mano più piccoli
        this.punti.add(m)
      }
      const pos: number[] = []
      for (const [a, b] of sk.ossa) { const A = sk.punti[a], B = sk.punti[b]; if (A && B) pos.push(...A.xyz, ...B.xyz) }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
      const l = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: '#ffd9a0', depthTest: false, transparent: true, opacity: 0.8 }))
      l.renderOrder = 9
      this.ossa.add(l)
    }
    const x = scelto && sk?.punti[scelto]
    if (x && visibile) { if (!this.trascino) this.maniglia.position.fromArray(x.xyz); this.gizmo.attach(this.maniglia) } else this.gizmo.detach()
    this.disegna()
  }

  /** la vista ritagliata su una scatola (✋ Mano): il resto del modello sparisce, la camera va sulla scatola */
  taglioDa(t: { centro: Terna; mezzo: number } | null) {
    const prima = this.taglio ? this.taglio.centro.join() + this.taglio.mezzo : '', ora = t ? t.centro.join() + t.mezzo : ''
    if (prima === ora) return
    this.taglio = t
    this.piani.length = 0
    if (t) for (let i = 0; i < 3; i++) {
      const n = new THREE.Vector3(); n.setComponent(i, 1)
      this.piani.push(new THREE.Plane(n.clone(), -(t.centro[i] - t.mezzo)), new THREE.Plane(n.negate(), t.centro[i] + t.mezzo))
    }
    this.disegno.localClippingEnabled = !!t
    if (this.modello) (this.modello.material as THREE.Material).needsUpdate = true
    if (!t) { this.inquadra(); return }
    const c = new THREE.Vector3(...t.centro), dir = this.camera.position.clone().sub(this.orbita.target).normalize()
    this.orbita.target.copy(c)
    this.camera.position.copy(c).addScaledVector(dir, t.mezzo * 1.2 / Math.sin(this.camera.fov * Math.PI / 360))
    this.orbita.update(); this.inquadraOrto(); this.disegna()
  }

  /** i segni delle note (📌) nella Verifica */
  noteDa(punti: Terna[]) {
    this.segniNote.clear()
    const palla = new THREE.SphereGeometry(0.5, 12, 8)
    for (const p of punti) { const m = new THREE.Mesh(palla, new THREE.MeshBasicMaterial({ color: '#38bdf8', depthTest: false })); m.position.fromArray(p); m.userData.px = 9; m.renderOrder = 11; this.segniNote.add(m) }
    this.disegna()
  }

  /** la camera guarda lungo una direzione passando per un punto (👁 Guarda lungo l'osso) */
  guarda(p: Terna, dir: Terna) {
    const c = new THREE.Vector3(...p), d = new THREE.Vector3(...dir).normalize(), dist = this.camera.position.distanceTo(this.orbita.target)
    this.orbita.target.copy(c); this.camera.position.copy(c).addScaledVector(d, -Math.max(0.4, Math.min(dist, 1.2)))
    this.orbita.update(); this.disegna()
  }

  /** porta l'inquadratura sul punto scelto senza cambiare l'angolo */
  centraSu(p: Terna) {
    const c = new THREE.Vector3(...p), sp = c.clone().sub(this.orbita.target)
    this.orbita.target.add(sp); this.camera.position.add(sp); this.orbita.update(); this.disegna()
  }

  spegni() {
    this.osservatore.disconnect()
    this.gizmo.detach(); this.gizmo.dispose(); this.orbita.dispose()
    if (this.modello) this.modello.geometry.dispose()
    this.disegno.dispose()
    this.disegno.domElement.remove()
  }

  get puntoScelto() { return this.scelto }
}
