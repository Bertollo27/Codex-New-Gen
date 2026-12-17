// IL GIORNALE DEI FATTI (capannone, passo 2 del piano approvato da Nico il 17/12/2026). È la bacheca comune dei motori:
// chi fa qualcosa lo scrive qui, ogni motore ascolta solo i generi che gli servono e legge quello che gli serve. Non è
// un motore: non decide niente, tiene i fatti, chi li conosce e l'Annulla. Regole in SCHEDA.md.
// Sta in un file del capannone (dati/capannone/<campagna>.db), non nel file della campagna: finché i motori sono in
// prova non servono migrazioni del core (Nico 17/12).

import { mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { DatabaseSync, type StatementSync } from 'node:sqlite'
import type { Fatto, FattoLeggero, FattoNuovo, FiltroFatti, Fonte, Gravita, Origine } from '../../forme/fatti.ts'

/** Come il giornale scarica il WAL sul file (per le prove sul pc2): ogni quante pagine, o a ogni scrittura. */
export interface OpzioniGiornale { walPagine?: number; checkpointOgniScrittura?: boolean }

export type Cosa = 'scritto' | 'annullato'
export type Ascoltatore = (f: Fatto, cosa: Cosa) => void
export interface ErroreAscolto { chi: string; fatto: string; errore: string }
export interface Conti { fatti: number; annullati: number; conoscenze: number }

const GENERE = /^[a-z][a-z0-9.-]{0,39}$/
const CODICE_PERSONA = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$/
const GRAVITA: readonly Gravita[] = ['lieve', 'serio', 'enorme']
const ORIGINI: readonly Origine[] = ['motore', 'master', 'gioco', 'banco']
const MAX_DATI = 2048
const MAX_ERRORI = 100
/** Righe per persona che si accumulano fra le «nuove» prima di passare all'archivio (circa un giorno di un paese da 500). */
export const TRAVASO = 8192
/** Il mese dei riassunti: 30 giorni di gioco in minuti, contati dall'inizio della campagna. */
export const MESE = 30 * 1440

/** Il file del giornale di una campagna, accanto ai dati del programma. */
export const fileDelGiornale = (dati: string, campagna: string) => join(dati, 'capannone', `${campagna}.db`)

/** Un codice di persona passato da un motore: se manca o è sbagliato, un errore che dice cosa, non quello di SQLite. */
function valida(persona: unknown): string {
  if (typeof persona !== 'string' || !CODICE_PERSONA.test(persona)) throw new Error(`Codice di persona non valido: ${String(persona)}`)
  return persona
}

const id = (codice: string) => {
  const m = /^FT-(\d+)$/.exec(codice)
  if (!m) throw new Error(`Codice di fatto non valido: ${codice}`)
  return Number(m[1])
}

function controlla(f: FattoNuovo): void {
  if (!GENERE.test(f.genere ?? '')) throw new Error(`Genere di fatto non valido: ${f.genere}`)
  if (!Array.isArray(f.chi) || !f.chi.length) throw new Error('Un fatto vuole almeno chi l\'ha fatto')
  for (const p of [...f.chi, ...(f.a ?? []), ...(f.testimoni ?? [])]) {
    if (!CODICE_PERSONA.test(p)) throw new Error(`Codice di persona non valido: ${p}`)
  }
  if (!Number.isInteger(f.quando) || f.quando < 0) throw new Error('Il momento del fatto è in minuti interi dall\'inizio')
  if (f.gravita != null && !GRAVITA.includes(f.gravita)) throw new Error(`Gravità non valida: ${f.gravita}`)
  if (!ORIGINI.includes(f.origine)) throw new Error(`Origine non valida: ${f.origine}`)
  if (!f.da) throw new Error('Un fatto dice chi l\'ha scritto (da)')
  for (const v of Object.values(f.dati ?? {})) {
    if (!['string', 'number', 'boolean'].includes(typeof v)) throw new Error('I dettagli di un fatto sono solo valori semplici')
  }
  if (JSON.stringify(f.dati ?? {}).length > MAX_DATI) throw new Error('Dettagli del fatto troppo lunghi')
}

interface RigaDaRiassumere { id: number; genere: string; quando: number; da: string; persone: string; annullato: number }
interface Riga { id: number; genere: string; quando: number; dove: string | null; gravita: Gravita | null; segreto: number; origine: Origine; da: string; dati: string; persone: string; annullato: number }

export class Giornale {
  readonly db: DatabaseSync
  private ascolti: { chi: string; generi: Set<string> | null; fn: Ascoltatore }[] = []
  private ascoltiImparati: { chi: string; fn: (persona: string, codice: string) => void }[] = []
  /** Millisecondi spesi da ogni ascoltatore (per chi ascolta): il banco li toglie a chi scrive e li dà a chi ascolta. */
  private cronometro = new Map<string, number>()
  private sbagli: ErroreAscolto[] = []
  /** Sale a ogni cambio (fatto scritto, annullato, imparato): chi tiene una memoria dei calcoli sa quando rifarli. */
  versione = 0
  private q: Record<string, StatementSync>
  /** Righe in attesa nella tabella delle nuove (si travasano a TRAVASO). */
  private nuove = 0
  /** Le istruzioni delle letture leggere, preparate una volta per forma del filtro. */
  private leggeriSql = new Map<string, StatementSync>()

  /** Apre (o crea) il giornale nel file indicato; «:memory:» per un giornale che non resta. */
  private opzioni: OpzioniGiornale

  constructor(file: string, opzioni: OpzioniGiornale = {}) {
    this.opzioni = opzioni
    if (file !== ':memory:') mkdirSync(dirname(file), { recursive: true })
    this.db = new DatabaseSync(file)
    this.db.exec(`
      PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; PRAGMA cache_size = -32000; PRAGMA temp_store = MEMORY; PRAGMA wal_autocheckpoint = ${Math.max(0, Math.floor(opzioni.walPagine ?? 1000))}; PRAGMA journal_size_limit = 6291456;
      CREATE TABLE IF NOT EXISTS fatti (id INTEGER PRIMARY KEY AUTOINCREMENT, genere TEXT NOT NULL, quando INTEGER NOT NULL, dove TEXT,
        gravita TEXT, segreto INTEGER NOT NULL, origine TEXT NOT NULL, da TEXT NOT NULL, dati TEXT NOT NULL,
        persone TEXT NOT NULL, annullato INTEGER NOT NULL DEFAULT 0, motivo TEXT);
      CREATE INDEX IF NOT EXISTS fatti_genere ON fatti (genere, quando);
      CREATE INDEX IF NOT EXISTS fatti_quando ON fatti (quando);
      CREATE TABLE IF NOT EXISTS fatti_persone (persona TEXT NOT NULL, quando INTEGER NOT NULL, fatto INTEGER NOT NULL,
        ruolo TEXT NOT NULL, sa INTEGER NOT NULL, PRIMARY KEY (persona, quando, fatto, ruolo)) WITHOUT ROWID;
      CREATE TABLE IF NOT EXISTS fatti_persone_nuove (persona TEXT NOT NULL, quando INTEGER NOT NULL, fatto INTEGER NOT NULL,
        ruolo TEXT NOT NULL, sa INTEGER NOT NULL, PRIMARY KEY (persona, quando, fatto, ruolo)) WITHOUT ROWID;
      CREATE VIEW IF NOT EXISTS fatti_persone_tutte AS SELECT * FROM fatti_persone UNION ALL SELECT * FROM fatti_persone_nuove;
      CREATE TABLE IF NOT EXISTS conoscenze (persona TEXT NOT NULL, fatto INTEGER NOT NULL, quando INTEGER NOT NULL,
        fonte TEXT NOT NULL, PRIMARY KEY (persona, fatto)) WITHOUT ROWID;
      CREATE INDEX IF NOT EXISTS conoscenze_quando ON conoscenze (persona, quando);
      CREATE INDEX IF NOT EXISTS conoscenze_fatto ON conoscenze (fatto);
      CREATE TABLE IF NOT EXISTS riassunti (persona TEXT NOT NULL, mese INTEGER NOT NULL, genere TEXT NOT NULL, ruolo TEXT NOT NULL,
        quanti INTEGER NOT NULL, PRIMARY KEY (persona, mese, genere, ruolo)) WITHOUT ROWID;
    `)
    // Le righe per persona entrano in una tabella piccola di «nuove» e passano all'archivio a blocchi, ordinate: così ogni
    // scrittura tocca poche pagine sempre le stesse e l'archivio cresce in fila, invece di sporcare a caso pagine sparse
    // (sul pc2 era il costo che cresceva con la storia: il checkpoint doveva riscrivere pagine sempre più sparpagliate).
    this.q = {
      fatto: this.db.prepare('INSERT INTO fatti (genere, quando, dove, gravita, segreto, origine, da, dati, persone) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)'),
      persona: this.db.prepare('INSERT OR IGNORE INTO fatti_persone_nuove (persona, quando, fatto, ruolo, sa) VALUES (?, ?, ?, ?, ?)'),
      impara: this.db.prepare('INSERT OR IGNORE INTO conoscenze (persona, fatto, quando, fonte) VALUES (?, ?, ?, ?)'),
      // Chi c'era lo sa dalla sua riga del fatto (sa = 1); chi l'ha saputo dopo, dalle conoscenze.
      conosce: this.db.prepare(`SELECT 1 FROM fatti f WHERE f.id = ?2 AND f.annullato = 0 AND (
        EXISTS (SELECT 1 FROM fatti_persone_tutte p WHERE p.persona = ?1 AND p.quando = f.quando AND p.fatto = f.id AND p.sa = 1)
        OR EXISTS (SELECT 1 FROM conoscenze c WHERE c.persona = ?1 AND c.fatto = f.id))`),
      saPresente: this.db.prepare('SELECT fatto, quando FROM fatti_persone_tutte WHERE persona = ? AND sa = 1 ORDER BY quando DESC, fatto DESC LIMIT ?'),
      saDopo: this.db.prepare('SELECT fatto, quando FROM conoscenze WHERE persona = ? ORDER BY quando DESC LIMIT ?'),
      uno: this.db.prepare('SELECT * FROM fatti WHERE id = ?'),
      annulla: this.db.prepare('UPDATE fatti SET annullato = 1, motivo = ? WHERE id = ? AND annullato = 0'),
      // I fatti in cui c'entra «con» (?2) e che «persona» (?1) sa (per esserci stata, sa = 1, o per averlo saputo dopo):
      // i fatti che sa la prima diventano un indice in memoria e si scorrono una volta sola quelli della seconda.
      conosciutiCon: this.db.prepare(`SELECT f.* FROM fatti_persone_tutte b JOIN fatti f ON f.id = b.fatto WHERE b.persona = ?2 AND f.annullato = 0
        AND b.fatto IN (SELECT fatto FROM fatti_persone_tutte WHERE persona = ?1 AND sa = 1 UNION ALL SELECT fatto FROM conoscenze WHERE persona = ?1)
        GROUP BY f.id ORDER BY f.quando DESC, f.id DESC LIMIT ?3`),
      // Gli stessi fatti, ma solo fino al confine dato (?4 = ultimo id, ?5 = ultimo minuto): letture sugli indici
      // limitate, per chi tiene in memoria i fatti nati dopo il confine.
      conosciutiConFino: this.db.prepare(`SELECT f.* FROM fatti_persone_tutte b JOIN fatti f ON f.id = b.fatto WHERE b.persona = ?2 AND b.quando <= ?5 AND b.fatto <= ?4 AND f.annullato = 0
        AND b.fatto IN (SELECT fatto FROM fatti_persone_tutte WHERE persona = ?1 AND quando <= ?5 AND sa = 1 AND fatto <= ?4 UNION ALL SELECT fatto FROM conoscenze WHERE persona = ?1 AND fatto <= ?4)
        GROUP BY f.id ORDER BY f.quando DESC, f.id DESC LIMIT ?3`),
      confine: this.db.prepare('SELECT coalesce(max(id), 0) AS id, coalesce(max(quando), 0) AS quando FROM fatti'),
      conti: this.db.prepare('SELECT (SELECT count(*) FROM fatti) AS fatti, (SELECT count(*) FROM fatti WHERE annullato = 1) AS annullati, (SELECT count(*) FROM fatti_persone_tutte WHERE sa = 1) + (SELECT count(*) FROM conoscenze) AS conoscenze'),
      daRiassumere: this.db.prepare(`SELECT id, genere, quando, da, persone, annullato FROM fatti WHERE gravita = 'lieve' AND quando < ?
        AND origine <> 'master' AND NOT EXISTS (SELECT 1 FROM json_each(?) WHERE value = fatti.genere) ORDER BY id LIMIT 1000`),
      riassunto: this.db.prepare('INSERT INTO riassunti (persona, mese, genere, ruolo, quanti) VALUES (?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET quanti = quanti + excluded.quanti'),
      // a blocchi: le chiavi arrivano come JSON [[persona, quando, fatto, ruolo], …], i fatti come [id, …]
      togliPersone: this.db.prepare(`DELETE FROM fatti_persone WHERE (persona, quando, fatto, ruolo) IN
        (SELECT value ->> 0, value ->> 1, value ->> 2, value ->> 3 FROM json_each(?))`),
      togliPersoneNuove: this.db.prepare(`DELETE FROM fatti_persone_nuove WHERE (persona, quando, fatto, ruolo) IN
        (SELECT value ->> 0, value ->> 1, value ->> 2, value ->> 3 FROM json_each(?))`),
      quanteNuove: this.db.prepare('SELECT count(*) AS n FROM fatti_persone_nuove'),
      togliConoscenze: this.db.prepare('DELETE FROM conoscenze WHERE fatto IN (SELECT value FROM json_each(?))'),
      chiSaDopo: this.db.prepare('SELECT persona FROM conoscenze WHERE fatto = ?'),
      togliFatti: this.db.prepare('DELETE FROM fatti WHERE id IN (SELECT value FROM json_each(?))'),
      riassuntiDi: this.db.prepare('SELECT mese, genere, ruolo, quanti FROM riassunti WHERE persona = ? AND mese >= ? ORDER BY mese, genere, ruolo'),
      contiDi: this.db.prepare('SELECT count(*) AS fatti, coalesce(sum(annullato), 0) AS annullati FROM fatti WHERE da = ?'),
    }
    this.nuove = Number((this.q.quanteNuove.get() as { n: number }).n)
  }

  /** Scrive un fatto: chi l'ha fatto e i testimoni lo sanno subito, chi l'ha subito anche (se non è segreto). */
  scrivi(f: FattoNuovo): Fatto {
    return this.scriviTanti([f])[0]
  }

  /** Scrive più fatti in una volta sola (una transazione), poi li annuncia in ordine. */
  scriviTanti(nuovi: FattoNuovo[]): Fatto[] {
    nuovi.forEach(controlla)
    const ordina = (v?: string[]) => [...new Set(v ?? [])].sort()
    const scritti: Fatto[] = []
    let righeNuove = 0
    this.db.exec('BEGIN')
    try {
      for (const f of nuovi) {
        const dati = f.dati ?? {}
        const chi = ordina(f.chi), a = ordina(f.a), testimoni = ordina(f.testimoni)
        const r = this.q.fatto.run(f.genere, f.quando, f.dove ?? null, f.gravita ?? null, f.segreto ? 1 : 0, f.origine, f.da, JSON.stringify(dati), JSON.stringify({ chi, a, testimoni }))
        const n = Number(r.lastInsertRowid)
        // Una riga per persona coinvolta: serve a cercare per persona e dice se lo sa (chi l'ha subito non sa i segreti).
        const ruoli: [string[], 'chi' | 'a' | 'testimone', number][] = [[chi, 'chi', 1], [a, 'a', f.segreto ? 0 : 1], [testimoni, 'testimone', 1]]
        for (const [persone, ruolo, sa] of ruoli) for (const p of persone) righeNuove += Number(this.q.persona.run(p, f.quando, n, ruolo, sa).changes)
        scritti.push({
          codice: `FT-${n}`, genere: f.genere, chi, a, testimoni, dove: f.dove ?? null,
          quando: f.quando, gravita: f.gravita ?? null, segreto: !!f.segreto, origine: f.origine, da: f.da, dati: { ...dati }, annullato: false,
        })
      }
      this.db.exec('COMMIT')
    } catch (e) {
      this.db.exec('ROLLBACK')
      throw e
    }
    if (this.opzioni.checkpointOgniScrittura) this.db.exec('PRAGMA wal_checkpoint(PASSIVE)')
    this.versione++
    this.nuove += righeNuove
    if (this.nuove >= TRAVASO) this.travasa()
    for (const f of scritti) this.annuncia(f, 'scritto')
    return scritti
  }

  /** Ascolta i fatti dei generi indicati ('*' = tutti). Torna la funzione che smette di ascoltare. */
  ascolta(chi: string, generi: string[] | '*', fn: Ascoltatore): () => void {
    const a = { chi, generi: generi === '*' ? null : new Set(generi), fn }
    this.ascolti.push(a)
    return () => { this.ascolti = this.ascolti.filter((x) => x !== a) }
  }

  /** Un fatto per codice. */
  fatto(codice: string): Fatto | null {
    const r = this.q.uno.get(id(codice)) as Riga | undefined
    return r ? this.daRighe([r])[0] : null
  }

  /** I fatti che rispondono al filtro, i più recenti per primi. Con la persona si legge dal suo indice per tempo. */
  leggi(filtro: FiltroFatti = {}): Fatto[] {
    const dove: string[] = []
    const par: (string | number)[] = []
    const limite = Math.max(1, Math.min(filtro.limite ?? 1000, 100_000))
    const t = filtro.persona ? 'p' : 'f'
    if (filtro.persona) {
      dove.push('p.persona = ?')
      par.push(filtro.persona)
      if (filtro.ruolo) { dove.push('p.ruolo = ?'); par.push(filtro.ruolo) }
    }
    if (filtro.generi?.length) { dove.push(`f.genere IN (${filtro.generi.map(() => '?').join(', ')})`); par.push(...filtro.generi) }
    if (filtro.dal != null) { dove.push(`${t}.quando >= ?`); par.push(filtro.dal) }
    if (filtro.al != null) { dove.push(`${t}.quando < ?`); par.push(filtro.al) }
    if (!filtro.annullati) dove.push('f.annullato = 0')
    // Una persona sta al massimo in tre ruoli dello stesso fatto: se ne prendono il triplo e si tolgono i doppioni.
    const da = filtro.persona ? 'fatti_persone_tutte p JOIN fatti f ON f.id = p.fatto' : 'fatti f'
    const quanti = filtro.persona && !filtro.ruolo ? limite * 3 : limite
    const sql = `SELECT f.* FROM ${da}${dove.length ? ` WHERE ${dove.join(' AND ')}` : ''} ORDER BY ${t}.quando DESC, ${t === 'p' ? 'p.fatto' : 'f.id'} DESC LIMIT ${quanti}`
    const visti = new Set<number>()
    const righe = (this.db.prepare(sql).all(...par) as unknown as Riga[]).filter((r) => !visti.has(r.id) && !!visti.add(r.id)).slice(0, limite)
    return this.daRighe(righe)
  }

  /**
   * I fatti di una persona in forma leggera (senza dati né luogo, mai gli annullati), i più recenti per primi: costa
   * molto meno di leggi() quando poi se ne tengono pochi. Stessi filtri di leggi() tranne «annullati».
   */
  leggeri(filtro: FiltroFatti & { persona: string }): FattoLeggero[] {
    const persona = valida(filtro.persona)
    const dove = ['p.persona = ?', 'f.annullato = 0']
    const par: (string | number)[] = [persona]
    if (filtro.ruolo) { dove.push('p.ruolo = ?'); par.push(filtro.ruolo) }
    if (filtro.generi?.length) { dove.push(`f.genere IN (${filtro.generi.map(() => '?').join(', ')})`); par.push(...filtro.generi) }
    if (filtro.dal != null) { dove.push('p.quando >= ?'); par.push(filtro.dal) }
    if (filtro.al != null) { dove.push('p.quando < ?'); par.push(filtro.al) }
    const limite = Math.max(1, Math.min(filtro.limite ?? 1000, 100_000))
    const sql = `SELECT DISTINCT f.id, f.genere, f.quando, f.gravita, f.segreto, f.da, f.persone FROM fatti_persone_tutte p JOIN fatti f ON f.id = p.fatto
      WHERE ${dove.join(' AND ')} ORDER BY f.quando DESC, f.id DESC LIMIT ${limite}`
    let st = this.leggeriSql.get(sql)
    if (!st) { st = this.db.prepare(sql); this.leggeriSql.set(sql, st) }
    return (st.all(...par) as unknown as { id: number; genere: string; quando: number; gravita: Gravita | null; segreto: number; da: string; persone: string }[]).map((r) => {
      const x = JSON.parse(r.persone) as { chi: string[]; a: string[]; testimoni: string[] }
      return { codice: `FT-${r.id}`, genere: r.genere, quando: Number(r.quando), gravita: r.gravita, segreto: !!r.segreto, da: r.da, chi: x.chi, a: x.a, testimoni: x.testimoni }
    })
  }

  /** Più fatti interi per codice, in una lettura sola, nell'ordine dato (quelli che non ci sono più si saltano). */
  fatti(codici: string[]): Fatto[] {
    const ids = codici.map(id)
    const righe = new Map<number, Riga>()
    for (let i = 0; i < ids.length; i += 500) {
      const pezzo = ids.slice(i, i + 500)
      for (const r of this.db.prepare(`SELECT * FROM fatti WHERE id IN (${pezzo.map(() => '?').join(', ')})`).all(...pezzo) as unknown as Riga[]) righe.set(r.id, r)
    }
    return this.daRighe(ids.filter((n) => righe.has(n)).map((n) => righe.get(n)!))
  }

  /** Una persona viene a sapere un fatto (dalle voci, da un'indagine…). Torna falso se lo sapeva già. */
  impara(persona: string, codice: string, quando: number, fonte: Fonte): boolean {
    if (!CODICE_PERSONA.test(persona)) throw new Error(`Codice di persona non valido: ${persona}`)
    if (!this.fatto(codice)) throw new Error(`Fatto sconosciuto: ${codice}`)
    if (this.conosce(persona, codice)) return false
    const nuovo = Number(this.q.impara.run(persona, id(codice), quando, fonte).changes) > 0
    if (nuovo) {
      this.versione++
      for (const a of this.ascoltiImparati) {
        const t0 = performance.now()
        try { a.fn(persona, codice) } catch (e) { if (this.sbagli.length < MAX_ERRORI) this.sbagli.push({ chi: a.chi, fatto: codice, errore: e instanceof Error ? e.message : String(e) }) }
        this.cronometro.set(a.chi, (this.cronometro.get(a.chi) ?? 0) + performance.now() - t0)
      }
    }
    return nuovo
  }

  /** Ascolta chi viene a sapere un fatto dopo (impara). Torna la funzione che smette di ascoltare. */
  ascoltaImparati(chi: string, fn: (persona: string, codice: string) => void): () => void {
    const a = { chi, fn }
    this.ascoltiImparati.push(a)
    return () => { this.ascoltiImparati = this.ascoltiImparati.filter((x) => x !== a) }
  }

  /** Il confine del giornale adesso: l'ultimo codice scritto (come numero) e il minuto più avanti fra i fatti. */
  confine(): { id: number; quando: number } {
    const r = this.q.confine.get() as { id: number; quando: number }
    return { id: Number(r.id), quando: Number(r.quando) }
  }

  /** Come conosciuti(persona, limite, con), ma solo i fatti entro il confine dato (vedi confine()). */
  conosciutiFino(persona: string, con: string, fino: { id: number; quando: number }, limite = 1000): Fatto[] {
    persona = valida(persona); valida(con)
    if (!fino.id) return []
    return this.daRighe(this.q.conosciutiConFino.all(persona, con, Math.max(1, Math.min(limite, 100_000)), fino.id, fino.quando) as unknown as Riga[])
  }

  /** Se una persona conosce un fatto (gli annullati non li conosce nessuno). */
  conosce(persona: string, codice: string): boolean {
    persona = valida(persona)
    return !!this.q.conosce.get(persona, id(codice))
  }

  /**
   * I fatti che una persona conosce, i più recenti per primi. Legge solo la coda più recente dei suoi indici. Con «con»
   * solo quelli in cui c'entra anche l'altra persona: si parte dai fatti dell'altra e si guarda se la prima li sa.
   */
  conosciuti(persona: string, limite = 1000, con?: string): Fatto[] {
    persona = valida(persona)
    if (con !== undefined) valida(con)
    const quanti = Math.max(1, Math.min(limite, 100_000))
    if (con) return this.daRighe(this.q.conosciutiCon.all(persona, con, quanti) as unknown as Riga[])
    for (let finestra = quanti * 2 + 16; ; finestra *= 4) {
      const presenti = this.q.saPresente.all(persona, finestra) as { fatto: number; quando: number }[]
      const saputi = this.q.saDopo.all(persona, finestra) as { fatto: number; quando: number }[]
      const visti = new Map<number, number>()
      for (const k of [...presenti, ...saputi]) visti.set(Number(k.fatto), Math.max(visti.get(Number(k.fatto)) ?? -1, Number(k.quando)))
      const ordine = [...visti].sort((x, y) => y[1] - x[1] || y[0] - x[0]).map(([f]) => f)
      const righe = new Map<number, Riga>()
      for (let i = 0; i < ordine.length; i += 500) {
        const pezzo = ordine.slice(i, i + 500)
        for (const r of this.db.prepare(`SELECT * FROM fatti WHERE annullato = 0 AND id IN (${pezzo.map(() => '?').join(', ')})`).all(...pezzo) as unknown as Riga[]) righe.set(r.id, r)
      }
      const vivi = ordine.filter((f) => righe.has(f)).slice(0, quanti)
      if (vivi.length === quanti || (presenti.length < finestra && saputi.length < finestra)) return this.daRighe(vivi.map((f) => righe.get(f)!))
    }
  }

  /** Annulla un fatto (registro con Annulla): resta scritto, ma nessuno lo conta più; gli ascoltatori lo sanno. */
  annulla(codice: string, motivo: string): Fatto {
    if (!this.q.annulla.run(motivo, id(codice)).changes) throw new Error(`Fatto inesistente o già annullato: ${codice}`)
    const f = this.fatto(codice)!
    this.versione++
    this.annuncia(f, 'annullato')
    return f
  }

  /** Quanti fatti, annullati e conoscenze; con «da», solo fatti e annullati scritti da quel motore (le conoscenze sono di tutti). */
  conti(da?: string): Conti {
    const r = this.q.conti.get() as Record<string, number>
    const c = { fatti: Number(r.fatti), annullati: Number(r.annullati), conoscenze: Number(r.conoscenze) }
    if (da == null) return c
    const d = this.q.contiDi.get(da) as Record<string, number>
    return { ...c, fatti: Number(d.fatti), annullati: Number(d.annullati) }
  }

  /**
   * Riassume i fatti lievi sbiaditi (Nico 17/12/2026, «Riassumerli»): i fatti lievi scritti prima di «prima» si tolgono e
   * per ogni persona resta un conteggio per mese, genere e ruolo. Restano sempre i fatti del master e i generi in «salvo»
   * (quelli che nel catalogo non sbiadiscono). Gli annullati lievi si tolgono senza conteggio. Dopo, l'Annulla di quei
   * fatti non c'è più. Torna quanti fatti e annullati ha tolto, per autore.
   */
  riassumi(prima: number, salvo: string[] = []): Record<string, { fatti: number; annullati: number }> {
    const tolti: Record<string, { fatti: number; annullati: number }> = {}
    for (;;) {
      const righe = this.q.daRiassumere.all(prima, JSON.stringify(salvo)) as unknown as RigaDaRiassumere[]
      if (!righe.length) break
      this.togli(righe, tolti)
    }
    if (Object.keys(tolti).length) this.versione++
    return tolti
  }

  /**
   * Riassume proprio questi fatti (qualunque gravità), per il motore che sa quali sono sbiaditi per tutti quelli che li
   * sanno (le relazioni: un rancoroso ricorda i torti per sempre). Stessi conteggi di riassumi; i fatti del master restano.
   */
  riassumiFatti(codici: string[]): Record<string, { fatti: number; annullati: number }> {
    const tolti: Record<string, { fatti: number; annullati: number }> = {}
    const righe = codici.map((c) => this.q.uno.get(id(c)) as unknown as RigaDaRiassumere | undefined)
      .filter((r): r is RigaDaRiassumere => !!r && (r as unknown as Riga).origine !== 'master')
    for (let i = 0; i < righe.length; i += 500) this.togli(righe.slice(i, i + 500), tolti)
    if (Object.keys(tolti).length) this.versione++
    return tolti
  }

  /** Chi sa un fatto: chi c'era e lo sa (chi l'ha fatto, i testimoni, chi l'ha subito se non è segreto) e chi l'ha saputo dopo. */
  chiSa(f: Fatto): string[] {
    const dopo = (this.q.chiSaDopo.all(id(f.codice)) as { persona: string }[]).map((r) => r.persona)
    return [...new Set([...f.chi, ...f.testimoni, ...(f.segreto ? [] : f.a), ...dopo])].sort()
  }

  /** I fatti validi dei generi indicati, dal minuto «dal» (compreso) a «prima» (escluso), dal più vecchio. */
  vecchi(generi: string[], prima: number, limite = 5000, dal = 0): Fatto[] {
    if (!generi.length) return []
    const righe = this.db.prepare(`SELECT * FROM fatti WHERE annullato = 0 AND quando >= ? AND quando < ? AND genere IN (${generi.map(() => '?').join(', ')}) ORDER BY quando, id LIMIT ?`)
      .all(dal, prima, ...generi, Math.max(1, Math.min(limite, 100_000))) as unknown as Riga[]
    return this.daRighe(righe)
  }

  /** Toglie le righe in una transazione e conta chi c'era: cancellazioni a blocchi e un conteggio per riga di riassunto. */
  private togli(righe: RigaDaRiassumere[], tolti: Record<string, { fatti: number; annullati: number }>): void {
    const persone: [string, number, number, string][] = []
    const conti = new Map<string, number>()
    for (const r of righe) {
      const x = JSON.parse(r.persone) as Record<'chi' | 'a' | 'testimoni', string[]>
      const mese = Math.floor(Number(r.quando) / MESE)
      for (const [chiave, ruolo] of [['chi', 'chi'], ['a', 'a'], ['testimoni', 'testimone']] as const) {
        for (const p of x[chiave]) {
          persone.push([p, Number(r.quando), r.id, ruolo])
          if (!r.annullato) { const k = JSON.stringify([p, mese, r.genere, ruolo]); conti.set(k, (conti.get(k) ?? 0) + 1) }
        }
      }
      const t = (tolti[r.da] ??= { fatti: 0, annullati: 0 })
      t.fatti++
      if (r.annullato) t.annullati++
    }
    const ids = JSON.stringify(righe.map((r) => r.id)), chiavi = JSON.stringify(persone)
    this.db.exec('BEGIN')
    try {
      this.q.togliPersone.run(chiavi)
      this.q.togliPersoneNuove.run(chiavi)
      for (const [k, n] of conti) { const [p, mese, genere, ruolo] = JSON.parse(k) as [string, number, string, string]; this.q.riassunto.run(p, mese, genere, ruolo, n) }
      this.q.togliConoscenze.run(ids)
      this.q.togliFatti.run(ids)
      this.db.exec('COMMIT')
    } catch (e) {
      this.db.exec('ROLLBACK')
      throw e
    }
  }

  /** I conteggi dei fatti lievi riassunti di una persona, dal mese indicato (mesi di 30 giorni dall'inizio). */
  riassunti(persona: string, dalMese = 0): { mese: number; genere: string; ruolo: string; quanti: number }[] {
    return (this.q.riassuntiDi.all(persona, dalMese) as { mese: number; genere: string; ruolo: string; quanti: number }[])
      .map((r) => ({ mese: Number(r.mese), genere: r.genere, ruolo: r.ruolo, quanti: Number(r.quanti) }))
  }

  /** Millisecondi spesi finora da ogni ascoltatore, per nome di chi ascolta (misura del banco). */
  tempiAscolto(): Record<string, number> {
    return Object.fromEntries(this.cronometro)
  }

  /** Gli errori degli ascoltatori: uno che sbaglia non ferma gli altri né chi scrive. */
  errori(): ErroreAscolto[] {
    return [...this.sbagli]
  }

  /** Passa le righe nuove all'archivio, in ordine di persona e tempo (una transazione). Si fa da sé ogni TRAVASO righe. */
  travasa(): void {
    this.db.exec('BEGIN')
    try {
      this.db.exec('INSERT OR IGNORE INTO fatti_persone SELECT * FROM fatti_persone_nuove ORDER BY persona, quando, fatto, ruolo; DELETE FROM fatti_persone_nuove;')
      this.db.exec('COMMIT')
    } catch (e) {
      this.db.exec('ROLLBACK')
      throw e
    }
    this.nuove = 0
  }

  chiudi(): void {
    this.ascolti = []
    this.db.close()
  }

  private annuncia(f: Fatto, cosa: Cosa): void {
    for (const a of this.ascolti) {
      if (a.generi && !a.generi.has(f.genere)) continue
      const t = performance.now()
      try {
        a.fn(f, cosa)
      } catch (e) {
        if (this.sbagli.length < MAX_ERRORI) this.sbagli.push({ chi: a.chi, fatto: f.codice, errore: e instanceof Error ? e.message : String(e) })
      }
      this.cronometro.set(a.chi, (this.cronometro.get(a.chi) ?? 0) + performance.now() - t)
    }
  }

  /** Dalle righe ai fatti: le persone stanno già nella riga, nessuna lettura in più. */
  private daRighe(righe: Riga[]): Fatto[] {
    return righe.map((r) => {
      const x = JSON.parse(r.persone) as { chi: string[]; a: string[]; testimoni: string[] }
      return {
        codice: `FT-${r.id}`, genere: r.genere, chi: x.chi, a: x.a, testimoni: x.testimoni, dove: r.dove, quando: Number(r.quando),
        gravita: r.gravita, segreto: !!r.segreto, origine: r.origine, da: r.da, dati: JSON.parse(r.dati), annullato: !!r.annullato,
      }
    })
  }
}
