// La VISTA 3D DEGLI EDITOR (kit comune): telecamera fluida (camera-controls, con «vai a» animato), cubo d'orientamento
// cliccabile stile Blender (three-viewport-gizmo) e maniglie per spostare, girare e scalare (TransformControls di
// three.js). Disegna SOLO quando qualcosa cambia, mai a ciclo continuo, e libera tutto con spegni().
// Si carica solo quando un editor apre una vista 3D (kit/indice.ts).

import * as THREE from 'three'
import CameraControls from 'camera-controls'
import { ViewportGizmo } from 'three-viewport-gizmo'
import { TransformControls } from 'three/addons/controls/TransformControls.js'

CameraControls.install({ THREE })

export interface Vista3D {
  scena: THREE.Scene; camera: THREE.PerspectiveCamera; renderer: THREE.WebGLRenderer; telecamera: CameraControls
  /** chiede un disegno (al prossimo fotogramma, uno solo anche se chiesto più volte) */
  disegna: () => void
  /** attacca le maniglie a un oggetto (o le stacca con null); fine(oggetto) arriva quando si lascia la maniglia */
  maniglie: (o: THREE.Object3D | null, modo?: 'translate' | 'rotate' | 'scale', fine?: (o: THREE.Object3D) => void) => void
  spegni: () => void
}

export function accendiVista3D(contenitore: HTMLElement): Vista3D {
  const renderer = new THREE.WebGLRenderer({ antialias: true })
  renderer.setPixelRatio(Math.min(2, devicePixelRatio))
  contenitore.append(renderer.domElement)
  const scena = new THREE.Scene()
  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 2000)
  camera.up.set(0, 0, 1) // z in alto, come il Mondo 3D e Blender
  camera.position.set(8, -10, 8)
  const telecamera = new CameraControls(camera, renderer.domElement)
  const gizmo = new ViewportGizmo(camera, renderer, { container: contenitore, size: 80 })
  const orologio = new THREE.Clock()

  let chiesto = 0
  const disegna = () => { if (!chiesto) chiesto = requestAnimationFrame(passo) }
  function passo() {
    chiesto = 0
    const muove = telecamera.update(orologio.getDelta())
    renderer.render(scena, camera); gizmo.render()
    if (muove) disegna() // la telecamera sta ancora scivolando: un altro fotogramma, poi si ferma
  }
  telecamera.addEventListener('update', () => { gizmo.cameraUpdate(); disegna() })
  telecamera.addEventListener('controlstart', () => { orologio.getDelta(); disegna() })
  // il cubo gira la telecamera attorno al punto guardato
  gizmo.addEventListener('start', () => { telecamera.enabled = false })
  gizmo.addEventListener('change', () => {
    const p = camera.position, t = gizmo.target
    void telecamera.setLookAt(p.x, p.y, p.z, t.x, t.y, t.z, false); disegna()
  })
  gizmo.addEventListener('end', () => { telecamera.enabled = true })

  const manico = new TransformControls(camera, renderer.domElement)
  const aiuto = manico.getHelper()
  scena.add(aiuto)
  let allaFine: ((o: THREE.Object3D) => void) | undefined
  manico.addEventListener('change', disegna)
  manico.addEventListener('dragging-changed', (e) => {
    telecamera.enabled = !e.value
    if (!e.value && manico.object && allaFine) allaFine(manico.object)
  })
  const maniglie: Vista3D['maniglie'] = (o, modo = 'translate', fine) => {
    allaFine = fine
    if (o) { manico.attach(o); manico.setMode(modo) } else manico.detach()
    disegna()
  }

  const misura = () => {
    const w = contenitore.clientWidth, h = contenitore.clientHeight
    if (!w || !h) return
    renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); gizmo.update(); disegna()
  }
  const occhio = new ResizeObserver(misura)
  occhio.observe(contenitore); misura()

  const spegni = () => {
    cancelAnimationFrame(chiesto); occhio.disconnect()
    manico.detach(); manico.dispose(); scena.remove(aiuto); telecamera.dispose(); gizmo.dispose()
    scena.traverse((o) => {
      const m = o as THREE.Mesh
      m.geometry?.dispose()
      for (const x of ([] as THREE.Material[]).concat(m.material ?? [])) x.dispose()
    })
    renderer.dispose(); renderer.forceContextLoss(); renderer.domElement.remove()
  }
  return { scena, camera, renderer, telecamera, disegna, maniglie, spegni }
}
