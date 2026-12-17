// IL MOTORE DELLA CRESCITA DEI PNG (capannone, filone B del piano approvato da Nico il 17/12/2026). Un PNG cresce solo
// da scatti stabiliti, dentro i tetti del suo grado primario e dei suoi tag; le scene con i PG non danno PE ma tag e
// contatori; il tempo porta il ritmo di base, le scadenze e l'età. Legge e scrive fatti solo dal giornale; tutto quello
// che cambia finisce nel suo registro con Annulla. Regole decise in SCHEDA.md, numeri nelle regole (regole.ts).
// Sta in un file del capannone (dati/capannone/<campagna>-crescita.db): niente migrazioni del core finché è in prova.

import { mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { DatabaseSync, type StatementSync } from 'node:sqlite'
import type { Fatto, FattoNuovo } from '../../forme/fatti.ts'
import type { CondizioneStima, Grado, NascitaPng, Pronto, Provenienza, RigaCrescita, Scatto, ScattoNuovo, StatoPng, TagPng, TipoPronto } from '../../forme/crescita.ts'
import type { Giornale } from '../giornale/giornale.ts'
import { chiama, type Contesto } from '../../../../server/porta.ts'
import { dado, figlio } from '../../banco/seme.ts'
import { CATALOGO, FATTI_DI_SCENA, GRADI, GRADINI, ID, definizione, type Regole } from './regole.ts'

export { ID } from './regole.ts'
export const fileDellaCrescita = (dati: string, campagna: string) => join(dati, 'capannone', `${campagna}-crescita.db`)

/** Le regole lette dal nucleo, dalla porta (motore.regole): con un PNG che ha una scheda valgono anche i suoi ritocchi. */
export function regoleDallaPorta(ctx: Contesto, campagna: string, voceDi: (png: string) => string | undefined = () => undefined) {
  return (png?: string): Regole => {
    const voce = png ? voceDi(png) : undefined
    return chiama<{ valori: Regole }>(ctx, 'motore.regole', { campagna, motore: ID, ...(voce ? { voce } : {}) }).valori
  }
}

const GIORNO = 1440
const CODICE = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,39}$/

/** Un PG del gruppo, come lo dà chi conosce i PG (i PG seguono il manuale, non questo motore). */
export interface PgGruppo { codice: string; livello: number; presente: boolean }

export interface OpzioniCrescita {
  file: string
  giornale: Giornale
  /** Le soglie dei PE per livello (soglie[0] = livello 1), dal pacchetto del gioco: stesse unità dei PG (Nico 11/12). */
  soglie: number[]
  /** Il seme del motore: con il codice fisso del PNG dà la sua partenza. */
  seme: number
  /** Le regole della campagna (motore.regole), spianate; con un PNG anche i ritocchi della sua scheda. */
  regole: (png?: string) => Regole
  /** I PG del gruppo. */
  gruppo?: () => PgGruppo[]
  /** Il gradino di stima di un PNG verso un PG, dal motore delle relazioni; senza, vale quello messo a mano. */
  stima?: (png: string, pg: string) => string | null
}

interface RigaPng {
  codice: string; grado: Grado; grado_mano: number; pe: number; pe_mano: number; pe0: number; livello0: number; eta: number
  mezza: number; ceto: string; oltre: number; prossimo_ritmo: number | null; prossimo_ambizione: number | null; prossimo_anno: number; nascita: string
}
interface RigaTag { png: string; tag: string; su: string; valore: number; scade: number | null; mano: number; spento: number }
type Riga = Record<string, string | number | null>
interface Cambio { t: 'png' | 'tag'; k: (string | number)[]; prima: Riga | null; dopo: Riga | null }
interface RigaRegistro { n: number; quando: number; chi: string; descrizione: string; fatto: string | null; cambi: string; pe: number; pronti: string; annullata: number; scritti: string }
interface RigaPronto { n: number; png: string; tipo: TipoPronto; chiave: string; perche: string; cosa: string; quando: number; fatto: string | null; stato: string }
type CosaPronto = Pronto['cosa']

/** I campi dove l'Annulla toglie la differenza invece di rimettere il valore di prima: le crescite dopo restano. */
const DIFFERENZE = new Set(['pe', 'oltre', 'valore'])
const CHIAVI = { png: ['codice'], tag: ['png', 'tag', 'su'] } as const

/** Un'azione in corso: raccoglie i cambi per il registro e i fatti da scrivere sul giornale. */
class Azione {
  cambi: Cambio[] = []
  chi = new Set<string>()
  fatti: FattoNuovo[] = []
  pe = 0
  righe: string[] = []
  pronti: number[] = []
  readonly quando: number
  constructor(quando: number) { this.quando = quando }
}

export class Crescita {
  readonly db: DatabaseSync
  private q: Record<string, StatementSync>
  private generi = new Set<string>(FATTI_DI_SCENA)
  private r: Regole | null = null
  private aperta = 0
  private smetti: () => void
  private o: OpzioniCrescita

