// AVVISI DELLE NOTE (Nico 22/12: le note e la chat dei banchi devono avvisare Claude da sole, «se no non serve a
// molto»: due note lasciate sul banco nessuno le aveva lette). Ogni nota entra in una coda sul disco,
// <dati>/avvisi/coda/<id>.json, e parte appena c'è rete verso la posta del master della casella (POST
// /v1/master/posta, una voce di tipo «banco»), la stessa dei «Non va»: lì la sveglia chiama chi smista.
// Si accende con «avvisi»: true in impostazioni.json (spento di base). La chiave della campagna sta solo nelle
// impostazioni in userData: mai nel repository, mai nelle note salvate, mai nei messaggi di errore.
// Stati: in_attesa → inviata → letta → risposta. «letta» e «risposta» li segna chi riceve (segna): oggi la casella
// non le rimanda al PC, quindi restano ferme a «inviata» finché la casella non avrà una strada per le risposte.
// Qui non si importa Electron.
import { mkdir, readdir, readFile, rename, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import type { StatoAvviso } from './pagina/avvisi.ts'
export { statoLeggibile } from './pagina/avvisi.ts'

export const CARTELLA_AVVISI = 'avvisi'
/** La casella non tiene voci più grandi di 20.000 caratteri: la foto si toglie se non ci sta. */
export const MAX_VOCE = 19_000
/** Pausa fra un tentativo e l'altro: 30 s, poi raddoppia, al massimo un'ora. */
export const PAUSA_BASE = 30_000, PAUSA_MAX = 3_600_000

export type { StatoAvviso }

export interface Nota {
  /** id locale (lettere, cifre, - e _, da 3 a 64): abbina la risposta */
  id: string
  banco: { codice: string; nome: string }
  scheda: { codice: string; nome: string }
  testo: string
  modello?: string
  /** punto o freccia sul modello, nelle coordinate del banco */
  punto?: number[]
  freccia?: number[][]
  /** foto piccola, «data:image/webp;base64,…» */
  foto?: string
  /** se la nota risponde a una risposta */
  rispondiA?: string
}

export interface Avviso extends Nota {
  stato: StatoAvviso
  creata: number
  tentativi: number
  /** prima di quando non si ritenta */
  prossimo: number
  inviata?: number
  fotoTolta?: boolean
  errore?: string
  risposta?: { testo: string; quando: number }
}

export interface ImpostazioniAvvisi { acceso: boolean; indirizzo: string | null; chiave: string | null }

/** Da impostazioni.json: { avvisi: true, casella: { indirizzo, chiave } }. Senza indirizzo o chiave non parte niente. */
export function impostazioniAvvisi (imp: unknown): ImpostazioniAvvisi {
  const i = (imp && typeof imp === 'object' ? imp : {}) as { avvisi?: unknown; casella?: { indirizzo?: unknown; chiave?: unknown } }
  const indirizzo = typeof i.casella?.indirizzo === 'string' && /^https:\/\//.test(i.casella.indirizzo) ? i.casella.indirizzo.replace(/\/+$/, '') : null
  const chiave = typeof i.casella?.chiave === 'string' && i.casella.chiave.includes('.') ? i.casella.chiave : null
  return { acceso: i.avvisi === true, indirizzo, chiave }
}

const ID = /^[\w-]{3,64}$/
const corto = (s: string, n: number) => s.length > n ? s.slice(0, n - 1) + '…' : s

/** Il titolo che legge chi smista: «Banco scultura · Archetipi 0 · <inizio del testo>». */
export function titoloNota (n: Nota): string {
  return `${n.banco.nome} · ${n.scheda.nome} · ${corto(n.testo.replace(/\s+/g, ' ').trim(), 80)}`
}

/** La voce per la casella. Se non ci sta, prima si toglie la foto, poi si accorcia il testo. */
export function voceDiNota (n: Nota): { voce: Record<string, unknown>; fotoTolta: boolean } {
  if (!ID.test(n.id)) throw new Error(`id della nota non valido: ${n.id}`)
  const v: Record<string, unknown> = {
    id: n.id, tipo: 'banco', voce: `banco/${n.banco.codice}/${n.scheda.codice}`, titolo: titoloNota(n),
    banco: n.banco, scheda: n.scheda, testo: n.testo,
    ...(n.modello ? { modello: n.modello } : {}), ...(n.punto ? { punto: n.punto } : {}), ...(n.freccia ? { freccia: n.freccia } : {}),
    ...(n.rispondiA ? { rispondiA: n.rispondiA } : {}), ...(n.foto ? { foto: n.foto } : {}),
  }
  let fotoTolta = false
  if (JSON.stringify(v).length > MAX_VOCE && v.foto) { delete v.foto; fotoTolta = true }
  const eccesso = JSON.stringify(v).length - MAX_VOCE
  if (eccesso > 0) v.testo = corto(n.testo, Math.max(200, n.testo.length - eccesso - 10))
  return { voce: v, fotoTolta }
}

type Invia = (indirizzo: string, init: { method: string; headers: Record<string, string>; body: string; signal?: AbortSignal }) => Promise<{ ok: boolean; status: number }>

/** La coda delle note di un banco. «invia» è la fetch (nelle prove una finta), «ora» l'orologio. */
export class Avvisi {
  private readonly cartella: string
  private readonly imp: () => ImpostazioniAvvisi
  private readonly invia: Invia
  private readonly ora: () => number
  private inCorso: Promise<number> | null = null
  constructor (dati: string, imp: () => ImpostazioniAvvisi, invia: Invia = fetch, ora: () => number = Date.now) {
    this.cartella = join(dati, CARTELLA_AVVISI, 'coda'); this.imp = imp; this.invia = invia; this.ora = ora
  }

  private file (id: string) { return join(this.cartella, `${id}.json`) }
  private async scrivi (a: Avviso) {
    await mkdir(this.cartella, { recursive: true })
    const f = this.file(a.id), t = f + '.tmp'
    await writeFile(t, JSON.stringify(a, null, 1)); await rename(t, f)
  }

  /** Una nota nuova entra in coda (anche ad avvisi spenti: partirà quando si accendono). */
  async metti (n: Nota): Promise<Avviso> {
    voceDiNota(n) // controlla l'id prima di salvarla
    const a: Avviso = { ...n, stato: 'in_attesa', creata: this.ora(), tentativi: 0, prossimo: 0 }
    await this.scrivi(a)
    void this.giro()
    return a
  }

  /** Tutte le note, dalla più vecchia. */
  async elenco (): Promise<Avviso[]> {
    let nomi: string[] = []
    try { nomi = (await readdir(this.cartella)).filter((n) => n.endsWith('.json')) } catch { return [] }
    const r: Avviso[] = []
    for (const n of nomi) { try { r.push(JSON.parse(await readFile(join(this.cartella, n), 'utf8'))) } catch { /* file a metà: lo salta */ } }
    return r.sort((a, b) => a.creata - b.creata || a.id.localeCompare(b.id))
  }

  /** Chi riceve segna letta o risposta (o la pagina quando la risposta arriva da un'altra strada). */
  async segna (id: string, stato: 'letta' | 'risposta', risposta?: string): Promise<Avviso | null> {
    let a: Avviso
    try { a = JSON.parse(await readFile(this.file(id), 'utf8')) } catch { return null }
    a.stato = stato
    if (stato === 'risposta' && risposta) a.risposta = { testo: risposta, quando: this.ora() }
    await this.scrivi(a)
    return a
  }

  /** Spedisce le note in attesa il cui turno è venuto; ritorna quante sono partite. Un giro alla volta. */
  giro (): Promise<number> {
    if (!this.inCorso) this.inCorso = this.spedisci().finally(() => { this.inCorso = null })
    return this.inCorso
  }

  private async spedisci (): Promise<number> {
    const imp = this.imp()
    if (!imp.acceso || !imp.indirizzo || !imp.chiave) return 0
    const ora = this.ora(), pronte = (await this.elenco()).filter((a) => a.stato === 'in_attesa' && a.prossimo <= ora).slice(0, 50)
    if (!pronte.length) return 0
    const voci = pronte.map((a) => voceDiNota(a))
    let errore: string | null = null
    try {
      const r = await this.invia(`${imp.indirizzo}/v1/master/posta`, {
        method: 'POST',
        headers: { authorization: `Bearer ${imp.chiave}`, 'content-type': 'application/json' },
        body: JSON.stringify({ voci: voci.map((v) => v.voce) }),
        signal: AbortSignal.timeout(20_000),
      })
      if (!r.ok) errore = `la casella ha risposto ${r.status}`
    } catch (e) { errore = `casella non raggiunta (${e instanceof Error ? e.name : 'errore'})` }
    for (let i = 0; i < pronte.length; i++) {
      const a = pronte[i]
      if (errore) {
        a.tentativi++; a.errore = errore
        a.prossimo = ora + Math.min(PAUSA_MAX, PAUSA_BASE * 2 ** (a.tentativi - 1))
      } else {
        a.stato = 'inviata'; a.inviata = ora; delete a.errore
        if (voci[i].fotoTolta) a.fotoTolta = true
      }
      await this.scrivi(a)
    }
    return errore ? 0 : pronte.length
  }

  /** Ritenta da solo ogni «ogniMs» (di base un minuto); ritorna la funzione che lo ferma. */
  avvia (ogniMs = 60_000): () => void {
    void this.giro()
    const t = setInterval(() => { void this.giro() }, ogniMs)
    t.unref?.()
    return () => clearInterval(t)
  }
}
