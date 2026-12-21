// LO SCHELETRO DI PARTENZA (funzione pura, usata da pagina e programma): i punti delle foto, coi ritocchi di prima.
import type { PuntoRitoccato, Scheletro, ScheletroFoto } from './forme.ts'

/** Lo scheletro di partenza dalle foto, tenendo i ritocchi di uno scheletro di prima (se le foto sono state rifatte). */
export function daFoto (foto: ScheletroFoto, prima?: Scheletro | null): Scheletro {
  const punti: Record<string, PuntoRitoccato> = {}
  for (const [k, p] of Object.entries(foto.punti)) {
    const v = prima?.punti[k]
    punti[k] = { ...p, orig: [...p.xyz], ritoccato: !!v?.ritoccato, xyz: v?.ritoccato ? [...v.xyz] : [...p.xyz] }
  }
  return { punti }
}
