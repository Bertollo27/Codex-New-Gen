// LA CODA DELLE ATTESE (Nico 16/12/2026, conversione a VibeRight): UNA sola coda per tutto il programma. Ogni
// richiesta al programma passa da server.ts e si iscrive qui; le pagine non contano niente, leggono soltanto il posto
// in coda e l'avanzamento dei loro pezzi e li mostrano col sigillo d'attesa (Attesa.tsx). I tempi sono regole del
// profilo e li controlla test/attesa.test.ts. Le soglie d'avviso per tipo le decide il server (lentezza.soglie):
// oltre la soglia il sigillo diventa ambra e, a fine attesa, server.ts la segna nel registro delle lentezze.
import type { Attesa, TipoAttesa } from '../../condiviso/attesa.ts'

/** I tempi di risposta (Nico 16/12/2026). */
export const TEMPI = {
  /** Ogni clic cambia aspetto entro questo tempo: vuol dire «ricevuto». */
  rispostaClicMs: 100,
  /** Un'azione normale risponde entro questo tempo. */
  rispostaAzioneMs: 200,
  /** Il sigillo d'attesa compare solo se si aspetta più di così (le attese brevi non lampeggiano). */
  indicatoreDopoMs: 600,
  /** Il sigillo si aggiorna al massimo tante volte al secondo. */
  aggiornamentiAlSecondo: 5,
  /** Oltre questo numero di sigilli in un riquadro se ne mostra uno solo, col totale. */
  massimoPerRiquadro: 8,
} as const

/** Un'attesa finita oltre la soglia del suo tipo: la riceve chi si iscrive con alLento (server.ts, per il registro). */
export interface AttesaLenta { cosa: string; tipo: TipoAttesa; durataMs: number }

type Voce = { id: string; cosa: string; tipo: TipoAttesa; avanzamento: number | null; da: number }
const voci = new Map<string, Voce>()
const ordine: string[] = [] // la coda: chi aspetta ancora di partire, in ordine d'arrivo
const ascolti = new Set<() => void>()
const lenti = new Set<(a: AttesaLenta) => void>()
let soglie: Readonly<Record<TipoAttesa, number>> | null = null
let contatore = 0

const avvisa = () => { for (const f of ascolti) f() }
const lenta = (v: Voce, adesso: number) => !!soglie && adesso - v.da >= soglie[v.tipo]

/** Le soglie d'avviso decise dal server; finché non arrivano nessuna attesa è segnata lenta. */
export function impostaSoglie(s: Readonly<Record<TipoAttesa, number>> | null) { soglie = s; avvisa() }

/** Entra in coda. Torna l'id dell'attesa (quello dato, se c'è). */
export function entra(id?: string, adesso = Date.now(), cosa?: string, tipo: TipoAttesa = 'azione'): string {
  const k = id ?? `a${++contatore}`
  if (!voci.has(k)) { voci.set(k, { id: k, cosa: cosa ?? k, tipo, avanzamento: null, da: adesso }); ordine.push(k); avvisa() }
  return k
}
/** Parte davvero (esce dalla coda d'attesa ma resta in caricamento). */
export function parte(id: string) { const i = ordine.indexOf(id); if (i >= 0) { ordine.splice(i, 1); avvisa() } }
/** Avanzamento fra 0 e 1, quando chi carica lo sa. */
export function avanza(id: string, quanto: number) { const v = voci.get(id); if (v) { v.avanzamento = Math.max(0, Math.min(1, quanto)); avvisa() } }
/** Finito (bene o male): se è stata lenta lo dice a chi ascolta. */
export function esce(id: string, adesso = Date.now()) {
  const v = voci.get(id); if (!v) return
  parte(id); voci.delete(id); avvisa()
  if (lenta(v, adesso)) for (const f of lenti) f({ cosa: v.cosa, tipo: v.tipo, durataMs: Math.round(adesso - v.da) })
}

/** Come sta un'attesa; null se non c'è. */
export function leggi(id: string, adesso = Date.now()): Attesa | null {
  const v = voci.get(id); if (!v) return null
  const i = ordine.indexOf(id)
  return { id, cosa: v.cosa, tipo: v.tipo, posto: i < 0 ? null : i + 1, avanzamento: v.avanzamento, da: v.da, lenta: lenta(v, adesso) }
}
/** Le attese più lunghe della soglia del sigillo, per il sigillo generale della testata. */
export function lunghe(adesso = Date.now()): Attesa[] {
  return [...voci.keys()].map((k) => leggi(k, adesso)).filter((a): a is Attesa => !!a && adesso - a.da >= TEMPI.indicatoreDopoMs)
}
export function ascolta(f: () => void): () => void { ascolti.add(f); return () => { ascolti.delete(f) } }
export function alLento(f: (a: AttesaLenta) => void): () => void { lenti.add(f); return () => { lenti.delete(f) } }

/** Avvolge una richiesta: entra in coda, parte, esce comunque vada. */
export async function inAttesa<T>(fai: () => Promise<T>, id?: string, cosa?: string, tipo: TipoAttesa = 'azione'): Promise<T> {
  const k = entra(id, Date.now(), cosa, tipo)
  try { parte(k); return await fai() } finally { esce(k) }
}
