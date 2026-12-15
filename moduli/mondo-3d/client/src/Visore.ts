// IL VISORE: disegna il progetto grezzo in 3D e raccoglie i gesti (scegliere, spostare, girare, misurare).
// Non decide niente: riceve le forme già pronte dal back (posizione, rotazione, misure in metri, colore) e, quando
// un gesto finisce, passa i nuovi valori alla pagina, che li manda al back con un'azione.
// Assi come in Blender: z verso l'alto. Rotazioni nell'ordine di Blender (x, poi y, poi z) = Euler «ZYX» di three.

import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { TransformControls } from 'three/addons/controls/TransformControls.js'
import type { FormaVista, Primitiva, Terna } from '../../condiviso.ts'

export type Modo = 'translate' | 'rotate' | 'scale'
const GRADI = 180 / Math.PI

function geometria(p: Primitiva): THREE.BufferGeometry {
  switch (p) {
    case 'blocco': return new THREE.BoxGeometry(1, 1, 1)
    case 'cilindro': return new THREE.CylinderGeometry(0.5, 0.5, 1, 24).rotateX(Math.PI / 2)
    case 'piano': return new THREE.PlaneGeometry(1, 1)
    case 'sfera': return new THREE.SphereGeometry(0.5, 24, 12)
    case 'cono': return new THREE.ConeGeometry(0.5, 1, 24).rotateX(Math.PI / 2)
  }
}

export class Visore {
  private scena = new THREE.Scene()
  private camera: THREE.PerspectiveCamera
  private disegno: THREE.WebGLRenderer
  private orbita: OrbitControls
  private gizmo: TransformControls
  private oggetti = new Map<string, THREE.Mesh>()
  private contorni = new THREE.Group()
  private geometrie = new Map<Primitiva, THREE.BufferGeometry>()
  private forme: FormaVista[] = []
  private scelte: string[] = []
  private osservatore: ResizeObserver
  private premuto: { x: number; y: number } | null = null
  /** chiamato quando si tocca una forma (o il vuoto: null); con Maiusc si aggiunge alla scelta */
  onScegli: (codice: string | null, aggiungi: boolean) => void = () => {}
  /** chiamato a gesto finito con i valori nuovi della forma */
  onCambia: (codice: string, x: { pos: Terna; rot: Terna; dim: Terna }) => void = () => {}

