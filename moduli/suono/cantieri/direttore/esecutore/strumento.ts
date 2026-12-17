// Uno strumento della libreria pronto da suonare: l'SFZ letto, l'indice della resa e i campioni con il ciclo cucito.
import { cuciCiclo } from './ciclo.ts'
import { leggiSfz, type Indice } from './sfz.ts'
import type { StrumentoSfz } from './resa.ts'

export function strumentoDa(sfz: string, indice: Indice): StrumentoSfz & { cartella: string } {
  const { cartella, regioni } = leggiSfz(sfz)
  return { nome: indice.nome, tipo: indice.tipo, sr: indice.sr, regioni, note: indice.note ?? {}, cartella }
}

/** I campioni da caricare: per ogni file, i punti del ciclo da cucire (0,1 s di dissolvenza, come nella libreria). */
export function daCucire(s: StrumentoSfz): Map<string, [number, number] | null> {
  const m = new Map<string, [number, number] | null>()
  for (const r of s.regioni) m.set(r.file, r.ciclo === 'loop_continuous' && r.cicloA > r.cicloDa ? [r.cicloDa, r.cicloA] : null)
  return m
}
export function prepara(x: Float32Array, ciclo: [number, number] | null, sr: number): Float32Array {
  return ciclo ? cuciCiclo(x, ciclo[0], ciclo[1], Math.round(0.1 * sr)) : x
}
