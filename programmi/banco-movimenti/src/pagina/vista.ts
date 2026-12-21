// LA VISTA 3D: scena, luci, pavimento a metri, camera che gira attorno, e l'inquadratura di tutto il tavolo da una
// vista scelta (fronte, lato, retro, tre quarti, alto). Si disegna solo quando la scheda è davanti (le schede
// dietro sono nascoste dal programma e il browser ferma il ciclo da sé).
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

export const main = document.querySelector<HTMLElement>('#vista')!
export const rend = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })   // preserve: la foto della porta
rend.setPixelRatio(Math.min(devicePixelRatio, 2)); rend.outputColorSpace = THREE.SRGBColorSpace
main.prepend(rend.domElement)
export const scena = new THREE.Scene(); scena.background = new THREE.Color('#15171c')
export const cam = new THREE.PerspectiveCamera(32, 1, 0.01, 200); cam.position.set(0, 1.4, 4.2)
export const ctr = new OrbitControls(cam, rend.domElement); ctr.target.set(0, 0.9, 0); ctr.enableDamping = true; ctr.update()
scena.add(new THREE.HemisphereLight('#fff6e8', '#30343c', 1.2))
const sole = new THREE.DirectionalLight('#fff1dc', 2.2); sole.position.set(-2, 3.5, 3); scena.add(sole)
const contro = new THREE.DirectionalLight('#9fb6d6', 0.8); contro.position.set(2.5, 1, -2); scena.add(contro)
const griglia = new THREE.GridHelper(40, 40, '#3a3e47', '#24272d'); scena.add(griglia)   // un quadrato = 1 m
export const tavolo = new THREE.Group(); scena.add(tavolo)

/** La scatola di un oggetto dalle sue maglie nella posa di legatura (senza le ossa): stabile anche prima del primo
 *  disegno, quando le matrici delle ossa non sono ancora pronte e la scatola «precisa» di three esce sbagliata. */
export function scatola (o: THREE.Object3D, soloVisibili = false): THREE.Box3 {
  const b = new THREE.Box3(), t = new THREE.Box3()
  o.updateWorldMatrix(true, true)
  const giro = (x: THREE.Object3D) => {
    if (soloVisibili && !x.visible) return
    const m = x as THREE.Mesh
    if ((x as THREE.Bone).isBone) b.expandByPoint(x.getWorldPosition(new THREE.Vector3()))   // mocap .bvh: solo ossa, niente pelle
    if (m.isMesh && m.geometry) { if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); t.copy(m.geometry.boundingBox!).applyMatrix4(m.matrixWorld); b.union(t) }
    for (const c of x.children) giro(c)
  }
  giro(o)
  return b
}

function dimensiona () { const r = main.getBoundingClientRect(); rend.setSize(r.width, r.height, false); cam.aspect = r.width / Math.max(1, r.height); cam.updateProjectionMatrix() }
new ResizeObserver(dimensiona).observe(main)
const ogniFotogramma: ((dt: number) => void)[] = []
export const aOgniFotogramma = (f: (dt: number) => void) => ogniFotogramma.push(f)
const orologio = new THREE.Clock()
rend.setAnimationLoop(() => { const dt = Math.min(0.1, orologio.getDelta()); ctr.update(); for (const f of ogniFotogramma) f(dt); rend.render(scena, cam) })

/** Inquadra tutto ciò che si vede sul tavolo dalla vista chiesta («com-è» = tiene la direzione di adesso). */
export function inquadra (vista = 'com-è') {
  const box = scatola(tavolo, true)
  if (box.isEmpty()) box.set(new THREE.Vector3(-0.5, 0, -0.5), new THREE.Vector3(0.5, 1.8, 0.5))
  const c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3())
  const dir = new THREE.Vector3()
  switch (vista) {
    case 'fronte': dir.set(0, 0.08, 1); break
    case 'retro': dir.set(0, 0.08, -1); break
    case 'lato': dir.set(1, 0.08, 0); break
    case 'lato-destro': dir.set(-1, 0.08, 0); break
    case 'tre-quarti': dir.set(0.75, 0.3, 1); break
    case 'alto': dir.set(0, 1, 0.02); break
    default: dir.copy(cam.position).sub(ctr.target); if (dir.lengthSq() < 1e-6) dir.set(0, 0.1, 1)
  }
  dir.normalize()
  const raggio = Math.max(0.3, s.length() / 2), dist = raggio / Math.sin(THREE.MathUtils.degToRad(cam.fov / 2)) * 1.05
  cam.position.copy(c).addScaledVector(dir, dist); ctr.target.copy(c)
  cam.near = Math.max(0.005, dist / 400); cam.far = dist * 20 + 50; cam.updateProjectionMatrix()   // tanti modelli in fila: il piano lontano si allarga
  ctr.update()
}
