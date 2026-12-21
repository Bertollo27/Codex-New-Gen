// COLORI CIELAB (funzioni pure): la distanza fra due colori in Lab (ΔE) segue l'occhio meglio di quella in RGB.
// Stesse formule del cantiere (sRGB, bianco D65).

export type Lab = [number, number, number]

/** sRGB 0-255 → luce lineare 0-1, una tabella per non ripetere la potenza milioni di volte */
export const LINEARE = Float32Array.from({ length: 256 }, (_, i) => { const c = i / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4 })

/** Dalla luce lineare (0-1): così le medie si fanno sulla luce, come fa l'occhio con i pixel vicini. */
export function labDaLineare (R: number, G: number, B: number): Lab {
  const h = (v: number) => v > 0.008856 ? Math.cbrt(v) : 7.787 * v + 16 / 116
  const x = h((R * 0.4124 + G * 0.3576 + B * 0.1805) / 0.95047), y = h(R * 0.2126 + G * 0.7152 + B * 0.0722), z = h((R * 0.0193 + G * 0.1192 + B * 0.9505) / 1.08883)
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)]
}

export const aLab = (r: number, g: number, b: number): Lab => labDaLineare(LINEARE[Math.round(r)], LINEARE[Math.round(g)], LINEARE[Math.round(b)])

export function labInRgb ([L, a, b]: Lab): [number, number, number] {
  const fy = (L + 16) / 116, fx = fy + a / 500, fz = fy - b / 200, h = (t: number) => t ** 3 > 0.008856 ? t ** 3 : (t - 16 / 116) / 7.787
  const x = h(fx) * 0.95047, y = h(fy), z = h(fz) * 1.08883
  const g = (c: number) => Math.round(255 * Math.max(0, Math.min(1, c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055)))
  return [g(3.2406 * x - 1.5372 * y - 0.4986 * z), g(-0.9689 * x + 1.8758 * y + 0.0415 * z), g(0.0557 * x - 0.204 * y + 1.057 * z)]
}

export const cssLab = (l: Lab) => `rgb(${labInRgb(l).join(',')})`
