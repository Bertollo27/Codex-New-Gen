// LA VISTA 3D: mostra il modello (argilla nella fase Punti, la sua texture nella fase Colore) e gli strati che arrivano
// dal programma come dati (lo scheletro; le zone del colore le disegna vista-colore.ts). Nessun calcolo del Banco qui.
// Il modello sta nelle coordinate del suo file: si spostano la camera e la griglia, mai il modello.
import * as THREE from 'three'
import { acceleratedRaycast, computeBoundsTree } from 'three-mesh-bvh'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { TransformControls } from 'three/examples/jsm/controls/TransformControls.js'
import { leggiModello, triangoliMondo } from '../modello/carica.ts'
import { ossaPresenti } from '../scheletro/triangola.ts'
import { eMano, ossaMano } from '../scheletro/mano.ts'

const OSSA_MANI = [...ossaMano('_S'), ...ossaMano('_D')]
import type { PuntoScheletro, Xyz } from '../scheletro/forme.ts'

// il puntamento sul modello con un indice (BVH): su un milione di triangoli 0,2 ms invece di 50 (cantiere, Nico 20/12 07:20).
// «indirect» lascia l'ordine dei triangoli com'è: è l'indice comune delle zone.
THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree
THREE.Mesh.prototype.raycast = acceleratedRaycast

export type ModoVista = 'argilla' | 'texture' | 'scura' | 'terracotta'
const MATERIALE: Record<Exclude<ModoVista, 'texture'>, THREE.Material> = {
  argilla: new THREE.MeshStandardMaterial({ color: 0xb9a58f, roughness: 0.85, metalness: 0 }),
  scura: new THREE.MeshStandardMaterial({ color: 0x46413c, roughness: 0.55, metalness: 0.05 }),
  terracotta: new THREE.MeshStandardMaterial({ color: 0xb8684a, roughness: 0.8, metalness: 0 }),
}
/** il materiale «texture» di una maglia: la sua immagine e il suo rilievo, luce uguale per tutti (come il cantiere) */
function materialeTexture (m: THREE.Material | THREE.Material[]): THREE.Material {
  const o = (Array.isArray(m) ? m[0] : m) as THREE.MeshStandardMaterial
  return new THREE.MeshStandardMaterial({ map: o.map ?? null, normalMap: o.normalMap ?? null, color: o.map ? 0xffffff : (o.color ?? new THREE.Color(0xcccccc)), roughness: 0.75, metalness: 0, side: o.side })
}

/** Un colpo sul modello: il punto, la normale e il triangolo nell'ordine comune. */
export interface Colpo { punto: Xyz; normale: Xyz; tri: number }
const COLORE_PUNTO = (nome: string, p: PuntoScheletro) => p.scarto_cm > 6 ? 0xff3b30 : nome.endsWith('_S') ? 0x2a9d8f : nome.endsWith('_D') ? 0xe76f51 : 0xf2c14e

