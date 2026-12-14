// La CASSAFORTE del nucleo (regola A34, specs/001-cassaforte-centralino): l'ambiente protetto che custodisce le
// informazioni sensibili (chiavi dei servizi, segreti degli account). I valori stanno cifrati su disco (AES-256-GCM)
// in <dati>/cassaforte/cassaforte.json; la chiave che li apre sta FUORI dalla cartella dei dati
// (CODEX_CHIAVE_CASSAFORTE, di base ~/.codex-new-gen/chiave-cassaforte), così una copia dei dati (backup, altro PC)
// non porta chiavi leggibili. I valori si usano solo dentro il server: verso fuori escono nome, codice e data, mai il valore.

import { createCipheriv, createDecipheriv, randomBytes } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { homedir } from 'node:os'
import { dirname, join } from 'node:path'
import { nuovoCodice } from './codici.ts'

export interface LuogoCassaforte { dati: string; chiaveCassaforte?: string }
interface Voce { nome: string; iv: string; tag: string; cifrato: string; cambiata: string }
interface File { versione: 1; voci: Record<string, Voce> }
export interface VoceCassaforte { codice: string; nome: string; cambiata: string; leggibile: boolean }

const fileCassaforte = (l: LuogoCassaforte) => join(l.dati, 'cassaforte', 'cassaforte.json')
const fileChiave = (l: LuogoCassaforte) => l.chiaveCassaforte ?? process.env.CODEX_CHIAVE_CASSAFORTE ?? join(homedir(), '.codex-new-gen', 'chiave-cassaforte')

function scrivi(f: string, testo: string) {
  mkdirSync(dirname(f), { recursive: true })
  writeFileSync(f + '.tmp', testo, { mode: 0o600 }); renameSync(f + '.tmp', f)
}

function leggiFile(l: LuogoCassaforte): File {
  const f = fileCassaforte(l)
  return existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) as File : { versione: 1, voci: {} }
}

/** La chiave che apre la cassaforte; se manca e serve scrivere, si crea (le voci cifrate con una chiave persa restano «da reinserire»). */
function chiave(l: LuogoCassaforte, crea: boolean): Buffer | null {
  const f = fileChiave(l)
  if (existsSync(f)) return Buffer.from(readFileSync(f, 'utf8').trim(), 'hex')
  if (!crea) return null
  const k = randomBytes(32)
  scrivi(f, k.toString('hex'))
  return k
}

function apri(v: Voce, codice: string, k: Buffer | null): string | null {
  if (!k) return null
  try {
    const d = createDecipheriv('aes-256-gcm', k, Buffer.from(v.iv, 'base64'))
    d.setAAD(Buffer.from(codice)); d.setAuthTag(Buffer.from(v.tag, 'base64'))
    return Buffer.concat([d.update(Buffer.from(v.cifrato, 'base64')), d.final()]).toString('utf8')
  } catch { return null }
}

/** Custodisce un valore (nuovo, o al posto di quello del codice dato) e ne restituisce il codice fisso ch-XXXX. */
export function custodisci(l: LuogoCassaforte, nome: string, valore: string, codice?: string): string {
  const file = leggiFile(l)
  if (codice && !file.voci[codice]) throw new Error(`Chiave sconosciuta: ${codice}`)
  const c = codice ?? nuovoCodice('ch', Object.keys(file.voci))
  const k = chiave(l, true)!
  const iv = randomBytes(12)
  const x = createCipheriv('aes-256-gcm', k, iv)
  x.setAAD(Buffer.from(c))
  const cifrato = Buffer.concat([x.update(valore, 'utf8'), x.final()])
  file.voci[c] = { nome, iv: iv.toString('base64'), tag: x.getAuthTag().toString('base64'), cifrato: cifrato.toString('base64'), cambiata: new Date().toISOString() }
  scrivi(fileCassaforte(l), JSON.stringify(file, null, 1))
  return c
}

/** SOLO PER IL SERVER: il valore in chiaro, o null se manca o non si apre. Non va mai messo in una risposta. */
export function usa(l: LuogoCassaforte, codice: string): string | null {
  const v = leggiFile(l).voci[codice]
  return v ? apri(v, codice, chiave(l, false)) : null
}

export function togli(l: LuogoCassaforte, codice: string) {
  const file = leggiFile(l)
  if (!file.voci[codice]) return
  delete file.voci[codice]
  scrivi(fileCassaforte(l), JSON.stringify(file, null, 1))
}

/** Cosa c'è nella cassaforte, senza valori: leggibile = false se la chiave che lo apriva è andata persa (va reinserito). */
export function elenco(l: LuogoCassaforte): VoceCassaforte[] {
  const k = chiave(l, false)
  return Object.entries(leggiFile(l).voci).map(([codice, v]) => ({ codice, nome: v.nome, cambiata: v.cambiata, leggibile: apri(v, codice, k) !== null }))
}
