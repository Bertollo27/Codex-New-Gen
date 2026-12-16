// LA CODA DELLE ATTESE (Nico 16/12/2026, conversione a VibeRight): UNA sola coda per tutto il programma. Ogni
// richiesta al programma passa da server.ts e si iscrive qui; le pagine non contano niente, leggono soltanto il posto
// in coda e l'avanzamento dei loro pezzi e li mostrano col sigillo d'attesa (Attesa.tsx). I tempi sono regole del
// profilo e li controlla test/attesa.test.ts.
import type { Attesa } from '../../condiviso/tipi.ts'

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

type Voce = Attesa & { aperta: boolean }
const voci = new Map<string, Voce>()
const ordine: string[] = [] // la coda: chi aspetta ancora di partire, in ordine d'arrivo
const ascolti = new Set<() => void>()
let contatore = 0

const avvisa = () => { for (const f of ascolti) f() }

/** Entra in coda. Torna l'id dell'attesa (quello dato, se c'è). */
export function entra(id?: string, adesso = Date.now()): string {
  const k = id ?? `a${++contatore}`
  if (!voci.has(k)) { voci.set(k, { id: k, posto: null, avanzamento: null, da: adesso, aperta: false }); ordine.push(k); avvisa() }
  return k
}
/** Parte davvero (esce dalla coda d'attesa ma resta in caricamento). */
export function parte(id: string) { const i = ordine.indexOf(id); if (i >= 0) { ordine.splice(i, 1); const v = voci.get(id); if (v) v.aperta = true; avvisa() } }
/** Avanzamento fra 0 e 1, quando chi carica lo sa. */
export function avanza(id: string, quanto: number) { const v = voci.get(id); if (v) { v.avanzamento = Math.max(0, Math.min(1, quanto)); avvisa() } }
/** Finito (bene o male). */
export function esce(id: string) { parte(id); if (voci.delete(id)) avvisa() }

/** Come sta un'attesa: posto in coda (1 = la prossima) o null se è già partita; null se non c'è. */
export function leggi(id: string): Attesa | null {
  const v = voci.get(id); if (!v) return null
  const i = ordine.indexOf(id)
  return { id, posto: i < 0 ? null : i + 1, avanzamento: v.avanzamento, da: v.da }
}
/** Le attese più lunghe della soglia, per il sigillo generale della testata. */
export function lunghe(adesso = Date.now()): Attesa[] {
  return [...voci.keys()].map(leggi).filter((a): a is Attesa => !!a && adesso - a.da >= TEMPI.indicatoreDopoMs)
}
export function ascolta(f: () => void): () => void { ascolti.add(f); return () => { ascolti.delete(f) } }

/** Avvolge una richiesta: entra in coda, parte, esce comunque vada. */
export async function inAttesa<T>(fai: () => Promise<T>, id?: string): Promise<T> {
  const k = entra(id)
  try { parte(k); return await fai() } finally { esce(k) }
}
