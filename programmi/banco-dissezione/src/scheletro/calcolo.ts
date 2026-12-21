// LO SCHELETRO DALLE FOTO nel fascicolo: controlla ciò che arriva dall'officina, triangola e salva la voce
// «scheletro_foto» con la sua firma (versione del calcolo + regole + base + riconoscitore). Solo Node: si prova senza finestre.
import { salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import type { FotoModello, ScheletroFoto } from './forme.ts'
import { REGOLE, VERSIONE, scheletroDaFoto } from './triangola.ts'

/** Sotto questo numero di punti non c'è una figura umana riconosciuta (il cantiere usava la stessa soglia). */
export const PUNTI_MIN = 8

const numeri = (x: unknown, n: number) => Array.isArray(x) && x.length === n && x.every((v) => typeof v === 'number' && Number.isFinite(v))

/** Ciò che arriva dall'officina viene da un'altra finestra: si controlla la forma prima di usarlo. */
export function fotoValida (x: unknown): FotoModello {
  const f = x as FotoModello
  const ok = f && typeof f === 'object' && typeof f.base === 'number' && typeof f.riconoscitore === 'string' && Array.isArray(f.viste) &&
    f.viste.every((v) => typeof v.angolo === 'number' && numeri(v.proiezioneInversa, 16) && numeri(v.mondo, 16) && Array.isArray(v.punti) &&
      v.punti.every((p) => typeof p.x === 'number' && typeof p.y === 'number' && typeof p.visibilita === 'number'))
  if (!ok) throw new ErroreComune("L'officina ha mandato foto in una forma sconosciuta", 'BD-0016')
  return f
}

export function salvaScheletroFoto (ctx: Contesto, d: { codice: string; nome: string; foto: unknown }): { scheletro: ScheletroFoto; voce: VoceSalvata } {
  const foto = fotoValida(d.foto)
  const scheletro = scheletroDaFoto(foto, d.nome), n = Object.keys(scheletro.punti).length
  if (n < PUNTI_MIN) throw new ErroreComune(`Nelle foto non trovo una figura umana in piedi (${n} punti): gira il modello di fronte e riprova da quella vista`, 'BD-0017')
  const voce = salva(ctx, { codice: d.codice, voce: 'scheletro_foto', versione: VERSIONE, parametri: { regole: REGOLE, base: foto.base, riconoscitore: foto.riconoscitore, viste: foto.viste.map((v) => v.angolo) }, dati: scheletro })
  return { scheletro, voce }
}
