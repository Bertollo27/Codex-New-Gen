// LE FORME che la pagina riceve dal programma (stesse di src/laboratorio, senza importare Node).
import type { Risposta } from '../../../comune/src/risposta.ts'
import type { Effetto } from '../laboratorio/effetti.ts'
import type { Elemento, Tavolo } from '../laboratorio/tavolo.ts'
import type { Sfogliata } from '../laboratorio/libreria.ts'
export type { Effetto, Elemento, Tavolo, Sfogliata, Risposta }

export interface PortaMovimenti {
  azione<T> (nome: string, dati?: unknown): Promise<Risposta<T>>
  scegliFile (tavolo: string): Promise<Risposta<Elemento[]>>
  nuovaScheda (): Promise<Risposta<boolean>>
  foto (richiesta: string, png: string): void
  suEvento (f: (x: { tipo: string; tavolo?: string; vista?: string; tempo?: number; richiesta?: string }) => void): void
}
declare global { interface Window { movimenti: PortaMovimenti } }
