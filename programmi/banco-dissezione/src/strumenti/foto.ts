// FOTO SENZA SCHEDA GRAFICA per gli strumenti a script: il modello disegnato triangolo per triangolo (vista ortogonale,
// profondità per pixel, luce frontale), un colore per triangolo, e un PNG scritto con lo zlib di node. Serve per le
// tavole prima/dopo dei lavori in serie; la pagina usa three.
import { deflateSync } from 'node:zlib'

export interface Immagine { w: number; h: number; rgb: Uint8Array }

export const nuova = (w: number, h: number, fondo: [number, number, number] = [24, 26, 30]): Immagine => {
  const rgb = new Uint8Array(w * h * 3)
  for (let i = 0; i < w * h; i++) rgb.set(fondo, i * 3)
  return { w, h, rgb }
}

/**
 * Il modello visto da un angolo (gradi attorno all'asse Y, 0 = di fronte, cioè guardando verso −Z), dentro il riquadro
 * (x, y, l, a) dell'immagine. «colore(t)» dà il colore del triangolo t, o null per non disegnarlo.
 */
export function disegna (im: Immagine, tri: Float32Array, colore: (t: number) => [number, number, number] | null, angolo: number, riq: [number, number, number, number]) {
  const nt = tri.length / 9, c = Math.cos(angolo * Math.PI / 180), s = Math.sin(angolo * Math.PI / 180)
  const X = new Float32Array(nt * 3), Y = new Float32Array(nt * 3), Z = new Float32Array(nt * 3)
  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity
  for (let i = 0; i < nt * 3; i++) {
    const x = tri[i * 3], y = tri[i * 3 + 1], z = tri[i * 3 + 2]
    X[i] = x * c - z * s; Z[i] = x * s + z * c; Y[i] = y
    x0 = Math.min(x0, X[i]); x1 = Math.max(x1, X[i]); y0 = Math.min(y0, Y[i]); y1 = Math.max(y1, Y[i])
  }
  const [rx, ry, rl, ra] = riq, k = Math.min((rl - 8) / (x1 - x0 || 1), (ra - 8) / (y1 - y0 || 1))
  const ox = rx + (rl - (x1 - x0) * k) / 2, oy = ry + (ra - (y1 - y0) * k) / 2
  const prof = new Float32Array(rl * ra).fill(-Infinity)
  for (let t = 0; t < nt; t++) {
    const col = colore(t); if (!col) continue
    const a = t * 3, b = a + 1, d = a + 2
    const px = [ox + (X[a] - x0) * k, ox + (X[b] - x0) * k, ox + (X[d] - x0) * k]
    const py = [oy + (y1 - Y[a]) * k, oy + (y1 - Y[b]) * k, oy + (y1 - Y[d]) * k]
    // luce: la normale vista di fronte (verso +Z della vista)
    const ux = X[b] - X[a], uy = Y[b] - Y[a], uz = Z[b] - Z[a], vx = X[d] - X[a], vy = Y[d] - Y[a], vz = Z[d] - Z[a]
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, nl = Math.hypot(nx, ny, nz) || 1
    const luce = 0.35 + 0.65 * Math.abs(nz / nl) * 0.85 + 0.15 * Math.max(0, ny / nl)
    const minx = Math.max(rx, Math.floor(Math.min(...px))), maxx = Math.min(rx + rl - 1, Math.ceil(Math.max(...px)))
    const miny = Math.max(ry, Math.floor(Math.min(...py))), maxy = Math.min(ry + ra - 1, Math.ceil(Math.max(...py)))
    const den = (py[1] - py[2]) * (px[0] - px[2]) + (px[2] - px[1]) * (py[0] - py[2])
    if (Math.abs(den) < 1e-12) continue
    for (let yy = miny; yy <= maxy; yy++) for (let xx = minx; xx <= maxx; xx++) {
      const qx = xx + 0.5, qy = yy + 0.5
      const w0 = ((py[1] - py[2]) * (qx - px[2]) + (px[2] - px[1]) * (qy - py[2])) / den
      const w1 = ((py[2] - py[0]) * (qx - px[2]) + (px[0] - px[2]) * (qy - py[2])) / den
      const w2 = 1 - w0 - w1
      if (w0 < 0 || w1 < 0 || w2 < 0) continue
      const zz = w0 * Z[a] + w1 * Z[b] + w2 * Z[d], j = (yy - ry) * rl + (xx - rx)
      if (zz <= prof[j]) continue
      prof[j] = zz
      const o = (yy * im.w + xx) * 3
      im.rgb[o] = Math.min(255, col[0] * luce); im.rgb[o + 1] = Math.min(255, col[1] * luce); im.rgb[o + 2] = Math.min(255, col[2] * luce)
    }
  }
}

/** Un colore fisso per nome (stesso tipo = stesso colore in tutte le foto). */
export function coloreDi (nome: string): [number, number, number] {
  if (nome === 'da_classificare' || nome === 'da classificare') return [110, 110, 110]
  if (nome === 'pelle') return [222, 180, 150]
  let h = 2166136261; for (const ch of nome) h = Math.imul(h ^ ch.charCodeAt(0), 16777619)
  const tono = ((h >>> 0) % 360) / 60, f = tono - Math.floor(tono), v = 230, m = 70
  const q = m + (v - m) * (1 - f), u = m + (v - m) * f
  return ([[v, u, m], [q, v, m], [m, v, u], [m, q, v], [u, m, v], [v, m, q]] as [number, number, number][])[Math.floor(tono) % 6]
}

/** Un rettangolo pieno (per le legende). */
export function rettangolo (im: Immagine, x: number, y: number, l: number, a: number, col: [number, number, number]) {
  for (let yy = Math.max(0, y); yy < Math.min(im.h, y + a); yy++) for (let xx = Math.max(0, x); xx < Math.min(im.w, x + l); xx++) im.rgb.set(col, (yy * im.w + xx) * 3)
}

export function png (im: Immagine): Buffer {
  const righe = Buffer.alloc((im.w * 3 + 1) * im.h)
  for (let y = 0; y < im.h; y++) { righe[y * (im.w * 3 + 1)] = 0; Buffer.from(im.rgb.buffer, im.rgb.byteOffset + y * im.w * 3, im.w * 3).copy(righe, y * (im.w * 3 + 1) + 1) }
  const crcT = new Int32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c })
  const crc = (b: Buffer) => { let c = -1; for (const x of b) c = crcT[(c ^ x) & 0xff] ^ (c >>> 8); return (c ^ -1) >>> 0 }
  const blocco = (tipo: string, dati: Buffer) => { const l = Buffer.alloc(4); l.writeUInt32BE(dati.length); const td = Buffer.concat([Buffer.from(tipo), dati]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([l, td, c]) }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(im.w, 0); ihdr.writeUInt32BE(im.h, 4); ihdr[8] = 8; ihdr[9] = 2
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), blocco('IHDR', ihdr), blocco('IDAT', deflateSync(righe, { level: 6 })), blocco('IEND', Buffer.alloc(0))])
}
