// LO SCHELETRO RITOCCATO (cantiere: Nico 19/12 14:57-16:17, 20/12 05:06): parte dalle foto, Nico lo ritocca (maniglia,
// cursori, fette, centro del volume) e lo approva come ufficiale. Si salva da solo come voce «scheletro»; un ritocco dopo
// l'approvazione cambia la firma e il cancello si richiude da solo (motore della base comune).
import { leggi, salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import type { PuntoRitoccato, Scheletro, Xyz } from './forme.ts'
export { daFoto } from './partenza.ts'

export const VERSIONE_RITOCCO = '1'
/** Quanto lontano può andare un punto da dove l'hanno messo le foto (i cursori del cantiere: ±20 cm). */
export const SPOSTAMENTO_MAX = 0.5

const xyz = (x: unknown): x is Xyz => Array.isArray(x) && x.length === 3 && x.every((v) => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) < 1e4)

/** Controlla lo scheletro che arriva dalla pagina e lo salva come voce «scheletro» (dopo «scheletro_foto»). */
export function salvaScheletro (ctx: Contesto, d: { codice: string; scheletro: unknown }): VoceSalvata {
  const s = d.scheletro as Scheletro
  if (!s || typeof s !== 'object' || !s.punti || typeof s.punti !== 'object') throw new ErroreComune('Scheletro: serve «punti»', 'BC-0001')
  const punti: Record<string, PuntoRitoccato> = {}
  for (const [k, p] of Object.entries(s.punti)) {
    if (!/^[a-zA-Z0-9_]{1,40}$/.test(k) || !p || !xyz(p.xyz) || !xyz(p.orig) || typeof p.ritoccato !== 'boolean' || !Array.isArray(p.viste) || typeof p.scarto_cm !== 'number') throw new ErroreComune(`Scheletro: punto «${k}» non valido`, 'BC-0001')
    // un punto messo col clic sul modello (segnato) è una scelta di Nico: può stare lontano da dove l'avevano messo le foto
    if (p.segnato !== true && Math.hypot(p.xyz[0] - p.orig[0], p.xyz[1] - p.orig[1], p.xyz[2] - p.orig[2]) > SPOSTAMENTO_MAX) throw new ErroreComune(`Scheletro: «${k}» è a più di ${SPOSTAMENTO_MAX * 100} cm dal punto delle foto`, 'BC-0001')
    punti[k] = { xyz: p.xyz.map((v) => +v.toFixed(4)) as Xyz, orig: p.orig, ritoccato: p.ritoccato, viste: p.viste.filter((v) => typeof v === 'number'), scarto_cm: p.scarto_cm, ...(typeof p.stimato === 'string' ? { stimato: p.stimato } : {}), ...(p.segnato === true ? { segnato: true } : {}) }
  }
  if (Object.keys(punti).length < 2) throw new ErroreComune('Scheletro: troppo pochi punti', 'BC-0001')
  const ritoccati = Object.values(punti).filter((p) => p.ritoccato).length
  const v = salva(ctx, { codice: d.codice, voce: 'scheletro', versione: VERSIONE_RITOCCO, parametri: { ritoccati }, dati: { punti } })
  return v
}

/** Lo stato dello scheletro per la pagina: bozza o ufficiale (approvazione valida sulla firma attuale). */
export function eUfficiale (ctx: Contesto, codice: string): boolean {
  const x = leggi(ctx, codice), a = x.approvazioni.scheletro_ufficiale
  return !!a && x.voci.scheletro?.firma === a.firma
}
