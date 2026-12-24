// IL PANNELLO DEI CURSORI: il banco non sa quali cursori ha una ricetta. Li legge dal motore (regole/pannello.json),
// così quando il motore aggiunge un cursore il banco lo mostra senza riscriverlo. Il motore lo scrive, il banco legge.
//   pannello.json = { "cursori": [ { id, titolo, min, max, passo, predefinito, descrizione?, gruppo?, etichette? } ] }
//   etichette = [ { fino: 0.33, testo: "povera" }, … ] per dire a parole dove sta il cursore
//   "scelte": [ { id, campo: "sedute.composizione", titolo, valori: [ { id: "panche", testo: "panche" }, … ],
//                 predefinito: "automatica", descrizione?, gruppo? } ]   menu a tendina; il predefinito non va nella ricetta
// Un cursore con «gruppo» (es. «altro») resta chiuso sotto «Altro»: in vista c'è solo ciò che serve (Nico 24/12:
// «meno cose a schermo e più chiarezza grafica»).
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

import type { Cursore, Pannello, Scelta, Valore } from './pannello-forma.ts'
export type { Cursore, Etichetta, Pannello, Scelta, Valore } from './pannello-forma.ts'
export { etichetta } from './pannello-forma.ts'

/** Se il motore non ha ancora il pannello, il banco mostra almeno il lusso (la richiesta di Nico del 24/12). */
export const PANNELLO_DI_PARTENZA: Pannello = {
  cursori: [{
    id: 'lusso', titolo: 'Lusso', min: 0, max: 1, passo: 0.05, predefinito: 0.5,
    descrizione: 'Da povera a lussuosa: cambia forme, parti (braccioli, cuscini, intarsi) e legno',
    etichette: [{ fino: 0.25, testo: 'povera' }, { fino: 0.6, testo: 'comune' }, { fino: 0.85, testo: 'ricca' }, { fino: 1, testo: 'lussuosa' }],
  }],
}

const num = (x: unknown) => typeof x === 'number' && Number.isFinite(x) ? x : undefined
const testo = (x: unknown, max = 80) => typeof x === 'string' && x.trim() ? x.trim().slice(0, max) : undefined

/** Un cursore controllato: senza id, titolo o con min ≥ max si scarta (un dato rotto non ferma il pannello). */
export function cursore (x: unknown): Cursore | null {
  const d = (x && typeof x === 'object' ? x : {}) as Record<string, unknown>
  const id = typeof d.id === 'string' && /^[a-z_]{1,30}$/.test(d.id) ? d.id : undefined
  const titolo = testo(d.titolo, 40), min = num(d.min), max = num(d.max)
  if (!id || !titolo || min === undefined || max === undefined || min >= max) return null
  const passo = num(d.passo) && num(d.passo)! > 0 ? num(d.passo)! : (max - min) / 20
  const pred = Math.min(max, Math.max(min, num(d.predefinito) ?? min))
  const c: Cursore = { id, titolo, min, max, passo, predefinito: pred }
  const des = testo(d.descrizione, 300); if (des) c.descrizione = des
  const gr = testo(d.gruppo, 30); if (gr) c.gruppo = gr
  if (Array.isArray(d.etichette)) {
    const e = d.etichette.map((x) => ({ fino: num((x as { fino?: unknown; testo?: unknown })?.fino), testo: testo((x as { fino?: unknown; testo?: unknown })?.testo, 30) }))
      .filter((x): x is { fino: number; testo: string } => x.fino !== undefined && !!x.testo).sort((a, b) => a.fino - b.fino)
    if (e.length) c.etichette = e
  }
  return c
}

/** Un menu a scelta controllato: id, campo, titolo e almeno due valori; il predefinito deve essere fra i valori. */
export function scelta (x: unknown): Scelta | null {
  const d = (x && typeof x === 'object' ? x : {}) as Record<string, unknown>
  const id = typeof d.id === 'string' && /^[a-z_]{1,30}$/.test(d.id) ? d.id : undefined
  const campo = typeof d.campo === 'string' && /^[a-z_]{1,30}(\.[a-z_]{1,30})?$/.test(d.campo) ? d.campo : undefined
  const titolo = testo(d.titolo, 40)
  const visti = new Set<string | number>()
  const valori = (Array.isArray(d.valori) ? d.valori : []).map((v): Valore | null => {
    const o = (v && typeof v === 'object' ? v : {}) as Record<string, unknown>
    const i = (typeof o.id === 'string' && /^[a-z0-9_]{1,30}$/.test(o.id)) || (typeof o.id === 'number' && Number.isInteger(o.id) && o.id >= 0 && o.id <= 99) ? o.id as string | number : undefined
    if (i === undefined || visti.has(i)) return null
    visti.add(i); return { id: i, testo: testo(o.testo, 30) ?? String(i) }
  }).filter((v): v is Valore => !!v)
  if (!id || !campo || !titolo || valori.length < 2) return null
  const pred = valori.find((v) => v.id === d.predefinito)?.id ?? valori[0]!.id
  const c: Scelta = { id, campo, titolo, valori, predefinito: pred }
  const des = testo(d.descrizione, 300); if (des) c.descrizione = des
  const gr = testo(d.gruppo, 30); if (gr) c.gruppo = gr
  return c
}

/** Il pannello del motore: <codice>/../regole/pannello.json (o la cartella regole data). Rotto o mancante = quello di partenza, con avviso. */
export function leggiPannello (regole: string): Pannello {
  const f = join(regole, 'pannello.json')
  if (!existsSync(f)) return { ...PANNELLO_DI_PARTENZA, avviso: 'Il motore non ha ancora il pannello: mostro solo il lusso' }
  try {
    const d = JSON.parse(readFileSync(f, 'utf8').replace(/^\uFEFF/, '')) as Record<string, unknown>
    const cc = (Array.isArray(d.cursori) ? d.cursori : []).map(cursore).filter((c): c is Cursore => !!c)
    const visti = new Set<string>(), cursori = cc.filter((c) => !visti.has(c.id) && visti.add(c.id))
    if (!cursori.length) return { ...PANNELLO_DI_PARTENZA, avviso: 'Il pannello del motore non ha cursori validi: mostro solo il lusso' }
    const campi = new Set<string>()
    const scelte = (Array.isArray(d.scelte) ? d.scelte : []).map(scelta).filter((c): c is Scelta => !!c && !campi.has(c.campo) && !!campi.add(c.campo))
    return scelte.length ? { cursori, scelte } : { cursori }
  } catch {
    return { ...PANNELLO_DI_PARTENZA, avviso: 'Il pannello del motore non si legge: mostro solo il lusso' }
  }
}