  constructor(o: OpzioniCrescita) {
    this.o = o
    if (!o.soglie.length || o.soglie[0] !== 0 || o.soglie.some((s, i) => i && s <= o.soglie[i - 1])) throw new Error('Soglie dei PE non valide: partono da 0 e crescono')
    if (o.file !== ':memory:') mkdirSync(dirname(o.file), { recursive: true })
    this.db = new DatabaseSync(o.file)
    this.db.exec(`
      PRAGMA journal_mode = WAL; PRAGMA synchronous = NORMAL; PRAGMA temp_store = MEMORY; PRAGMA wal_autocheckpoint = 10000;
      CREATE TABLE IF NOT EXISTS png (codice TEXT PRIMARY KEY, grado TEXT NOT NULL, grado_mano INTEGER NOT NULL, pe INTEGER NOT NULL,
        pe_mano INTEGER NOT NULL, pe0 INTEGER NOT NULL, livello0 INTEGER NOT NULL, eta INTEGER NOT NULL, mezza INTEGER NOT NULL,
        ceto TEXT NOT NULL, oltre INTEGER NOT NULL, prossimo_ritmo INTEGER, prossimo_ambizione INTEGER, prossimo_anno INTEGER NOT NULL,
        nascita TEXT NOT NULL) WITHOUT ROWID;
      CREATE INDEX IF NOT EXISTS png_ritmo ON png (prossimo_ritmo) WHERE prossimo_ritmo IS NOT NULL;
      CREATE INDEX IF NOT EXISTS png_ambizione ON png (prossimo_ambizione) WHERE prossimo_ambizione IS NOT NULL;
      CREATE INDEX IF NOT EXISTS png_anno ON png (prossimo_anno);
      CREATE TABLE IF NOT EXISTS tag (png TEXT NOT NULL, tag TEXT NOT NULL, su TEXT NOT NULL, valore INTEGER NOT NULL, scade INTEGER,
        mano INTEGER NOT NULL, spento INTEGER NOT NULL, PRIMARY KEY (png, tag, su)) WITHOUT ROWID;
      CREATE INDEX IF NOT EXISTS tag_scade ON tag (scade) WHERE scade IS NOT NULL;
      CREATE TABLE IF NOT EXISTS stima_mano (png TEXT NOT NULL, pg TEXT NOT NULL, gradino TEXT NOT NULL, PRIMARY KEY (png, pg)) WITHOUT ROWID;
      CREATE TABLE IF NOT EXISTS scatti (n INTEGER PRIMARY KEY, dati TEXT NOT NULL, genere TEXT, prossimo INTEGER, volte INTEGER NOT NULL, chiuso INTEGER NOT NULL);
      CREATE INDEX IF NOT EXISTS scatti_genere ON scatti (genere) WHERE genere IS NOT NULL AND chiuso = 0;
      CREATE INDEX IF NOT EXISTS scatti_prossimo ON scatti (prossimo) WHERE prossimo IS NOT NULL AND chiuso = 0;
      CREATE TABLE IF NOT EXISTS registro (n INTEGER PRIMARY KEY, quando INTEGER NOT NULL, chi TEXT NOT NULL, descrizione TEXT NOT NULL,
        fatto TEXT, cambi TEXT NOT NULL, pe INTEGER NOT NULL, pronti TEXT NOT NULL, annullata INTEGER NOT NULL DEFAULT 0, scritti TEXT NOT NULL DEFAULT '');
      CREATE INDEX IF NOT EXISTS registro_fatto ON registro (fatto) WHERE fatto IS NOT NULL;
      CREATE TABLE IF NOT EXISTS pronti (n INTEGER PRIMARY KEY, png TEXT NOT NULL, tipo TEXT NOT NULL, chiave TEXT NOT NULL, perche TEXT NOT NULL,
        cosa TEXT NOT NULL, quando INTEGER NOT NULL, fatto TEXT, stato TEXT NOT NULL);
      CREATE INDEX IF NOT EXISTS pronti_png ON pronti (png, chiave) WHERE stato = 'pronto';
      CREATE INDEX IF NOT EXISTS pronti_fatto ON pronti (fatto) WHERE fatto IS NOT NULL AND stato = 'pronto';
    `)
    this.q = {
      png: this.db.prepare('SELECT * FROM png WHERE codice = ?'),
      tagDi: this.db.prepare('SELECT * FROM tag WHERE png = ?'),
      tag: this.db.prepare('SELECT * FROM tag WHERE png = ? AND tag = ? AND su = ?'),
      registro: this.db.prepare('INSERT INTO registro (quando, chi, descrizione, fatto, cambi, pe, pronti) VALUES (?, ?, ?, ?, ?, ?, ?)'),
      pronto: this.db.prepare("SELECT * FROM pronti WHERE png = ? AND chiave = ? AND stato = 'pronto'"),
      riga: this.db.prepare('SELECT * FROM registro WHERE n = ?'),
      stimaMano: this.db.prepare('SELECT gradino FROM stima_mano WHERE png = ? AND pg = ?'),
    }
    for (const r of this.db.prepare('SELECT genere FROM scatti WHERE genere IS NOT NULL AND chiuso = 0').all() as { genere: string }[]) this.generi.add(r.genere)
    this.smetti = o.giornale.ascolta(ID, '*', (f, cosa) => {
      if (!this.generi.has(f.genere)) return
      if (cosa === 'scritto') this.alFatto(f)
      else this.annullaFatto(f.codice)
    })
  }

  // ---------- regole ----------
  private regole(png?: string): Regole {
    if (png) return this.o.regole(png)
    return this.r ?? this.o.regole()
  }
  private num(r: Regole, k: string): number {
    const v = r[k]
    if (typeof v !== 'number' || !Number.isFinite(v)) throw new Error(`Regola della crescita mancante o non numerica: ${k}`)
    return v
  }
  private acceso = (r: Regole) => r.acceso !== false

  // ---------- livelli e fasce ----------
  private livello(pe: number): number {
    const s = this.o.soglie
    let L = 1
    while (L < s.length && pe >= s[L]) L++
    return L
  }
  private soglia = (L: number) => this.o.soglie[Math.max(1, Math.min(L, this.o.soglie.length)) - 1]
  private fascia(pe: number): number {
    const L = this.livello(pe)
    return L < this.o.soglie.length ? this.o.soglie[L] - this.o.soglie[L - 1] : 0
  }

  // ---------- nascita (partenza automatica) ----------
  /** Fa nascere dei PNG nel motore: grado, PE, tag, ritmo ed età li assegna il Codex; quello scritto dal master resta suo. */
  nasce(nuovi: NascitaPng[], quando: number): StatoPng[] {
    const r = this.regole()
    const ins = this.db.prepare('INSERT INTO png VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?)')
    const insTag = this.db.prepare('INSERT OR IGNORE INTO tag VALUES (?, ?, ?, 0, NULL, ?, 0)')
    this.transazione(() => {
      for (const p of nuovi) {
        if (!CODICE.test(p.codice)) throw new Error(`Codice di PNG non valido: ${p.codice}`)
        if (!Number.isInteger(p.eta) || p.eta < 0) throw new Error(`Età non valida per ${p.codice}`)
        if (this.q.png.get(p.codice)) throw new Error(`PNG già nel motore: ${p.codice}`)
        const a = this.partenza(p, r, quando)
        ins.run(p.codice, a.grado, p.grado ? 1 : 0, a.pe, p.pe != null ? 1 : 0, a.pe, this.livello(a.pe), p.eta, a.mezza, p.ceto ?? 'medio', a.ritmo, a.ambizione, a.anno, JSON.stringify(p))
        for (const t of a.tag) insTag.run(p.codice, t, '', (p.tratti ?? []).includes(t) ? 1 : 0)
      }
    })
    return nuovi.map((p) => this.stato(p.codice)!)
  }

  private partenza(p: NascitaPng, r: Regole, quando: number) {
    const d = dado(figlio(this.o.seme, p.codice))
    let grado: Grado = 'dormiente'
    if (p.grado) grado = p.grado
    else if (p.importanza) grado = p.importanza === 'maggiore' ? 'principale' : p.importanza === 'ruolo' ? 'importante' : 'dormiente'
    else if (p.abitantiLuogo) grado = this.popolamento(r, p.abitantiLuogo, d.numero())
    const L = Math.max(1, Math.min(p.livello ?? 1, this.o.soglie.length))
    const fascia = this.fascia(this.soglia(L))
    const pe = p.pe ?? this.soglia(L) + Math.floor(d.numero() * fascia * this.num(r, 'partenza.varieta') / 100)
    if (!Number.isInteger(pe) || pe < 0) throw new Error(`PE non validi per ${p.codice}`)
    const mezza = p.mezzaEta ?? this.num(r, 'eta.mezza')
    const tag = new Set<string>()
    if (p.talento) tag.add('talento-naturale')
    if (p.talento && p.eta < this.num(r, 'eta.giovane')) tag.add('prodigio')
    if (p.eta >= mezza) tag.add('anziano')
    for (const t of p.tratti ?? []) {
      const def = definizione(t)
      if (!def || def.modo !== 'acceso' || def.richiede) throw new Error(`Tratto di crescita sconosciuto: ${t}`)
      tag.add(t)
    }
    const fase = d.numero()
    const ritmo = grado === 'dormiente' ? null : quando + Math.max(1, Math.floor(fase * this.num(r, `ritmo.${grado}.giorni`) * GIORNO))
    const ambizione = tag.has('ambizioso') && grado !== 'dormiente' ? quando + Math.max(1, Math.floor(fase * this.num(r, 'ritmo.ambizioso.giorni') * GIORNO)) : null
    const anno = quando + 1 + Math.floor(d.numero() * this.num(r, 'eta.giorniAnno') * GIORNO)
    return { grado, pe, mezza, tag: [...tag], ritmo, ambizione, anno }
  }