  constructor(private contenitore: HTMLElement) {
    this.disegno = new THREE.WebGLRenderer({ antialias: true })
    this.disegno.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    contenitore.appendChild(this.disegno.domElement)
    this.scena.background = new THREE.Color('#e9e4d8')
    this.camera = new THREE.PerspectiveCamera(45, 1, 0.05, 50_000)
    this.camera.up.set(0, 0, 1)
    this.camera.position.set(-8, -10, 9)
    this.orbita = new OrbitControls(this.camera, this.disegno.domElement)
    this.orbita.addEventListener('change', () => this.disegna())
    // luce: cielo morbido + sole da sud-ovest, come nelle BM
    this.scena.add(new THREE.HemisphereLight('#fffaf0', '#8a7f6a', 1.6))
    const sole = new THREE.DirectionalLight('#fff4e0', 1.8)
    sole.position.set(-30, -40, 60)
    this.scena.add(sole)
    // terreno: griglia di 1 m, linea ogni 10 m più scura; freccia del nord
    const griglia = new THREE.GridHelper(200, 200, '#b9b09c', '#d3ccbb')
    griglia.rotateX(Math.PI / 2)
    const dieci = new THREE.GridHelper(200, 20, '#9c917b', '#9c917b')
    dieci.rotateX(Math.PI / 2)
    dieci.position.z = 0.001
    this.scena.add(griglia, dieci, new THREE.ArrowHelper(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 0.01), 3, '#8b2e25', 0.6, 0.35))
    this.scena.add(this.contorni)
    this.gizmo = new TransformControls(this.camera, this.disegno.domElement)
    this.gizmo.setTranslationSnap(0.1)
    this.gizmo.setRotationSnap(THREE.MathUtils.degToRad(15))
    this.gizmo.setScaleSnap(0.1)
    this.gizmo.addEventListener('change', () => { this.aggiornaContorni(); this.disegna() })
    this.gizmo.addEventListener('dragging-changed', (e) => {
      this.orbita.enabled = !e.value
      if (!e.value) this.fineGesto()
    })
    this.scena.add(this.gizmo.getHelper())
    // toccare: si sceglie solo se il puntatore non si è mosso (altrimenti era un giro della camera)
    const tela = this.disegno.domElement
    tela.addEventListener('pointerdown', (e) => { this.premuto = { x: e.clientX, y: e.clientY } })
    tela.addEventListener('pointerup', (e) => {
      const p = this.premuto
      this.premuto = null
      if (!p || Math.hypot(e.clientX - p.x, e.clientY - p.y) > 4 || this.gizmo.dragging) return
      this.tocca(e)
    })
    this.osservatore = new ResizeObserver(() => this.misura())
    this.osservatore.observe(contenitore)
    this.misura()
  }

  private misura() {
    const { clientWidth: w, clientHeight: h } = this.contenitore
    if (!w || !h) return
    this.disegno.setSize(w, h)
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
    this.disegna()
  }

  private disegna() { this.disegno.render(this.scena, this.camera) }

  private geo(p: Primitiva) {
    let g = this.geometrie.get(p)
    if (!g) { g = geometria(p); this.geometrie.set(p, g) }
    return g
  }

  private metti(o: THREE.Object3D, f: FormaVista) {
    o.position.set(...f.pos)
    o.rotation.set(f.rot[0] / GRADI, f.rot[1] / GRADI, f.rot[2] / GRADI, 'ZYX')
    o.scale.set(f.dim[0], f.dim[1], f.primitiva === 'piano' ? 1 : f.dim[2])
  }

  /** Il progetto è cambiato nel back: rimette le forme come sono adesso. */
  mostra(forme: FormaVista[], scelte: string[]) {
    this.forme = forme
    const vive = new Set(forme.map((f) => f.codice))
    for (const [c, o] of this.oggetti) if (!vive.has(c)) { this.scena.remove(o); (o.material as THREE.Material).dispose(); this.oggetti.delete(c) }
    for (const f of forme) {
      let o = this.oggetti.get(f.codice)
      if (!o || o.userData.primitiva !== f.primitiva) {
        if (o) { this.scena.remove(o); (o.material as THREE.Material).dispose() }
        o = new THREE.Mesh(this.geo(f.primitiva), new THREE.MeshStandardMaterial({ roughness: 0.9, side: THREE.DoubleSide }))
        o.userData = { codice: f.codice, primitiva: f.primitiva }
        this.scena.add(o)
        this.oggetti.set(f.codice, o)
      }
      ;(o.material as THREE.MeshStandardMaterial).color.set(f.colore)
      this.metti(o, f)
    }
    this.scegli(scelte)
  }

  /** Evidenzia le forme scelte; il gizmo prende l'ultima. */
  scegli(scelte: string[]) {
    this.scelte = scelte.filter((c) => this.oggetti.has(c))
    const ultima = this.scelte.at(-1)
    if (ultima) this.gizmo.attach(this.oggetti.get(ultima)!); else this.gizmo.detach()
    this.aggiornaContorni()
    this.disegna()
  }

  private aggiornaContorni() {
    for (const c of [...this.contorni.children]) { this.contorni.remove(c); (c as THREE.LineSegments).geometry.dispose() }
    for (const c of this.scelte) {
      const o = this.oggetti.get(c)!
      const l = new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 20), new THREE.LineBasicMaterial({ color: '#c0392b' }))
      l.position.copy(o.position); l.quaternion.copy(o.quaternion); l.scale.copy(o.scale)
      this.contorni.add(l)
    }
  }

  modo(m: Modo) { this.gizmo.setMode(m); this.disegna() }

  /** Porta la camera a guardare tutte le forme (o il centro, se il progetto è vuoto). */
  inquadra() {
    const box = new THREE.Box3()
    for (const o of this.oggetti.values()) box.expandByObject(o)
    const centro = box.isEmpty() ? new THREE.Vector3() : box.getCenter(new THREE.Vector3())
    const raggio = box.isEmpty() ? 6 : Math.max(3, box.getSize(new THREE.Vector3()).length() * 0.7)
    this.orbita.target.copy(centro)
    this.camera.position.copy(centro).add(new THREE.Vector3(-0.6, -0.8, 0.7).normalize().multiplyScalar(raggio * 2.2))
    this.orbita.update()
    this.disegna()
  }

  private tocca(e: PointerEvent) {
    const b = this.disegno.domElement.getBoundingClientRect()
    const r = new THREE.Raycaster()
    r.setFromCamera(new THREE.Vector2(((e.clientX - b.left) / b.width) * 2 - 1, -((e.clientY - b.top) / b.height) * 2 + 1), this.camera)
    const colpita = r.intersectObjects([...this.oggetti.values()], false)[0]
    this.onScegli(colpita ? colpita.object.userData.codice as string : null, e.shiftKey)
  }

  private fineGesto() {
    const o = this.gizmo.object
    const f = o && this.forme.find((x) => x.codice === o.userData.codice)
    if (!o || !f) return
    const e = new THREE.Euler().setFromQuaternion(o.quaternion, 'ZYX')
    this.onCambia(f.codice, {
      pos: [o.position.x, o.position.y, o.position.z],
      rot: [e.x * GRADI, e.y * GRADI, e.z * GRADI],
      dim: [Math.abs(o.scale.x), Math.abs(o.scale.y), f.primitiva === 'piano' ? f.dim[2] : Math.abs(o.scale.z)],
    })
  }

  distruggi() {
    this.osservatore.disconnect()
    this.gizmo.dispose(); this.orbita.dispose()
    for (const g of this.geometrie.values()) g.dispose()
    this.disegno.dispose()
    this.disegno.domElement.remove()
  }
}
