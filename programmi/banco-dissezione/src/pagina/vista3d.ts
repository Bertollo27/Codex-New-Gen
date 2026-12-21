// LA VISTA 3D: mostra il modello (argilla di base, come deciso nel cantiere) e gli strati che arrivano dal programma
// come dati (per ora lo scheletro). Nessun calcolo del Banco qui. Il modello sta nelle coordinate del suo file: si
// spostano la camera e la griglia, mai il modello.
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { TransformControls } from 'three/examples/jsm/controls/TransformControls.js'
import { leggiModello, triangoliMondo } from '../modello/carica.ts'
import { OSSA } from '../scheletro/triangola.ts'
import type { PuntoScheletro, Xyz } from '../scheletro/forme.ts'

const ARGILLA = new THREE.MeshStandardMaterial({ color: 0xb9a58f, roughness: 0.85, metalness: 0 })
const COLORE_PUNTO = (nome: string, p: PuntoScheletro) => p.scarto_cm > 6 ? 0xff3b30 : nome.endsWith('_S') ? 0x2a9d8f : nome.endsWith('_D') ? 0xe76f51 : 0xf2c14e

export class Vista3d {
  private renderer: THREE.WebGLRenderer
  private scena = new THREE.Scene()
  private camera = new THREE.PerspectiveCamera(35, 1, 0.01, 500)
  private orbita: OrbitControls
  private griglia = new THREE.GridHelper(4, 40, 0x3a3f4a, 0x262a33)
  private modello: THREE.Object3D | null = null
  private scheletro = new THREE.Group()
  private sporco = true
  private contenitore: HTMLElement
  private gizmo: TransformControls
  private maniglia = new THREE.Object3D()
  private sfere = new Map<THREE.Object3D, string>()
  private scelto: string | null = null
  /** i triangoli del modello in coordinate del file, per le sezioni */
  triangoli: Float32Array = new Float32Array(0)
  /** chi ascolta: un punto scelto col clic, la maniglia che si muove e che si ferma */
  suScelta: (k: string | null) => void = () => {}
  suManiglia: (xyz: Xyz, fine: boolean) => void = () => {}

  constructor (contenitore: HTMLElement) {
    this.contenitore = contenitore
    this.renderer = new THREE.WebGLRenderer({ antialias: true })
    this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio))
    contenitore.appendChild(this.renderer.domElement)
    this.scena.background = new THREE.Color(0x15171c)
    this.scena.add(new THREE.HemisphereLight(0xffffff, 0x404040, 1.6))
    const sole = new THREE.DirectionalLight(0xffffff, 1.8); sole.position.set(2, 4, 3); this.scena.add(sole)
    this.scena.add(this.griglia, this.scheletro)
    this.camera.position.set(0, 1.2, 4)
    this.orbita = new OrbitControls(this.camera, this.renderer.domElement)
    this.orbita.target.set(0, 0.9, 0)
    this.orbita.addEventListener('change', () => { this.sporco = true })
    // la maniglia del punto scelto: si trascina negli assi del mondo, la camera sta ferma mentre la tieni
    this.gizmo = new TransformControls(this.camera, this.renderer.domElement)
    this.gizmo.setSize(0.7); this.scena.add(this.maniglia, this.gizmo.getHelper())
    this.gizmo.addEventListener('dragging-changed', (e) => { this.orbita.enabled = !e.value; if (!e.value) this.suManiglia(this.maniglia.position.toArray() as Xyz, true) })
    this.gizmo.addEventListener('objectChange', () => { this.suManiglia(this.maniglia.position.toArray() as Xyz, false) })
    this.gizmo.addEventListener('change', () => { this.sporco = true })
    // clic su un punto dello scheletro = sceglierlo (senza trascinare la camera)
    let giu: { x: number; y: number } | null = null
    this.renderer.domElement.addEventListener('pointerdown', (e) => { giu = { x: e.clientX, y: e.clientY } })
    this.renderer.domElement.addEventListener('pointerup', (e) => {
      if (!giu || Math.hypot(e.clientX - giu.x, e.clientY - giu.y) > 4 || this.gizmo.dragging) { giu = null; return }
      giu = null
      const r = this.renderer.domElement.getBoundingClientRect(), mouse = new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1)
      const ray = new THREE.Raycaster(); ray.setFromCamera(mouse, this.camera)
      const colpo = ray.intersectObjects([...this.sfere.keys()], false)[0]
      if (colpo) this.suScelta(this.sfere.get(colpo.object) ?? null)
    })
    new ResizeObserver(() => this.misura()).observe(contenitore)
    const giro = () => { if (this.sporco) { this.sporco = false; this.renderer.render(this.scena, this.camera) } requestAnimationFrame(giro) }   // disegna solo quando serve
    giro()
  }

  private misura () {
    const { clientWidth: w, clientHeight: h } = this.contenitore
    this.renderer.setSize(w, h, false); this.camera.aspect = w / Math.max(1, h); this.camera.updateProjectionMatrix(); this.sporco = true
  }

  /** L'angolo da cui guardi il modello attorno all'asse verticale (0 = davanti, come nelle foto). */
  angolo (): number {
    const d = this.camera.position.clone().sub(this.orbita.target)
    return Math.round(Math.atan2(d.x, d.z) * 180 / Math.PI)
  }

  async mostra (nome: string, byte: Uint8Array): Promise<{ triangoli: number; altezza: number }> {
    const m = await leggiModello(nome, byte)
    m.oggetto.traverse((x) => { if ((x as THREE.Mesh).isMesh) (x as THREE.Mesh).material = ARGILLA })
    if (this.modello) this.scena.remove(this.modello)
    this.modello = m.oggetto; this.scena.add(m.oggetto); this.mostraScheletro(null)
    this.triangoli = triangoliMondo(m.oggetto)
    const c = m.box.getCenter(new THREE.Vector3()), altezza = m.box.max.y - m.box.min.y
    this.griglia.position.set(c.x, m.box.min.y, c.z)
    this.orbita.target.copy(c); this.camera.position.set(c.x, c.y + altezza * 0.1, c.z + altezza * 2.4); this.orbita.update(); this.sporco = true
    return { triangoli: m.triangoli, altezza }
  }

  /** Punti e linee dello scheletro sopra il modello (si vedono anche attraverso). */
  mostraScheletro (punti: Record<string, PuntoScheletro> | null, scelto: string | null = this.scelto) {
    this.scheletro.clear(); this.sfere.clear(); this.sporco = true; this.scelto = scelto
    if (!punti || !scelto || !punti[scelto]) this.gizmo.detach()
    if (!punti) return
    const geo = new THREE.SphereGeometry(0.016, 14, 10), grande = new THREE.SphereGeometry(0.022, 16, 12)
    for (const [k, p] of Object.entries(punti)) {
      const s = new THREE.Mesh(k === scelto ? grande : geo, new THREE.MeshBasicMaterial({ color: k === scelto ? 0xffffff : COLORE_PUNTO(k, p), depthTest: false })); s.position.fromArray(p.xyz); s.renderOrder = 1001; this.scheletro.add(s); this.sfere.set(s, k)
    }
    if (scelto && punti[scelto]) { this.maniglia.position.fromArray(punti[scelto].xyz); if (!this.gizmo.dragging) this.gizmo.attach(this.maniglia) }
    const pos: number[] = []
    for (const [a, b] of OSSA) if (punti[a] && punti[b]) pos.push(...punti[a].xyz, ...punti[b].xyz)
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
    const l = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0x00c8ff, depthTest: false })); l.renderOrder = 1000; this.scheletro.add(l)
  }
}
