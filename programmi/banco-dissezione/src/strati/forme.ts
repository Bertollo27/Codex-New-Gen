// LE FORME DEGLI STRATI E DEI GUSCI nel fascicolo, e il passaggio dalla misura al testo (funzioni pure, uguali nella
// pagina e nel programma). Un byte per triangolo per lo strato, due byte per punto saldato per la distanza (decimi di
// millimetro: ±3 m), un byte per punto per la zona del corpo, due byte per triangolo per il guscio.
import { byteInTesto, testoInByte } from '../colore/bitset.ts'
import { STRATI, type Gusci, type Guscio, type Strati } from './strati.ts'

export interface StratiSalvati {
  formato: 'strati-banco/1'; triangoli: number; punti: number
  strati: string; distanze: string; zone: string; gruppi: string[]
  percentuali: Record<string, number>; per_pezzo: Record<string, Record<string, number>>
}
export interface GusciSalvati { formato: 'gusci-banco/1'; triangoli: number; guscio: string; gusci: Guscio[] }

const testo = (a: ArrayBufferView) => byteInTesto(new Uint8Array(a.buffer, a.byteOffset, a.byteLength))
const DECIMI = 10000

export function stratiInTesto (s: Strati): StratiSalvati {
  const d = new Int16Array(s.distanze.length); for (let i = 0; i < d.length; i++) d[i] = Math.max(-32767, Math.min(32767, Math.round(s.distanze[i] * DECIMI)))
  return { formato: 'strati-banco/1', triangoli: s.strati.length, punti: s.distanze.length, strati: testo(s.strati), distanze: testo(d), zone: testo(s.zone), gruppi: s.gruppi, percentuali: s.percentuali, per_pezzo: s.perPezzo }
}
export function stratiDaTesto (x: StratiSalvati): Strati {
  const strati = testoInByte(x.strati, x.triangoli), zone = testoInByte(x.zone, x.punti), b = testoInByte(x.distanze, x.punti * 2)
  const d16 = new Int16Array(b.buffer, 0, x.punti), distanze = new Float32Array(x.punti); for (let i = 0; i < x.punti; i++) distanze[i] = d16[i] / DECIMI
  for (const v of strati) if (v >= STRATI.length) throw new Error('strato sconosciuto')
  return { strati, zone, distanze, gruppi: x.gruppi, percentuali: x.percentuali, perPezzo: x.per_pezzo }
}

export function gusciInTesto (g: Gusci): GusciSalvati {
  return { formato: 'gusci-banco/1', triangoli: g.guscio.length, guscio: testo(g.guscio), gusci: g.gusci }
}
export function gusciDaTesto (x: GusciSalvati): Gusci {
  const b = testoInByte(x.guscio, x.triangoli * 2), guscio = new Uint16Array(b.buffer, 0, x.triangoli)
  for (const v of guscio) if (v >= x.gusci.length) throw new Error('guscio sconosciuto')
  return { guscio, gusci: x.gusci }
}
