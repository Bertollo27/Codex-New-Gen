// L'OFFICINA: una finestra nascosta che fa i lavori che vogliono la scheda video (foto del modello) e il riconoscitore
// delle pose (MediaPipe Pose Landmarker heavy, Apache 2.0). Restituisce solo dati grezzi: le foto riconosciute e le
// camere. I conti (triangolazione) li fa il programma, dove si provano (src/scheletro/triangola.ts).
import * as THREE from 'three'
import { FilesetResolver, PoseLandmarker } from '@mediapipe/tasks-vision'
import { leggiModello, triangoliMondo } from '../modello/carica.ts'
import { salda } from '../colore/superficie.ts'
import type { FotoModello, Vista } from '../scheletro/forme.ts'

declare global { interface Window { officina: { suLavoro (f: (tipo: string, dati: unknown) => Promise<unknown>): void } } }

/** Gli angoli delle foto attorno al davanti; il margine è quanto spazio resta attorno al modello (si riprova se non vede). */
export const ANGOLI = [-75, -45, -30, -15, 0, 15, 30, 45, 75]
const MARGINI = [0.85, 1.4, 1.1, 1.8]
const LATO = 640
export const RICONOSCITORE = 'MediaPipe Pose Landmarker heavy float16 v1 (Apache 2.0)'

let rilevatore: PoseLandmarker | null = null
async function preparaPose (): Promise<PoseLandmarker> {
  if (rilevatore) return rilevatore
  const fs = await FilesetResolver.forVisionTasks(new URL('wasm', location.href).href)
  rilevatore = await PoseLandmarker.createFromOptions(fs, {
    baseOptions: { modelAssetPath: new URL('pose_landmarker_heavy.task', location.href).href, delegate: 'CPU' },
    runningMode: 'IMAGE', numPoses: 1, minPoseDetectionConfidence: 0.2, minPosePresenceConfidence: 0.2,
  })
  return rilevatore
}

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true })
renderer.setSize(LATO, LATO, false)

/** I pixel di una scena vista dalla camera, righe dall'alto (la scheda video legge dal basso). */
function leggiPixel (scena: THREE.Scene, cam: THREE.Camera, lato: number, numeri: boolean): Uint8Array {
  const rt = new THREE.WebGLRenderTarget(lato, lato, numeri ? { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter } : {})
  if (!numeri) rt.texture.colorSpace = THREE.SRGBColorSpace
  const tm = renderer.toneMapping; if (numeri) renderer.toneMapping = THREE.NoToneMapping
  renderer.setRenderTarget(rt); renderer.render(scena, cam)
  const px = new Uint8Array(lato * lato * 4); renderer.readRenderTargetPixels(rt, 0, 0, lato, lato, px); renderer.setRenderTarget(null); rt.dispose(); renderer.toneMapping = tm
  const su = new Uint8Array(px.length)
  for (let y = 0; y < lato; y++) su.set(px.subarray((lato - 1 - y) * lato * 4, (lato - y) * lato * 4), y * lato * 4)
  return su
}

/** Una scena col solo modello, fondo bianco e luci; la luce principale viene dalla camera. */
function studio (oggetto: THREE.Object3D, lato = LATO) {
  const scena = new THREE.Scene(); scena.background = new THREE.Color(0xffffff)
  scena.add(new THREE.HemisphereLight(0xffffff, 0x606060, 2.2))
  const luce = new THREE.DirectionalLight(0xffffff, 1.6); scena.add(luce, oggetto)
  const box = new THREE.Box3().setFromObject(oggetto), c = box.getCenter(new THREE.Vector3()), dim = box.getSize(new THREE.Vector3())
  return (gradi: number, margine: number) => {
    const cam = new THREE.PerspectiveCamera(30, 1, 0.01, 100), d = Math.max(dim.x, dim.y, dim.z) * margine / Math.tan(15 * Math.PI / 180), r = gradi * Math.PI / 180
    cam.position.set(c.x + Math.sin(r) * d, c.y + dim.y * 0.03, c.z + Math.cos(r) * d); cam.lookAt(c); cam.updateMatrixWorld(); cam.updateProjectionMatrix()
    luce.position.copy(cam.position)
    const img = new ImageData(lato, lato); img.data.set(leggiPixel(scena, cam, lato, false))
    for (let i = 3; i < img.data.length; i += 4) img.data[i] = 255   // tutto opaco: il riconoscitore vuole il fondo bianco vero
    return { img, cam }
  }
}

/**
 * La scena «a numeri di faccia»: ogni triangolo colorato col suo numero + 1 (rosso = byte basso, poi verde e blu), fondo
 * nero = 0. I triangoli nell'ordine comune (triangoliMondo), colori esatti (byte normalizzati, niente luci né toni).
 */