  private popolamento(r: Regole, abitanti: number, x: number): Grado {
    const fasce = Object.keys(r).filter((k) => k.startsWith('partenza.popolamento.') && k.endsWith('.fino')).map((k) => k.slice(21, -5))
      .map((f) => ({ f, fino: this.num(r, `partenza.popolamento.${f}.fino`) || Infinity })).sort((a, b) => a.fino - b.fino)
    const f = fasce.find((y) => abitanti <= y.fino) ?? fasce.at(-1)
    if (!f) return 'dormiente'
    let soglia = 0
    for (const g of ['principale', 'importante', 'comprimario'] as const) {
      soglia += this.num(r, `partenza.popolamento.${f.f}.${g}`) / 100
      if (x < soglia) return g
    }
    return 'dormiente'
  }

  // ---------- lettura ----------
  private pngRiga = (codice: string) => this.q.png.get(codice) as RigaPng | undefined
  private tagRighe = (png: string) => this.q.tagDi.all(png) as unknown as RigaTag[]

  /** Il gradino di stima del PNG verso un PG: dal motore delle relazioni, altrimenti quello messo a mano. */
  gradino(png: string, pg: string): string | null {
    return this.o.stima?.(png, pg) ?? (this.q.stimaMano.get(png, pg) as { gradino: string } | undefined)?.gradino ?? null
  }
  private nelGradino(g: string | null, c: { fino?: string; da?: string }): boolean {
    if (!g) return false
    const i = GRADINI.indexOf(g as typeof GRADINI[number])
    if (i < 0) return false
    if (c.fino && i > GRADINI.indexOf(c.fino as typeof GRADINI[number])) return false
    if (c.da && i < GRADINI.indexOf(c.da as typeof GRADINI[number])) return false
    return true
  }
  private pg = () => this.o.gruppo?.() ?? []
  private stimaVera(png: string, c: CondizioneStima): boolean {
    const verso = c.verso === 'pg-presenti' ? this.pg().filter((p) => p.presente).map((p) => p.codice) : [c.verso]
    return verso.some((pg) => this.nelGradino(this.gradino(png, pg), c))
  }

  /** Tetti sommati, moltiplicatori moltiplicati, il blocco vince (Nico 11/12). */
  private variazioni(p: RigaPng, tag: RigaTag[], r: Regole) {
    const L = this.livello(p.pe)
    const base = this.num(r, `gradi.${p.grado}`)
    let tetto = base, molt = 1, blocco = false, baseNemesi = 0
    const fermo = base === 0
    const valgono: TagPng[] = []
    for (const t of tag) {
      if (t.spento) continue
      const def = definizione(t.tag)
      if (!def) continue
      const vale = !def.richiede || this.nelGradino(this.gradino(p.codice, t.su), def.richiede)
      valgono.push({ tag: t.tag, su: t.su, modo: def.modo, valore: t.valore, scade: t.scade, provenienza: t.mano ? 'mano' : 'automatico', vale })
      if (!vale || def.modo === 'contatore' || !(`tag.${t.tag}.moltiplicatore` in r)) continue
      molt *= this.num(r, `tag.${t.tag}.moltiplicatore`)
      tetto += this.num(r, `tag.${t.tag}.tetto`)
      if (r[`tag.${t.tag}.blocco`] === true) blocco = true
      if (t.tag === 'nemesi') {
        const rivale = this.pg().find((x) => x.codice === t.su)
        if (rivale) baseNemesi = Math.max(baseNemesi, rivale.livello + this.num(r, 'tag.nemesi.sopraRivale'))
      }
    }
    // la Nemesi alza la base del tetto al livello del suo PG +2; gli altri tag si sommano sopra (Nico 11/12)
    if (baseNemesi > base) tetto += baseNemesi - base
    if (fermo) tetto = L
    tetto = Math.min(tetto, this.o.soglie.length)
    return { tetto, molt, blocco: blocco || !this.acceso(r), tag: valgono, livello: L }
  }

  /** Un PNG com'è adesso, con il risultato dei suoi tag. */
  stato(codice: string): StatoPng | null {
    const p = this.pngRiga(codice)
    if (!p) return null
    const v = this.variazioni(p, this.tagRighe(codice), this.regole(codice))
    return {
      codice, grado: p.grado, provenienzaGrado: p.grado_mano ? 'mano' : 'automatico', pe: p.pe, livello: v.livello, eta: p.eta, mezzaEta: p.mezza,
      tag: v.tag, tetto: v.tetto, moltiplicatore: Math.round(v.molt * 1000) / 1000, bloccato: v.blocco, oltre: p.oltre,
      sopraTetto: v.livello > Math.max(v.tetto + p.oltre, p.livello0),
    }
  }

  // ---------- scritture dentro un'azione ----------
  private leggiRiga(t: 'png' | 'tag', k: (string | number)[]): Riga | null {
    return (t === 'png' ? this.q.png.get(...k) : this.q.tag.get(...k)) as Riga | undefined ?? null
  }
  private scriviRiga(t: 'png' | 'tag', k: (string | number)[], riga: Riga | null) {
    this.db.prepare(`DELETE FROM ${t} WHERE ${CHIAVI[t].map((c) => `${c} = ?`).join(' AND ')}`).run(...k)
    if (riga) this.db.prepare(`INSERT INTO ${t} (${Object.keys(riga).join(', ')}) VALUES (${Object.keys(riga).map(() => '?').join(', ')})`).run(...Object.values(riga))
  }
  private cambia(a: Azione, t: 'png' | 'tag', k: (string | number)[], dopo: Riga | null) {
    const prima = this.leggiRiga(t, k)
    if (JSON.stringify(prima) === JSON.stringify(dopo)) return
    this.scriviRiga(t, k, dopo)
    a.cambi.push({ t, k, prima, dopo })
    a.chi.add(String(k[0]))
  }
  private patchPng(a: Azione, p: RigaPng, x: Partial<RigaPng>): RigaPng {
    const n = { ...p, ...x }
    this.cambia(a, 'png', [p.codice], n as unknown as Riga)
    return n
  }

  /** Cresce un PNG: PE fissi, pezzo di fascia o livelli, dentro il tetto (o oltre, col megaboost). Torna il PNG aggiornato. */
  private cresci(a: Azione, p: RigaPng, c: { pe?: number; fascia?: number; livelli?: number }, o: { tetto?: number; oltreTetto?: boolean; molt?: number; motivo: string }): RigaPng {
    const r = this.regole(p.codice)
    const v = this.variazioni(p, this.tagRighe(p.codice), r)
    if (v.blocco) return p
    const L = v.livello, max = this.o.soglie.length
    let pe = p.pe, oltre = p.oltre
    if (o.oltreTetto) {
      const nuovo = Math.min(max, L + (c.livelli ?? 0))
      if (nuovo <= L) return p
      pe = Math.max(pe, this.soglia(nuovo))
      oltre += Math.max(0, nuovo - Math.max(v.tetto + p.oltre, L))
    } else {
      const tetto = Math.min(v.tetto + p.oltre, o.tetto ?? Infinity)
      const peMax = this.soglia(Math.min(tetto, max))
      if (pe >= peMax) return p
      const molt = v.molt * (o.molt ?? 1)
      let delta = ((c.pe ?? 0) + ((c.fascia ?? 0) * this.fascia(pe)) / 100) * molt
      if (c.livelli) delta += this.soglia(L + c.livelli) - pe
      pe = Math.min(pe + Math.floor(delta), peMax)
    }
    if (pe === p.pe) return p
    a.pe += pe - p.pe
    const n = this.patchPng(a, p, { pe, oltre })
    const L2 = this.livello(pe)
    a.righe.push(`${p.codice} +${pe - p.pe} PE (${o.motivo})`)
    if (L2 > L) a.fatti.push({ genere: 'crescita-livello', chi: [p.codice], quando: a.quando, origine: 'motore', da: ID, gravita: 'lieve', dati: { da: L, a: L2, oltreTetto: !!o.oltreTetto } })
    return n
  }

