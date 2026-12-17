// IL MOTORE DEI MESTIERI (capannone, quarto filone del piano approvato da Nico il 17/12/2026). Tiene la tabella dei
// mestieri di ogni persona, PG o PNG (più mestieri, uno principale), e la fa crescere coi fatti «lavoro» del giornale:
// tempo di lavoro in tempo di gioco, qualità, mentore, premi fissi di eventi e quest (Nico 11/12). A ogni cambio di grado
// scrive un fatto «mestiere-grado», così gli altri motori (il mercato per gli sconti del mercante) lo sanno senza
// chiamarlo. Regole decise in SCHEDA.md; i numeri da tarare sono regole della matrioska del nucleo (motore «mestieri»).
// Sostanza ripresa dal Codex di prima (server/mondo/mestieri.ts e apprendimento.ts, PR 479 e studio del 13/12).
// I suoi dati stanno in un file del capannone (dati/capannone/<campagna>-mestieri.db), non nel file della campagna.

import { mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { DatabaseSync, type StatementSync } from 'node:sqlite'
import { chiama, registraMotore, type Contesto } from '../../../../server/porta.ts'
import type { Fatto, Origine } from '../../forme/fatti.ts'
import type { ContoLavoro, DatiLavoro, MestiereAdesso, MestiereCatalogo, PersonaMestieri, ProntoMestiere, Spunto, ValoriMestieri } from '../../forme/mestieri.ts'
import type { Giornale } from '../giornale/giornale.ts'

export const ID = 'mestieri'
export const LAVORO = 'lavoro'
export const GRADO = 'mestiere-grado'
export const MANO = 'mestiere-mano'
const CRESCITA_GRADO = 'crescita-grado'
/** Le compravendite del mercato: fanno crescere il mercante (Nico 17/12). */
export const SCAMBIO = 'scambio'

/** I cinque gradi (Nico 11/12): l'indice è il grado. */
export const GRADI = ['Apprendista', 'Garzone', 'Artigiano', 'Maestro', 'Gran Maestro'] as const
export const GRADO_MAX = GRADI.length - 1
const GIORNO = 1440

/** L'albero delle regole nella matrioska del nucleo. Numeri di partenza dal Codex di prima, da tarare sul banco. */
export const ALBERO_MESTIERI = {
  _nome: 'Mestieri',
  soglie: [0, 500, 2000, 6000, 15000], // esperienza totale per i gradi 0-4 (il pacchetto le cambia)
  ritmo: { _nome: 'Ritmo di crescita', perOra: 10 }, // esperienza per ora di lavoro alla pari (0 = nessuno impara)
  sfida: { _nome: 'Sfida', moltoFacile: 0.1, facile: 0.4, pari: 1, difficile: 2, moltoDifficile: 3 },
  qualita: { _nome: 'Qualità del lavoro', soglie: [30, 70, 95], fattori: [0.5, 1, 1.25, 1.5] },
  giornata: { _nome: 'Tetto della giornata', tetto: 120, oltre: 0.2 },
  mentore: { _nome: 'Mentore accanto', bonus: 1.5 },
  tetti: { _nome: 'Tetto del grado primario', rispetta: true, dormiente: -1, comprimario: 2, importante: 3, principale: 4 },
  png: { _nome: 'PNG', imparano: 'reclutati' }, // nessuno | reclutati | tutti: chi impara lavorando oltre ai PG
  conferma: { _nome: 'Conferma del master', png: true }, // la crescita simulata dei PNG resta pronta (Nico 17/12)
  tag: { _nome: 'Tag di mestiere', talentoTetto: 1, talento: 1.5, mentore: 0.5, prodigio: 2 },
  ruggine: { _nome: 'Ruggine', attiva: false, dalGrado: 3, dopoGiorni: 30, perGiorno: 5 },
  // Nico 17/12: il mercante sale commerciando (ogni compravendita conta come tempo di lavoro), la qualità è il guadagno
  // in vendita o lo sconto strappato in acquisto, e vendere merce rara dà un bonus per grado di rarità.
  mercante: { _nome: 'Mercante', mestiere: 'mercante', orePerScambio: 1, guadagno: 1, sconto: 1, rarita: 0.25 },
}
export const PROFILI_MESTIERI = [
  { codice: 'mestieri-normale', nome: 'Normale', blocco: '', descrizione: 'Un mestiere si impara in mesi di lavoro; il tetto della giornata ferma le scorciatoie.', valori: {} },
  { codice: 'mestieri-fermo', nome: 'Fermo', blocco: '', descrizione: 'Nessuno impara lavorando: i mestieri cambiano solo a mano o coi premi degli eventi.', valori: { 'ritmo.perOra': 0 } },
  { codice: 'mestieri-lento', nome: 'Lento', blocco: '', descrizione: 'Realistico: anni per diventare maestri, e chi smette arrugginisce.',
    valori: { 'ritmo.perOra': 4, 'giornata.tetto': 60, 'ruggine.attiva': true } },
  { codice: 'mestieri-rapido', nome: 'Rapido', blocco: '', descrizione: 'Da avventura: si cresce in fretta, il tetto della giornata è largo.',
    valori: { 'ritmo.perOra': 25, 'giornata.tetto': 300, 'giornata.oltre': 0.5 } },
  { codice: 'mestieri-tutto-automatico', nome: 'Tutto automatico', blocco: 'conferma', descrizione: 'Anche la crescita simulata dei PNG parte da sola, senza card.', valori: { 'conferma.png': false } },
]

let iscritto = false
/** Iscrive il motore al nucleo dalla porta (una volta per processo). */
export function iscriviMestieri(): void {
  if (iscritto) return
  registraMotore({ id: ID, nome: 'Mestieri (professioni)', famiglia: 'simulazione', albero: ALBERO_MESTIERI, profili: PROFILI_MESTIERI })
  iscritto = true
}

/** I valori di base dell'albero, spianati («blocco.voce»). */
export function valoriBase(o: Record<string, unknown> = ALBERO_MESTIERI, pre = ''): ValoriMestieri {
  const out: ValoriMestieri = {}
  for (const [k, v] of Object.entries(o)) {
    if (k.startsWith('_')) continue
    const p = pre ? `${pre}.${k}` : k
    if (v && typeof v === 'object' && !Array.isArray(v)) Object.assign(out, valoriBase(v as Record<string, unknown>, p))
    else out[p] = v
  }
  return out
}

/** Le regole dal nucleo per la campagna, con i ritocchi della scheda della persona se si sa la sua voce. */
export function regoleDallaPorta(ctx: Contesto, campagna: string, voceDi: (persona: string) => string | undefined = () => undefined) {
  iscriviMestieri()
  return (persona?: string): ValoriMestieri => {
    const voce = persona ? voceDi(persona) : undefined
    return chiama<{ valori: ValoriMestieri }>(ctx, 'motore.regole', { campagna, motore: ID, ...(voce ? { voce } : {}) }).valori
  }
}

export const fileDeiMestieri = (dati: string, campagna: string) => join(dati, 'capannone', `${campagna}-mestieri.db`)

// ---------- calcoli puri ----------

const num = (v: unknown, d: number) => (typeof v === 'number' && Number.isFinite(v) ? v : d)
const clampGrado = (g: number) => Math.max(0, Math.min(GRADO_MAX, Math.round(g)))

/** Le soglie sistemate: crescenti, la prima 0, una per grado. */
export function soglieDa(r: ValoriMestieri): number[] {
  const s = Array.isArray(r.soglie) ? (r.soglie as unknown[]).map((x) => num(x, NaN)) : []
  const out: number[] = []
  for (let i = 0; i <= GRADO_MAX; i++) out.push(i === 0 ? 0 : Math.max(Number.isFinite(s[i]) ? Math.round(s[i]) : ALBERO_MESTIERI.soglie[i], out[i - 1] + 1))
  return out
}
export function gradoDaXp(xp: number, soglie: number[]): number {
  let g = 0
  for (let i = 0; i < soglie.length; i++) if (xp >= soglie[i]) g = i
  return Math.min(g, GRADO_MAX)
}
/** «Maestro fabbro»: il sottotitolo sotto il nome (Nico 11/12). */
export const sottotitolo = (grado: number, nome: string) => `${GRADI[clampGrado(grado)]} ${nome.toLowerCase()}`

export function sfida(r: ValoriMestieri, differenza: number): { fattore: number; parola: string } {
  if (differenza <= -2) return { fattore: num(r['sfida.moltoFacile'], 0.1), parola: 'molto facile' }
  if (differenza === -1) return { fattore: num(r['sfida.facile'], 0.4), parola: 'facile' }
  if (differenza === 0) return { fattore: num(r['sfida.pari'], 1), parola: 'alla pari' }
  if (differenza === 1) return { fattore: num(r['sfida.difficile'], 2), parola: 'difficile' }
  return { fattore: num(r['sfida.moltoDifficile'], 3), parola: 'molto difficile' }
}
export function fattoreQualita(r: ValoriMestieri, q: number): number {
  const soglie = Array.isArray(r['qualita.soglie']) ? (r['qualita.soglie'] as number[]) : ALBERO_MESTIERI.qualita.soglie
  const fattori = Array.isArray(r['qualita.fattori']) ? (r['qualita.fattori'] as number[]) : ALBERO_MESTIERI.qualita.fattori
  let i = 0
  while (i < soglie.length && q >= soglie[i]) i++
  return num(fattori[i], 1)
}

// ---------- il motore ----------

interface RigaMestiere { persona: string; mestiere: string; partenza: number; guadagno: number; mano: number; principale: number; bottega: string }
interface RigaPersona { codice: string; tipo: 'pg' | 'png'; reclutato: number; tag: string; primario: string | null }
interface RigaContributo { id: number; fatto: string; persona: string; mestiere: string; xp: number; stato: string; perche: string; quando: number }

export interface OpzioniMestieri {
  /** Il file dei dati (":memory:" per le prove). */
  file: string
  giornale: Giornale
  /** Il catalogo dei mestieri del pacchetto del gioco. */
  catalogo: MestiereCatalogo[]
  /** Le regole valide per una persona (matrioska del nucleo); di base i valori di base. */
  regole?: (persona?: string) => ValoriMestieri
  /** Il grado primario di un PNG come lo sa la crescita (Crescita.stato(png).grado); i fatti «crescita-grado» lo aggiornano. */
  gradoPrimario?: (png: string) => string | undefined
}

export interface Conti { persone: number; righe: number; dati: number; pronti: number; tolti: number; scartati: number; gradi: number }

export class Mestieri {
  readonly db: DatabaseSync
  readonly giornale: Giornale
  private catalogo: Map<string, MestiereCatalogo>
  private regole: (persona?: string) => ValoriMestieri
  private primarioEsterno?: (png: string) => string | undefined
  private primari = new Map<string, string>()
  private q: Record<string, StatementSync>
  private smetti: () => void
  private gradiScritti = 0

  constructor(o: OpzioniMestieri) {
    this.giornale = o.giornale
    this.catalogo = new Map(o.catalogo.map((m) => [m.id, m]))
    const base = valoriBase()
    this.regole = o.regole ?? (() => base)
    this.primarioEsterno = o.gradoPrimario
    if (o.file !== ':memory:') mkdirSync(dirname(o.file), { recursive: true })
    this.db = new DatabaseSync(o.file)
    this.db.exec(`
      PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL;
      CREATE TABLE IF NOT EXISTS persone (codice TEXT PRIMARY KEY, tipo TEXT NOT NULL, reclutato INTEGER NOT NULL, tag TEXT NOT NULL, primario TEXT);
      CREATE TABLE IF NOT EXISTS mestieri (persona TEXT NOT NULL, mestiere TEXT NOT NULL, partenza INTEGER NOT NULL, guadagno INTEGER NOT NULL,
        mano INTEGER NOT NULL, principale INTEGER NOT NULL, bottega TEXT NOT NULL, PRIMARY KEY (persona, mestiere)) WITHOUT ROWID;
      CREATE TABLE IF NOT EXISTS contributi (id INTEGER PRIMARY KEY, fatto TEXT NOT NULL, persona TEXT NOT NULL, mestiere TEXT NOT NULL,
        xp INTEGER NOT NULL, stato TEXT NOT NULL, perche TEXT NOT NULL, quando INTEGER NOT NULL);
      CREATE INDEX IF NOT EXISTS contributi_fatto ON contributi (fatto);
      CREATE INDEX IF NOT EXISTS contributi_pronti ON contributi (stato, persona);
      CREATE TABLE IF NOT EXISTS giornata (persona TEXT NOT NULL, mestiere TEXT NOT NULL, giorno INTEGER NOT NULL, xp INTEGER NOT NULL,
        PRIMARY KEY (persona, mestiere)) WITHOUT ROWID;
    `)
    this.q = {
      persona: this.db.prepare('SELECT * FROM persone WHERE codice = ?'),
      mettiPersona: this.db.prepare('INSERT INTO persone (codice, tipo, reclutato, tag, primario) VALUES (?, ?, ?, ?, ?) ON CONFLICT (codice) DO UPDATE SET tipo = excluded.tipo, reclutato = excluded.reclutato, tag = excluded.tag, primario = excluded.primario'),
      riga: this.db.prepare('SELECT * FROM mestieri WHERE persona = ? AND mestiere = ?'),
      righe: this.db.prepare('SELECT * FROM mestieri WHERE persona = ? ORDER BY mestiere'),
      tutte: this.db.prepare('SELECT * FROM mestieri ORDER BY persona, mestiere'),
      diMestiere: this.db.prepare('SELECT * FROM mestieri WHERE mestiere = ?'),
      principale: this.db.prepare('SELECT mestiere FROM mestieri WHERE persona = ? ORDER BY principale DESC, partenza + guadagno + mano DESC, mestiere LIMIT 1'),
      partenza: this.db.prepare(`INSERT INTO mestieri (persona, mestiere, partenza, guadagno, mano, principale, bottega) VALUES (?, ?, ?, 0, 0, ?, ?)
        ON CONFLICT (persona, mestiere) DO UPDATE SET partenza = excluded.partenza, principale = excluded.principale, bottega = excluded.bottega`),
      guadagno: this.db.prepare('UPDATE mestieri SET guadagno = guadagno + ?, mano = MAX(mano, ?) WHERE persona = ? AND mestiere = ?'),
      contributo: this.db.prepare('INSERT INTO contributi (fatto, persona, mestiere, xp, stato, perche, quando) VALUES (?, ?, ?, ?, ?, ?, ?)'),
      diFatto: this.db.prepare('SELECT * FROM contributi WHERE fatto = ?'),
      uno: this.db.prepare('SELECT * FROM contributi WHERE id = ?'),
      stato: this.db.prepare('UPDATE contributi SET stato = ?, xp = ? WHERE id = ?'),
      pronti: this.db.prepare("SELECT * FROM contributi WHERE stato = 'pronto' AND persona = ? ORDER BY id"),
      tuttiPronti: this.db.prepare("SELECT * FROM contributi WHERE stato = 'pronto' ORDER BY id"),
      quantiPronti: this.db.prepare("SELECT count(*) AS n FROM contributi WHERE stato = 'pronto' AND persona = ?"),
      giornata: this.db.prepare('SELECT giorno, xp FROM giornata WHERE persona = ? AND mestiere = ?'),
      mettiGiornata: this.db.prepare('INSERT INTO giornata (persona, mestiere, giorno, xp) VALUES (?, ?, ?, ?) ON CONFLICT (persona, mestiere) DO UPDATE SET giorno = excluded.giorno, xp = excluded.xp'),
      ultimi: this.db.prepare('SELECT persona, mestiere, giorno FROM giornata'),
      conti: this.db.prepare(`SELECT (SELECT count(*) FROM persone) AS persone, (SELECT count(*) FROM mestieri) AS righe,
        (SELECT count(*) FROM contributi WHERE stato = 'dato') AS dati, (SELECT count(*) FROM contributi WHERE stato = 'pronto') AS pronti,
        (SELECT count(*) FROM contributi WHERE stato = 'tolto') AS tolti, (SELECT count(*) FROM contributi WHERE stato = 'scartato') AS scartati`),
      somme: this.db.prepare("SELECT (SELECT coalesce(sum(guadagno), 0) FROM mestieri) AS guadagni, (SELECT coalesce(sum(xp), 0) FROM contributi WHERE stato = 'dato') AS dati"),
    }
    // il grado primario dei PNG: dai fatti della crescita (dal più vecchio), poi tenuto aggiornato ascoltando
    for (const f of this.giornale.leggi({ generi: [CRESCITA_GRADO], limite: 100_000 }).reverse()) this.alPrimario(f)
    this.smetti = this.giornale.ascolta(ID, [LAVORO, MANO, CRESCITA_GRADO, SCAMBIO], (f, cosa) => this.alFatto(f, cosa))
  }

  /** Smette di ascoltare e chiude il suo file (il giornale resta aperto: è di tutti). */
  chiudi(): void {
    this.smetti()
    this.db.close()
  }

  // ---------- contenuto: persone e partenze ----------

  /** Fa nascere (o aggiorna) persone e tabella dei mestieri di partenza. L'esperienza guadagnata giocando resta. */
  nasce(persone: PersonaMestieri[]): void {
    for (const p of persone) {
      if (p.tipo !== 'pg' && p.tipo !== 'png') throw new Error(`Tipo di persona non valido: ${p.tipo}`)
      for (const m of p.mestieri) {
        if (!this.catalogo.has(m.mestiere)) throw new Error(`Mestiere sconosciuto: ${m.mestiere}`)
        if (p.tipo === 'pg') this.ancheDaPg(m.mestiere)
      }
    }
    this.db.exec('BEGIN')
    try {
      for (const p of persone) {
        this.q.mettiPersona.run(p.codice, p.tipo, p.reclutato ? 1 : 0, JSON.stringify(p.tag ?? []), p.gradoPrimario ?? null)
        const soglie = soglieDa(this.regole(p.codice))
        let principale = p.mestieri.findIndex((m) => m.principale)
        if (principale < 0) principale = 0
        p.mestieri.forEach((m, i) => this.q.partenza.run(p.codice, m.mestiere, soglie[clampGrado(m.grado)] + Math.max(0, Math.round(m.xp ?? 0)), i === principale ? 1 : 0, m.bottega ?? ''))
      }
      this.db.exec('COMMIT')
    } catch (e) { this.db.exec('ROLLBACK'); throw e }
  }

  /** Cambia chi è una persona: reclutata o no, tag di mestiere. */
  imposta(codice: string, x: { reclutato?: boolean; tag?: string[]; gradoPrimario?: string | null }): void {
    const p = this.persona(codice)
    this.q.mettiPersona.run(codice, p.tipo, x.reclutato === undefined ? p.reclutato : x.reclutato ? 1 : 0, JSON.stringify(x.tag ?? JSON.parse(p.tag)), x.gradoPrimario === undefined ? p.primario : x.gradoPrimario)
  }

  // ---------- letture ----------

  /** La tabella dei mestieri di una persona com'è adesso; il principale è quello segnato, altrimenti il grado più alto. */
  mestieri(persona: string): MestiereAdesso[] {
    const soglie = soglieDa(this.regole(persona))
    const out = (this.q.righe.all(persona) as unknown as RigaMestiere[]).map((r) => this.adesso(r, soglie))
    if (out.length && !out.some((m) => m.principale)) [...out].sort((a, b) => b.xp - a.xp)[0].principale = true
    return out
  }

  /** Il grado di una persona in un mestiere (0-4), −1 se non lo fa: la domanda del mercato per il mercante. */
  grado(persona: string, mestiere: string): number {
    const r = this.q.riga.get(persona, mestiere) as RigaMestiere | undefined
    return r ? gradoDaXp(Math.max(0, r.partenza + r.guadagno), soglieDa(this.regole(persona))) : -1
  }

  /** Il sottotitolo sotto il nome: il mestiere principale col suo grado («Maestro fabbro»). */
  sottotitolo(persona: string): string | null {
    const p = this.mestieri(persona).find((m) => m.principale)
    return p ? sottotitolo(p.grado, p.nome) : null
  }

  /** Chi fa un mestiere, dal grado più alto (per cercare «un fabbro»). */
  artigiani(mestiere: string, minimo = 0): { persona: string; grado: number }[] {
    const soglie = soglieDa(this.regole())
    return (this.q.diMestiere.all(mestiere) as unknown as RigaMestiere[])
      .map((r) => ({ persona: r.persona, grado: gradoDaXp(Math.max(0, r.partenza + r.guadagno), soglie) }))
      .filter((x) => x.grado >= minimo).sort((a, b) => b.grado - a.grado || a.persona.localeCompare(b.persona))
  }

  /** Il tetto di grado di una persona in un mestiere: i PG non ne hanno; un PNG dal grado primario più il Talento. */
  tetto(persona: string, mestiere: string): number | undefined {
    const p = this.q.persona.get(persona) as RigaPersona | undefined
    if (!p || p.tipo === 'pg') return undefined
    const r = this.regole(persona)
    if (r['tetti.rispetta'] === false) return undefined
    const primario = this.primarioDi(p)
    if (!primario) return undefined
    const base = r[`tetti.${primario}`]
    if (typeof base !== 'number') return undefined
    const tag = JSON.parse(p.tag) as string[]
    const talento = tag.includes(`talento:${mestiere}`) ? num(r['tag.talentoTetto'], 1) : 0
    return Math.max(-1, Math.min(GRADO_MAX, base + talento))
  }

  /** Gli spunti di incarichi ed eventi di un mestiere al grado della persona (Nico 17/12). */
  spunti(persona: string, mestiere: string, tipo?: Spunto['tipo']): Spunto[] {
    const g = this.grado(persona, mestiere)
    if (g < 0) return []
    return (this.catalogo.get(mestiere)?.spunti ?? []).filter((s) => (s.daGrado ?? 0) <= g && (!tipo || s.tipo === tipo))
  }

  /** I mestieri del catalogo che un PG può prendere, con la meccanica del minigioco. */
  mestieriDaPg(): MestiereCatalogo[] {
    return [...this.catalogo.values()].filter((m) => !m.soloPng)
  }

  /** Il conto di un lavoro senza scrivere niente (l'anteprima della card e delle prove). */
  conto(persona: string, l: DatiLavoro, quando: number): ContoLavoro {
    return this.calcola(persona, l, quando, false)
  }

  /** Le crescite pronte di una persona (la card di conferma) o di tutti. */
  pronti(persona?: string): ProntoMestiere[] {
    const righe = (persona ? this.q.pronti.all(persona) : this.q.tuttiPronti.all()) as unknown as RigaContributo[]
    return righe.map((r) => ({ id: r.id, persona: r.persona, mestiere: r.mestiere, xp: r.xp, perche: JSON.parse(r.perche), fatto: r.fatto, quando: r.quando }))
  }
  /** Il numero sull'icona della persona. */
  contaPronti(persona: string): number {
    return Number((this.q.quantiPronti.get(persona) as { n: number }).n)
  }

  conti(): Conti {
    const r = this.q.conti.get() as Record<string, number>
    return { persone: Number(r.persone), righe: Number(r.righe), dati: Number(r.dati), pronti: Number(r.pronti), tolti: Number(r.tolti), scartati: Number(r.scartati), gradi: this.gradiScritti }
  }
  /** Per la sonda di conservazione: la somma dei guadagni e la somma dei contributi dati devono essere uguali. */
  somme(): { guadagni: number; dati: number } {
    const r = this.q.somme.get() as Record<string, number>
    return { guadagni: Number(r.guadagni), dati: Number(r.dati) }
  }
  /** Tutte le righe, per il banco (stato e derive). */
  tutte(): { persona: string; mestiere: string; xp: number; grado: number; mano: boolean }[] {
    const soglie = soglieDa(this.regole())
    return (this.q.tutte.all() as unknown as RigaMestiere[]).map((r) => {
      const xp = Math.max(0, r.partenza + r.guadagno)
      return { persona: r.persona, mestiere: r.mestiere, xp, grado: gradoDaXp(xp, soglie), mano: !!r.mano }
    })
  }

  // ---------- scrivere: lavori, ritocchi, conferme ----------

  /** Scrive un fatto «lavoro» sul giornale (il motore lo sente come quelli scritti dal Tavolo o da altri motori). */
  lavora(chi: string[], l: DatiLavoro, quando: number, o: { dove?: string; origine?: Origine; da?: string } = {}): Fatto {
    return this.giornale.scrivi({ genere: LAVORO, chi, quando, dove: o.dove, origine: o.origine ?? 'gioco', da: o.da ?? ID, dati: Object.fromEntries(Object.entries(l).filter(([, v]) => v !== undefined)) as Record<string, string | number> })
  }

  /**
   * Il ritocco del master: grado o esperienza scelti a mano diventano il nuovo punto di partenza e la crescita continua da
   * lì (Nico 11/12 14:43). È un fatto «mestiere-mano»: si annulla dal giornale come tutto il resto.
   */
  ritocca(persona: string, mestiere: string, x: { grado?: number; xp?: number }, quando: number): Fatto {
    if (!this.catalogo.has(mestiere)) throw new Error(`Mestiere sconosciuto: ${mestiere}`)
    if ((this.q.persona.get(persona) as RigaPersona | undefined)?.tipo === 'pg') this.ancheDaPg(mestiere)
    const soglie = soglieDa(this.regole(persona))
    const xp = x.xp !== undefined ? Math.max(0, Math.round(x.xp)) : x.grado !== undefined ? soglie[clampGrado(x.grado)] : NaN
    if (!Number.isFinite(xp)) throw new Error('Il ritocco dice il grado o l\'esperienza')
    return this.giornale.scrivi({ genere: MANO, chi: [persona], quando, origine: 'master', da: ID, segreto: true, dati: { mestiere, xp } })
  }

  /** Conferma crescite pronte (la card): partono adesso, dentro il tetto di adesso. Torna quante ne sono partite. */
  conferma(ids: number[], quando: number): number {
    let n = 0
    for (const id of ids) {
      const c = this.q.uno.get(id) as RigaContributo | undefined
      if (!c || c.stato !== 'pronto') continue
      this.dai(c.persona, c.mestiere, c.xp, quando, c.fatto, JSON.parse(c.perche), id)
      n++
    }
    return n
  }
  /** Scarta crescite pronte. */
  scarta(ids: number[]): number {
    let n = 0
    for (const id of ids) {
      const c = this.q.uno.get(id) as RigaContributo | undefined
      if (c?.stato === 'pronto') { this.q.stato.run('scartato', c.xp, id); n++ }
    }
    return n
  }

  /** Quando passa il tempo: la ruggine (spenta di base) toglie esperienza a chi non usa da tanto un mestiere alto. */
  alTempo(da: number, a: number): number {
    const r = this.regole()
    if (r['ruggine.attiva'] !== true) return 0
    const giornoA = Math.floor(a / GIORNO), giornoDa = Math.floor(da / GIORNO)
    if (giornoA <= giornoDa) return 0
    let n = 0
    for (const u of this.q.ultimi.all() as { persona: string; mestiere: string; giorno: number }[]) {
      const rr = this.regole(u.persona)
      if (this.grado(u.persona, u.mestiere) < num(rr['ruggine.dalGrado'], 3)) continue
      const fermo = Math.max(0, giornoA - Math.max(u.giorno + num(rr['ruggine.dopoGiorni'], 30), giornoDa))
      if (!fermo) continue
      this.dai(u.persona, u.mestiere, -fermo * num(rr['ruggine.perGiorno'], 5), a, `ruggine@${giornoA}`, ['ruggine'])
      n++
    }
    return n
  }

  // ---------- dentro ----------

  private alFatto(f: Fatto, cosa: 'scritto' | 'annullato'): void {
    if (f.genere === CRESCITA_GRADO) { this.alPrimario(f, cosa); return }
    if (cosa === 'annullato') { this.togli(f); return }
    if (f.genere === SCAMBIO) { this.alloScambio(f); return }
    const mestiere = typeof f.dati.mestiere === 'string' ? f.dati.mestiere : ''
    if (!mestiere && f.genere === LAVORO) { this.lavoroSenzaMestiere(f); return }
    if (!this.catalogo.has(mestiere)) throw new Error(`Mestiere sconosciuto nel fatto ${f.codice}: ${mestiere || '(manca)'}`)
    if (f.genere === MANO) {
      const persona = f.chi[0]
      this.conosci(persona)
      const prima = this.xpDi(persona, mestiere)
      this.dai(persona, mestiere, num(f.dati.xp, prima) - prima, f.quando, f.codice, ['messo a mano dal master'], undefined, true)
      return
    }
    const l = f.dati as unknown as DatiLavoro
    for (const persona of f.chi) {
      const p = this.conosci(persona)
      if (p.tipo === 'pg' && this.catalogo.get(mestiere)?.soloPng) continue // un PG non impara un mestiere solo da PNG
      if (typeof l.xp === 'number') {
        // premio fisso di un evento o di una quest: storia programmata, parte da solo (Nico 11/12 12:45 e 17/12)
        if (l.xp) this.dai(persona, mestiere, Math.round(l.xp), f.quando, f.codice, [`premio fisso: ${Math.round(l.xp)}`])
        continue
      }
      this.impara(f, p, l)
    }
  }

  /**
   * Un «lavoro» che non dice il mestiere (scritto dal Tavolo, da un altro motore o dal paese): vale per il mestiere
   * principale di ognuno; chi non ha mestieri non impara niente. Il master non è mai bloccato da un fatto incompleto.
   */
  private lavoroSenzaMestiere(f: Fatto): void {
    for (const persona of f.chi) {
      const r = this.q.principale.get(persona) as { mestiere: string } | undefined
      if (!r || !this.catalogo.has(r.mestiere)) continue
      const p = this.conosci(persona)
      if (p.tipo === 'pg' && this.catalogo.get(r.mestiere)?.soloPng) continue
      const l = { ...(f.dati as unknown as DatiLavoro), mestiere: r.mestiere }
      if (typeof l.xp === 'number') { if (l.xp) this.dai(persona, r.mestiere, Math.round(l.xp), f.quando, f.codice, [`premio fisso: ${Math.round(l.xp)}`]); continue }
      this.impara(f, p, l, ['mestiere principale (il fatto non lo dice)'])
    }
  }

  /** La formula per chi impara lavorando: i PG da soli, i PNG secondo le regole (reclutati, pronti con la conferma). */
  private impara(f: Fatto, p: RigaPersona, l: DatiLavoro, perche: string[] = []): void {
    const r = this.regole(p.codice)
    const imparano = String(r['png.imparano'] ?? 'reclutati')
    if (p.tipo === 'png' && (imparano === 'nessuno' || (imparano === 'reclutati' && !p.reclutato))) return
    const c = this.calcola(p.codice, l, f.quando, true)
    if (!c.xp) return
    const conti = [...perche, ...c.conti]
    if (p.tipo === 'png' && r['conferma.png'] !== false) {
      this.q.contributo.run(f.codice, p.codice, l.mestiere, c.xp, 'pronto', JSON.stringify(conti), f.quando)
    } else this.dai(p.codice, l.mestiere, c.xp, f.quando, f.codice, conti)
  }

  /**
   * Una compravendita di chi fa il mercante (Nico 17/12, «tempo più guadagno»): conta come tempo di lavoro; in vendita la
   * qualità è il guadagno sul costo (50 a pari, 95 da +45%), in acquisto lo sconto strappato sul prezzo pieno (`listino`);
   * vendere merce rara (`rarita` 1-4) moltiplica. Chi non fa il mercante non impara niente dalle compravendite.
   */
  private alloScambio(f: Fatto): void {
    const persona = f.chi[0]
    const r = this.regole(persona)
    const mestiere = String(r['mercante.mestiere'] ?? 'mercante')
    if (!this.catalogo.has(mestiere) || this.grado(persona, mestiere) < 0) return
    const d = f.dati
    const quantita = num(d.quantita, 0), totale = num(d.totale, NaN)
    const perche: string[] = []
    let qualita = 50
    if (quantita < 0 && typeof d.guadagno === 'number' && num(d.costo, 0) > 0) {
      const m = d.guadagno / num(d.costo, 1)
      qualita = 50 + m * 100 * num(r['mercante.guadagno'], 1)
      perche.push(`vendita con guadagno del ${Math.round(m * 100)}%`)
    } else if (quantita > 0 && num(d.listino, 0) > 0 && Number.isFinite(totale)) {
      const sc = 1 - totale / num(d.listino, 1)
      qualita = 50 + sc * 100 * num(r['mercante.sconto'], 1)
      perche.push(`acquisto con sconto del ${Math.round(sc * 100)}%`)
    } else if (quantita < 0 && num(d.listino, 0) > 0 && Number.isFinite(totale)) {
      // vendita di pezzi non comprati al mercato: conta quanto ha strappato sopra il prezzo di base
      const sc = totale / num(d.listino, 1) - 1
      qualita = 50 + sc * 100 * num(r['mercante.sconto'], 1)
      perche.push(`vendita a ${Math.round(sc * 100)}% sopra il prezzo di base`)
    } else perche.push(quantita < 0 ? 'vendita' : 'acquisto')
    const l: DatiLavoro = { mestiere, ore: num(r['mercante.orePerScambio'], 1), qualita: Math.max(0, Math.min(100, Math.round(qualita))) }
    if (quantita < 0 && num(d.rarita, 0) > 0) l.rarita = Math.min(4, Math.round(num(d.rarita, 0)))
    this.impara(f, this.persona(persona), l, perche)
  }

  /** Il conto della formula: ore × ritmo, sfida, qualità, tag, mentore, tetto della giornata. */
  private calcola(persona: string, l: DatiLavoro, quando: number, segna: boolean): ContoLavoro {
    const r = this.regole(persona)
    const conti: string[] = []
    const giorni = Math.max(1, Math.round(num(l.giorni, 1)))
    const ore = Math.max(0, Math.min(24 * giorni, l.ore !== undefined ? num(l.ore, 0) : num(l.giorni, 0) * 8))
    const perOra = num(r['ritmo.perOra'], 10)
    let xp = perOra * ore
    conti.push(`${ore} ore × ${perOra} = ${Math.round(xp)}`)
    const grado = Math.max(0, this.grado(persona, l.mestiere))
    const s = sfida(r, Math.round(num(l.difficolta, grado)) - grado)
    if (s.fattore !== 1) { xp *= s.fattore; conti.push(`lavoro ${s.parola} per il suo grado: ×${s.fattore}`) }
    if (l.qualita !== undefined) {
      const fq = fattoreQualita(r, num(l.qualita, 50))
      if (fq !== 1) { xp *= fq; conti.push(`qualità ${Math.round(num(l.qualita, 50))}: ×${fq}`) }
    }
    const tag = JSON.parse((this.q.persona.get(persona) as RigaPersona | undefined)?.tag ?? '[]') as string[]
    const ha = (t: string) => tag.includes(t) || tag.includes(`${t}:${l.mestiere}`)
    for (const [t, nome] of [['talento', 'Talento'], ['mentore', 'Mentore (cresce la metà)'], ['prodigio', 'Prodigio']] as const) {
      if (ha(t)) { const k = num(r[`tag.${t}`], 1); xp *= k; conti.push(`${nome}: ×${k}`) }
    }
    if (l.rarita) {
      const k = 1 + num(r['mercante.rarita'], 0.25) * l.rarita
      xp *= k; conti.push(`merce rara (grado ${l.rarita}): ×${k}`)
    }
    if (l.mentore) {
      if (this.grado(l.mentore, l.mestiere) > grado) { const b = num(r['mentore.bonus'], 1.5); xp *= b; conti.push(`col mentore accanto: ×${b}`) }
      else conti.push('il mentore non è più bravo di lui: nessun aiuto')
    }
    const tetto = num(r['giornata.tetto'], 120) * giorni
    const giorno = Math.floor(quando / GIORNO)
    const g = this.q.giornata.get(persona, l.mestiere) as { giorno: number; xp: number } | undefined
    const gia = g && g.giorno === giorno ? g.xp : 0
    if (tetto > 0 && gia + xp > tetto) {
      const dentro = Math.max(0, tetto - gia), q = num(r['giornata.oltre'], 0.2)
      xp = dentro + (xp - dentro) * q
      conti.push(`oltre ${tetto} al giorno impara solo ×${q}`)
    }
    xp = Math.round(xp)
    if (segna && xp > 0) this.q.mettiGiornata.run(persona, l.mestiere, giorno, gia + xp)
    return { xp, conti }
  }

  /** Dà (o toglie) esperienza dentro il tetto, segna il contributo e scrive «mestiere-grado» se il grado cambia. */
  private dai(persona: string, mestiere: string, xp: number, quando: number, fatto: string, perche: string[], pronto?: number, mano = false): void {
    if (!this.q.riga.get(persona, mestiere)) this.q.partenza.run(persona, mestiere, 0, 0, '')
    const soglie = soglieDa(this.regole(persona))
    const prima = this.xpDi(persona, mestiere)
    let delta = Math.round(xp)
    const tetto = mano ? undefined : this.tetto(persona, mestiere)
    if (delta > 0 && tetto !== undefined) {
      const fino = tetto < 0 ? prima : Math.max(prima, tetto >= GRADO_MAX ? Infinity : soglie[tetto + 1] - 1)
      if (prima + delta > fino) { perche = [...perche, `tetto del grado: ${prima + delta - fino} scartata`]; delta = Math.max(0, fino - prima) }
    }
    if (delta < 0) delta = Math.max(-prima, delta) // l'esperienza non va sotto zero
    if (pronto !== undefined) this.q.stato.run('dato', delta, pronto)
    else this.q.contributo.run(fatto, persona, mestiere, delta, 'dato', JSON.stringify(perche), quando)
    if (!delta && !mano) return
    this.q.guadagno.run(delta, mano ? 1 : 0, persona, mestiere)
    this.annunciaGrado(persona, mestiere, gradoDaXp(prima, soglie), gradoDaXp(prima + delta, soglie), quando, mano ? 'master' : 'motore')
  }

  /** Un fatto annullato: toglie l'esperienza che aveva dato e scarta le crescite pronte che aveva fatto nascere. */
  private togli(f: Fatto): void {
    for (const c of this.q.diFatto.all(f.codice) as unknown as RigaContributo[]) {
      if (c.stato === 'pronto') { this.q.stato.run('scartato', c.xp, c.id); continue }
      if (c.stato !== 'dato') continue
      const soglie = soglieDa(this.regole(c.persona))
      const prima = this.xpDi(c.persona, c.mestiere)
      this.q.guadagno.run(-c.xp, 0, c.persona, c.mestiere)
      this.q.stato.run('tolto', c.xp, c.id)
      this.annunciaGrado(c.persona, c.mestiere, gradoDaXp(prima, soglie), gradoDaXp(this.xpDi(c.persona, c.mestiere), soglie), f.quando, 'motore')
    }
  }

  private annunciaGrado(persona: string, mestiere: string, da: number, a: number, quando: number, origine: Origine): void {
    if (da === a) return
    this.gradiScritti++
    this.giornale.scrivi({ genere: GRADO, chi: [persona], quando, origine, da: ID, gravita: 'lieve', dati: { mestiere, grado: a, da } })
  }

  private alPrimario(f: Fatto, cosa: 'scritto' | 'annullato' = 'scritto'): void {
    const a = typeof f.dati.a === 'string' ? f.dati.a : '', da = typeof f.dati.da === 'string' ? f.dati.da : ''
    for (const p of f.chi) {
      if (cosa === 'scritto' && a) this.primari.set(p, a)
      else if (cosa === 'annullato' && da && this.primari.get(p) === a) this.primari.set(p, da)
    }
  }

  private primarioDi(p: RigaPersona): string | undefined {
    return p.primario ?? this.primari.get(p.codice) ?? this.primarioEsterno?.(p.codice)
  }

  /** Una persona che il motore non conosce ancora nasce come PNG senza mestieri (impara solo coi premi e i ritocchi). */
  private conosci(codice: string): RigaPersona {
    const p = this.q.persona.get(codice) as RigaPersona | undefined
    if (p) return p
    this.q.mettiPersona.run(codice, 'png', 0, '[]', null)
    return this.q.persona.get(codice) as unknown as RigaPersona
  }
  private ancheDaPg(mestiere: string): void {
    if (this.catalogo.get(mestiere)?.soloPng) throw new Error(`Il mestiere ${mestiere} è solo da PNG: un PG non lo prende`)
  }
  private persona(codice: string): RigaPersona {
    const p = this.q.persona.get(codice) as RigaPersona | undefined
    if (!p) throw new Error(`Persona sconosciuta ai mestieri: ${codice}`)
    return p
  }
  private xpDi(persona: string, mestiere: string): number {
    const r = this.q.riga.get(persona, mestiere) as RigaMestiere | undefined
    return r ? Math.max(0, r.partenza + r.guadagno) : 0
  }
  private adesso(r: RigaMestiere, soglie: number[]): MestiereAdesso {
    const c = this.catalogo.get(r.mestiere)
    const xp = Math.max(0, r.partenza + r.guadagno)
    const grado = gradoDaXp(xp, soglie), da = soglie[grado], a = grado < GRADO_MAX ? soglie[grado + 1] : null
    return {
      mestiere: r.mestiere, nome: c?.nome ?? r.mestiere, grado, nomeGrado: GRADI[grado], xp,
      fascia: { da, a, percento: a === null ? 100 : Math.max(0, Math.min(100, Math.round(((xp - da) / (a - da)) * 100))) },
      principale: !!r.principale, bottega: r.bottega, illegale: !!c?.illegale, mano: !!r.mano,
      specialita: (c?.specialita ?? []).filter((s) => s.daGrado <= grado).map((s) => s.id),
    }
  }
}
