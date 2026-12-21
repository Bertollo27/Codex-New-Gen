// GUARDARE E MISURARE: riferimento sovrapposto (un disegno dietro il modello), sezione (la fetta del modello come
// linea, con le misure) e righello (distanza fra due punti). Non cambiano il modello.
import * as THREE from 'three'
import type { V3 } from '../forme/ricetta.ts'
import { S, $, cm } from './stato.ts'
import { I, imp, pannello } from './strumenti.ts'
import { aOgniFotogramma, aT, aSchermo, cam, creta, ctr, gruppo, main, rend, scena } from './vista.ts'

// ---------- riferimento sovrapposto
let rifTex: THREE.Texture | null = null, rifAsp = 1
const rif = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide }))
rif.visible = false; scena.add(rif)
const fileRif = Object.assign(document.createElement('input'), { type: 'file', accept: 'image/*', hidden: true }); document.body.append(fileRif)
fileRif.addEventListener('change', () => {
  const f = fileRif.files?.[0]; if (!f) return
  const url = URL.createObjectURL(f)
  new THREE.TextureLoader().load(url, (t) => {
    t.colorSpace = THREE.SRGBColorSpace; rifTex?.dispose(); rifTex = t; rifAsp = t.image.width / t.image.height
    rif.material.map = t; rif.material.needsUpdate = true; imp.riferimento.mostra = true
    if (S.attrezzo === 'riferimento') pannello(); piazzaRif(); guardaDa(String(imp.riferimento.vista))
  })
  fileRif.value = ''
})
export const caricaRiferimento = () => fileRif.click()
export function piazzaRif () {
  const v = I('riferimento'); rif.visible = !!rifTex && !!v.mostra; if (!rifTex) return
  const h = v.altezza / 100; rif.scale.set(h * rifAsp, h, 1); rif.material.opacity = v.opacita / 100
  rif.material.depthTest = !v.davanti; rif.renderOrder = v.davanti ? 3 : 0
  const y = centroY() + v.su / 100
  if (v.vista === 'fronte') { rif.position.set(0, y, -0.3); rif.rotation.set(0, 0, 0) } else { rif.position.set(-0.32, y, 0); rif.rotation.set(0, Math.PI / 2, 0) }
}
const centroY = () => { const g = S.ric.griglia; return g.lo[2] + g.n[2] * g.passo / 2 }
export function guardaDa (vista: string) {
  const t = new THREE.Vector3(0, centroY() + num('riferimento', 'su') / 100, 0)
  ctr.target.copy(t); cam.position.copy(t).add(vista === 'fronte' ? new THREE.Vector3(0, 0, 1.9) : new THREE.Vector3(1.9, 0, 0)); ctr.update()
}
const num = (t: string, k: string) => Number(imp[t][k])