  private mettiGrado(a: Azione, p: RigaPng, grado: Grado, motivo: string, o: { soloSu?: boolean; mano?: boolean } = {}): RigaPng {
    if (!GRADI.includes(grado)) throw new Error(`Grado sconosciuto: ${grado}`)
    if (grado === p.grado || (o.soloSu && GRADI.indexOf(grado) <= GRADI.indexOf(p.grado))) return p
    const r = this.regole(p.codice)
    const ritmo = grado === 'dormiente' ? null : p.prossimo_ritmo ?? a.quando + this.num(r, `ritmo.${grado}.giorni`) * GIORNO
    const ha = this.tagRighe(p.codice).some((t) => t.tag === 'ambizioso' && !t.spento)
    const ambizione = grado === 'dormiente' || !ha ? null : p.prossimo_ambizione ?? a.quando + this.num(r, 'ritmo.ambizioso.giorni') * GIORNO
    const n = this.patchPng(a, p, { grado, grado_mano: o.mano ? 1 : p.grado_mano, prossimo_ritmo: ritmo, prossimo_ambizione: ambizione })
    a.righe.push(`${p.codice}: ${p.grado} → ${grado} (${motivo})`)
    a.fatti.push({ genere: 'crescita-grado', chi: [p.codice], quando: a.quando, origine: o.mano ? 'master' : 'motore', da: ID, gravita: 'lieve', dati: { da: p.grado, a: grado } })
    return n
  }

  private mettiTag(a: Azione, p: RigaPng, tag: string, o: { su?: string; giorni?: number; mano?: boolean; motivo: string }): RigaPng {
    const def = definizione(tag)
    if (!def) throw new Error(`Tag sconosciuto: ${tag}`)
    const su = o.su ?? ''
    const ora = this.q.tag.get(p.codice, tag, su) as RigaTag | undefined
    if (ora?.spento && ora.mano && !o.mano) return p // tolto a mano dal master: l'automatico non lo rimette
    let scade: number | null = null
    if (def.modo === 'scadenza') {
      const giorni = o.giorni ?? this.num(this.regole(p.codice), `tag.${tag}.giorni`)
      scade = a.quando + Math.max(1, Math.round(giorni)) * GIORNO
      if (ora && !ora.spento && ora.scade !== null && ora.scade >= scade) return p
    } else if (ora && !ora.spento) return p
    this.cambia(a, 'tag', [p.codice, tag, su], { png: p.codice, tag, su, valore: ora?.valore ?? 0, scade, mano: o.mano ? 1 : 0, spento: 0 })
    a.righe.push(`${p.codice}: ${def.nome}${su ? ` (${su})` : ''}${scade !== null ? ' a scadenza' : ''} (${o.motivo})`)
    if (tag === 'ambizioso' && p.grado !== 'dormiente' && p.prossimo_ambizione === null) {
      return this.patchPng(a, p, { prossimo_ambizione: a.quando + this.num(this.regole(p.codice), 'ritmo.ambizioso.giorni') * GIORNO })
    }
    return p
  }

  private togliTag(a: Azione, p: RigaPng, tag: string, o: { su?: string; mano?: boolean; motivo: string }) {
    const su = o.su ?? ''
    const ora = this.q.tag.get(p.codice, tag, su) as RigaTag | undefined
    if (!ora || ora.spento) return
    // tolto a mano resta come segno spento, così la partenza e l'età non lo rimettono; tolto da un automatismo sparisce
    this.cambia(a, 'tag', [p.codice, tag, su], o.mano ? { ...ora, spento: 1, mano: 1 } as unknown as Riga : null)
    a.righe.push(`${p.codice}: via ${definizione(tag)?.nome ?? tag} (${o.motivo})`)
  }

  /** Fa salire un contatore; a ogni soglia alza il grado primario (Volto noto: 3 Comprimario, 8 Importante, 15 Principale). */
  private conta(a: Azione, p: RigaPng, n: number, motivo: string): RigaPng {
    if (n <= 0) return p
    const r = this.regole(p.codice)
    const ora = this.q.tag.get(p.codice, 'volto-noto', '') as RigaTag | undefined
    const da = ora?.valore ?? 0, aa = da + n
    this.cambia(a, 'tag', [p.codice, 'volto-noto', ''], { png: p.codice, tag: 'volto-noto', su: '', valore: aa, scade: null, mano: ora?.mano ?? 0, spento: ora?.spento ?? 0 })
    let q = p
    for (const g of ['comprimario', 'importante', 'principale'] as const) {
      const s = this.num(r, `scene.voltoNoto.${g}`)
      if (da < s && aa >= s) q = this.oPronto(a, q, 'scene', 'scena', `volto-noto-${g}`, `Volto noto arrivato a ${s} (${motivo})`, { grado: g, soloSu: true })
    }
    return q
  }

  // ---------- azioni e registro ----------
  private transazione<T>(fn: () => T): T {
    if (this.aperta) { this.aperta++; try { return fn() } finally { this.aperta-- } }
    this.aperta = 1
    this.db.exec('BEGIN')
    try {
      const x = fn()
      this.db.exec('COMMIT')
      return x
    } catch (e) {
      this.db.exec('ROLLBACK')
      throw e
    } finally { this.aperta = 0 }
  }

  /** Un'azione del registro: tutti i cambi di fn in una riga sola, che si annulla con un clic. */
  private azione(quando: number, descrizione: string, fatto: string | null, fn: (a: Azione) => void): number | null {
    const a = new Azione(quando)
    const n = this.transazione(() => {
      fn(a)
      // anche una conferma che non cambia niente (PNG già al tetto) lascia la riga: il master ha deciso
      if (!a.cambi.length && !a.pronti.length) return null
      const testo = a.righe.length ? `${descrizione}: ${a.righe.slice(0, 20).join('; ')}${a.righe.length > 20 ? `; e altri ${a.righe.length - 20}` : ''}` : descrizione
      return Number(this.q.registro.run(quando, [...a.chi].join(','), testo, fatto, JSON.stringify(a.cambi), a.pe, a.pronti.join(',')).lastInsertRowid)
    })
    if (n !== null && a.fatti.length) {
      const scritti = this.o.giornale.scriviTanti(a.fatti).map((f) => f.codice)
      this.db.prepare('UPDATE registro SET scritti = ? WHERE n = ?').run(scritti.join(','), n)
    }
    return n
  }

