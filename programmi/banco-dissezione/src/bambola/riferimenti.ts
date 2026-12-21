// LE BAMBOLE DI RIFERIMENTO nel Banco (Node). I file RIF non stanno nel programma (la licenza del modello di partenza è
// ancora da chiarire): il master ne porta uno con «📥 Porta una bambola…», il Banco lo controlla e lo copia nella sua
// cartella dei dati (riferimenti/<codice>-v<versione>.json). Ogni modello sceglie la sua bambola: voce «bambola» del
// fascicolo (chiave, codice, versione, impronta del file), da cui dipendono spezzato, strati e pelle.
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { salva, type Contesto } from '../../../comune/src/fascicolo.ts'
import { sha256 } from '../../../comune/src/firme.ts'
import type { VoceSalvata } from '../../../comune/src/forme.ts'
import { ErroreComune } from '../archivio/errori.ts'
import { leggiRif } from './rif.ts'

export const VERSIONE_BAMBOLA = '1'
export interface RigaRiferimento { chiave: string; codice: string; versione: number; nome: string; altezza: number; impronta: string }

const cartellaRif = (ctx: Contesto) => join(ctx.dati, 'riferimenti')
const CHIAVE = /^RIF-\d{4}-v\d{1,3}$/
const fileDi = (ctx: Contesto, chiave: string) => { if (!CHIAVE.test(chiave)) throw new ErroreComune('Bambola sconosciuta', 'BC-0001'); return join(cartellaRif(ctx), `${chiave}.json`) }

/** Controlla il file RIF e lo copia fra i riferimenti del Banco (lo stesso file due volte non cambia niente). */
export function portaRiferimento (ctx: Contesto, byte: Uint8Array): RigaRiferimento {
  let j: unknown
  try { j = JSON.parse(Buffer.from(byte).toString('utf8')) } catch { throw new ErroreComune('Il file non è un .json leggibile', 'BD-0021') }
  let r
  try { r = leggiRif(j) } catch (e) { throw new ErroreComune(`${(e as Error).message}`, 'BD-0021') }
  const chiave = `${r.codice}-v${r.versione}`, f = join(cartellaRif(ctx), `${chiave}.json`)
  mkdirSync(cartellaRif(ctx), { recursive: true })
  if (!existsSync(f) || sha256(readFileSync(f)) !== sha256(byte)) writeFileSync(f, byte)
  return { chiave, codice: r.codice, versione: r.versione, nome: r.nome, altezza: r.altezza, impronta: sha256(byte).slice(0, 16) }
}

/** Le bambole portate nel Banco (si legge solo la testa di ogni file: nome, altezza). */
export function elencoRiferimenti (ctx: Contesto): RigaRiferimento[] {
  if (!existsSync(cartellaRif(ctx))) return []
  return readdirSync(cartellaRif(ctx)).filter((n) => CHIAVE.test(n.replace(/\.json$/, ''))).sort().flatMap((n) => {
    try {
      const b = readFileSync(join(cartellaRif(ctx), n)), j = JSON.parse(b.toString('utf8'))
      return [{ chiave: n.replace(/\.json$/, ''), codice: j.codice, versione: Number(j.versione) || 1, nome: String(j.nome ?? j.codice), altezza: Number(j.altezza_m), impronta: sha256(b).slice(0, 16) }]
    } catch { return [] }   // un file rotto non ferma l'elenco: non compare
  })
}

/** Il file di una bambola, per la pagina (che lo legge con leggiRif). */
export function leggiRiferimento (ctx: Contesto, chiave: string): { chiave: string; testo: string; impronta: string } {
  const f = fileDi(ctx, chiave)
  if (!existsSync(f)) throw new ErroreComune(`La bambola ${chiave} non è nel Banco: portala con «📥 Porta una bambola…»`, 'BD-0021')
  const b = readFileSync(f)
  return { chiave, testo: b.toString('utf8'), impronta: sha256(b).slice(0, 16) }
}

/** La bambola del modello: voce «bambola» con l'impronta del file (se il file cambia, ciò che dipende si rifà). */
export function scegliBambola (ctx: Contesto, d: { codice: string; rif: string }): VoceSalvata {
  const x = leggiRiferimento(ctx, d.rif), j = JSON.parse(x.testo)
  return salva(ctx, { codice: d.codice, voce: 'bambola', versione: VERSIONE_BAMBOLA, parametri: { rif: d.rif }, dati: { rif: d.rif, codice: j.codice, versione: Number(j.versione) || 1, nome: String(j.nome ?? j.codice), impronta: x.impronta } })
}
