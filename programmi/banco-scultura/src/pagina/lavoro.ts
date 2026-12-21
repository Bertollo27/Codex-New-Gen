// IL LAVORO IN CORSO: fra la pagina, il motore in sottofondo e il programma. Tiene la superficie aggiornata e dice
// agli altri pezzi della pagina quando è cambiata (colori, maniglie, sezione). Le versioni le salva il programma.
import { azzera, dopoModifica } from './bozza.ts'
import type { Pennellata, Ricetta, Tratto, Versione } from '../forme/ricetta.ts'
import { azione } from './chiamate.ts'
import type { Risposta as RispostaMotore } from '../motore/lavoratore.ts'
import { chiedi } from './motore.ts'
import { S, $, avvisa, copia } from './stato.ts'
import { colora, fantasma, mostra } from './vista.ts'
import { imp } from './strumenti.ts'
import { segnaUltimo } from './maglia.ts'

const dopo: (() => void)[] = []
/** Chi vuole sapere quando la superficie è cambiata (sezione, maniglie…). */
export const dopoRete = (f: () => void) => dopo.push(f)

function usa (r: RispostaMotore | null) {
  if (!r?.rete) return
  S.rete = r.rete; mostra(r.rete); colora(!!imp.scegli.colori)
  $('#stato').textContent = `${Math.round(r.rete.i.length / 3000)} mila triangoli · ${r.ms} ms · griglia ${S.ric.griglia.passo * 1000} mm`
  for (const f of dopo) f()
}
const male = (e: Error) => avvisa(`Il motore si è fermato: ${e.message}`, true)

/** Il motore riceve una volta sola l'argilla di una scultura nata da un modello importato (volume.bin). */
const volumiDati = new Set<string>()
export async function preparaVolume (codice: string, r: Ricetta) {
  if (!r.volume) return
  const nome = `${codice}/${r.volume.file}`
  if (volumiDati.has(nome)) return
  const b = await azione<Uint8Array>('scultura.volume', { codice, file: r.volume.file }); if (!b) return
  const dati = new Int16Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength))
  await chiedi({ op: 'tieni', nome: r.volume.file + '@' + codice, dati }); volumiDati.add(nome)
}
/** Il nome con cui il motore conosce il volume (lo stesso file in due sculture diverse resta distinto). */
export const conNomeVolume = (codice: string, r: Ricetta): Ricetta => r.volume ? { ...r, volume: { ...r.volume, file: r.volume.file + '@' + codice } } : r

/** Rifà tutto dalla ricetta in lavorazione e dai ritocchi (dopo una maniglia, un cursore o una versione aperta). */
let ricalcoloInCorso = false, ricalcoloDopo = false
export async function ricalcola () {
  if (!S.codice) return
  if (ricalcoloInCorso) { ricalcoloDopo = true; return }
  ricalcoloInCorso = true
  try { await preparaVolume(S.codice, S.ric); usa(await chiedi({ op: 'carica', ricetta: conNomeVolume(S.codice, S.ric), tratti: S.tratti })) } catch (e) { male(e as Error) }
  ricalcoloInCorso = false
  if (ricalcoloDopo) { ricalcoloDopo = false; void ricalcola() }
}
/** Un tratto finito (pennello): entra nei ritocchi e nel motore. */
export function applica (tr: Tratto) { if (!tr.length) return; S.tratti.push(tr); segnaModifica(); chiedi({ op: 'applica', tratto: tr }).then(usa, male) }
/** Un pezzo di pennellata mentre il mouse corre: va nel tratto in corso (già nei ritocchi) e nel motore. */
export function aggiungi (tr: Tratto, d: Pennellata[]) { tr.push(...d); chiedi({ op: 'applica', tratto: d }).then(usa, male) }
export function inizia () { void chiedi({ op: 'inizia' }) }
export function anteprima (tr: Tratto) { chiedi({ op: 'anteprima', tratto: tr }).then(usa, male) }
export function conferma (tr: Tratto) { if (tr.length) { S.tratti.push(tr); segnaModifica() } chiedi({ op: 'conferma', tratto: tr }).then(usa, male) }
export async function traduci () { return chiedi({ op: 'traduci' }) }

export function segnaModifica () {
  segnaUltimo('scultura')
  if (!S.modificata) { S.modificata = true; for (const f of quandoModifica) f() }
  dopoModifica(); aggiornaTitolo()
}
const quandoModifica: (() => void)[] = []
export const suModifica = (f: () => void) => quandoModifica.push(f)
export function aggiornaTitolo () {
  const v = S.versioni[S.att]
  $('#chi').textContent = v ? `${S.ric.nome} · v${v.n}${S.modificata ? ' + modifiche' : ''}` : ''
}

/** Apre una versione: la sua ricetta e i suoi ritocchi diventano il lavoro in corso. */
export function apriVersione (i: number) {
  S.att = i; const v = S.versioni[i]; S.ric = copia(v.ricetta); S.tratti = copia(v.tratti); S.modificata = false; azzera()
  void ricalcola(); void aggiornaFantasma(); aggiornaTitolo()
}
/** La versione prima (non annullata), in trasparenza. */
export async function aggiornaFantasma () {
  const prima = S.versioni.slice(0, S.att).reverse().find((v: Versione) => !v.annullata)
  fantasma.visible = ($('#confronta') as HTMLInputElement).checked && !!prima
  if (!fantasma.visible || !prima) return
  try { await preparaVolume(S.codice, prima.ricetta); const r = await chiedi({ op: 'fantasma', ricetta: conNomeVolume(S.codice, prima.ricetta), tratti: prima.tratti }); if (r?.rete) mostra(r.rete, fantasma.geometry) } catch (e) { male(e as Error) }
}
