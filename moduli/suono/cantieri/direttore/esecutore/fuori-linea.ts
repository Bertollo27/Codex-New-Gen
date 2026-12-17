// Il rendering FUORI LINEA di un piano: stessa matematica di Web Audio (lettura del campione a velocità «rate» con
// interpolazione lineare, ciclo fra due punti, volume a rampe lineari). Serve alle prove e al confronto con il motore
// della libreria; dal vivo suona web.ts.
import type { PianoNota } from './resa.ts'

const volumeA = (punti: [number, number][], t: number) => {
  if (t <= punti[0][0]) return punti[0][1]
  for (let i = 1; i < punti.length; i++) if (t <= punti[i][0]) {
    const [t0, v0] = punti[i - 1], [t1, v1] = punti[i]; return t1 === t0 ? v1 : v0 + (v1 - v0) * (t - t0) / (t1 - t0)
  }
  return punti[punti.length - 1][1]
}

/** Somma i piani in un'uscita a «sr»; i campioni sono già alla stessa frequenza dell'uscita. */
export function rendi(piani: PianoNota[], campioni: Map<string, Float32Array>, sr: number, durata: number, uscita = new Float32Array(Math.ceil(durata * sr))): Float32Array {
  for (const p of piani) {
    const x = campioni.get(p.file); if (!x) continue
    for (const s of p.segmenti) {
      const i0 = Math.max(0, Math.round((p.inizio + s.da) * sr)), i1 = Math.min(uscita.length, Math.round((p.inizio + s.a) * sr))
      let pos = s.offset * sr
      const da = s.ciclo ? s.ciclo[0] * sr : 0, a = s.ciclo ? Math.min(s.ciclo[1] * sr, x.length - 1) : x.length - 1
      for (let i = i0; i < i1; i++) {
        if (s.ciclo && pos >= a) pos = da + (pos - a)
        if (pos >= x.length - 1) break
        const k = Math.floor(pos), f = pos - k, v = x[k] * (1 - f) + x[k + 1] * f
        uscita[i] += v * volumeA(s.volume, i / sr - p.inizio)
        pos += p.rate
      }
    }
  }
  return uscita
}
