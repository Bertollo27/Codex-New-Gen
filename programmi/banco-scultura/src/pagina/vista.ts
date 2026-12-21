// LA VISTA 3D: scena, luci, il modello in creta, la versione prima in trasparenza, il cursore del pennello e i gruppi
// dei segni (maniglie, zona, punti, misure). Dati: z su, davanti −y → three: y su, davanti +z.
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import type { V3 } from '../forme/ricetta.ts'
import type { Rete } from '../motore/superficie.ts'
import { S, $ } from './stato.ts'

export const aT = (x: number, y: number, z: number) => new THREE.Vector3(x, z, -y)
export const daT = (v: THREE.Vector3): V3 => [v.x, -v.z, v.y]
export const main = $('#vista')
export const rend = new THREE.WebGLRenderer({ antialias: true })
rend.setPixelRatio(Math.min(devicePixelRatio, 2)); main.prepend(rend.domElement); rend.localClippingEnabled = true
export const scena = new THREE.Scene(); scena.background = new THREE.Color('#15171c')
export const cam = new THREE.PerspectiveCamera(32, 1, 0.01, 20); cam.position.set(0.66, 0.86, 1.8)
export const ctr = new OrbitControls(cam, rend.domElement); ctr.target.set(0.02, 0.37, 0); ctr.enableDamping = true; ctr.update()
scena.add(new THREE.HemisphereLight('#fff6e8', '#30343c', 1.1))
const sole = new THREE.DirectionalLight('#fff1dc', 2.2); sole.position.set(-1, 1.6, 1.4); scena.add(sole)
const contro = new THREE.DirectionalLight('#9fb6d6', 0.7); contro.position.set(1.2, 0.4, -1); scena.add(contro)
export const creta = new THREE.MeshStandardMaterial({ color: '#c9b49a', roughness: 0.82, metalness: 0, vertexColors: true })
const geo = new THREE.BufferGeometry()
export const busto = new THREE.Mesh(geo, creta); scena.add(busto)
export const fantasma = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ color: '#6fa8dc', wireframe: true, transparent: true, opacity: 0.18 }))
fantasma.visible = false; scena.add(fantasma)
export const gruppo = () => { const g = new THREE.Group(); scena.add(g); return g }
export const cursore = new THREE.Mesh(new THREE.RingGeometry(0.97, 1, 48), new THREE.MeshBasicMaterial({ color: '#d6a64a', transparent: true, opacity: 0.8, depthTest: false, side: THREE.DoubleSide }))
cursore.renderOrder = 5; cursore.visible = false; scena.add(cursore)

function dimensiona () { const r = main.getBoundingClientRect(); rend.setSize(r.width, r.height, false); cam.aspect = r.width / Math.max(1, r.height); cam.updateProjectionMatrix() }
new ResizeObserver(dimensiona).observe(main)
const ogniFotogramma: (() => void)[] = []
export const aOgniFotogramma = (f: () => void) => ogniFotogramma.push(f)
rend.setAnimationLoop(() => { ctr.update(); for (const f of ogniFotogramma) f(); rend.render(scena, cam) })

/** Mette una rete del motore in una geometria (metri dei dati → assi di three). */
export function mostra (r: Rete, g: THREE.BufferGeometry = geo) {
  const p = new Float32Array(r.v.length)
  for (let i = 0; i < r.v.length; i += 3) { p[i] = r.v[i]; p[i + 1] = r.v[i + 2]; p[i + 2] = -r.v[i + 1] }
  g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setIndex(new THREE.BufferAttribute(r.i, 1))
  g.deleteAttribute('normal'); g.computeVertexNormals(); g.computeBoundingSphere() // la normale vecchia ha un'altra misura: si rifà
}

/** I colori della creta: massa scelta in oro, gruppi se accesi, maschera in azzurro. */
export function colora (vediGruppi: boolean) {
  const r = S.rete; if (!r) return
  const n = r.massa.length, col = new Float32Array(n * 3), base = new THREE.Color('#c9b49a'), oro = new THREE.Color('#e0b04f'), azz = new THREE.Color('#3f7fbf'), tmp = new THREE.Color()
  const gruppi = S.ric.gruppi ?? {}
  for (let i = 0; i < n; i++) {
    const mi = r.massa[i]; let c = base
    if (mi >= 0) { const m = S.ric.masse[mi]; if (m?.id === S.scelta) c = oro; else if (vediGruppi && m) { tmp.set(gruppi[m.gruppo ?? ''] ?? '#c9b49a').lerp(base, 0.35 + 0.15 * (mi % 3)); c = tmp } }
    const mk = r.maschera[i]
    if (mk > 0.02) { tmp.copy(c).lerp(azz, Math.min(1, mk) * 0.65); c = tmp }
    col[3 * i] = c.r; col[3 * i + 1] = c.g; col[3 * i + 2] = c.b
  }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3))
}

// ---------- puntare il modello
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2()
export function colpo (e: PointerEvent | MouseEvent, oggetti: THREE.Object3D[] = [busto], dentro = false) {
  const r = rend.domElement.getBoundingClientRect(); mouse.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1)
  ray.setFromCamera(mouse, cam); return ray.intersectObjects(oggetti.filter((o) => o.visible), dentro).find((h) => visibileTutto(h.object)) // una scultura spenta non si tocca; dentro = anche i figli (la fila dei modelli)
}
function visibileTutto (o: THREE.Object3D | null): boolean {
  for (; o; o = o.parent) if (!o.visible) return false
  return true
}
export const normaleDati = (h: THREE.Intersection) => daT(h.face!.normal.clone().transformDirection(h.object.matrixWorld))
export function pianoVista (punto: THREE.Vector3) { const n = new THREE.Vector3(); cam.getWorldDirection(n); return new THREE.Plane().setFromNormalAndCoplanarPoint(n, punto) }
export function suPiano (e: PointerEvent, piano: THREE.Plane) { colpo(e, []); const p = new THREE.Vector3(); return ray.ray.intersectPlane(piano, p) ? p : null }
/** Dove sta un punto della scena sullo schermo (pixel della pagina). */
export function aSchermo (v: THREE.Vector3): [number, number, boolean] {
  const r = rend.domElement.getBoundingClientRect(), p = v.clone().project(cam)
  return [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height, p.z <= 1]
}
