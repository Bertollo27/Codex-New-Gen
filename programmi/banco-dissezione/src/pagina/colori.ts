// I COLORI DEL MODELLO letti dalla sua texture: per ogni angolo di triangolo (ordine comune) la luce lineare (RGB) del
// pixel sotto la sua UV. È lettura di immagini, non logica: la media per punto e le scelte stanno in src/colore/.
import type * as THREE from 'three'
import { LINEARE } from '../colore/lab.ts'

type Immagine = CanvasImageSource & { width: number; height: number }
const LATO_MAX = 2048

export function coloriAngoli (maglie: { me: THREE.Mesh; tex: THREE.Material }[], angoli: number): Float32Array {
  const fuori = new Float32Array(angoli * 3), pixel = new Map<unknown, { D: Uint8ClampedArray; W: number; H: number }>(); let o = 0
  // la texture si legge al massimo a 2048 px di lato: un punto della maglia copre comunque molti pixel, e leggere
  // un'immagine da 8192 costa secondi (Aurencast: 3,5 s → 0,3 s)
  const leggi = (im: Immagine) => {
    let p = pixel.get(im); if (p) return p
    const k = Math.min(1, LATO_MAX / Math.max(im.width, im.height)), W = Math.max(1, Math.round(im.width * k)), H = Math.max(1, Math.round(im.height * k))
    const cv = new OffscreenCanvas(W, H), cx = cv.getContext('2d', { willReadFrequently: true })!; cx.drawImage(im, 0, 0, W, H)
    p = { D: cx.getImageData(0, 0, W, H).data, W, H }; pixel.set(im, p); return p
  }
  for (const { me, tex: mt } of maglie) {
    const g = me.geometry, ix = g.index!.array, uv = g.attributes.uv as THREE.BufferAttribute | undefined
    const m = mt as THREE.MeshStandardMaterial, tex = m.map, im = tex?.image as Immagine | undefined
    if (im && uv && im.width && !uv.normalized && !(uv as unknown as { isInterleavedBufferAttribute?: boolean }).isInterleavedBufferAttribute) {
      const { D, W, H } = leggi(im), U = uv.array, giu = tex!.flipY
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
  console.info(`Colori: ${pixel.size} immagini lette a ${[...pixel.values()].map((p) => p.W + '×' + p.H).join(', ')}`)
  return fuori
}
