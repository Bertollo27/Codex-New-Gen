// IL CATALOGO DELLA BOTTEGA (specifiche/001-catalogo.md): gli stili validati entrano dalla porta (aggiungi), si tolgono
// e si rimettono senza perdere nulla. Ogni versione entrata resta in archivio, immutabile, in stili/STL-nnnn/vN/.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs'
import { join } from 'node:path'
import type { Catalogo, InArrivo, RigaCatalogo, Stile, StileInBottega } from '../forme/stile.ts'
import { aggiungiRiga, scriviJson } from './base.ts'
import { ErroreBottega, leggiJson } from './errori.ts'
import { CODICE_STILE, improntaPacchetto, leggiPacchetto } from './pacchetto.ts'
import { nomiProfili } from './profili.ts'

export interface Contesto { dati: string; adesso?: () => string }

export const ora = (ctx: Contesto) => (ctx.adesso ?? (() => new Date().toISOString().slice(0, 19)))()
const fileCatalogo = (ctx: Contesto) => join(ctx.dati, 'catalogo.json')
export const cartellaVersione = (ctx: Contesto, codice: string, v: number) => join(ctx.dati, 'stili', codice, `v${v}`)
export const cartellaInArrivo = (ctx: Contesto) => join(ctx.dati, 'in-arrivo')
export const registra = (ctx: Contesto, azione: string, dati: Record<string, unknown>) =>
  aggiungiRiga(join(ctx.dati, 'registro.jsonl'), { quando: ora(ctx), azione, ...dati })

export function leggiCatalogo (ctx: Contesto): Catalogo {
  const f = fileCatalogo(ctx)
  if (!existsSync(f)) return { formato: 'bottega-catalogo/1', stili: {} }
  const c = leggiJson<Catalogo>(() => readFileSync(f, 'utf8'), 'BP-0012', 'Catalogo')
  if (c?.formato !== 'bottega-catalogo/1' || typeof c.stili !== 'object') throw new ErroreBottega('Catalogo: formato sconosciuto', 'BP-0012')
  return c
}

function riga (ctx: Contesto, codice: string): { c: Catalogo; r: RigaCatalogo } {
  if (!CODICE_STILE.test(codice)) throw new ErroreBottega(`Codice di stile non valido: ${codice}`, 'BP-0001')
  const c = leggiCatalogo(ctx), r = c.stili[codice]
  if (!r) throw new ErroreBottega(`${codice} non è in bottega`, 'BP-0007')
  return { c, r }
}

/** Il pacchetto di una versione in archivio, ricontrollato. */
export function stile (ctx: Contesto, codice: string, versione?: number): Stile {
  const { r } = riga(ctx, codice), v = versione ?? r.versione
  if (!r.versioni.includes(v)) throw new ErroreBottega(`${codice} non ha la versione ${v}`, 'BP-0007')
  return leggiPacchetto(cartellaVersione(ctx, codice, v))
}

// Provvisoria: la copia di una cartella con verifica dell'impronta arriva dalla base comune (thread del Banco).
function copiaControllata (da: string, a: string) {
  mkdirSync(a, { recursive: true })
  cpSync(da, a, { recursive: true })
  if (improntaPacchetto(a) !== improntaPacchetto(da)) { rmSync(a, { recursive: true, force: true }); throw new ErroreBottega('La copia del pacchetto non è uguale all\'originale: non entra nulla', 'BP-0013') }
}

export interface Aggiunto { riga: RigaCatalogo; giaDentro: boolean }

/** La porta: un pacchetto validato entra in bottega. L'originale resta dov'è. */
export function aggiungi (ctx: Contesto, cartella: string): Aggiunto {
  if (!existsSync(cartella) || !statSync(cartella).isDirectory()) throw new ErroreBottega('La cartella del pacchetto non esiste', 'BP-0001')
  const s = leggiPacchetto(cartella), c = leggiCatalogo(ctx), r = c.stili[s.codice], dest = cartellaVersione(ctx, s.codice, s.versione)
  if (r?.versioni.includes(s.versione)) {
    if (improntaPacchetto(dest) !== improntaPacchetto(cartella)) throw new ErroreBottega(`${s.codice} v${s.versione} è già in bottega con un contenuto diverso: serve una versione nuova`, 'BP-0005')
    return { riga: r, giaDentro: true }
  }
  if (r && s.versione < Math.max(...r.versioni)) throw new ErroreBottega(`${s.codice}: in bottega c'è già la v${Math.max(...r.versioni)}, questa è la v${s.versione}`, 'BP-0006')
  copiaControllata(cartella, dest)
  const nuova: RigaCatalogo = { codice: s.codice, nome: s.nome, stato: 'in_uso', versione: s.versione, versioni: [...(r?.versioni ?? []), s.versione].sort((a, b) => a - b), quando: ora(ctx) }
  c.stili[s.codice] = nuova
  scriviJson(fileCatalogo(ctx), c)
  registra(ctx, 'stile.aggiungi', { codice: s.codice, versione: s.versione, origine: cartella, decisione: s.decisione })
  return { riga: nuova, giaDentro: false }
}

