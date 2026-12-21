// IL MOTORE IN SOTTOFONDO (Web Worker della finestra): tiene il campo e rifà la superficie, così la finestra non si
// blocca mai mentre si scolpisce. Riceve solo messaggi con un «op» e risponde con la rete (array trasferiti, non copiati).
import { DA_FOTO, type Griglia, type Ricetta, type Tratto } from '../forme/ricetta.ts'
import { aInt16, daInt16, daTriangoli } from './volume.ts'
import { Campo } from './campo.ts'
import { superficie, type Rete } from './superficie.ts'
import { traduci } from './traduci.ts'

export type Richiesta =
  | { op: 'carica'; ricetta: Ricetta; tratti: Tratto[] }      // ricetta nuova o versione aperta: rifà tutto e rigioca
  | { op: 'applica'; tratto: Tratto }                         // un tratto finito (pennello): resta
  | { op: 'inizia' }                                          // inizio di un gesto che si rifà a ogni movimento
  | { op: 'anteprima'; tratto: Tratto }                       // il gesto com'è adesso, partendo da com'era all'inizio
  | { op: 'conferma'; tratto: Tratto }                        // fine del gesto: resta
  | { op: 'fantasma'; ricetta: Ricetta; tratti: Tratto[] }   // la versione prima, per il confronto (campo a parte)
  | { op: 'traduci' }                                         // «Trasforma in ricetta»
  | { op: 'volume'; tri: Float32Array; griglia: Griglia }      // da modello ad argilla: il campo firmato in Int16
  | { op: 'tieni'; nome: string; dati: Int16Array }           // un volume da tenere pronto (si manda una volta sola)
export type Risposta = { id: number; ms: number; rete?: Rete; ricetta?: Ricetta; cambiate?: number; volume?: Int16Array; errore?: string }

let campo: Campo | null = null, ricetta: Ricetta | null = null, fermo: { rit: Float32Array; tot: Float32Array; maschera: Float32Array; copia: Float32Array | null } | null = null
let ultima: Rete | null = null

function stessaGriglia (a: Campo, r: Ricetta) { return a.NX === r.griglia.n[0] && a.NY === r.griglia.n[1] && a.NZ === r.griglia.n[2] && a.P0 === r.griglia.passo && a.LO.every((v, i) => v === r.griglia.lo[i]) }
function fotoSeServe (tr: Tratto) { if (tr.some((d) => DA_FOTO.has(d.t))) campo!.fotografa() }
function ripristina () { const c = campo!; c.rit.set(fermo!.rit); c.tot.set(fermo!.tot); c.maschera.set(fermo!.maschera); c.copia = fermo!.copia }

const volumi = new Map<string, Float32Array>()
/** Il volume di una ricetta nel campo (se la ricetta ne ha uno e il motore l'ha già ricevuto). */
function conVolume (c: Campo, r: Ricetta) {
  const v = r.volume ? volumi.get(r.volume.file) ?? null : null
  if (v && v.length !== c.N) throw new Error('Il volume non è della misura della griglia')
  c.volume = v; c.volumeNome = r.volume?.file ?? ''
}

function esegui (q: Richiesta): Omit<Risposta, 'id' | 'ms'> {
  if (q.op === 'tieni') { volumi.set(q.nome, daInt16(q.dati)); return {} }
  if (q.op === 'volume') return { volume: aInt16(daTriangoli(q.tri, q.griglia)) }
  if (q.op === 'fantasma') { const c = new Campo(q.ricetta.griglia); conVolume(c, q.ricetta); c.calcola(q.ricetta); c.azzeraRitocchi(); c.rigioca(q.tratti); return { rete: superficie(c, q.ricetta) } }
  if (q.op === 'carica') {
    if (!campo || !stessaGriglia(campo, q.ricetta)) campo = new Campo(q.ricetta.griglia)
    ricetta = q.ricetta; conVolume(campo, q.ricetta); campo.calcola(q.ricetta); campo.azzeraRitocchi(); campo.rigioca(q.tratti); fermo = null
  } else {
    if (!campo || !ricetta) throw new Error('Motore senza ricetta')
    if (q.op === 'traduci') { const t = traduci(campo, ricetta, ultima ?? superficie(campo, ricetta)); return { ricetta: t.ricetta, cambiate: t.cambiate } }
    if (q.op === 'applica') { fotoSeServe(q.tratto); for (const d of q.tratto) campo.pennellata(d) } else if (q.op === 'inizia') {
      campo.fotografa(); fermo = { rit: campo.rit.slice(), tot: campo.tot.slice(), maschera: campo.maschera.slice(), copia: campo.copia }; return {}
    } else { // anteprima e conferma ripartono da com'era all'inizio del gesto
      if (!fermo) throw new Error('Gesto non iniziato')
      ripristina(); for (const d of q.tratto) campo.pennellata(d)
      if (q.op === 'conferma') fermo = null
    }
  }
  ultima = superficie(campo, ricetta)
  return { rete: ultima }
}

self.onmessage = (e: MessageEvent<Richiesta & { id: number }>) => {
  const t0 = performance.now()
  let r: Risposta
  try { r = { id: e.data.id, ms: 0, ...esegui(e.data) } } catch (err) { r = { id: e.data.id, ms: 0, errore: (err as Error).message } }
  r.ms = Math.round(performance.now() - t0)
  // la rete dell'ultima risposta resta qui per «Trasforma in ricetta»: si manda una copia, l'originale non si trasferisce
  if (r.volume) { (self as unknown as Worker).postMessage(r, [r.volume.buffer]); return }
  const rete = r.rete && r.rete === ultima ? { v: ultima.v.slice(), i: ultima.i.slice(), massa: ultima.massa.slice(), maschera: ultima.maschera.slice() } : r.rete
  if (rete) r.rete = rete
  ;(self as unknown as Worker).postMessage(r, rete ? [rete.v.buffer, rete.i.buffer, rete.massa.buffer, rete.maschera.buffer] : [])
}
