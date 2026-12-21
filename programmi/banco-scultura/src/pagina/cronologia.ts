// LA CRONOLOGIA DELLE AZIONI (Nico 21/12): ora sta nella base comune (comune/src/pagina/cronologia.ts, uguale in tutti
// i banchi). Qui solo l'aggancio dello scultore: ogni voce sa se è un gesto sui modelli (si può togliere da solo,
// `tocca` = le celle di 5 cm toccate, per l'avviso giallo) o un passo della scultura in argilla (solo indietro).
import { Cronologia, type VoceCronologia } from '../../../comune/src/pagina/cronologia.ts'
import { $ } from './stato.ts'

type Voce = VoceCronologia & { tipo: 'modello' | 'scultura'; gesto?: number }
interface Azioni { annulla (): boolean; ripeti (): boolean; togli (gesto: number): boolean }
let az: Azioni = { annulla: () => false, ripeti: () => false, togli: () => false }
export function collegaCronologia (a: Azioni) { az = a }

const cron: Cronologia = new Cronologia($('#cronologia'), {
  annulla: () => az.annulla(),
  ripeti: () => az.ripeti(),
  togli: (i): boolean => { const g: number | undefined = (cron.fatti[i] as Voce | undefined)?.gesto; return g != null && az.togli(g) },
}, {
  chiave: 'scultura.cronologia',
  nomeAttrezzo: (t) => document.querySelector(`#attrezzi button[data-t="${t}"]`)?.textContent ?? t,
  pulsanti: { radice: () => document.querySelector('#attrezzi'), attributo: 'data-t' },
})

/** Un'azione nuova (gesto sui modelli col suo numero e le celle che tocca, o passo della scultura). */
export function nuovaAzione (tipo: Voce['tipo'], attrezzo: string, nome: string, gesto?: number, tocca?: string[]) {
  cron.nuova(attrezzo, nome, { tocca, togliibile: gesto != null, tipo, gesto } as { tocca?: string[]; togliibile?: boolean })
}
export const ultimaFatta = () => cron.fatti.at(-1) as Voce | undefined
export const prossimaDaRipetere = () => cron.disfatti.at(-1) as Voce | undefined
export const segnaAnnullata = () => cron.annullata()
export const segnaRifatta = () => cron.rifatta()
/** Una scultura nuova o riaperta: i suoi passi di prima non valgono più (i gesti sui modelli restano). */
export function dimenticaScultura () {
  for (const p of [cron.fatti, cron.disfatti]) for (let i = p.length - 1; i >= 0; i--) if ((p[i] as Voce).tipo === 'scultura') p.splice(i, 1)
  cron.disegna()
}