function cambia (ctx: Contesto, codice: string, azione: string, f: (r: RigaCatalogo) => void): RigaCatalogo {
  const { c, r } = riga(ctx, codice)
  f(r); r.quando = ora(ctx)
  scriviJson(fileCatalogo(ctx), c)
  registra(ctx, azione, { codice, versione: r.versione, stato: r.stato })
  return r
}

/** Toglie lo stile dalla bottega: resta in archivio con tutte le versioni, si rimette con un clic. */
export const togli = (ctx: Contesto, codice: string) => cambia(ctx, codice, 'stile.togli', (r) => { r.stato = 'tolto' })
export const rimetti = (ctx: Contesto, codice: string) => cambia(ctx, codice, 'stile.rimetti', (r) => { r.stato = 'in_uso' })
/** Torna a una versione in archivio (o avanti alla più nuova). */
export function usaVersione (ctx: Contesto, codice: string, versione: number): RigaCatalogo {
  const { r } = riga(ctx, codice)
  if (!r.versioni.includes(versione)) throw new ErroreBottega(`${codice} non ha la versione ${versione}`, 'BP-0007')
  return cambia(ctx, codice, 'stile.versione', (x) => { x.versione = versione })
}

/** Tutti gli stili della bottega (in uso e tolti) con il pacchetto della versione in uso. */
export function elenco (ctx: Contesto): StileInBottega[] {
  return Object.values(leggiCatalogo(ctx).stili).sort((a, b) => a.codice.localeCompare(b.codice))
    .map((r) => { const s = stile(ctx, r.codice); return { riga: r, stile: s, profili: nomiProfili(ctx, s) } })
}

/** I pacchetti lasciati in in-arrivo/: cosa sono e se possono entrare. Non sposta nulla. */
export function inArrivo (ctx: Contesto): InArrivo[] {
  const d = cartellaInArrivo(ctx)
  if (!existsSync(d)) return []
  const c = leggiCatalogo(ctx)
  return readdirSync(d).sort().filter((n) => statSync(join(d, n)).isDirectory()).map((n): InArrivo => {
    const cartella = join(d, n)
    try {
      const s = leggiPacchetto(cartella), r = c.stili[s.codice], base = { cartella, codice: s.codice, nome: s.nome, versione: s.versione }
      if (!r) return { ...base, stato: 'nuovo' }
      if (r.versioni.includes(s.versione)) return improntaPacchetto(cartellaVersione(ctx, s.codice, s.versione)) === improntaPacchetto(cartella) ? { ...base, stato: 'già in bottega' } : { ...base, stato: 'non valido', motivo: 'stessa versione di uno stile in bottega, contenuto diverso' }
      return s.versione > Math.max(...r.versioni) ? { ...base, stato: 'versione nuova' } : { ...base, stato: 'non valido', motivo: 'versione più vecchia di quella in bottega' }
    } catch (e) {
      if (e instanceof ErroreBottega) return { cartella, stato: 'non valido', motivo: `${e.message} (${e.codice})` }
      throw e
    }
  })
}

/** Il file di un esempio di uno stile in bottega (per mostrarlo nella pagina). */
export function fileEsempio (ctx: Contesto, codice: string, n: number): string {
  const s = stile(ctx, codice), rel = s.esempi[n]
  if (!rel) throw new ErroreBottega(`${codice}: non c'è l'esempio ${n + 1}`, 'BP-0001')
  return join(cartellaVersione(ctx, codice, riga(ctx, codice).r.versione), rel)
}
