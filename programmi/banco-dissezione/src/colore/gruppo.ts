// PROPOSTE SUL GRUPPO (Nico 21/12 19:23: «il riconoscitore potrebbe fare delle proposte sul gruppo? gli chiediamo di
// riconoscere che cosa è?»). Risposta del lavoro gruppo/1 del riconoscitore: gruppo-proposta/1, concordata col suo
// thread il 21/12. Si controlla qui (funzione pura) prima di tenerla nel gruppo; resta una proposta finché Nico non
// sceglie il tipo con ✓.
import { ErroreComune } from '../archivio/errori.ts'

export interface GruppoProposta {
  formato: 'gruppo-proposta/1'
  /** i primi tre tipi, sicurezza 0-1 = quota delle foto in cui quel tipo vince */
  tipi: { tipo: string; sicurezza: number; punteggio?: number }[]
  non_so: boolean
  colori: { rgb: string; quota: number; lab?: number[] }[]
  viste?: number
  facce_gruppo?: number
}

const no = (t: string) => new ErroreComune(`Proposta sul gruppo: ${t}`, 'BD-0019')
const parola = (x: unknown) => typeof x === 'string' && /^[a-z][a-z0-9_]{0,39}$/.test(x)
const frazione = (x: unknown) => typeof x === 'number' && Number.isFinite(x) && x >= 0 && x <= 1

export function propostaGruppoValida (x: unknown): GruppoProposta {
  const p = x as GruppoProposta
  if (!p || typeof p !== 'object' || p.formato !== 'gruppo-proposta/1') throw no('formato sconosciuto')
  if (!Array.isArray(p.tipi) || p.tipi.length > 3 || !p.tipi.every((t) => t && parola(t.tipo) && frazione(t.sicurezza))) throw no('tipi non validi')
  if (!Array.isArray(p.colori) || p.colori.length > 4 || !p.colori.every((c) => c && typeof c.rgb === 'string' && /^#[0-9a-f]{6}$/i.test(c.rgb) && frazione(c.quota))) throw no('colori non validi')
  return { formato: p.formato, tipi: p.tipi.map((t) => ({ tipo: t.tipo, sicurezza: +t.sicurezza.toFixed(3), ...(typeof t.punteggio === 'number' && Number.isFinite(t.punteggio) ? { punteggio: +t.punteggio.toFixed(3) } : {}) })), non_so: !!p.non_so,
    colori: p.colori.map((c) => ({ rgb: c.rgb.toLowerCase(), quota: +c.quota.toFixed(3) })), ...(Number.isInteger(p.viste) ? { viste: p.viste } : {}), ...(Number.isInteger(p.facce_gruppo) ? { facce_gruppo: p.facce_gruppo } : {}) }
}