  /** Annulla un'azione del registro. I contatori e i PE tolgono solo la loro differenza: quello che è venuto dopo resta. */
  annulla(numero: number, motivo = 'annullata dal master'): RigaCrescita {
    const r = this.q.riga.get(numero) as RigaRegistro | undefined
    if (!r) throw new Error(`Riga del registro inesistente: ${numero}`)
    if (r.annullata) throw new Error(`Riga del registro già annullata: ${numero}`)
    this.transazione(() => {
      const cambi = JSON.parse(r.cambi) as Cambio[]
      for (const c of [...cambi].reverse()) this.ripristina(c)
      this.db.prepare('UPDATE registro SET annullata = 1 WHERE n = ?').run(numero)
      // gli scatti pronti che questa azione aveva confermato tornano pronti, con la loro icona
      for (const x of r.pronti ? r.pronti.split(',') : []) this.db.prepare("UPDATE pronti SET stato = 'pronto' WHERE n = ?").run(Number(x))
    })
    for (const f of r.scritti ? r.scritti.split(',') : []) {
      try { this.o.giornale.annulla(f, `crescita: ${motivo}`) } catch { /* già annullato da altri: niente da togliere */ }
    }
    return this.riga(numero)!
  }

  private ripristina(c: Cambio) {
    const ora = this.leggiRiga(c.t, c.k)
    if (!c.prima) {
      if (!ora) return
      // creata da questa azione: se dopo qualcuno l'ha fatta crescere (un contatore), resta con quello che è venuto dopo
      const v = Number(ora.valore ?? 0) - Number(c.dopo?.valore ?? 0)
      this.scriviRiga(c.t, c.k, c.t === 'tag' && v > 0 ? { ...ora, valore: v } : null)
      return
    }
    if (!c.dopo) { if (!ora) this.scriviRiga(c.t, c.k, c.prima); return }
    if (!ora) return
    const n: Riga = { ...ora }
    for (const k of Object.keys(c.prima)) {
      if (DIFFERENZE.has(k)) n[k] = Math.max(0, Number(ora[k]) - (Number(c.dopo[k]) - Number(c.prima[k])))
      else if (ora[k] === c.dopo[k]) n[k] = c.prima[k]
    }
    this.scriviRiga(c.t, c.k, n)
  }

  private riga(n: number): RigaCrescita | null {
    const r = this.q.riga.get(n) as RigaRegistro | undefined
    return r ? this.daRiga(r) : null
  }
  private daRiga = (r: RigaRegistro): RigaCrescita => ({
    numero: Number(r.n), quando: Number(r.quando), chi: r.chi ? r.chi.split(',') : [], descrizione: r.descrizione, fatto: r.fatto,
    pronti: r.pronti ? r.pronti.split(',').map(Number) : [], annullata: !!r.annullata, pe: Number(r.pe),
  })

  /** Il registro, le righe più recenti prima; con un PNG solo le sue. */
  registro(f: { chi?: string; limite?: number } = {}): RigaCrescita[] {
    const lim = Math.max(1, Math.min(f.limite ?? 200, 10_000))
    const righe = (f.chi
      ? this.db.prepare("SELECT * FROM registro WHERE ',' || chi || ',' LIKE ? ORDER BY n DESC LIMIT ?").all(`%,${f.chi},%`, lim)
      : this.db.prepare('SELECT * FROM registro ORDER BY n DESC LIMIT ?').all(lim)) as unknown as RigaRegistro[]
    return righe.map(this.daRiga)
  }

  // ---------- scatti pronti: icona sul PNG e card di conferma (Nico 17/12) ----------
  /** O applica subito (regola «conferma.<blocco>» spenta) o lascia lo scatto pronto col suo perché. Gli scatti pronti
   *  della stessa origine si sommano (il ritmo di tre mesi è un'icona sola, «3 volte»). */
  private oPronto(a: Azione, p: RigaPng, blocco: string, tipo: TipoPronto, chiave: string, perche: string, cosa: CosaPronto, fatto: string | null = null): RigaPng {
    const r = this.regole(p.codice)
    if (cosa.grado && cosa.soloSu && GRADI.indexOf(cosa.grado) <= GRADI.indexOf(p.grado) && !cosa.pe && !cosa.fascia && !cosa.livelli) return p
    if (r[`conferma.${blocco}`] !== true) return this.esegui(a, p, cosa, perche)
    const ora = this.q.pronto.get(p.codice, chiave) as RigaPronto | undefined
    const somma = !!ora && !cosa.grado && !cosa.oltreTetto && !JSON.parse(ora.cosa).grado
    if (ora && somma) {
      const c = JSON.parse(ora.cosa) as CosaPronto
      for (const k of ['pe', 'fascia', 'livelli'] as const) if (cosa[k]) c[k] = (c[k] ?? 0) + cosa[k]!
      const motivi = JSON.parse(ora.perche) as string[]
      motivi.push(perche)
      this.db.prepare('UPDATE pronti SET cosa = ?, perche = ? WHERE n = ?').run(JSON.stringify(c), JSON.stringify(motivi.slice(-50)), ora.n)
    } else if (!ora) {
      this.db.prepare("INSERT INTO pronti (png, tipo, chiave, perche, cosa, quando, fatto, stato) VALUES (?, ?, ?, ?, ?, ?, ?, 'pronto')")
        .run(p.codice, tipo, chiave, JSON.stringify([perche]), JSON.stringify(cosa), a.quando, fatto)
    }
    return p
  }

  /** Esegue una crescita: prima grado e tag (un risveglio prende subito la spinta), poi i PE. */
  private esegui(a: Azione, p: RigaPng, c: CosaPronto, motivo: string): RigaPng {
    if (c.grado) p = this.mettiGrado(a, p, c.grado, motivo, { soloSu: c.soloSu })
    for (const t of c.togliTag ?? []) this.togliTag(a, p, t.tag, { su: t.su, motivo })
    for (const t of c.mettiTag ?? []) p = this.mettiTag(a, p, t.tag, { su: t.su, giorni: t.giorni, motivo })
    if (c.pe || c.fascia || c.livelli) p = this.cresci(a, p, c, { tetto: c.tetto, oltreTetto: c.oltreTetto, molt: c.molt, motivo })
    if (c.oltreTetto) a.fatti.push({ genere: 'crescita-megaboost', chi: [p.codice], quando: a.quando, origine: 'motore', da: ID, gravita: 'lieve', dati: { livelli: c.livelli ?? 0 } })
    return p
  }

  /** Quanti scatti pronti ha ogni PNG (il numero dell'icona); con un PNG solo il suo. */
  contaPronti(png?: string): Record<string, number> {
    const righe = (png
      ? this.db.prepare("SELECT png, count(*) AS n FROM pronti WHERE stato = 'pronto' AND png = ? GROUP BY png").all(png)
      : this.db.prepare("SELECT png, count(*) AS n FROM pronti WHERE stato = 'pronto' GROUP BY png ORDER BY png").all()) as { png: string; n: number }[]
    return Object.fromEntries(righe.map((r) => [r.png, Number(r.n)]))
  }

  /** La card di conferma di un PNG: tutti i suoi scatti pronti col perché e l'anteprima dei PE. Senza un PNG, tutti
   *  (l'anteprima allora si chiede a parte: costa una prova per scatto). */
  pronti(png?: string, o: { anteprima?: boolean } = {}): Pronto[] {
    const conAnteprima = o.anteprima ?? !!png
    const righe = (png
      ? this.db.prepare("SELECT * FROM pronti WHERE stato = 'pronto' AND png = ? ORDER BY n").all(png)
      : this.db.prepare("SELECT * FROM pronti WHERE stato = 'pronto' ORDER BY n").all()) as unknown as RigaPronto[]
    return righe.map((r) => {
      const cosa = JSON.parse(r.cosa) as CosaPronto
      return { numero: Number(r.n), png: r.png, tipo: r.tipo, perche: JSON.parse(r.perche) as string[], cosa, quando: Number(r.quando), fatto: r.fatto, anteprimaPe: conAnteprima ? this.anteprima(r.png, cosa) : 0 }
    })
  }

