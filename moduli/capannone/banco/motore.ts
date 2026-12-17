// COME UN MOTORE ENTRA NEL BANCO. Ogni motore del capannone dà al banco queste cinque cose; il banco lo fa nascere sul
// mondo dello scenario, lo fa agire a ogni scatto dell'orologio e dopo ogni scatto ne legge le sonde. Quando il motore
// passa nel core continua a entrare nel banco allo stesso modo, così le prove restano le stesse (regola 6).

import type { Contesto } from '../../../server/porta.ts'
import type { Mondo } from './scenario.ts'

/** Uno scatto dell'orologio del mondo, in minuti dall'inizio della campagna. */
export interface Scatto { numero: number; da: number; a: number }

/** Le sei famiglie di controlli della parte A. */
export type Famiglia = 'confini' | 'conservazione' | 'coerenza' | 'derive' | 'ripetibilita' | 'isolamento'

/** Un controllo: null se va bene, altrimenti cosa non va (una riga, con la chiave fissa di chi sbaglia). */
export interface Sonda { id: string; famiglia: Famiglia; controlla(): string | null }

export interface MotoreBanco {
  id: string
  nome: string
  /** Fa nascere lo stato del motore sul mondo dello scenario; il seme è già quello del motore (figlio del mondo). */
  prepara(ctx: Contesto, mondo: Mondo, seme: number): void
  /** Agisce per uno scatto. */
  scatto(ctx: Contesto, s: Scatto): void
  /** I controlli di correttezza, letti dopo ogni scatto. */
  sonde(): Sonda[]
  /** Lo stato in un testo ordinato per chiave fissa: stesso seme e stessi scatti devono dare lo stesso testo. */
  stato(): string
  /** Per le derive: quante voci per fascia (es. PNG per gradino di stima), letto a fine giro. */
  distribuzioni?(): Record<string, Record<string, number>>
  /** A fine giro: chiude file e risorse del motore. */
  fine?(): void
}
