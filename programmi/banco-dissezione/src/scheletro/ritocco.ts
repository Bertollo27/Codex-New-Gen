// LO SCHELETRO RITOCCATO (cantiere: Nico 19/12 14:57-16:17, 20/12 05:06): parte dalle foto, Nico lo ritocca (maniglia,
// cursori, fette, centro del volume) e lo approva come ufficiale. Si salva da solo come voce «scheletro»; un ritocco dopo
// l'approvazione cambia la firma e il cancello si richiude da solo (motore della base comune).
import { leggi, salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import type { PuntoRitoccato, Scheletro, Xyz } from './forme.ts'
export { daFoto } from './partenza.ts'

export const VERSIONE_RITOCCO = '1'
/** Oltre questa distanza dalle foto un punto conta comunque come ritoccato (non si rifiuta più: Nico 21/12). */
export const SPOSTAMENTO_MAX = 0.5

const xyz = (x: unknown): x is Xyz => Array.isArray(x) && x.length === 3 && x.every((v) => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) < 1e4)

/**
 * Controlla lo scheletro che arriva dalla pagina e lo salva come voce «scheletro» (dopo «scheletro_foto»).
 * IL LAVORO DI NICO NON SI BLOCCA (21/12, un'ora di punti mai salvati): un punto storto non fa più rifiutare tutto lo
 * scheletro. I campi di contorno che mancano (viste, scarto, posizione delle foto) si completano; un punto lontano dalle
 * foto si salva comunque (lo ha messo Nico); solo un punto senza coordinate valide resta fuori, e lo si dice in `scartati`.
 */
export function salvaScheletro (ctx: Contesto, d: { codice: string; scheletro: unknown }): VoceSalvata & { scartati: string[] } {
  const s = d.scheletro as Scheletro
  if (!s || typeof s !== 'object' || !s.punti || typeof s.punti !== 'object') throw new ErroreComune('Scheletro: serve «punti»', 'BC-0001')
  const punti: Record<string, PuntoRitoccato> = {}, scartati: string[] = []
  for (const [k, p] of Object.entries(s.punti)) {
    if (!/^[a-zA-Z0-9_]{1,40}$/.test(k) || !p || typeof p !== 'object' || !xyz(p.xyz)) { scartati.push(k.slice(0, 40)); continue }
    const orig: Xyz = xyz(p.orig) ? p.orig : [...p.xyz]
    const lontano = Math.hypot(p.xyz[0] - orig[0], p.xyz[1] - orig[1], p.xyz[2] - orig[2]) > SPOSTAMENTO_MAX
    punti[k] = {
      xyz: p.xyz.map((v) => +v.toFixed(4)) as Xyz, orig, ritoccato: p.ritoccato === true || lontano,
      viste: Array.isArray(p.viste) ? p.viste.filter((v) => typeof v === 'number' && Number.isFinite(v)) : [],
      scarto_cm: typeof p.scarto_cm === 'number' && Number.isFinite(p.scarto_cm) ? p.scarto_cm : 0,
      ...(typeof p.stimato === 'string' ? { stimato: p.stimato } : {}), ...(p.segnato === true ? { segnato: true } : {})
    }
  }
  if (Object.keys(punti).length < 2) throw new ErroreComune('Scheletro: troppo pochi punti', 'BC-0001')
  const ritoccati = Object.values(punti).filter((p) => p.ritoccato).length
  const v = salva(ctx, { codice: d.codice, voce: 'scheletro', versione: VERSIONE_RITOCCO, parametri: { ritoccati }, dati: { punti } })
  return { ...v, scartati }
}

/** Lo stato dello scheletro per la pagina: bozza o ufficiale (approvazione valida sulla firma attuale). */
export function eUfficiale (ctx: Contesto, codice: string): boolean {
  const x = leggi(ctx, codice), a = x.approvazioni.scheletro_ufficiale
  return !!a && x.voci.scheletro?.firma === a.firma
}