  /** I PE che lo scatto darebbe adesso: si prova in una transazione che poi si disfa. */
  private anteprima(png: string, cosa: CosaPronto): number {
    if (this.aperta) return 0
    let pe = 0
    this.db.exec('SAVEPOINT anteprima')
    try {
      const p = this.pngRiga(png)
      if (p) { const a = new Azione(0); this.esegui(a, p, cosa, 'anteprima'); pe = a.pe }
    } finally { this.db.exec('ROLLBACK TO anteprima'); this.db.exec('RELEASE anteprima') }
    return pe
  }

  /** Il master conferma degli scatti pronti (tutti quelli di un PNG, o quelli scelti): un'azione sola, annullabile. */
  conferma(scelta: { png?: string; numeri?: number[] }, quando: number): number | null {
    const righe = this.scelti(scelta)
    if (!righe.length) return null
    return this.azione(quando, 'Scatti confermati dal master', null, (a) => {
      for (const r of righe) {
        const p = this.pngRiga(r.png)
        if (p) this.esegui(a, p, JSON.parse(r.cosa) as CosaPronto, (JSON.parse(r.perche) as string[]).at(-1) ?? r.tipo)
        this.db.prepare("UPDATE pronti SET stato = 'confermato' WHERE n = ?").run(r.n)
        a.pronti.push(Number(r.n))
        a.chi.add(r.png)
      }
    })
  }

  /** Il master scarta degli scatti pronti: l'icona li perde, il PNG resta com'è. */
  scarta(scelta: { png?: string; numeri?: number[] }): number {
    const righe = this.scelti(scelta)
    for (const r of righe) this.db.prepare("UPDATE pronti SET stato = 'scartato' WHERE n = ?").run(r.n)
    return righe.length
  }

  private scelti(s: { png?: string; numeri?: number[] }): RigaPronto[] {
    if (s.numeri) {
      return s.numeri.map((n) => {
        const r = this.db.prepare("SELECT * FROM pronti WHERE n = ? AND stato = 'pronto'").get(n) as RigaPronto | undefined
        if (!r) throw new Error(`Scatto pronto inesistente o già deciso: ${n}`)
        return r
      })
    }
    if (!s.png) throw new Error('Dire quale PNG o quali scatti')
    return this.db.prepare("SELECT * FROM pronti WHERE png = ? AND stato = 'pronto' ORDER BY n").all(s.png) as unknown as RigaPronto[]
  }

  // ---------- il master, a mano (non blocca gli automatismi: Nico 11/12 14:43) ----------
  /** Ritocco a mano di grado, PE o età. Gli automatismi ripartono dal valore messo a mano. */
  ritocca(codice: string, x: { grado?: Grado; pe?: number; eta?: number }, quando: number): number | null {
    const p0 = this.pngRiga(codice)
    if (!p0) throw new Error(`PNG sconosciuto: ${codice}`)
    if (x.pe != null && (!Number.isInteger(x.pe) || x.pe < 0)) throw new Error('I PE sono un intero da 0 in su')
    if (x.eta != null && (!Number.isInteger(x.eta) || x.eta < 0)) throw new Error('L\'età è un intero da 0 in su')
    return this.azione(quando, 'Ritocco del master', null, (a) => {
      let p = p0
      if (x.grado) p = this.mettiGrado(a, p, x.grado, 'a mano', { mano: true })
      if (x.pe != null && x.pe !== p.pe) { a.pe += x.pe - p.pe; a.righe.push(`${codice}: PE ${p.pe} → ${x.pe}`); p = this.patchPng(a, p, { pe: x.pe, pe_mano: 1 }) }
      if (x.eta != null && x.eta !== p.eta) { a.righe.push(`${codice}: età ${p.eta} → ${x.eta}`); p = this.patchPng(a, p, { eta: x.eta }); this.eta(a, p) }
    })
  }

  /** «Torna all'automatico»: rimette il grado o i PE come li darebbe la partenza. */
  tornaAllAutomatico(codice: string, campo: 'grado' | 'pe', quando: number): number | null {
    const p0 = this.pngRiga(codice)
    if (!p0) throw new Error(`PNG sconosciuto: ${codice}`)
    const n = JSON.parse(p0.nascita) as NascitaPng
    const auto = this.partenza({ ...n, grado: undefined, pe: undefined }, this.regole(), quando)
    return this.azione(quando, 'Torna all\'automatico', null, (a) => {
      if (campo === 'grado') { const p = this.mettiGrado(a, p0, auto.grado, 'torna all\'automatico', { mano: true }); this.patchPng(a, p, { grado_mano: 0 }) }
      else { a.pe += auto.pe - p0.pe; this.patchPng(a, p0, { pe: auto.pe, pe_mano: 0 }) }
    })
  }

  /** Il master mette o toglie un tag sulla scheda. Tolto a mano, l'automatico non lo rimette. */
  tagAMano(codice: string, tag: string, metti: boolean, quando: number, o: { su?: string; giorni?: number } = {}): number | null {
    const p = this.pngRiga(codice)
    if (!p) throw new Error(`PNG sconosciuto: ${codice}`)
    if (!definizione(tag)) throw new Error(`Tag sconosciuto: ${tag}`)
    return this.azione(quando, metti ? 'Tag messo dal master' : 'Tag tolto dal master', null, (a) => {
      if (metti) this.mettiTag(a, p, tag, { ...o, mano: true, motivo: 'a mano' })
      else this.togliTag(a, p, tag, { su: o.su, mano: true, motivo: 'a mano' })
    })
  }

  /** Finché il motore delle relazioni non c'è, il master mette la stima a mano (gradino; null la toglie). */
  stimaAMano(png: string, pg: string, gradino: string | null) {
    if (gradino !== null && !GRADINI.includes(gradino as typeof GRADINI[number])) throw new Error(`Gradino di stima sconosciuto: ${gradino}`)
    if (gradino === null) this.db.prepare('DELETE FROM stima_mano WHERE png = ? AND pg = ?').run(png, pg)
    else this.db.prepare('INSERT OR REPLACE INTO stima_mano VALUES (?, ?, ?)').run(png, pg, gradino)
  }

  // ---------- scatti (contenuto: li scrivono master o IA) ----------
  scriviScatto(s: ScattoNuovo, quando: number): Scatto {
    if (!s.chi?.length || s.chi.some((c) => !CODICE.test(c))) throw new Error('Uno scatto vuole almeno un PNG')
    const c = s.cosa ?? {}
    for (const k of ['pe', 'fascia', 'livelli'] as const) if (c[k] != null && (!Number.isFinite(c[k]) || c[k]! < 0)) throw new Error(`Valore non valido nello scatto: ${k}`)
    if (c.grado && !GRADI.includes(c.grado)) throw new Error(`Grado sconosciuto: ${c.grado}`)
    for (const t of [...(c.mettiTag ?? []), ...(c.togliTag ?? [])]) if (!definizione(t.tag)) throw new Error(`Tag sconosciuto: ${t.tag}`)
    const w = s.quando ?? {}
    if (w.ogniGiorni != null && (!Number.isInteger(w.ogniGiorni) || w.ogniGiorni < 1)) throw new Error('La cadenza è un numero di giorni da 1 in su')
    if (w.fatto && !/^[a-z][a-z0-9.-]{0,39}$/.test(w.fatto.genere)) throw new Error(`Genere di fatto non valido: ${w.fatto.genere}`)
    if (!w.fatto && !w.ogniGiorni && !w.livelloGruppo && w.dal == null && !w.stima) throw new Error('Uno scatto vuole almeno una condizione')
    const unaVolta = s.unaVolta ?? !w.ogniGiorni
    // a cadenza: il primo controllo fra N giorni; una volta e senza fatto (livello del gruppo, dal giorno…): ogni giorno
    const prossimo = w.fatto ? null : w.ogniGiorni ? quando + w.ogniGiorni * GIORNO : Math.max(quando, w.dal ?? quando)
    const dati = { ...s, unaVolta }
    const n = Number(this.db.prepare('INSERT INTO scatti (dati, genere, prossimo, volte, chiuso) VALUES (?, ?, ?, 0, 0)').run(JSON.stringify(dati), w.fatto?.genere ?? null, prossimo).lastInsertRowid)
    if (w.fatto) this.generi.add(w.fatto.genere)
    return { ...dati, codice: `SC-${n}`, volte: 0, chiuso: false }
  }

