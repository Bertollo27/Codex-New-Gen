// LA LIBRERIA DEI MODELLI (Nico 20/12/2026 21:24) sulla libreria comune: un modello aperto nel Banco viene INCAMERATO,
// spostato con controllo dentro il suo fascicolo (<dati>/fascicoli/bd-…/modello/). Qui solo ciò che è del Banco: i
// formati 3D, i file che vanno con un .gltf o un .obj, e il .banco.json del cantiere che entra in cantiere/ e si importa.
import { existsSync, readFileSync, statSync } from 'node:fs'
import { basename, dirname, isAbsolute, join, normalize, sep } from 'node:path'
import { incamera as incameraComune, type Incamerato } from '../../../comune/src/libreria.ts'
import { registra, leggi, type Contesto } from '../../../comune/src/fascicolo.ts'
import { ErroreComune } from './errori.ts'
import { chiaveDi, importa } from './ponte.ts'

export { fileModello, restituisci } from '../../../comune/src/libreria.ts'
export const FORMATI = ['glb', 'gltf', 'fbx', 'obj', 'stl']
const MAX_BYTE = 1024 * 1024 * 1024

/** I file che vanno col modello, relativi alla sua cartella: solo quelli che esistono e stanno sotto di lei. */
export function compagniDi (percorso: string): string[] {
  const dir = dirname(percorso), est = percorso.toLowerCase().split('.').pop(), trovati = new Set<string>()
  const metti = (rel: string) => {
    if (!rel || /^[a-z]+:/i.test(rel) || isAbsolute(rel)) return   // data:, http:, percorsi assoluti: non sono file accanto
    const r = normalize(decodeURIComponent(rel))
    if (r.startsWith('..') || !existsSync(join(dir, r)) || statSync(join(dir, r)).isDirectory()) return
    trovati.add(r.split(sep).join('/'))
  }
  if (est === 'gltf') {
    let j: { buffers?: { uri?: string }[]; images?: { uri?: string }[] }
    try { j = JSON.parse(readFileSync(percorso, 'utf8')) } catch { throw new ErroreComune('Il .gltf non è un JSON leggibile', 'BD-0013') }
    for (const x of [...(j.buffers ?? []), ...(j.images ?? [])]) if (x.uri) metti(x.uri)
  } else if (est === 'obj') {
    const mtl = [...readFileSync(percorso, 'utf8').matchAll(/^mtllib\s+(.+)$/gm)].map((m) => m[1].trim())
    for (const m of mtl) {
      metti(m)
      if (!existsSync(join(dir, m))) continue
      // la trama è l'ultima parola della riga (prima ci sono le opzioni come -s 1 1 1)
      for (const t of readFileSync(join(dir, m), 'utf8').matchAll(/^\s*(?:map_\w+|bump|disp|norm)\s+(.+)$/gm)) metti(t[1].trim().split(/\s+/).pop() ?? '')
    }
  }
  return [...trovati]
}

/**
 * I file del Banco accanto al modello: il .banco.json del cantiere e la scansione a pezzi, col nome a chiave
 * (vulkaros.pezzi_proposta.json) o col nome del file (VULKAROS — Ember.pezzi_proposta.json, come la scrive lo studio dei
 * pezzi). Su Windows i nomi non badano alle maiuscole: lo stesso file non si prende due volte.
 */
export function accantoDi (p: string): { file: string; sotto: string }[] {
  const dir = dirname(p), chiave = chiaveDi(basename(p)), nome = basename(p).replace(/\.[^.]+$/, ''), visti = new Set<string>()
  return [chiave + '.banco.json', chiave + '.pezzi_proposta.json', nome + '.pezzi_proposta.json']
    .filter((f) => { const k = f.toLowerCase(); if (visti.has(k)) return false; visti.add(k); return true })
    .map((f) => ({ file: join(dir, f), sotto: 'cantiere' }))
}

export interface ModelloIncamerato extends Omit<Incamerato, 'accanto'> { importate: string[] }

/** Porta il modello nella libreria; se accanto c'erano il suo .banco.json del cantiere o la sua scansione a pezzi, entrano in cantiere/ e si importano. */
export function incamera (ctx: Contesto, percorso: string): ModelloIncamerato {
  const r = incameraComune(ctx, percorso, {
    formati: FORMATI, maxByte: MAX_BYTE, compagni: compagniDi,
    accanto: (p) => accantoDi(p),
  })
  let importate: string[] = []
  for (const f of r.accanto) {
    let j: Record<string, unknown> | null = null
    try { j = JSON.parse(readFileSync(f, 'utf8')) } catch { registra(ctx, r.fascicolo.codice, 'libreria.cantiere_illeggibile', { file: basename(f) }) }
    if (j) importate = importate.concat(importa(ctx, { codice: r.fascicolo.codice, json: j }).importate)
  }
  return { fascicolo: importate.length ? leggi(ctx, r.fascicolo.codice) : r.fascicolo, nuovo: r.nuovo, giaDentro: r.giaDentro, importate }
}