export class Vista3d {
  readonly renderer: THREE.WebGLRenderer
  readonly scena = new THREE.Scene()
  readonly camera = new THREE.PerspectiveCamera(35, 1, 0.01, 500)
  readonly orbita: OrbitControls
  /** le maglie del modello nell'ordine dei triangoli comuni, col primo triangolo di ognuna */
  maglie: { me: THREE.Mesh; da: number; tex: THREE.Material; orig: THREE.Material | THREE.Material[] }[] = []
  private modo: ModoVista = 'argilla'
  /** dopo ogni disegno (il confronto con l'originale e la lente disegnano sopra) */
  dopoDisegno: () => void = () => {}
  /** chi vuole sapere quando la vista è stata ridisegnata (es. la barra dello zoom, che segue la camera) */
  readonly ascoltaDisegno = new Set<() => void>()
  private griglia = new THREE.GridHelper(4, 40, 0x3a3f4a, 0x262a33)
  /** il pavimento a quadretti (nello spezzato dei pezzi si toglie: taglierebbe le colonne dei pezzi) */
  set conGriglia (on: boolean) { this.griglia.visible = on; this.sporco = true }
  private modello: THREE.Object3D | null = null
  /** l'ingombro del modello aperto (per mettere la bambola accanto) */
  box = new THREE.Box3()
  private scheletro = new THREE.Group()
  private sporco = true
  private contenitore: HTMLElement
  private gizmo: TransformControls
  private maniglia = new THREE.Object3D()
  private sfere = new Map<THREE.Object3D, string>()
  private scelto: string | null = null
  /** chi disegna il modello in un altro modo (l'esploso dei pezzi) risponde lui al puntamento */
  colpoAltro: ((ray: THREE.Raycaster) => Colpo | null) | null = null
  /** i triangoli del modello in coordinate del file, per le sezioni */
  triangoli: Float32Array = new Float32Array(0)
  /** chi ascolta: un punto scelto col clic, la maniglia che si muove e che si ferma */
  suScelta: (k: string | null) => void = () => {}
  suManiglia: (xyz: Xyz, fine: boolean) => void = () => {}
  /** «✋ Segna a mano»: finché c'è, un clic fermo sulla vista va qui (coordinate -1..1) e non sceglie punti */
  segnando: ((x: number, y: number) => void) | null = null
  /** un clic fermo sul modello che non cade su un punto (per piazzare il punto scelto dal disegno) */
  suClicModello: ((x: number, y: number) => void) | null = null
  /** il mouse fermo sul modello (senza tasti premuti) o uscito (null): per l'anteprima di dove andrebbe il punto */
  suSopraModello: ((xy: [number, number] | null) => void) | null = null
  private timerSopra = 0
  private ultimoClic: { t: number; x: number; y: number } | null = null
  /** la pallina bianca: dove «⊙ Al centro» porterebbe il punto scelto */
  private proposta = new THREE.Mesh(new THREE.SphereGeometry(0.012, 14, 10), new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true, opacity: 0.85 }))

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
      if (this.segnando) { this.segnando(mouse.x, mouse.y); return }
      const ray = new THREE.Raycaster(); ray.setFromCamera(mouse, this.camera)
      const colpo = ray.intersectObjects([...this.sfere.keys()], false)[0]
      if (colpo) this.suScelta(this.sfere.get(colpo.object) ?? null)
      else if (this.suClicModello) {
        // il secondo clic di un doppio clic non piazza di nuovo: il doppio clic centra la camera
        const ora = performance.now(), doppio = this.ultimoClic && ora - this.ultimoClic.t < 400 && Math.hypot(e.clientX - this.ultimoClic.x, e.clientY - this.ultimoClic.y) < 6
        this.ultimoClic = doppio ? null : { t: ora, x: e.clientX, y: e.clientY }
        if (!doppio) this.suClicModello(mouse.x, mouse.y)
      }
    })
    // il mouse si ferma sul modello: dopo 80 ms si chiede l'anteprima (non a ogni movimento: il calcolo pesa sui modelli grandi)
    this.renderer.domElement.addEventListener('pointermove', (e) => {
      if (!this.suSopraModello) return
      clearTimeout(this.timerSopra)
      if (e.buttons || this.gizmo.dragging) return
      const r = this.renderer.domElement.getBoundingClientRect(), x = ((e.clientX - r.left) / r.width) * 2 - 1, y = -((e.clientY - r.top) / r.height) * 2 + 1
      this.timerSopra = window.setTimeout(() => this.suSopraModello?.([x, y]), 80)
    })
    this.renderer.domElement.addEventListener('pointerleave', () => { clearTimeout(this.timerSopra); this.suSopraModello?.(null) })
    // doppio clic: la camera si centra dove hai cliccato e si avvicina (il «centra» del cantiere, Nico 21/12)
    this.renderer.domElement.addEventListener('dblclick', (e) => { const c = this.colpo(e); if (c) this.centraSu(c.punto) })
    this.proposta.visible = false; this.proposta.renderOrder = 1002; this.scena.add(this.proposta)
    new ResizeObserver(() => this.misura()).observe(contenitore)
    const giro = () => { if (this.sporco) { this.sporco = false; this.renderer.render(this.scena, this.camera); this.dopoDisegno(); for (const f of this.ascoltaDisegno) f() } requestAnimationFrame(giro) }   // disegna solo quando serve
    giro()
  }

  /** Ridisegna al prossimo giro (il disegno avviene solo quando serve). */
  segnaSporco () { this.sporco = true }

  /** La tela, per chi ascolta i gesti sul modello. */
  get tela (): HTMLCanvasElement { return this.renderer.domElement }

  /** Lo scheletro si vede solo nella fase Punti. */
  set scheletroVisibile (v: boolean) { this.scheletro.visible = v; if (!v) { this.gizmo.detach(); this.proposta.visible = false } this.sporco = true }

  /** Argilla (fase Punti), la texture del modello o le due argille della fase Colore. */
  vista (m: ModoVista) { this.modo = m; this.materiali(m); this.sporco = true }
  /** Solo i materiali, senza chiedere un nuovo disegno (per le passate in più del confronto). */
  materiali (m: ModoVista) { for (const x of this.maglie) x.me.material = m === 'texture' ? x.tex : MATERIALE[m] }
  get modoVista () { return this.modo }

  /** Il modello sotto il puntatore (o null). */
  colpo (e: { clientX: number; clientY: number }): Colpo | null {
    if (!this.modello) return null
    const ray = this.raggio(e)
    if (this.colpoAltro) return this.colpoAltro(ray)
    ;(ray as THREE.Raycaster & { firstHitOnly?: boolean }).firstHitOnly = true
    const h = ray.intersectObjects(this.maglie.map((x) => x.me), false)[0]
    if (!h || h.faceIndex == null || !h.face) return null
    const da = this.maglie.find((x) => x.me === h.object)!.da, n = h.face.normal.clone().transformDirection(h.object.matrixWorld)
    return { punto: h.point.toArray() as Xyz, normale: n.toArray() as Xyz, tri: da + h.faceIndex }
  }

  /** Il raggio dalla camera attraverso il puntatore. */
  raggio (e: { clientX: number; clientY: number }): THREE.Raycaster {
    const r = this.tela.getBoundingClientRect(), ray = new THREE.Raycaster()
    ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), this.camera)
    return ray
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
    this.maglie = []; let da = 0
    m.oggetto.traverse((x) => {
      const me = x as THREE.Mesh
      if (!me.isMesh) return
      const g = me.geometry
      if (!g.index) { const n = g.attributes.position.count, ix = n > 65535 ? new Uint32Array(n) : new Uint16Array(n); for (let i = 0; i < n; i++) ix[i] = i; g.setIndex(new THREE.BufferAttribute(ix, 1)) }
      g.computeBoundsTree({ indirect: true })
      this.maglie.push({ me, da, tex: materialeTexture(me.material), orig: me.material }); da += g.index!.count / 3
    })
    if (this.modello) this.scena.remove(this.modello)
    this.modello = m.oggetto; this.scena.add(m.oggetto); this.mostraScheletro(null); this.vista(this.modo)
    this.triangoli = triangoliMondo(m.oggetto)
    this.box.copy(m.box)
    const c = m.box.getCenter(new THREE.Vector3()), altezza = m.box.max.y - m.box.min.y
    this.griglia.position.set(c.x, m.box.min.y, c.z)
    this.orbita.target.copy(c); this.camera.position.set(c.x, c.y + altezza * 0.1, c.z + altezza * 2.4); this.orbita.update(); this.sporco = true
    return { triangoli: m.triangoli, altezza }
  }

  /**
   * Il centro del volume lungo il raggio dal punto (x, y) della vista (-1..1): a metà fra la prima superficie colpita e
   * quella dopo (il modello si attraversa); null se il raggio non tocca il modello. Si colpiscono anche le facce di dietro.
   */
  centroLungoRaggio (x: number, y: number): Xyz | null {
    if (!this.modello) return null
    const ray = new THREE.Raycaster(); ray.setFromCamera(new THREE.Vector2(x, y), this.camera)
    const prima = new Map<THREE.Material, THREE.Side>()
    for (const m of this.maglie) for (const mt of ([] as THREE.Material[]).concat(m.me.material)) if (!prima.has(mt)) { prima.set(mt, mt.side); mt.side = THREE.DoubleSide }
    let h: THREE.Intersection[]
    try { h = ray.intersectObjects(this.maglie.map((m) => m.me), false) } finally { for (const [mt, s] of prima) mt.side = s }
    if (!h.length) return null
    const a = h[0], b = h.find((q) => q.distance > a.distance + 0.002)
    return (b ? a.point.clone().add(b.point).multiplyScalar(0.5) : a.point).toArray() as Xyz
  }

  /** Dove cade un punto del mondo nella vista (-1..1). */
  proietta (p: Xyz): [number, number] { const v = new THREE.Vector3().fromArray(p).project(this.camera); return [v.x, v.y] }

  /** La camera di fronte, che abbraccia tutto il riquadro (il modello e ciò che gli sta accanto, come la bambola). */
  inquadra (b: THREE.Box3) {
    if (b.isEmpty()) return
    const c = b.getCenter(new THREE.Vector3()), s = b.getSize(new THREE.Vector3())
    const mezzo = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)), d = Math.max(s.y / 2, s.x / 2 / this.camera.aspect) / mezzo * 1.15 + s.z / 2
    this.orbita.target.copy(c); this.camera.position.set(c.x, c.y + s.y * 0.05, c.z + d); this.orbita.update(); this.sporco = true
  }

  /** Avvicina la camera al punto, tenendo la direzione da cui guardi: un riquadro del 12% dell'altezza del modello. */
  centraSu (p: Xyz) {
    const c = new THREE.Vector3().fromArray(p), lato = Math.max(0.08, this.box.getSize(new THREE.Vector3()).y * 0.12)
    const mezzo = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2)), d = lato / 2 / mezzo * 1.6
    const dir = this.camera.position.clone().sub(this.orbita.target).normalize()
    this.orbita.target.copy(c); this.camera.position.copy(c).addScaledVector(dir, d); this.orbita.update(); this.sporco = true
  }

  /** La pallina bianca della proposta (null = spenta). */
  mostraProposta (p: Xyz | null) { this.proposta.visible = !!p && this.scheletro.visible; if (p) this.proposta.position.fromArray(p); this.sporco = true }

  /** Punti e linee dello scheletro sopra il modello (si vedono anche attraverso). */
  mostraScheletro (punti: Record<string, PuntoScheletro> | null, scelto: string | null = this.scelto) {
    this.scheletro.clear(); this.sfere.clear(); this.sporco = true; this.scelto = scelto
    if (!punti || !scelto || !punti[scelto]) this.gizmo.detach()
    if (!punti) return
    // i punti della mano sono vicini fra loro: sfere più piccole
    const geo = new THREE.SphereGeometry(0.016, 14, 10), grande = new THREE.SphereGeometry(0.022, 16, 12), piccola = new THREE.SphereGeometry(0.005, 10, 8), piccolaGrande = new THREE.SphereGeometry(0.008, 12, 10)
    for (const [k, p] of Object.entries(punti)) {
      const s = new THREE.Mesh(eMano(k) ? (k === scelto ? piccolaGrande : piccola) : k === scelto ? grande : geo, new THREE.MeshBasicMaterial({ color: k === scelto ? 0xffffff : COLORE_PUNTO(k, p), depthTest: false })); s.position.fromArray(p.xyz); s.renderOrder = 1001; this.scheletro.add(s); this.sfere.set(s, k)
    }
    if (scelto && punti[scelto]) { this.maniglia.position.fromArray(punti[scelto].xyz); if (!this.gizmo.dragging) this.gizmo.attach(this.maniglia) }
    const pos: number[] = []
    for (const [a, b] of [...ossaPresenti((k) => !!punti[k]), ...OSSA_MANI]) if (punti[a] && punti[b]) pos.push(...punti[a].xyz, ...punti[b].xyz)
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3))
    const l = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0x00c8ff, depthTest: false })); l.renderOrder = 1000; this.scheletro.add(l)
  }
}
