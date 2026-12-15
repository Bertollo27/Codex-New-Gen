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

/** Il muro curvo: tratto di anello attorno al centro, raggio esterno 0,5 e interno ri, da 0 ad «angolo» gradi. */
function curvo(angolo: number, ri: number): THREE.BufferGeometry {
  const A = (angolo * Math.PI) / 180, s = new THREE.Shape()
  if (angolo >= 360) { s.absarc(0, 0, 0.5, 0, Math.PI * 2, false); s.holes.push(new THREE.Path().absarc(0, 0, ri, 0, Math.PI * 2, true)) }
  else { s.absarc(0, 0, 0.5, 0, A, false); s.absarc(0, 0, ri, A, 0, true); s.closePath() }
  return new THREE.ExtrudeGeometry(s, { depth: 1, bevelEnabled: false, curveSegments: Math.max(2, Math.ceil(angolo / 7.5)) }).translate(0, 0, -0.5)
}

/** La forma base di una forma: per il muro curvo dipende da angolo e spessore (si condivide fra forme uguali). */
const chiave = (f: FormaVista) => f.curva ? `curvo ${f.curva.angolo} ${(0.5 - f.curva.spessore / f.dim[0]).toFixed(4)}` : f.primitiva

function geometria(k: string): THREE.BufferGeometry {
  const [p, a, ri] = k.split(' ') as [Primitiva, string, string]
  switch (p) {
    case 'curvo': return curvo(Number(a), Number(ri))
    case 'blocco': return new THREE.BoxGeometry(1, 1, 1)
    case 'cilindro': return new THREE.CylinderGeometry(0.5, 0.5, 1, 24).rotateX(Math.PI / 2)
    case 'piano': return new THREE.PlaneGeometry(1, 1)
    case 'sfera': return new THREE.SphereGeometry(0.5, 24, 12)
    case 'cono': return new THREE.ConeGeometry(0.5, 1, 24).rotateX(Math.PI / 2)
  }
}

export class Visore {
  private scena = new THREE.Scene()
  private libera: THREE.PerspectiveCamera
  private orto = new THREE.OrthographicCamera()
  /** la camera che disegna adesso: libera (prospettica, gira dove vuoi) o quella del livello (ortografica, verso nord) */
  private camera: THREE.PerspectiveCamera | THREE.OrthographicCamera
  /** inclinazione della camera del livello in gradi, o null per la vista libera */
  private inclinazione: number | null = null
  private disegno: THREE.WebGLRenderer
  private orbita: OrbitControls
  private gizmo: TransformControls
  private oggetti = new Map<string, THREE.Mesh>()
  private contorni = new THREE.Group()
  private geometrie = new Map<string, THREE.BufferGeometry>()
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
    this.libera = new THREE.PerspectiveCamera(45, 1, 0.05, 50_000)
    this.libera.up.set(0, 0, 1)
    this.libera.position.set(-8, -10, 9)
    this.camera = this.libera
    this.orbita = this.nuovaOrbita()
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
    this.libera.aspect = w / h
    this.libera.updateProjectionMatrix()
    if (this.inclinazione !== null) this.inquadra()
    this.disegna()
  }

  private nuovaOrbita() {
    const o = new OrbitControls(this.camera, this.disegno.domElement)
    o.addEventListener('change', () => this.disegna())
    return o
  }

  /**
   * Guarda con la camera del livello (ortografica, rivolta a nord, inclinata di «gradi» sul piano: 90 = dall'alto),
   * com'è nella cottura; con null torna alla vista libera. Con la camera del livello si sposta e si avvicina, non si gira.
   */
  vista(gradi: number | null) {
    if (gradi === this.inclinazione) return
    this.inclinazione = gradi
    this.camera = gradi === null ? this.libera : this.orto
    if (gradi !== null) {
      const e = THREE.MathUtils.degToRad(gradi)
      this.orto.up.set(0, Math.sin(e), Math.cos(e))
    }
    this.orbita.dispose()
    this.orbita = this.nuovaOrbita()
    this.orbita.enableRotate = gradi === null
    this.orbita.enabled = !this.gizmo.dragging
    this.gizmo.camera = this.camera
    this.inquadra()
  }

  private disegna() { this.disegno.render(this.scena, this.camera) }

  private geo(p: string) {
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
      if (!o || o.userData.primitiva !== chiave(f)) {
        if (o) { this.scena.remove(o); (o.material as THREE.Material).dispose() }
        o = new THREE.Mesh(this.geo(chiave(f)), new THREE.MeshStandardMaterial({ roughness: 0.9, side: THREE.DoubleSide }))
        o.userData = { codice: f.codice, primitiva: chiave(f) }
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
    if (this.inclinazione === null) {
      // vicino e lontano seguono la misura del progetto: da una stanza (metri) a una regione (decine di km)
      this.libera.near = raggio / 2000; this.libera.far = raggio * 40
      this.libera.updateProjectionMatrix()
      this.libera.position.copy(centro).add(new THREE.Vector3(-0.6, -0.8, 0.7).normalize().multiplyScalar(raggio * 2.2))
    } else {
      // la camera sta a sud e guarda verso nord, scesa di «inclinazione» sotto l'orizzonte
      const e = THREE.MathUtils.degToRad(this.inclinazione)
      const avanti = new THREE.Vector3(0, Math.cos(e), -Math.sin(e))
      const o = this.orto
      o.position.copy(centro).addScaledVector(avanti, -raggio * 4)
      o.lookAt(centro)
      o.updateMatrixWorld()
      // il riquadro: gli angoli del progetto visti dalla camera, con un po' di margine, nelle proporzioni dello schermo
      const destra = new THREE.Vector3().setFromMatrixColumn(o.matrixWorld, 0)
      const su = new THREE.Vector3().setFromMatrixColumn(o.matrixWorld, 1)
      let mx = 3, my = 3
      if (!box.isEmpty()) for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
        const d = new THREE.Vector3(x, y, z).sub(centro)
        mx = Math.max(mx, Math.abs(d.dot(destra))); my = Math.max(my, Math.abs(d.dot(su)))
      }
      const { clientWidth: w, clientHeight: h } = this.contenitore
      const a = w && h ? w / h : 1
      mx *= 1.1; my *= 1.1
      if (mx / my > a) my = mx / a; else mx = my * a
      Object.assign(o, { left: -mx, right: mx, top: my, bottom: -my, near: 0.01, far: raggio * 10, zoom: 1 })
      o.updateProjectionMatrix()
    }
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