function scenaNumeri (tri: Float32Array): THREE.Scene {
  const nt = tri.length / 9, col = new Uint8Array(nt * 9)
  for (let t = 0; t < nt; t++) { const id = t + 1; for (let k = 0; k < 3; k++) { col[t * 9 + k * 3] = id & 255; col[t * 9 + k * 3 + 1] = (id >> 8) & 255; col[t * 9 + k * 3 + 2] = (id >> 16) & 255 } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(tri, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3, true))
  const sc = new THREE.Scene(); sc.background = new THREE.Color(0, 0, 0)
  sc.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })))
  return sc
}

/** Le foto per il riconoscitore a zone: per ogni angolo la foto a colori (PNG) e quella a numeri di faccia (uint32). */
async function fotoZone (d: { nome: string; byte: Uint8Array; angoli: number[]; lato: number }) {
  const { oggetto } = await leggiModello(d.nome, d.byte), tri = triangoliMondo(oggetto), nt = tri.length / 9
  if (nt >= 0xffffff) throw new Error(`il modello ha ${nt} triangoli: le foto a numeri ne contano al massimo 16 milioni`)
  const foto = studio(oggetto, d.lato), numeri = scenaNumeri(tri), tela = new OffscreenCanvas(d.lato, d.lato), ctx = tela.getContext('2d')!
  const viste = []
  try {
    for (const a of d.angoli) {
      const { img, cam } = foto(a, 0.8)
      ctx.putImageData(img, 0, 0)
      const col = new Uint8Array(await (await tela.convertToBlob({ type: 'image/png' })).arrayBuffer())
      const px = leggiPixel(numeri, cam, d.lato, true), id = new Uint32Array(d.lato * d.lato)
      for (let i = 0; i < id.length; i++) id[i] = px[i * 4] | (px[i * 4 + 1] << 8) | (px[i * 4 + 2] << 16)
      viste.push({ angolo: a, col, id: new Uint8Array(id.buffer) })
      await new Promise((ok) => setTimeout(ok, 0))
    }
  } finally { numeri.traverse((m) => { const me = m as THREE.Mesh; if (me.isMesh) { me.geometry.dispose(); (me.material as THREE.Material).dispose() } }) }
  const facce = new Uint8Array(salda(tri).sald.buffer)
  return { lato: d.lato, nfacce: nt, viste, facce }
}

async function fotoScheletro (d: { nome: string; byte: Uint8Array; base?: number | null }): Promise<FotoModello> {
  const det = await preparaPose(), { oggetto } = await leggiModello(d.nome, d.byte), foto = studio(oggetto)
  const riconosci = (img: ImageData) => det.detect(img)?.landmarks?.[0] ?? null
  // la prima foto in cui la figura si vede, provando prima il margine di base e poi più vicino o più lontano
  const prima = (gradi: number) => { for (const m of MARGINI) { const f = foto(gradi, m), L = riconosci(f.img); if (L) return { ...f, L } } return null }
  // da che parte guarda il modello, se non lo dice Nico: fra davanti e dietro vince la foto dove il viso si vede meglio
  const viso = (b: number) => Math.max(-1, ...[-20, 0, 20].map((a) => { const r = prima(a + b); return r ? [0, 2, 5, 7, 8].reduce((s, i) => s + (r.L[i].visibility ?? 0), 0) : -1 }))
  const base = d.base ?? (viso(180) > viso(0) + 0.5 ? 180 : 0)
  const viste: Vista[] = []
  for (const a0 of ANGOLI) {
    // se la figura non si vede, si riprova a 5° di distanza (Harley di fronte: il bastone davanti al corpo la nasconde)
    let a = a0, r = prima(a + base)
    for (const s of [5, -5]) { if (r) break; a = a0 + s; r = prima(a + base) }
    if (r) viste.push({ angolo: a, proiezioneInversa: [...r.cam.projectionMatrixInverse.elements], mondo: [...r.cam.matrixWorld.elements], punti: r.L.map((l) => ({ x: l.x, y: l.y, visibilita: l.visibility ?? 0 })) })
    await new Promise((ok) => setTimeout(ok, 0))
  }
  return { base, viste, riconoscitore: RICONOSCITORE }
}

window.officina.suLavoro(async (tipo, dati) => {
  if (tipo === 'foto-scheletro') return fotoScheletro(dati as Parameters<typeof fotoScheletro>[0])
  if (tipo === 'foto-zone') return fotoZone(dati as Parameters<typeof fotoZone>[0])
  throw new Error(`Lavoro sconosciuto: ${tipo}`)
})
