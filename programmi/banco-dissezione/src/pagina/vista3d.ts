// LA VISTA 3D: mostra il modello e basta (argilla di base, come deciso nel cantiere). Nessun calcolo del Banco qui:
// i calcoli stanno nel programma e arrivano come dati.
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { FBXLoader } from 'three/examples/jsm/loaders/FBXLoader.js'
import { OBJLoader } from 'three/examples/jsm/loaders/OBJLoader.js'
import { STLLoader } from 'three/examples/jsm/loaders/STLLoader.js'

const ARGILLA = new THREE.MeshStandardMaterial({ color: 0xb9a58f, roughness: 0.85, metalness: 0 })

export class Vista3d {
  private renderer: THREE.WebGLRenderer
  private scena = new THREE.Scene()
  private camera = new THREE.PerspectiveCamera(35, 1, 0.01, 500)
  private orbita: OrbitControls
  private modello: THREE.Object3D | null = null
  private sporco = true

  private contenitore: HTMLElement

  constructor (contenitore: HTMLElement) {
    this.contenitore = contenitore
    this.renderer = new THREE.WebGLRenderer({ antialias: true })
    this.renderer.setPixelRatio(Math.min(2, window.devicePixelRatio))
    contenitore.appendChild(this.renderer.domElement)
    this.scena.background = new THREE.Color(0x15171c)
    this.scena.add(new THREE.HemisphereLight(0xffffff, 0x404040, 1.6))
    const sole = new THREE.DirectionalLight(0xffffff, 1.8); sole.position.set(2, 4, 3); this.scena.add(sole)
    this.scena.add(new THREE.GridHelper(4, 40, 0x3a3f4a, 0x262a33))
    this.camera.position.set(0, 1.2, 4)
    this.orbita = new OrbitControls(this.camera, this.renderer.domElement)
    this.orbita.target.set(0, 0.9, 0)
    this.orbita.addEventListener('change', () => { this.sporco = true })
    new ResizeObserver(() => this.misura()).observe(contenitore)
    const giro = () => { if (this.sporco) { this.sporco = false; this.renderer.render(this.scena, this.camera) } requestAnimationFrame(giro) }   // disegna solo quando serve
    giro()
  }

  private misura () {
    const { clientWidth: w, clientHeight: h } = this.contenitore
    this.renderer.setSize(w, h, false); this.camera.aspect = w / Math.max(1, h); this.camera.updateProjectionMatrix(); this.sporco = true
  }

  /** Mostra il modello dai byte del file. Oltre 20 m di altezza lo si considera in centimetri. */
  async mostra (nome: string, byte: Uint8Array): Promise<{ triangoli: number; altezza: number }> {
    const est = nome.toLowerCase().split('.').pop()
    const buf = byte.buffer.slice(byte.byteOffset, byte.byteOffset + byte.byteLength) as ArrayBuffer
    let o: THREE.Object3D
    if (est === 'glb' || est === 'gltf') o = (await new GLTFLoader().parseAsync(buf, '')).scene
    else if (est === 'fbx') o = new FBXLoader().parse(buf, '')
    else if (est === 'obj') o = new OBJLoader().parse(new TextDecoder().decode(byte))
    else if (est === 'stl') o = new THREE.Mesh(new STLLoader().parse(buf))
    else throw new Error(`Formato non letto: .${est}`)
    let triangoli = 0
    o.traverse((m) => { if ((m as THREE.Mesh).isMesh) { const g = (m as THREE.Mesh).geometry; if (!g.attributes.normal) g.computeVertexNormals(); (m as THREE.Mesh).material = ARGILLA; triangoli += (g.index ? g.index.count : g.attributes.position.count) / 3 } })
    let box = new THREE.Box3().setFromObject(o)
    if (box.max.y - box.min.y > 20) { o.scale.setScalar(0.01); box = new THREE.Box3().setFromObject(o) }
    o.position.y -= box.min.y; o.position.x -= (box.min.x + box.max.x) / 2; o.position.z -= (box.min.z + box.max.z) / 2
    if (this.modello) this.scena.remove(this.modello)
    this.modello = o; this.scena.add(o)
    const altezza = box.max.y - box.min.y
    this.orbita.target.set(0, altezza / 2, 0); this.camera.position.set(0, altezza * 0.6, altezza * 2.4); this.orbita.update(); this.sporco = true
    return { triangoli, altezza }
  }
}
