// RIFARE IL TAGLIO NEL SOLCO su un modello già analizzato (Nico 22/12 02:40: «lancialo a script su tutti i modelli
// analizzati»). Funzioni pure: i pezzi nati dalla scansione e mai toccati da Nico si sostituiscono coi pezzi tagliati
// lungo i solchi; tutto quello che Nico ha toccato (nome, tipo, gruppo, tag, triangoli messi o tolti, gruppi composti,
// zone confermate, pezzi registrati a mano) resta com'è, e i pezzi nuovi non gli rubano triangoli. Si può rilanciare
// quando il riconoscitore manda una scansione nuova: la chiave dice quale scansione e quale versione del taglio.
import { impacchetta, spacchetta } from './bitset.ts'
import type { ZonaColore, ZoneColore } from './forme.ts'
import type { PezzoProposto } from './proposta.ts'

/** Cambia quando cambia il taglio: i modelli già tagliati con la versione di prima si rifanno. */
export const VERSIONE_TAGLIO = '1'
export const chiaveTaglio = (contenutoScansione: string) => `taglio:${contenutoScansione.slice(0, 16)}:v${VERSIONE_TAGLIO}`
export const chiaveScansione = (contenutoScansione: string) => `scansione:${contenutoScansione.slice(0, 16)}`

const AUTOMATICI = new Set(['scansione', 'taglio_solco', 'taglio_rifatto'])
const conta = (f: Uint8Array) => { let n = 0; for (const x of f) n += x; return n }

/** Un pezzo della scansione che Nico non ha mai toccato: si può sostituire. */
export function pezzoIntatto (z: ZonaColore, z0: ZoneColore): boolean {
  if (!z.corpo || !z.passi.length || z.passi[0].azione !== 'scansione') return false
  if (!z.passi.every((p) => AUTOMATICI.has(String(p.azione)))) return false
  if (z.gruppo || z.tag?.length || z0.confermate?.includes(z.corpo)) return false
  if (z0.insiemi?.some((g) => g.pezzi.includes(z.id))) return false
  const tipo = String(z.passi[0].tipo ?? '')
  if (z.materiale !== (tipo === 'pelle' ? 'pelle' : 'da taggare')) return false
  const auto = `${tipo.replace(/_/g, ' ')} · ${z.corpo.replace(/_/g, ' ')}`
  return z.nome === auto || z.nome === `${auto} · da guardare`
}

export interface EsitoRifai {
  zone: ZoneColore
  /** pezzi della scansione tolti perché mai toccati */
  tolti: number
  /** pezzi di Nico tenuti com'erano */
  tenuti: string[]
  /** pezzi nuovi messi, e quelli «da guardare» fra loro */
  messi: number; daGuardare: string[]
  /** triangoli dei pezzi nuovi lasciati ai pezzi di Nico */
  ceduti: number
  /** già fatto con questa scansione e questa versione: niente da cambiare */
  giaFatto: boolean
}

/**
 * Le zone del modello col taglio rifatto. «nuovi» sono i pezzi della scansione già tagliati (pezziDaProposta sulla
 * proposta corretta da catenaNelSolco), «contenuto» l'impronta della voce pezzi_proposta. Le zone senza zona del corpo
 * (il vecchio riconoscitore, i colori) restano e non contano: possono già coprire tutto il modello.
 */
export function rifaiTaglio (z0: ZoneColore, nuovi: PezzoProposto[], contenuto: string, adesso = Date.now()): EsitoRifai {
  const chiave = chiaveTaglio(contenuto)
  if (z0.applicate?.includes(chiave)) return { zone: z0, tolti: 0, tenuti: [], messi: 0, daGuardare: [], ceduti: 0, giaFatto: true }
  const n = z0.triangoli, tenute: ZonaColore[] = [], occupato = new Uint8Array(n), tenuti: string[] = []
  let tolti = 0
  for (const z of z0.zone) {
    if (pezzoIntatto(z, z0)) { tolti++; continue }
    tenute.push(z)
    if (z.corpo) {
      tenuti.push(z.nome)
      const f = spacchetta(z.facce, n)
      for (let t = 0; t < n; t++) if (f[t]) occupato[t] = 1
    }
  }
  let messi = 0, ceduti = 0
  const daGuardare: string[] = [], nuoveZone: ZonaColore[] = []
  for (const p of nuovi) {
    if (p.facce.length !== n) throw new Error(`pezzo «${p.nome}»: ${p.facce.length} triangoli invece di ${n}`)
    const f = new Uint8Array(n)
    for (let t = 0; t < n; t++) if (p.facce[t]) { if (occupato[t]) ceduti++; else f[t] = 1 }
    const k = conta(f)
    if (!k) continue
    const passi = p.passi.concat([{ azione: 'taglio_rifatto', chiave, versione: VERSIONE_TAGLIO }])
    nuoveZone.push({ id: `z-${adesso.toString(36)}-t${messi}`, nome: p.nome, materiale: p.materiale, nascosta: false, spenta: false, passi, n: k, facce: impacchetta(f), corpo: p.corpo })
    messi++
    if (p.nome.endsWith('da guardare')) daGuardare.push(p.nome)
  }
  const applicate = [...new Set([...(z0.applicate ?? []), chiaveScansione(contenuto), chiave])]
  return { zone: { ...z0, zone: tenute.concat(nuoveZone), applicate }, tolti, tenuti, messi, daGuardare, ceduti, giaFatto: false }
}