  scatti(): Scatto[] {
    return (this.db.prepare('SELECT * FROM scatti ORDER BY n').all() as { n: number; dati: string; volte: number; chiuso: number }[])
      .map((r) => ({ ...JSON.parse(r.dati) as ScattoNuovo, codice: `SC-${r.n}`, volte: Number(r.volte), chiuso: !!r.chiuso }))
  }

  /** Il perché di uno scatto, in parole, per la card di conferma. */
  private perche(s: ScattoNuovo, codice: string): string {
    const w = s.quando, parti: string[] = []
    if (w.ogniGiorni) parti.push(`ogni ${w.ogniGiorni} giorni`)
    if (w.livelloGruppo) parti.push(`livello ${w.livelloGruppo.misura} del gruppo almeno ${w.livelloGruppo.almeno}`)
    if (w.stima) parti.push(`stima ${w.stima.fino ? `fino a ${w.stima.fino}` : ''}${w.stima.da ? `da ${w.stima.da}` : ''} verso ${w.stima.verso}`)
    if (w.dal != null) parti.push(`dal minuto ${w.dal}`)
    return `${s.nome ?? codice}${parti.length ? `: ${parti.join(', ')}` : ''}`
  }

  private condizioniVere(s: ScattoNuovo, png: string, quando: number): boolean {
    const w = s.quando
    if (w.dal != null && quando < w.dal) return false
    if (w.al != null && quando >= w.al) return false
    if (w.livelloGruppo) {
      const l = this.pg().map((p) => p.livello)
      if (!l.length) return false
      const v = w.livelloGruppo.misura === 'minimo' ? Math.min(...l) : w.livelloGruppo.misura === 'massimo' ? Math.max(...l) : l.reduce((x, y) => x + y, 0) / l.length
      if (v < w.livelloGruppo.almeno) return false
    }
    if (w.stima && !this.stimaVera(png, w.stima)) return false
    return true
  }

  /** Applica uno scatto di storia ai suoi PNG: è un aggiornamento di stato e parte da solo (Nico 17/12). */
  private applica(a: Azione, s: ScattoNuovo, codice: string): boolean {
    let scattato = false
    for (const chi of s.chi) {
      const p = this.pngRiga(chi)
      if (!p || !this.condizioniVere(s, chi, a.quando)) continue
      this.esegui(a, p, { ...s.cosa, tetto: s.tetto }, codice)
      scattato = true
    }
    return scattato
  }

  // ---------- i fatti del giornale ----------
  private alFatto(f: Fatto) {
    if (!this.acceso(this.regole())) return
    // una scena conta solo coi PG (Nico 11/12 13:45): sul giornale condiviso anche i PNG fra loro scrivono fughe e sconfitte.
    // Se il motore non conosce il gruppo, conta ogni scena (chi scrive sa già che c'erano i PG).
    const pg = new Set(this.pg().map((x) => x.codice))
    const conPg = !pg.size || [...f.chi, ...(f.a ?? [])].some((x) => pg.has(x))
    const scena = conPg && (FATTI_DI_SCENA as readonly string[]).includes(f.genere)
    const scatti = (this.db.prepare('SELECT * FROM scatti WHERE genere = ? AND chiuso = 0').all(f.genere) as { n: number; dati: string }[])
      .map((r) => ({ n: Number(r.n), s: JSON.parse(r.dati) as ScattoNuovo }))
      .filter(({ s }) => Object.entries(s.quando.fatto?.dati ?? {}).every(([k, v]) => f.dati[k] === v))
    if (!scena && !scatti.length) return
    this.azione(f.quando, `Dal fatto ${f.codice} (${f.genere})`, f.codice, (a) => {
      if (scena) for (const chi of f.chi) { const p = this.pngRiga(chi); if (p) this.scena(a, p, f) }
      for (const { n, s } of scatti) {
        if (this.applica(a, s, `SC-${n}`)) this.db.prepare('UPDATE scatti SET volte = volte + 1, chiuso = ? WHERE n = ?').run(s.unaVolta ? 1 : 0, n)
      }
    })
  }

  /** Le scene con i PG danno tag e contatori, non PE (Nico 11/12 13:45). */
  private scena(a: Azione, p: RigaPng, f: Fatto) {
    const r = this.regole(p.codice)
    const conto = f.genere === 'scena' ? 'scena' : f.genere === 'ruolo-nodo' ? 'ruolo-nodo' : 'scontro'
    p = this.conta(a, p, this.num(r, `scene.voltoNoto.${conto}`), `${f.genere} ${f.codice}`)
    if (f.genere === 'scontro-sopravvissuto') this.mettiTag(a, p, 'temprato', { motivo: f.codice })
    if (f.genere === 'costretto-fuga' || f.genere === 'sconfitto-vivo') {
      // megaboost (Nico 11/12): subito +1 livello oltre il tetto, Umiliato; se è ostile a un PG presente diventa Nemesi
      p = this.mettiTag(a, p, 'umiliato', { motivo: f.codice })
      const nome = f.genere === 'costretto-fuga' ? 'costretto alla fuga' : 'sconfitto e lasciato vivo'
      p = this.oPronto(a, p, 'megaboost', 'megaboost', `megaboost-${f.codice}`, `Megaboost: ${nome} (${f.codice})`, { livelli: this.num(r, 'scene.megaboost.livelli'), oltreTetto: true }, f.codice)
      const delGruppo = new Set(this.pg().map((x) => x.codice))
      for (const pg of f.a ?? []) {
        if (delGruppo.size && !delGruppo.has(pg)) continue
        if (!this.nelGradino(this.gradino(p.codice, pg), { fino: 'Ostile' })) continue
        p = this.mettiTag(a, p, 'nemesi', { su: pg, motivo: f.codice })
        p = this.oPronto(a, p, 'scene', 'scena', `nemesi-${pg}`, `Nemesi di ${pg}: una Nemesi è almeno Importante (${f.codice})`, { grado: 'importante', soloSu: true }, f.codice)
      }
    }
  }

  /** Un fatto annullato sul giornale: si annulla quello che aveva fatto qui, dal più recente. */
  private annullaFatto(codice: string) {
    const righe = this.db.prepare('SELECT n FROM registro WHERE fatto = ? AND annullata = 0 ORDER BY n DESC').all(codice) as { n: number }[]
    for (const r of righe) this.annulla(Number(r.n), `fatto ${codice} annullato`)
    this.db.prepare("UPDATE pronti SET stato = 'scartato' WHERE fatto = ? AND stato = 'pronto'").run(codice)
  }

