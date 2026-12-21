// L'ICONA DEI BANCHI (Nico 21/12: «devono avere tutti un'icona; stesso simbolo, colori diversi»). Un quadrato
// arrotondato del colore del banco con il simbolo bianco del banco da lavoro (piano, due gambe) e una gemma sopra.
// Disegnata qui coi conti (niente immagini né dipendenze): esce in PNG e in ICO (16-256 px) per Windows e
// electron-builder. Ogni programma sceglie il suo colore dalla tavolozza.
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { deflateSync } from 'node:zlib'

/** I colori dei banchi: lo stesso simbolo, un colore ciascuno. */
export const COLORI_BANCHI = {
  'banco-dissezione': '#b23a48',
  'banco-scultura': '#d6a64a',
  'bottega-pittura': '#2f7fc1',
  'riconoscitore-zone': '#3f9d6a',
  'banco-movimenti': '#7b5cc4',
  'riserva-2': '#4a5568'
} as const

type Rgb = [number, number, number]
const rgb = (h: string): Rgb => { const n = parseInt(h.replace('#', ''), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255] }

// distanze con segno (negativo = dentro), in coordinate 0-1 della tela
const rettangolo = (x: number, y: number, cx: number, cy: number, hx: number, hy: number, r: number) => {
  const qx = Math.abs(x - cx) - hx + r, qy = Math.abs(y - cy) - hy + r
  return Math.hypot(Math.max(qx, 0), Math.max(qy, 0)) + Math.min(Math.max(qx, qy), 0) - r
}
const rombo = (x: number, y: number, cx: number, cy: number, rx: number, ry: number) => (Math.abs(x - cx) / rx + Math.abs(y - cy) / ry - 1) * Math.min(rx, ry) / Math.SQRT2

/** Quanto è coperto il punto: 0 fuori, 1 dentro (bordo morbido largo un pixel). */
const copre = (d: number, px: number) => Math.min(1, Math.max(0, 0.5 - d / px))

/** L'icona in RGBA, lato × lato pixel. */
export function disegnaIcona (colore: string, lato: number): Uint8Array {
  const [r, g, b] = rgb(colore), scuro: Rgb = [r * 0.72, g * 0.72, b * 0.72], px = 1 / lato
  const out = new Uint8Array(lato * lato * 4)
  for (let j = 0; j < lato; j++) for (let i = 0; i < lato; i++) {
    const x = (i + 0.5) / lato, y = (j + 0.5) / lato
    const fondo = copre(rettangolo(x, y, 0.5, 0.5, 0.47, 0.47, 0.16), px)
    if (!fondo) continue
    // sfumatura dall'alto (colore) al basso (più scuro)
    const t = y, c: Rgb = [r + (scuro[0] - r) * t, g + (scuro[1] - g) * t, b + (scuro[2] - b) * t]
    const piano = rettangolo(x, y, 0.5, 0.6, 0.33, 0.06, 0.025)
    const gambe = Math.min(rettangolo(x, y, 0.27, 0.75, 0.045, 0.13, 0.015), rettangolo(x, y, 0.73, 0.75, 0.045, 0.13, 0.015))
    const gemma = rombo(x, y, 0.5, 0.36, 0.15, 0.17)
    const bianco = copre(Math.min(piano, gambe, gemma), px)
    // la faccetta della gemma: metà destra un po' velata, così si legge come un solido
    const velo = gemma < 0 && x > 0.5 ? 0.18 : 0
    const k = bianco * (1 - velo)
    const o = (j * lato + i) * 4
    out[o] = Math.round(c[0] + (255 - c[0]) * k); out[o + 1] = Math.round(c[1] + (255 - c[1]) * k); out[o + 2] = Math.round(c[2] + (255 - c[2]) * k)
    out[o + 3] = Math.round(255 * fondo)
  }
  return out
}

const CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0 } return t })()
function crc32 (b: Uint8Array) { let c = 0xffffffff; for (const x of b) c = CRC[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0 }
function pezzo (tipo: string, dati: Uint8Array): Buffer {
  const t = Buffer.from(tipo, 'ascii'), l = Buffer.alloc(4), c = Buffer.alloc(4)
  l.writeUInt32BE(dati.length); c.writeUInt32BE(crc32(Buffer.concat([t, dati])))
  return Buffer.concat([l, t, dati, c])
}

/** RGBA → PNG. */
export function png (rgba: Uint8Array, lato: number): Buffer {
  const righe = Buffer.alloc(lato * (lato * 4 + 1))
  for (let j = 0; j < lato; j++) { righe[j * (lato * 4 + 1)] = 0; righe.set(rgba.subarray(j * lato * 4, (j + 1) * lato * 4), j * (lato * 4 + 1) + 1) }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(lato, 0); ihdr.writeUInt32BE(lato, 4); ihdr[8] = 8; ihdr[9] = 6
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), pezzo('IHDR', ihdr), pezzo('IDAT', deflateSync(righe)), pezzo('IEND', new Uint8Array(0))])
}

/** Più PNG in un ICO (Windows accetta PNG dentro l'ICO da Vista in poi). */
export function ico (immagini: { lato: number; png: Buffer }[]): Buffer {
  const testa = Buffer.alloc(6 + 16 * immagini.length); testa.writeUInt16LE(1, 2); testa.writeUInt16LE(immagini.length, 4)
  let posto = testa.length
  immagini.forEach((im, k) => {
    const o = 6 + 16 * k
    testa[o] = im.lato >= 256 ? 0 : im.lato; testa[o + 1] = im.lato >= 256 ? 0 : im.lato
    testa.writeUInt16LE(1, o + 4); testa.writeUInt16LE(32, o + 6); testa.writeUInt32LE(im.png.length, o + 8); testa.writeUInt32LE(posto, o + 12)
    posto += im.png.length
  })
  return Buffer.concat([testa, ...immagini.map((i) => i.png)])
}

/** Scrive icona.ico (16-256 px) e icona.png (256 px) del colore dato nella cartella data. */
export function scriviIcone (colore: string, cartella: string): { ico: string; png: string } {
  mkdirSync(cartella, { recursive: true })
  const lati = [16, 24, 32, 48, 64, 128, 256], imm = lati.map((l) => ({ lato: l, png: png(disegnaIcona(colore, l), l) }))
  const fi = `${cartella}/icona.ico`, fp = `${cartella}/icona.png`
  mkdirSync(dirname(fi), { recursive: true })
  writeFileSync(fi, ico(imm)); writeFileSync(fp, imm[imm.length - 1].png)
  return { ico: fi, png: fp }
}