// ---------- sezione
const fettaG = new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: '#f0c062', depthTest: false }))
fettaG.renderOrder = 9; fettaG.visible = false; scena.add(fettaG)
const pianoTaglio = new THREE.Plane()
const ASSE: Record<string, number> = { oriz: 2, fronte: 1, lato: 0 } // fetta a z, y o x costante (dati)
export function aggiornaSezione () {
  const v = I('sezione'), acceso = S.attrezzo === 'sezione' || !!v.resta, r = S.rete
  fettaG.visible = acceso && !!r; creta.clippingPlanes = acceso && v.taglia ? [pianoTaglio] : []; creta.needsUpdate = true
  if (!acceso || !r) return
  const a = ASSE[v.asse], P = r.v, T = r.i
  let lo = Infinity, hi = -Infinity; for (let i = a; i < P.length; i += 3) { if (P[i] < lo) lo = P[i]; if (P[i] > hi) hi = P[i] }
  const c = lo + (hi - lo) * v.pos / 100, seg: V3[] = []
  for (let t = 0; t < T.length; t += 3) {
    const q = [T[t], T[t + 1], T[t + 2]], s = q.map((j) => P[3 * j + a] - c), pts: V3[] = []
    for (let e = 0; e < 3; e++) {
      const i0 = q[e], i1 = q[(e + 1) % 3], s0 = s[e], s1 = s[(e + 1) % 3]
      if ((s0 < 0) !== (s1 < 0)) { const u = s0 / (s0 - s1); pts.push([0, 1, 2].map((k) => P[3 * i0 + k] + (P[3 * i1 + k] - P[3 * i0 + k]) * u) as V3) }
    }
    if (pts.length === 2) seg.push(pts[0], pts[1])
  }
  const arr = new Float32Array(seg.length * 3); seg.forEach((p, i) => { const w = aT(...p); arr[3 * i] = w.x; arr[3 * i + 1] = w.y; arr[3 * i + 2] = w.z })
  fettaG.geometry.setAttribute('position', new THREE.BufferAttribute(arr, 3)); fettaG.geometry.computeBoundingSphere()
  const nT = [new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, -1, 0)][a] // tiene il lato «sotto», «dietro», «destro»
  pianoTaglio.setFromNormalAndCoplanarPoint(nT.clone().negate(), aT(a === 0 ? c : 0, a === 1 ? c : 0, a === 2 ? c : 0))
  disegnaFetta(seg, a, c)
}
function disegnaFetta (seg: V3[], a: number, c: number) {
  const cv = document.getElementById('fetta') as HTMLCanvasElement | null; if (!cv) return
  const g = cv.getContext('2d')!, [u, w] = a === 2 ? [0, 1] : a === 1 ? [0, 2] : [1, 2]
  g.fillStyle = '#15171c'; g.fillRect(0, 0, cv.width, cv.height)
  if (!seg.length) { $('#fettaMis').textContent = 'La fetta non tocca il modello.'; return }
  let mn = [Infinity, Infinity], mx = [-Infinity, -Infinity]
  for (const p of seg) { mn = [Math.min(mn[0], p[u]), Math.min(mn[1], p[w])]; mx = [Math.max(mx[0], p[u]), Math.max(mx[1], p[w])] }
  const sc = Math.min((cv.width - 30) / (mx[0] - mn[0] || 1), (cv.height - 30) / (mx[1] - mn[1] || 1))
  const X = (x: number) => 15 + (x - mn[0]) * sc, Y = (y: number) => cv.height - 15 - (y - mn[1]) * sc
  g.strokeStyle = '#f0c062'; g.lineWidth = 1.5; g.beginPath()
  for (let i = 0; i < seg.length; i += 2) { g.moveTo(X(seg[i][u]), Y(seg[i][w])); g.lineTo(X(seg[i + 1][u]), Y(seg[i + 1][w])) }
  g.stroke()
  const nomi = a === 2 ? ['larga', 'profonda'] : a === 1 ? ['larga', 'alta'] : ['profonda', 'alta']
  $('#fettaMis').textContent = `Fetta a ${cm(c)}: ${nomi[0]} ${cm(mx[0] - mn[0])}, ${nomi[1]} ${cm(mx[1] - mn[1])}.`
}
export const PANNELLO_SEZIONE = '<canvas id="fetta" width="300" height="200" aria-label="Profilo della fetta"></canvas><p id="fettaMis"></p>'

// ---------- righello
export const righello = { misure: [] as [V3, V3][], a: null as V3 | null }
const misureG = gruppo()
const etichette = document.createElement('div'); etichette.id = 'etichette'; main.append(etichette)
const lungo = ([a, b]: [V3, V3]) => cm(Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]))
export function disegnaMisure () {
  misureG.clear(); etichette.replaceChildren()
  if (S.attrezzo !== 'righello' && !I('righello').resta) return
  const mat = new THREE.LineBasicMaterial({ color: '#f0c062', depthTest: false }), pall = new THREE.MeshBasicMaterial({ color: '#f0c062', depthTest: false })
  const punto = (p: V3) => { const s = new THREE.Mesh(new THREE.SphereGeometry(0.004, 10, 6), pall); s.position.copy(aT(...p)); s.renderOrder = 9; misureG.add(s) }
  if (righello.a) punto(righello.a)
  for (const m of righello.misure) {
    punto(m[0]); punto(m[1])
    const l = new THREE.Line(new THREE.BufferGeometry().setFromPoints([aT(...m[0]), aT(...m[1])]), mat); l.renderOrder = 9; misureG.add(l)
    const et = document.createElement('span'); et.textContent = lungo(m); et.dataset.m = JSON.stringify(m[0].map((v, i) => (v + m[1][i]) / 2)); etichette.append(et)
  }
}
export function elencaMisure () {
  const ul = document.getElementById('misure'); if (!ul) return
  ul.replaceChildren(...(righello.misure.length ? righello.misure.map((m, i) => { const li = document.createElement('li'); li.textContent = `Misura ${i + 1}: ${lungo(m)}`; return li }) : [Object.assign(document.createElement('li'), { textContent: 'Nessuna misura.' })]))
}
export const PANNELLO_RIGHELLO = '<ul id="misure"></ul>'
aOgniFotogramma(() => { // le etichette seguono la vista
  const r = rend.domElement.getBoundingClientRect()
  for (const et of etichette.children as HTMLCollectionOf<HTMLElement>) { const [x, y, davanti] = aSchermo(aT(...(JSON.parse(et.dataset.m!) as V3))); et.style.left = (x - r.left) + 'px'; et.style.top = (y - r.top) + 'px'; et.hidden = !davanti }
})
