// I COLORI DEL MODELLO letti dalla sua texture: per ogni angolo di triangolo (ordine comune) la luce lineare (RGB) del
// pixel sotto la sua UV. È lettura di immagini, non logica: la media per punto e le scelte stanno in src/colore/.
import type * as THREE from 'three'
import { LINEARE, labDaLineare } from '../colore/lab.ts'

type Immagine = CanvasImageSource & { width: number; height: number }
type Pixel = { D: Uint8ClampedArray; W: number; H: number }
const LATO_MAX = 2048
/** le immagini già lette (una lettura costa secondi: colori e pattern la condividono) */
const lette = new WeakMap<object, Pixel>()

/**
 * Un'immagine come pixel, al massimo 2048 px di lato: un punto della maglia copre comunque molti pixel, e leggere
 * un'immagine da 8192 costa secondi (Aurencast).
 */
function leggi (im: Immagine): Pixel {
  let p = lette.get(im as object); if (p) return p
  const k = Math.min(1, LATO_MAX / Math.max(im.width, im.height)), W = Math.max(1, Math.round(im.width * k)), H = Math.max(1, Math.round(im.height * k))
  const cv = new OffscreenCanvas(W, H), cx = cv.getContext('2d', { willReadFrequently: true })!; cx.drawImage(im, 0, 0, W, H)
  p = { D: cx.getImageData(0, 0, W, H).data, W, H }; lette.set(im as object, p); return p
}

/** Metà lato (media di 2×2) finché il lato supera «max»: dai pixel già letti, senza rileggere l'immagine. */
function riduci (p: Pixel, max: number): Pixel {
  while (Math.max(p.W, p.H) > max) {
    const W = Math.max(1, p.W >> 1), H = Math.max(1, p.H >> 1), D = new Uint8ClampedArray(W * H * 4)
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let c = 0; c < 4; c++) {
      const a = ((2 * y) * p.W + 2 * x) * 4 + c, b = a + p.W * 4
      D[(y * W + x) * 4 + c] = (p.D[a] + p.D[a + 4] + p.D[b] + p.D[b + 4] + 2) >> 2
    }
    p = { D, W, H }
  }
  return p
}

export function coloriAngoli (maglie: { me: THREE.Mesh; tex: THREE.Material }[], angoli: number): Float32Array {
  const fuori = new Float32Array(angoli * 3), usate = new Set<Pixel>(); let o = 0
  for (const { me, tex: mt } of maglie) {
    const g = me.geometry, ix = g.index!.array, uv = g.attributes.uv as THREE.BufferAttribute | undefined
    const m = mt as THREE.MeshStandardMaterial, tex = m.map, im = tex?.image as Immagine | undefined
    if (im && uv && im.width && !uv.normalized && !(uv as unknown as { isInterleavedBufferAttribute?: boolean }).isInterleavedBufferAttribute) {
      const p = leggi(im), { D, W, H } = p, U = uv.array, giu = tex!.flipY; usate.add(p)
      for (let k = 0; k < ix.length; k++, o++) {
        const i = ix[k]; let u = U[i * 2], v = U[i * 2 + 1]; u -= Math.floor(u); v -= Math.floor(v); if (giu) v = 1 - v
        const q = (Math.min(H - 1, (v * H) | 0) * W + Math.min(W - 1, (u * W) | 0)) * 4
        fuori[o * 3] = LINEARE[D[q]]; fuori[o * 3 + 1] = LINEARE[D[q + 1]]; fuori[o * 3 + 2] = LINEARE[D[q + 2]]
      }
    } else if (im && uv && im.width) {
      // UV in forma rara (normalizzate o intrecciate): la via lenta ma sicura
      const { D, W, H } = leggi(im)
      for (let k = 0; k < ix.length; k++, o++) {
        let u = uv.getX(ix[k]), v = uv.getY(ix[k]); u -= Math.floor(u); v -= Math.floor(v); if (tex!.flipY) v = 1 - v
        const q = (Math.min(H - 1, (v * H) | 0) * W + Math.min(W - 1, (u * W) | 0)) * 4
        fuori[o * 3] = LINEARE[D[q]]; fuori[o * 3 + 1] = LINEARE[D[q + 1]]; fuori[o * 3 + 2] = LINEARE[D[q + 2]]
      }
    } else {
      const c = m.color ?? { r: 0.8, g: 0.8, b: 0.8 }   // three tiene già i colori in luce lineare
      for (let k = 0; k < ix.length; k++, o++) { fuori[o * 3] = c.r; fuori[o * 3 + 1] = c.g; fuori[o * 3 + 2] = c.b }
    }
  }
  console.info(`Colori: ${usate.size} immagini lette a ${[...usate].map((p) => p.W + '×' + p.H).join(', ')}`)
  return fuori
}

/** Le firme dei pattern per ogni angolo (6 numeri): ogni immagine letta a 1024 px al massimo, come il cantiere. */
export function firmeModello (maglie: { me: THREE.Mesh; tex: THREE.Material }[], angoli: number, firme: (im: { D: Uint8ClampedArray; W: number; H: number }, uv: Float32Array, giu: boolean) => Float32Array): Float32Array {
  const fuori = new Float32Array(angoli * 6), ridotte = new Map<Pixel, Pixel>(); let o = 0
  for (const { me, tex: mt } of maglie) {
    const ix = me.geometry.index!, uv = me.geometry.attributes.uv as THREE.BufferAttribute | undefined, m = mt as THREE.MeshStandardMaterial, im = m.map?.image as Immagine | undefined
    if (im && uv && im.width) {
      const grande = leggi(im); let p = ridotte.get(grande); if (!p) { p = riduci(grande, 1024); ridotte.set(grande, p) }
      // la firma si calcola una volta per vertice del file (non per angolo: Aurencast 1,6 contro 9,3 milioni) e poi si stende
      const U = new Float32Array(uv.count * 2); for (let i = 0; i < uv.count; i++) { U[i * 2] = uv.getX(i); U[i * 2 + 1] = uv.getY(i) }
      const perVertice = firme(p, U, !!m.map!.flipY), I = ix.array
      for (let k = 0; k < ix.count; k++) { const a = I[k] * 6, b = (o + k) * 6; for (let j = 0; j < 6; j++) fuori[b + j] = perVertice[a + j] }
    } else {
      const c = m.color ?? { r: 0.8, g: 0.8, b: 0.8 }, l = labDaLineare(c.r, c.g, c.b)
      for (let k = 0; k < ix.count; k++) fuori.set(l, (o + k) * 6)
    }
    o += ix.count
  }
  return fuori
}