  // ---------- il tempo ----------
  /** Il tempo passa da «da» ad «a» (minuti): scadenze, età, ritmo di base, ambizione, scatti a cadenza. Un'azione sola
   *  («Mentre passava il tempo»), che si annulla tutta insieme come «Riporta il tempo a…». */
  alTempo(da: number, a: number): number | null {
    if (a <= da) return null
    this.r = this.o.regole()
    try {
      const r = this.r
      return this.azione(a, 'Mentre passava il tempo', null, (az) => {
        for (const t of this.db.prepare('SELECT * FROM tag WHERE scade IS NOT NULL AND scade <= ? AND spento = 0').all(a) as unknown as RigaTag[]) {
          this.cambia(az, 'tag', [t.png, t.tag, t.su], null)
          az.righe.push(`${t.png}: finito ${definizione(t.tag)?.nome ?? t.tag}`)
        }
        const anno = this.num(r, 'eta.giorniAnno') * GIORNO
        for (const p0 of this.db.prepare('SELECT * FROM png WHERE prossimo_anno <= ?').all(a) as unknown as RigaPng[]) {
          let p = p0
          while (p.prossimo_anno <= a) p = this.patchPng(az, p, { eta: p.eta + 1, prossimo_anno: p.prossimo_anno + anno })
          this.eta(az, p)
        }
        if (!this.acceso(r)) return
        for (const p0 of this.db.prepare('SELECT * FROM png WHERE prossimo_ritmo IS NOT NULL AND prossimo_ritmo <= ?').all(a) as unknown as RigaPng[]) {
          let p = p0
          const rr = this.regole(p.codice)
          const giorni = this.num(rr, `ritmo.${p.grado}.giorni`) * GIORNO
          const molt = this.num(rr, `ritmo.ceto.${p.ceto}`)
          while (p.prossimo_ritmo !== null && p.prossimo_ritmo <= a) {
            p = this.oPronto(az, p, 'ritmo', 'ritmo', 'ritmo', `Ritmo di base (${p.grado}${p.ceto !== 'medio' ? `, ceto ${p.ceto}` : ''})`, { fascia: this.num(rr, `ritmo.${p.grado}.percento`) * molt })
            p = this.patchPng(az, p, { prossimo_ritmo: p.prossimo_ritmo! + giorni })
          }
        }
        for (const p0 of this.db.prepare('SELECT * FROM png WHERE prossimo_ambizione IS NOT NULL AND prossimo_ambizione <= ?').all(a) as unknown as RigaPng[]) {
          let p = p0
          const rr = this.regole(p.codice)
          const giorni = this.num(rr, 'ritmo.ambizioso.giorni') * GIORNO
          const ambizioso = this.tagRighe(p.codice).some((t) => t.tag === 'ambizioso' && !t.spento)
          if (!ambizioso || p.grado === 'dormiente') { this.patchPng(az, p, { prossimo_ambizione: null }); continue }
          while (p.prossimo_ambizione !== null && p.prossimo_ambizione <= a) {
            p = this.oPronto(az, p, 'ambizione', 'ambizione', 'ambizione', 'Ambizioso: cresce anche senza i PG', { fascia: this.num(rr, 'ritmo.ambizioso.percento') })
            p = this.patchPng(az, p, { prossimo_ambizione: p.prossimo_ambizione! + giorni })
          }
        }
        // gli scatti a cadenza o di condizione (livello del gruppo, stima, dal giorno) nascono dalla simulazione: pronti
        const upd = this.db.prepare('UPDATE scatti SET prossimo = ?, volte = volte + ?, chiuso = ? WHERE n = ?')
        for (const x of this.db.prepare('SELECT * FROM scatti WHERE prossimo IS NOT NULL AND prossimo <= ? AND chiuso = 0').all(a) as { n: number; dati: string; prossimo: number }[]) {
          const s = JSON.parse(x.dati) as ScattoNuovo
          let prossimo = Number(x.prossimo), volte = 0, chiuso = false
          const passo = (s.quando.ogniGiorni ?? 1) * GIORNO
          while (prossimo <= a && !chiuso) {
            const veri = s.chi.filter((c) => this.pngRiga(c) && this.condizioniVere(s, c, prossimo))
            for (const c of veri) this.oPronto(az, this.pngRiga(c)!, 'scatti', 'scatto', `SC-${x.n}`, this.perche(s, `SC-${x.n}`), { ...s.cosa, tetto: s.tetto })
            if (veri.length) volte++
            if (veri.length && s.unaVolta) chiuso = true
            if (s.quando.al != null && prossimo + passo >= s.quando.al) chiuso = true
            prossimo += passo
          }
          upd.run(chiuso ? null : prossimo, volte, chiuso ? 1 : 0, x.n)
        }
      })
    } finally { this.r = null }
  }

  /** L'età: oltre la mezza età della sua razza arriva Anziano (se il master non l'ha tolto a mano). */
  private eta(a: Azione, p: RigaPng) {
    if (p.eta >= p.mezza) this.mettiTag(a, p, 'anziano', { motivo: `${p.eta} anni` })
  }

  // ---------- conti per le sonde e il banco ----------
  conti() {
    const r = this.db.prepare(`SELECT (SELECT count(*) FROM png) AS png, (SELECT coalesce(sum(pe), 0) FROM png) AS pe, (SELECT coalesce(sum(pe0), 0) FROM png) AS pe0,
      (SELECT coalesce(sum(pe), 0) FROM registro WHERE annullata = 0) AS registro, (SELECT count(*) FROM registro) AS righe,
      (SELECT count(*) FROM registro WHERE annullata = 1) AS annullate, (SELECT count(*) FROM pronti WHERE stato = 'pronto') AS pronti`).get() as Record<string, number>
    return Object.fromEntries(Object.entries(r).map(([k, v]) => [k, Number(v)])) as { png: number; pe: number; pe0: number; registro: number; righe: number; annullate: number; pronti: number }
  }

  /** I codici di tutti i PNG, in ordine. */
  codici(): string[] {
    return (this.db.prepare('SELECT codice FROM png ORDER BY codice').all() as { codice: string }[]).map((r) => r.codice)
  }

  /** Quanti PNG per grado e per livello, per le derive del banco. */
  distribuzioni(): { gradi: Record<string, number>; livelli: Record<string, number>; tag: Record<string, number> } {
    const gradi: Record<string, number> = {}, livelli: Record<string, number> = {}, tag: Record<string, number> = {}
    for (const r of this.db.prepare('SELECT grado, pe FROM png').all() as { grado: string; pe: number }[]) {
      gradi[r.grado] = (gradi[r.grado] ?? 0) + 1
      const L = String(this.livello(Number(r.pe)))
      livelli[L] = (livelli[L] ?? 0) + 1
    }
    for (const r of this.db.prepare('SELECT tag, count(*) AS n FROM tag WHERE spento = 0 GROUP BY tag ORDER BY tag').all() as { tag: string; n: number }[]) tag[r.tag] = Number(r.n)
    return { gradi, livelli, tag }
  }

  chiudi(): void {
    this.smetti()
    this.db.close()
  }
}

/** Le definizioni del catalogo, per chi deve mostrarle. */
export const catalogoTag = () => CATALOGO.map((d) => ({ ...d }))
export type { Provenienza }
