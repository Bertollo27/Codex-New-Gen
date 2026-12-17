// IL MOTORE DEL MERCATO (capannone, filone D «economia» del piano approvato da Nico il 17/12/2026). Risponde sempre a
// «cosa si trova qui e a che prezzo». Regole in SCHEDA.md; calcoli puri in calcoli.ts.
// - Profili del Mercato decisi: Spento (prezzi del manuale, tutto ovunque) e Semplice (grandezza del luogo e segni di
//   lore). Il Realistico (risorse, rotte, mercanti) resta fuori finché Nico non lo decide.
// - Le scorte (prova del 13/12: domanda e offerta in un luogo solo) sono un motore a parte, SPENTO di base: si accende
//   solo col suo profilo, sopra il Semplice. Accenderle nella campagna è la domanda Mercato 3/3 di Nico.
// Il motore parla con gli altri solo dal giornale dei fatti: scrive un fatto «scambio» per ogni compravendita e ascolta
// i fatti «scambio» di chiunque (Tavolo, Mano del master, banco); un fatto annullato rimette le scorte.
// I suoi dati stanno in un file del capannone (dati/capannone/<campagna>-mercato.db), non nel file della campagna.

import { mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { DatabaseSync, type StatementSync } from 'node:sqlite'
import { chiama, registraMotore, type Contesto } from '../../../../server/porta.ts'
import type { Fatto } from '../../forme/fatti.ts'
import type { EsitoScambio, Merce, Offerta, Piazza, Scambio, StatoScorta } from '../../forme/mercato.ts'
import type { Giornale } from '../giornale/giornale.ts'
import { PEZZI_BASE, classeDi, contoScambio, fattorePrezzo, scortaAdesso, scortaNormale, valuta, vantaggioMercante, type Regole } from './calcoli.ts'

export const GENERE_SCAMBIO = 'scambio'
/** Il grado di mestiere arriva sul giornale dal motore delle professioni (accordo del 17/12): chi = la persona,
 *  dati { mestiere, grado } con grado 0 Apprendista … 4 Gran Maestro, −1 se non ha il mestiere. */
export const GENERE_GRADO = 'mestiere-grado'
/** Il grado di una persona in un mestiere: di base lo dicono i fatti «mestiere.grado»; il motore dei mestieri può sostituirla. */
export type GradoDi = (persona: string, mestiere: string) => number
const MAX_PEZZI = 5000
const ROMANI = ['I', 'II', 'III', 'IV', 'V', 'VI']

/** Le regole del Mercato (PR 505 del Codex di prima, valori uguali). */
export const MERCATO_BASE = {
  _nome: 'Mercato',
  modo: 'spento', // spento | semplice (il realistico arriva quando Nico lo decide)
  prezzi: { _nome: 'Prezzi', ricarico: 1 }, // moltiplica il prezzo del manuale; ritocco su un luogo = «qui è caro»
  semplice: {
    _nome: 'Disponibilità (Semplice)',
    soglie: [0, 1000, 5000, 25000], // abitanti per grado di rarità, dal più comune; oltre l'ultimo: su richiesta
    piccolo: 500, ricaricoPiccoli: 1.2,
    abbonda: 0.8, scarseggia: 1.5,
    scarsitaSoglia: 4,
  },
  vendita: { _nome: 'Vendere al mercato', quota: 0.5 }, // chi vende prende questa parte del prezzo (Patrician, PR 517)
  // Nico 17/12: il mercante deve poter guadagnare; salendo di grado nel mestiere ottiene più facilmente sconti (numeri da tarare)
  mercante: { _nome: 'Mestiere del mercante', mestiere: 'mercante', scontoPerGrado: 0.05, scontoMassimo: 0.2, quotaPerGrado: 0.1, quotaMassima: 0.9 },
}

/** Le regole delle scorte (PR 517 del Codex di prima, valori uguali; «acceso» nuovo: di base spente). */
export const SCORTE_BASE = {
  _nome: 'Scorte',
  acceso: false,
  classi: { _nome: 'Classi di mercato', abitanti: [100000, 25000, 8750, 3000, 1250, 0] },
  fasce: {
    _nome: 'Pezzi per fascia di prezzo',
    prezzi: [1, 10, 100, 1000, 10000],
    ...PEZZI_BASE,
  },
  curva: { _nome: 'Curva del prezzo', modo: 'gradini', soglie: [0.33, 1, 2, 3], fattori: [2, 1.4, 1, 0.7, 0.5], minimo: 0.5, massimo: 2 },
  ritorno: { _nome: 'Ritorno al normale', perGiorno: 0.1 },
  lore: { _nome: 'Segni di lore', abbonda: 3, scarseggia: 0.3 },
}

registraMotore({
  id: 'mercato', nome: 'Mercato', famiglia: 'simulazione', albero: MERCATO_BASE,
  profili: [
    { codice: 'mercato-spento', nome: 'Spento', blocco: '', descrizione: 'Prezzi del manuale, tutto si trova ovunque.', valori: { modo: 'spento' } },
    { codice: 'mercato-semplice', nome: 'Semplice', blocco: '', descrizione: 'Prezzi del manuale; cosa si trova dipende dalla grandezza del luogo e da cosa abbonda o scarseggia lì.', valori: { modo: 'semplice' } },
    { codice: 'prezzi-economici', nome: 'Economico', blocco: 'prezzi', valori: { 'prezzi.ricarico': 0.8 } },
    { codice: 'prezzi-manuale', nome: 'Come da manuale', blocco: 'prezzi', valori: { 'prezzi.ricarico': 1 } },
    { codice: 'prezzi-cari', nome: 'Caro', blocco: 'prezzi', valori: { 'prezzi.ricarico': 1.5 } },
    { codice: 'mercante-nessuno', nome: 'Nessun vantaggio', blocco: 'mercante', descrizione: 'Il grado di mercante non cambia i prezzi.', valori: { 'mercante.scontoPerGrado': 0, 'mercante.quotaPerGrado': 0 } },
  ],
})
registraMotore({
  id: 'scorte', nome: 'Scorte del mercato', famiglia: 'simulazione', albero: SCORTE_BASE,
  profili: [
    { codice: 'scorte-spente', nome: 'Spente', blocco: '', descrizione: 'Niente scorte: vale solo il Mercato.', valori: { acceso: false } },
    { codice: 'scorte-normali', nome: 'Normali', blocco: '', descrizione: 'Scorte dalla grandezza del luogo, prezzi a gradini, si torna al normale in una decina di giorni (solo col Mercato Semplice).', valori: { acceso: true } },
    { codice: 'scorte-lineare', nome: 'Prezzi lineari', blocco: 'curva', descrizione: 'Il prezzo scorre in linea fra minimo e massimo.', valori: { 'curva.modo': 'lineare' } },
    { codice: 'scorte-lente', nome: 'Mercati lenti', blocco: 'ritorno', descrizione: 'Svuotare un mercato pesa per settimane.', valori: { 'ritorno.perGiorno': 0.03 } },
    { codice: 'scorte-veloci', nome: 'Mercati veloci', blocco: 'ritorno', descrizione: 'Il giorno dopo è quasi tutto tornato com\'era.', valori: { 'ritorno.perGiorno': 0.5 } },
  ],
})

/** Il file del mercato di una campagna, accanto al giornale del capannone. */
export const fileDelMercato = (dati: string, campagna: string) => join(dati, 'capannone', `${campagna}-mercato.db`)

type Contesto3 = { rm: Regole; rs: Regole; p: Piazza }
const lista = (x: unknown): string[] => (Array.isArray(x) ? x.map(String).map((s) => s.trim()).filter(Boolean) : [])

export class Mercato {
  readonly db: DatabaseSync
  readonly campagna: string
  readonly giornale: Giornale
  private ctx: Contesto
  private q: Record<string, StatementSync>
  private preparate = new Map<string, StatementSync>()
  /** Un'istruzione preparata una volta sola e poi riusata. */
  private st(sql: string): StatementSync {
    let x = this.preparate.get(sql)
    if (!x) this.preparate.set(sql, x = this.db.prepare(sql))
    return x
  }
  private smetti: () => void
  private smettiGradi: () => void
  /** Il grado di mestiere di una persona: si sostituisce quando il motore dei mestieri offre la sua lettura. */
  gradoDi: GradoDi
  /** Le merci già lette (il listino cambia solo da listino()). */
  private merci = new Map<string, Merce>()
  /** Le piazze già lette (null = il luogo non ne ha una): cambiano solo da piazza(). */
  private piazze = new Map<string, { abitanti: number | null; abbonda: string[]; scarseggia: string[] } | null>()
  /** Il contesto dello scambio che il mercato sta scrivendo: il suo ascoltatore lo riusa invece di rileggerlo. */
  private inCorso: { luogo: string; c: Contesto3 } | null = null

  constructor(ctx: Contesto, campagna: string, giornale: Giornale, file = fileDelMercato(ctx.dati, campagna), gradoDi?: GradoDi) {
    this.ctx = ctx
    this.campagna = campagna
    this.giornale = giornale
    if (file !== ':memory:') mkdirSync(dirname(file), { recursive: true })
    this.db = new DatabaseSync(file)
    this.db.exec(`
      PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL;
      CREATE TABLE IF NOT EXISTS merci (codice TEXT PRIMARY KEY, nome TEXT NOT NULL, prezzo REAL, grado INTEGER NOT NULL, categoria TEXT NOT NULL DEFAULT '');
      CREATE TABLE IF NOT EXISTS piazze (luogo TEXT PRIMARY KEY, abitanti INTEGER, abbonda TEXT NOT NULL, scarseggia TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS scorte (luogo TEXT NOT NULL, merce TEXT NOT NULL, q REAL NOT NULL, dal INTEGER NOT NULL, PRIMARY KEY (luogo, merce)) WITHOUT ROWID;
      CREATE TABLE IF NOT EXISTS magazzino (persona TEXT NOT NULL, merce TEXT NOT NULL, pezzi REAL NOT NULL, costo REAL NOT NULL, PRIMARY KEY (persona, merce)) WITHOUT ROWID;
      CREATE TABLE IF NOT EXISTS movimenti (fatto TEXT PRIMARY KEY, persona TEXT NOT NULL, merce TEXT NOT NULL, pezzi REAL NOT NULL, costo REAL NOT NULL) WITHOUT ROWID;
      CREATE TABLE IF NOT EXISTS gradi (persona TEXT NOT NULL, mestiere TEXT NOT NULL, grado REAL NOT NULL, fatto TEXT NOT NULL, PRIMARY KEY (persona, mestiere)) WITHOUT ROWID;
      CREATE TABLE IF NOT EXISTS scambi (fatto TEXT PRIMARY KEY, luogo TEXT NOT NULL, merce TEXT NOT NULL, quantita INTEGER NOT NULL, stato TEXT NOT NULL) WITHOUT ROWID;
    `)
    this.q = {
      merce: this.db.prepare('SELECT codice, nome, prezzo, grado, categoria FROM merci WHERE codice = ?'),
      merci: this.db.prepare('SELECT codice, nome, prezzo, grado, categoria FROM merci ORDER BY codice'),
      metti: this.db.prepare('INSERT INTO merci (codice, nome, prezzo, grado, categoria) VALUES (?, ?, ?, ?, ?) ON CONFLICT (codice) DO UPDATE SET nome = excluded.nome, prezzo = excluded.prezzo, grado = excluded.grado, categoria = excluded.categoria'),
      piazza: this.db.prepare('SELECT abitanti, abbonda, scarseggia FROM piazze WHERE luogo = ?'),
      mettiPiazza: this.db.prepare('INSERT INTO piazze (luogo, abitanti, abbonda, scarseggia) VALUES (?, ?, ?, ?) ON CONFLICT (luogo) DO UPDATE SET abitanti = excluded.abitanti, abbonda = excluded.abbonda, scarseggia = excluded.scarseggia'),
      scorta: this.db.prepare('SELECT q, dal FROM scorte WHERE luogo = ? AND merce = ?'),
      mettiScorta: this.db.prepare('INSERT INTO scorte (luogo, merce, q, dal) VALUES (?, ?, ?, ?) ON CONFLICT (luogo, merce) DO UPDATE SET q = excluded.q, dal = excluded.dal'),
      scambio: this.db.prepare('SELECT luogo, merce, quantita, stato FROM scambi WHERE fatto = ?'),
      mettiScambio: this.db.prepare('INSERT INTO scambi (fatto, luogo, merce, quantita, stato) VALUES (?, ?, ?, ?, ?)'),
      statoScambio: this.db.prepare('UPDATE scambi SET stato = ? WHERE fatto = ?'),
    }
    this.smetti = giornale.ascolta('mercato', [GENERE_SCAMBIO], (f, cosa) => (cosa === 'scritto' ? this.registra(f) : this.rimetti(f)))
    this.smettiGradi = giornale.ascolta('mercato-gradi', [GENERE_GRADO], (f) => this.aggiornaGrado(f))
    this.gradoDi = gradoDi ?? ((persona, mestiere) => Number((this.st('SELECT grado FROM gradi WHERE persona = ? AND mestiere = ?').get(persona, mestiere) as { grado: number } | undefined)?.grado ?? 0))
  }

  // ---------- contenuto: listino e piazze ----------

  /** Il listino del pacchetto o della campagna: aggiunge o aggiorna le merci per codice. */
  listino(merci: Merce[]): number {
    for (const m of merci) {
      if (!m.codice || !m.nome) throw new Error('Una merce vuole codice e nome')
      if (m.prezzo !== null && !(Number.isFinite(m.prezzo) && m.prezzo >= 0)) throw new Error(`Prezzo non valido per ${m.codice}`)
      if (!Number.isInteger(m.grado) || m.grado < 0) throw new Error(`Grado di rarità non valido per ${m.codice}`)
    }
    this.db.exec('BEGIN')
    try {
      for (const m of merci) this.q.metti.run(m.codice, m.nome, m.prezzo, m.grado, m.categoria ?? '')
      this.db.exec('COMMIT')
      this.merci.clear()
    } catch (e) { this.db.exec('ROLLBACK'); throw e }
    return merci.length
  }

  merce(codice: string): Merce {
    const gia = this.merci.get(codice)
    if (gia) return gia
    const r = this.q.merce.get(codice) as unknown as Merce | undefined
    if (!r) throw new Error(`Merce sconosciuta: ${codice}`)
    const m = { ...r, prezzo: r.prezzo === null ? null : Number(r.prezzo), grado: Number(r.grado) }
    this.merci.set(codice, m)
    return m
  }

  private haMerce(codice: string): boolean {
    return this.merci.has(codice) || !!this.q.merce.get(codice)
  }

  /** Cosa sa il mercato di un luogo (contenuto della campagna): abitanti e segni di lore. */
  piazza(luogo: string, p: Piazza): void {
    chiama(this.ctx, 'entita.leggi', { campagna: this.campagna, codice: luogo })
    if (p.abitanti != null && !(Number.isInteger(p.abitanti) && p.abitanti >= 0)) throw new Error('Gli abitanti sono un intero da 0 in su')
    this.q.mettiPiazza.run(luogo, p.abitanti ?? null, JSON.stringify(lista(p.abbonda)), JSON.stringify(lista(p.scarseggia)))
    this.piazze.delete(luogo)
  }

  /** La piazza che vale per un luogo: abitanti del più vicino che li ha (anche i luoghi sopra), segni di tutti, il più vicino prima. */
  piazzaDi(luogo: string): Piazza {
    const out: { abitanti: number | undefined; abbonda: string[]; scarseggia: string[] } = { abitanti: undefined, abbonda: [], scarseggia: [] }
    const visti = new Set<string>()
    for (let c: string | null = luogo; c && !visti.has(c);) {
      visti.add(c)
      let r = this.piazze.get(c)
      if (r === undefined) {
        const x = this.q.piazza.get(c) as { abitanti: number | null; abbonda: string; scarseggia: string } | undefined
        r = x ? { abitanti: x.abitanti === null ? null : Number(x.abitanti), abbonda: JSON.parse(x.abbonda), scarseggia: JSON.parse(x.scarseggia) } : null
        this.piazze.set(c, r)
      }
      if (r) {
        if (out.abitanti === undefined && r.abitanti !== null) out.abitanti = r.abitanti
        for (const w of r.abbonda) if (!out.abbonda.includes(w) && !out.scarseggia.includes(w)) out.abbonda.push(w)
        for (const w of r.scarseggia) if (!out.abbonda.includes(w) && !out.scarseggia.includes(w)) out.scarseggia.push(w)
      }
      c = chiama<{ dentro: string | null }>(this.ctx, 'entita.leggi', { campagna: this.campagna, codice: c }).dentro
    }
    return { abitanti: out.abitanti ?? 0, abbonda: out.abbonda, scarseggia: out.scarseggia }
  }

  // ---------- la risposta di sempre ----------

  /**
   * Regole e piazza di un luogo, lette una volta: chi fa molte domande di fila sullo stesso luogo (un giro di scatto, una
   * pagina che mostra il mercato) le legge qui e le passa, così le regole non si rileggono a ogni merce.
   */
  contesto(luogo: string): Contesto3 {
    return { rm: this.regole('mercato', luogo), rs: this.regole('scorte', luogo), p: this.piazzaDi(luogo) }
  }

  private regole(motore: 'mercato' | 'scorte', luogo: string): Regole {
    return chiama<{ valori: Regole }>(this.ctx, 'motore.regole', { campagna: this.campagna, motore, voce: luogo }).valori
  }

  /** Cosa si trova qui e a che prezzo, per una merce, al minuto indicato (serve alle scorte che tornano col tempo). */
  offerta(luogo: string, merce: string | Merce, adesso: number, cache?: Contesto3): Offerta {
    const m = typeof merce === 'string' ? this.merce(merce) : merce
    const rm = cache?.rm ?? this.regole('mercato', luogo), rs = cache?.rs ?? this.regole('scorte', luogo)
    const p = cache?.p ?? this.piazzaDi(luogo)
    const conScorte = rs.acceso === true && rm.modo === 'semplice'
    const v = valuta(rm, m, p, conScorte)
    let { prezzo, disponibile } = v
    let perche = v.perche
    let scorta: StatoScorta | undefined
    if (rs.acceso === true && !conScorte) perche = [...perche, 'Scorte accese, ma valgono solo col Mercato Semplice']
    if (conScorte && prezzo !== null) {
      const ab = p.abitanti ?? 0
      const normale = scortaNormale(rs, ab, prezzo, v.segno)
      const riga = this.q.scorta.get(luogo, m.codice) as { q: number; dal: number } | undefined
      const adessoQ = riga ? scortaAdesso(rs, normale, Number(riga.q), Number(riga.dal), adesso) : normale
      const rapporto = normale > 0 ? adessoQ / normale : 0
      const fattore = normale > 0 ? fattorePrezzo(rs, rapporto) : Number(rs['curva.massimo'] ?? 2)
      const classe = classeDi(rs, ab)
      scorta = { classe, normale, scorta: adessoQ, rapporto, fattore }
      prezzo *= fattore
      disponibile = adessoQ >= 1 ? 'si' : normale < 1 ? 'su richiesta' : 'no'
      const tondo = Math.round(normale)
      perche = [
        ...perche.filter((x) => /^(Abbonda|Scarseggia)/.test(x)),
        `Mercato di classe ${ROMANI[classe - 1] ?? classe}: ${normale >= 1 ? `di solito ${tondo} ${tondo === 1 ? 'pezzo' : 'pezzi'}` : normale > 0 ? `${Math.round(normale * 100)}% di trovarne uno` : 'non si trova'}`,
      ]
      if (riga) perche.push(`Scorte adesso: ${Math.max(0, Math.floor(adessoQ))}`)
      if (Math.abs(fattore - 1) > 0.01) perche.push(`Prezzo ×${Math.round(fattore * 100) / 100} per le scorte`)
      if (disponibile === 'no') perche.push('Esaurito: le scorte tornano col passare dei giorni')
    }
    return { merce: m.codice, nome: m.nome, disponibile, prezzo: prezzo === null ? null : Math.round(prezzo * 100) / 100, perche, ...(scorta ? { scorta } : {}) }
  }

  /** Il mercato di un luogo: tutte le merci del listino (cerca = parte del nome), con disponibilità e prezzo. */
  mercatoDi(luogo: string, adesso: number, cerca = '', c?: Contesto3): { luogo: string; modo: string; scorte: boolean; piazza: Piazza; merci: Offerta[] } {
    const { rm, rs, p } = c ?? this.contesto(luogo)
    const q = cerca.trim().toLowerCase()
    const merci = (this.q.merci.all() as unknown as Merce[]).filter((m) => !q || m.nome.toLowerCase().includes(q))
      .map((m) => this.offerta(luogo, { ...m, prezzo: m.prezzo === null ? null : Number(m.prezzo), grado: Number(m.grado) }, adesso, { rm, rs, p }))
    return { luogo, modo: String(rm.modo), scorte: rs.acceso === true && rm.modo === 'semplice', piazza: p, merci }
  }

  // ---------- scambi: si scrivono sul giornale, le scorte cambiano ascoltando ----------

  /** Compra (quantità positiva) o vende (negativa). Scrive il fatto «scambio» sul giornale; le scorte seguono il fatto. */
  scambia(s: Scambio, c?: Contesto3): EsitoScambio {
    const n = Math.round(Number(s.quantita) || 0)
    if (!n) throw new Error('Scrivi quanti pezzi (negativo per vendere)')
    if (Math.abs(n) > MAX_PEZZI) throw new Error(`Al massimo ${MAX_PEZZI} pezzi per scambio`)
    const { rm, rs, p } = c ?? this.contesto(s.luogo)
    const o = this.offerta(s.luogo, s.merce, s.quando, { rm, rs, p })
    if (o.prezzo === null) throw new Error(`${o.nome} non ha un prezzo: non si compra né si vende`)
    if (n > 0 && !s.forza) {
      if (o.disponibile !== 'si') throw new Error(`${o.nome} qui ${o.disponibile === 'no' ? 'non si trova' : 'si trova solo su richiesta'}: ${o.perche.at(-1) ?? ''}`.trim())
      if (o.scorta && o.scorta.scorta < n) throw new Error(`Qui ce ne sono solo ${Math.max(0, Math.floor(o.scorta.scorta))}`)
    }
    // il grado di mercante più alto fra chi compra o vende: sconto quando compra, quota più alta quando vende
    const mestiere = String(rm['mercante.mestiere'] ?? 'mercante')
    const grado = Math.max(0, ...s.chi.map((c) => this.gradoDi(c, mestiere)))
    const { sconto, quota } = vantaggioMercante(rm, grado)
    const pieno = o.prezzo / (o.scorta?.fattore || 1)
    const normale = o.scorta && o.scorta.normale > 0 ? o.scorta.normale : null
    const conto = contoScambio(rs, pieno * (n > 0 ? 1 - sconto : 1), normale, o.scorta?.scorta ?? 0, n, quota)
    // lo stesso scambio a prezzo pieno, senza il vantaggio del mercante: serve alle professioni per misurare quanto ha strappato
    const listino = grado > 0 ? contoScambio(rs, pieno, normale, o.scorta?.scorta ?? 0, n, vantaggioMercante(rm, 0).quota).totale : conto.totale
    const rarita = this.merce(o.merce).grado
    // chi vende ciò che aveva comprato al mercato: costo di quei pezzi e guadagno (per il motore delle professioni)
    const resa = n < 0 ? this.resa(s.chi[0], o.merce, -n, conto.totale) : null
    this.inCorso = { luogo: s.luogo, c: { rm, rs, p } }
    let scritto: Fatto[]
    try { scritto = this.giornale.scriviTanti([{
      genere: GENERE_SCAMBIO, chi: s.chi, a: s.con ?? [], dove: s.luogo, quando: s.quando, origine: s.origine, da: 'mercato',
      dati: { merce: o.merce, quantita: n, totale: conto.totale, listino, rarita, ...(grado ? { grado } : {}), ...(resa ?? {}), ...(s.forza ? { forza: true } : {}) },
    }]) } finally { this.inCorso = null }
    const f = scritto[0]
    const od = o.scorta ? this.offerta(s.luogo, o.merce, s.quando, { rm, rs, p }) : o
    const dopo = od.scorta ? od.scorta.scorta : null
    return { fatto: f.codice, merce: o.merce, quantita: n, totale: conto.totale, prezzoMedio: Math.round((conto.totale / Math.abs(n)) * 100) / 100, scortaPrima: o.scorta?.scorta ?? null, scortaDopo: dopo, prezzoPrima: o.prezzo, prezzoDopo: od.prezzo, grado, sconto: n > 0 ? sconto : 0, quota: n < 0 ? quota : 1 }
  }

  /** «↺ Togli le prove»: le scorte di un luogo (o di tutti) tornano normali. Gli scambi restano sul giornale. */
  azzera(luogo?: string): void {
    if (luogo) this.st('DELETE FROM scorte WHERE luogo = ?').run(luogo)
    else this.db.exec('DELETE FROM scorte')
  }

  /** Lo stato delle scorte toccate, per il banco e le prove. */
  scorte(luogo?: string): { luogo: string; merce: string; q: number; dal: number }[] {
    const sql = `SELECT luogo, merce, q, dal FROM scorte${luogo ? ' WHERE luogo = ?' : ''} ORDER BY luogo, merce`
    return (this.st(sql).all(...(luogo ? [luogo] : [])) as { luogo: string; merce: string; q: number; dal: number }[]).map((r) => ({ ...r, q: Number(r.q), dal: Number(r.dal) }))
  }

  /** Gli scambi visti dal mercato: applicati alle scorte, solo annotati (scorte spente) o tolti (fatto annullato). */
  scambi(): { fatto: string; luogo: string; merce: string; quantita: number; stato: string }[] {
    return (this.st('SELECT fatto, luogo, merce, quantita, stato FROM scambi ORDER BY rowid').all() as { fatto: string; luogo: string; merce: string; quantita: number; stato: string }[])
      .map((r) => ({ ...r, quantita: Number(r.quantita) }))
  }

  /** Quanti scambi ha visto il mercato, per stato. */
  conti(): { scambi: number; applicati: number; annotati: number; tolti: number } {
    const r = this.st("SELECT count(*) AS n, sum(stato = 'applicato') AS a, sum(stato = 'annotato') AS o, sum(stato = 'tolto') AS t FROM scambi").get() as Record<string, number | null>
    return { scambi: Number(r.n ?? 0), applicati: Number(r.a ?? 0), annotati: Number(r.o ?? 0), tolti: Number(r.t ?? 0) }
  }

  chiudi(): void {
    this.smetti()
    this.smettiGradi()
    this.db.close()
  }

  /** Quanto rende una vendita: i pezzi venduti che erano nel magazzino di chi vende, il loro costo medio e il guadagno. */
  private resa(persona: string, merce: string, pezzi: number, totale: number): { pezziPropri: number; costo: number; guadagno: number } | null {
    const r = this.st('SELECT pezzi, costo FROM magazzino WHERE persona = ? AND merce = ?').get(persona, merce) as { pezzi: number; costo: number } | undefined
    const coperti = Math.min(pezzi, Number(r?.pezzi ?? 0))
    if (!r || coperti <= 0) return null
    const costo = Math.round((Number(r.costo) / Number(r.pezzi)) * coperti * 100) / 100
    return { pezziPropri: coperti, costo, guadagno: Math.round((totale * (coperti / pezzi) - costo) * 100) / 100 }
  }

  /** Il magazzino di chi compra e vende al mercato (il primo di «chi»): pezzi comprati e quanto sono costati. */
  magazzino(persona: string): { merce: string; pezzi: number; costo: number }[] {
    return (this.st('SELECT merce, pezzi, costo FROM magazzino WHERE persona = ? AND pezzi > 0 ORDER BY merce').all(persona) as { merce: string; pezzi: number; costo: number }[])
      .map((r) => ({ merce: r.merce, pezzi: Number(r.pezzi), costo: Math.round(Number(r.costo) * 100) / 100 }))
  }

  private muovi(persona: string, merce: string, pezzi: number, costo: number): void {
    const r = this.st('SELECT pezzi, costo FROM magazzino WHERE persona = ? AND merce = ?').get(persona, merce) as { pezzi: number; costo: number } | undefined
    const p = Math.max(0, Number(r?.pezzi ?? 0) + pezzi), c = p > 0 ? Math.max(0, Number(r?.costo ?? 0) + costo) : 0
    this.st('INSERT INTO magazzino (persona, merce, pezzi, costo) VALUES (?, ?, ?, ?) ON CONFLICT (persona, merce) DO UPDATE SET pezzi = excluded.pezzi, costo = excluded.costo').run(persona, merce, p, c)
  }

  /** Un fatto «mestiere-grado»: vale l'ultimo non annullato, così l'Annulla riporta il grado di prima. */
  private aggiornaGrado(f: Fatto): void {
    const mestiere = String(f.dati.mestiere ?? '')
    if (!mestiere) throw new Error(`Il fatto ${f.codice} non dice il mestiere`)
    for (const persona of f.chi) {
      const ultimo = this.giornale.leggi({ persona, ruolo: 'chi', generi: [GENERE_GRADO], limite: 1000 }).find((x) => x.dati.mestiere === mestiere)
      const g = Number(ultimo?.dati.grado)
      if (ultimo && Number.isFinite(g)) this.st('INSERT INTO gradi (persona, mestiere, grado, fatto) VALUES (?, ?, ?, ?) ON CONFLICT (persona, mestiere) DO UPDATE SET grado = excluded.grado, fatto = excluded.fatto').run(persona, mestiere, g, ultimo.codice)
      else this.st('DELETE FROM gradi WHERE persona = ? AND mestiere = ?').run(persona, mestiere)
    }
  }

  /** Un fatto «scambio» (di chiunque): se le scorte valgono, i pezzi escono o entrano al momento del fatto. */
  private registra(f: Fatto): void {
    if (this.q.scambio.get(f.codice)) return
    // Sul giornale condiviso anche altri scrivono «scambio» (es. il banco dei mestieri, uno scambio fuori dal mercato):
    // il mercato conta solo quelli che può mettere in una sua piazza, cioè con luogo, merce del listino e quantità.
    const merce = String(f.dati.merce ?? ''), n = Math.round(Number(f.dati.quantita) || 0)
    if (!f.dove || !merce || !n || !this.haMerce(merce)) return
    const mio = this.inCorso?.luogo === f.dove ? this.inCorso.c : null
    const rm = mio?.rm ?? this.regole('mercato', f.dove), rs = mio?.rs ?? this.regole('scorte', f.dove)
    let stato = 'annotato'
    if (rs.acceso === true && rm.modo === 'semplice') {
      const o = this.offerta(f.dove, merce, f.quando, { rm, rs, p: mio?.p ?? this.piazzaDi(f.dove) })
      if (o.scorta) {
        this.q.mettiScorta.run(f.dove, merce, Math.max(0, o.scorta.scorta - n), f.quando)
        stato = 'applicato'
      }
    }
    this.q.mettiScambio.run(f.codice, f.dove, merce, n, stato)
    // il magazzino di chi compra o vende: comprando entrano pezzi e costo, vendendo escono al costo medio
    const chi = f.chi[0], totale = Number(f.dati.totale)
    if (chi && Number.isFinite(totale)) {
      const r = this.st('SELECT pezzi, costo FROM magazzino WHERE persona = ? AND merce = ?').get(chi, merce) as { pezzi: number; costo: number } | undefined
      const pezzi = n > 0 ? n : -Math.min(-n, Number(r?.pezzi ?? 0))
      const costo = n > 0 ? totale : r && Number(r.pezzi) > 0 ? (Number(r.costo) / Number(r.pezzi)) * pezzi : 0
      if (pezzi) {
        this.muovi(chi, merce, pezzi, costo)
        this.st('INSERT INTO movimenti (fatto, persona, merce, pezzi, costo) VALUES (?, ?, ?, ?, ?)').run(f.codice, chi, merce, pezzi, costo)
      }
    }
  }

  /** Un fatto «scambio» annullato: i pezzi tornano dove erano (le scorte non vanno mai sotto zero). */
  private rimetti(f: Fatto): void {
    const s = this.q.scambio.get(f.codice) as { luogo: string; merce: string; quantita: number; stato: string } | undefined
    if (!s || s.stato === 'tolto') return
    if (s.stato === 'applicato') {
      const r = this.q.scorta.get(s.luogo, s.merce) as { q: number; dal: number } | undefined
      if (r) this.q.mettiScorta.run(s.luogo, s.merce, Math.max(0, Number(r.q) + Number(s.quantita)), Number(r.dal))
    }
    this.q.statoScambio.run('tolto', f.codice)
    const mv = this.st('SELECT persona, merce, pezzi, costo FROM movimenti WHERE fatto = ?').get(f.codice) as { persona: string; merce: string; pezzi: number; costo: number } | undefined
    if (mv) {
      this.muovi(mv.persona, mv.merce, -Number(mv.pezzi), -Number(mv.costo))
      this.st('DELETE FROM movimenti WHERE fatto = ?').run(f.codice)
    }
  }
}
