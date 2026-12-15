// LA LIBRERIA DEI MATERIALI (Nico 15/12/2026, filiera approvata alle 21:05; specs/012-libreria-materiali). Ripresa dal
// modulo «mondo 3D», dove è nata e si è provata: lo stesso calcolo, ora nel file comune delle librerie.
// Un materiale è una SCHEDA più una RICETTA procedurale: la scheda dice COM'È (assi e valori), e per ogni valore COSA
// CAMBIA rispetto alla base e DOVE SÌ (i campi della forma e del luogo). Le combinazioni non si catalogano a mano: il
// loro campo d'uso è l'incrocio dei «dove» dei loro valori, meno le esclusioni a coppie. La prova trova gli errori di
// catalogazione; i campioni cotti (misurati fuori dal core) confrontano ogni valore con la base; la revisione di Nico
// cambia per sempre la regola del valore. Codici fissi: ms- la scheda, mv- il valore (unico in tutta la libreria);
// la combinazione è fatta dai codici dei suoi valori. Le schede stanno in un indice in memoria, riletto solo quando
// una scrittura le cambia.

import type { DatabaseSync } from 'node:sqlite'
import { Errore } from '../azioni/catalogo.ts'
import type {
  AsseMateriale, CambiaMateriale, CampioneMateriale, CampoDove, CombinazioneMateriale, CoperturaMateriale, DecisioneMateriale,
  Dove, EsitoMateriale, LibreriaMateriale, ProvaMateriale, SceltaMateriale, SchedaMateriale, ValoreMateriale,
} from '../../condiviso/tipi.ts'

type Lib = { db: DatabaseSync }
type Dati = Record<string, unknown>
type Riga = Record<string, string | number | null>

export const CAMPI: CampoDove[] = ['tipo', 'materiale', 'tinta', 'ordine', 'condizione', 'ceto', 'ambiente']
const CAMBIA: CambiaMateriale[] = ['colore', 'rilievo leggero', 'rilievo suo', 'ruvidezza', 'lucido', 'strato sopra', 'misura']
const ESITI: EsitoMateriale[] = ['approvato', 'rilievo suo', 'fuori', 'da rivedere']
/** Le parole che valgono quando il luogo non ne dice una (le basi degli assi della situazione). */
const SENZA: Partial<Record<CampoDove, string>> = { tinta: 'nessuna', ordine: 'vissuto', condizione: 'integro', ceto: 'comune', ambiente: 'interno' }
/** Misurate sui campioni delle assi (15/12/2026): rilievo in parti dell'escursione della base (sotto 0,05 non cambia,
 *  oltre 1 è un rilievo suo), colore in differenza media 0-1 (sotto 0,04 uguale). */
export const SOGLIA = { rilievo: 0.05, colore: 0.04, rilievo_suo: 1 }
const adesso = () => new Date().toISOString()
const numero = (codice: string) => Number(codice.slice(3))
const codice = (prefisso: string, n: number) => `${prefisso}-${String(n).padStart(4, '0')}`

// ---------- l'indice in memoria ----------

interface Indice { schede: Map<string, SchedaMateriale>; decisioni: Map<string, Record<string, DecisioneMateriale>>; parole: Record<CampoDove, string[]> }
const INDICI = new WeakMap<DatabaseSync, Indice>()

function indice(l: Lib): Indice {
  const gia = INDICI.get(l.db)
  if (gia) return gia
  const i: Indice = { schede: new Map(), decisioni: new Map(), parole: Object.fromEntries(CAMPI.map((k) => [k, []])) as unknown as Record<CampoDove, string[]> }
  for (const r of l.db.prepare('SELECT * FROM materiali ORDER BY codice').all() as Riga[]) {
    i.schede.set(String(r.codice), {
      codice: String(r.codice), nome: String(r.nome), ricetta: String(r.ricetta), origine: String(r.origine),
      stile: JSON.parse(String(r.stile)), misura: JSON.parse(String(r.misura)), dove: JSON.parse(String(r.dove)), assi: [],
      esclusioni: JSON.parse(String(r.esclusioni)), sa_fare: JSON.parse(String(r.sa_fare)),
    })
    i.decisioni.set(String(r.codice), {})
  }
  for (const r of l.db.prepare('SELECT * FROM valori_materiale ORDER BY materiale, ordine_asse, ordine').all() as Riga[]) {
    const s = i.schede.get(String(r.materiale))!
    let a = s.assi[Number(r.ordine_asse)]
    if (!a) a = s.assi[Number(r.ordine_asse)] = { nome: String(r.asse), valori: [] }
    a.valori.push({ codice: String(r.codice), nome: String(r.nome), ...(r.base ? { base: true } : {}), cambia: JSON.parse(String(r.cambia)), dove: JSON.parse(String(r.dove)) })
    if (r.esito) i.decisioni.get(String(r.materiale))![String(r.codice)] = { esito: r.esito as EsitoMateriale, nota: String(r.nota), quando: String(r.deciso) }
  }
  for (const r of l.db.prepare('SELECT campo, parola FROM parole_dove ORDER BY rowid').all() as Riga[]) i.parole[r.campo as CampoDove]?.push(String(r.parola))
  INDICI.set(l.db, i)
  return i
}
const rileggi = (l: Lib) => INDICI.delete(l.db)

function grezza(l: Lib, c: unknown): SchedaMateriale {
  const s = typeof c === 'string' ? indice(l).schede.get(c) : undefined
  if (!s) throw new Errore('Materiale sconosciuto')
  return s
}

/** La scheda con le decisioni della revisione già applicate: «rilievo suo» entra in cosa cambia, «fuori» toglie il valore. */
function scheda(l: Lib, c: unknown): SchedaMateriale {
  const s = grezza(l, c)
  const dec = indice(l).decisioni.get(s.codice)!
  const v = structuredClone(s)
  for (const a of v.assi) {
    a.valori = a.valori.filter((x) => dec[x.codice]?.esito !== 'fuori')
    for (const x of a.valori) if (dec[x.codice]?.esito === 'rilievo suo' && !x.cambia.includes('rilievo suo')) x.cambia = [...x.cambia.filter((k) => k !== 'rilievo leggero'), 'rilievo suo']
  }
  return v
}

export const elenco = (l: Lib) => [...indice(l).schede.values()].map((s) => ({ codice: s.codice, nome: s.nome, ricetta: s.ricetta }))
export const parole = (l: Lib) => indice(l).parole

/** Una parola nuova per un campo del «dove» (il vocabolario cresce col lavoro). */
export function aggiungiParola(l: Lib, d: Dati) {
  if (!CAMPI.includes(d.campo as CampoDove)) throw new Errore(`Campo del dove: ${CAMPI.join(', ')}`)
  const p = typeof d.parola === 'string' ? d.parola.trim().toLowerCase() : ''
  if (!p) throw new Errore('Serve la parola')
  l.db.prepare('INSERT OR IGNORE INTO parole_dove (campo, parola) VALUES (?, ?)').run(String(d.campo), p)
  rileggi(l)
  return parole(l)
}

// ---------- salvare una scheda ----------

const lista = (x: unknown) => Array.isArray(x) && x.every((y) => typeof y === 'string')
const listeDi = (x: unknown) => !!x && typeof x === 'object' && !Array.isArray(x) && Object.values(x).every(lista)
const testo = (x: unknown, chi: string) => { if (typeof x !== 'string' || !x.trim()) throw new Errore(`Manca ${chi}`); return x.trim() }

/** Controlla la forma della scheda (i contenuti li giudica la prova) e le dà i codici che mancano. */
function forma(l: Lib, d: Dati): SchedaMateriale {
  const nome = testo(d.nome, 'il nome'), ricetta = testo(d.ricetta, 'la ricetta')
  const stile = d.stile as SchedaMateriale['stile'], misura = d.misura as SchedaMateriale['misura']
  if (!stile || !lista(stile.mondo) || !lista(stile.resa)) throw new Errore('Lo stile vuole { mondo: [], resa: [] }')
  if (!misura || typeof misura.verso !== 'string' || typeof misura.venatura !== 'string' || typeof misura.ripetibile !== 'boolean' || typeof misura.note !== 'string')
    throw new Errore('La misura vuole { verso, venatura, ripetibile, note }')
  if (!listeDi(d.dove ?? {})) throw new Errore('Il dove vuole, per campo, una lista di parole')
  if (!listeDi(d.sa_fare ?? {})) throw new Errore('Sa fare vuole, per asse, una lista di valori')
  const esclusioni = (d.esclusioni ?? []) as SchedaMateriale['esclusioni']
  if (!Array.isArray(esclusioni) || !esclusioni.every((e) => listeDi(e?.se) && listeDi(e?.con) && typeof e.perche === 'string' && e.perche.trim()))
    throw new Errore('Ogni esclusione vuole { se, con, perche }')
  if (!Array.isArray(d.assi) || !d.assi.length) throw new Errore('Serve almeno un asse')
  const s: SchedaMateriale = {
    codice: typeof d.codice === 'string' ? d.codice : '', nome, ricetta, origine: typeof d.origine === 'string' ? d.origine : '',
    stile: { mondo: stile.mondo, resa: stile.resa }, misura: { verso: misura.verso, venatura: misura.venatura, ripetibile: misura.ripetibile, note: misura.note },
    dove: (d.dove ?? {}) as Dove, assi: [], esclusioni, sa_fare: (d.sa_fare ?? {}) as Record<string, string[]>,
  }
  if (s.codice && !/^ms-\d{4}$/.test(s.codice)) throw new Errore('Il codice del materiale è ms- e quattro cifre')
  const visti = new Set<string>()
  for (const a of d.assi as AsseMateriale[]) {
    const an = testo(a?.nome, 'il nome di un asse')
    if (s.assi.some((x) => x.nome === an)) throw new Errore(`Asse ${an} doppio`)
    if (!Array.isArray(a.valori) || !a.valori.length) throw new Errore(`L'asse ${an} non ha valori`)
    const asse: AsseMateriale = { nome: an, valori: [] }
    for (const v of a.valori) {
      const vn = testo(v?.nome, `il nome di un valore di ${an}`)
      if (asse.valori.some((x) => x.nome === vn)) throw new Errore(`${an} «${vn}» doppio`)
      if (!lista(v.cambia ?? [])) throw new Errore(`${an} «${vn}»: cosa cambia vuole una lista`)
      if (!listeDi(v.dove ?? {})) throw new Errore(`${an} «${vn}»: il dove vuole, per campo, una lista di parole`)
      const c = typeof v.codice === 'string' ? v.codice : ''
      if (c && !/^mv-\d{4}$/.test(c)) throw new Errore(`${an} «${vn}»: il codice del valore è mv- e quattro cifre`)
      if (c && visti.has(c)) throw new Errore(`${an} «${vn}»: codice ${c} doppio`)
      if (c) visti.add(c)
      asse.valori.push({ codice: c, nome: vn, ...(v.base ? { base: true } : {}), cambia: (v.cambia ?? []) as CambiaMateriale[], dove: (v.dove ?? {}) as Dove })
    }
    s.assi.push(asse)
  }
  const altrove = l.db.prepare('SELECT materiale FROM valori_materiale WHERE codice = ?')
  for (const c of visti) {
    const r = altrove.get(c) as Riga | undefined
    if (r && r.materiale !== s.codice) throw new Errore(`Il codice ${c} è già di un valore di ${r.materiale}`)
  }
  const max = (sql: string) => Number((l.db.prepare(sql).get() as Riga).n ?? 0)
  if (!s.codice) s.codice = codice('ms', max("SELECT MAX(CAST(substr(codice, 4) AS INTEGER)) n FROM materiali") + 1)
  let mv = Math.max(max("SELECT MAX(CAST(substr(codice, 4) AS INTEGER)) n FROM valori_materiale"), ...[...visti].map(numero))
  for (const a of s.assi) for (const x of a.valori) if (!x.codice) x.codice = codice('mv', ++mv)
  return s
}

/** Salva una scheda, nuova o cambiata. I valori che restano tengono la loro decisione; quelli tolti spariscono. */
export function salva(l: Lib, d: Dati): LibreriaMateriale {
  const s = forma(l, d)
  const gia = indice(l).schede.get(s.codice)
  const ora = adesso()
  l.db.exec('BEGIN')
  try {
    const campi = [s.nome, s.ricetta, s.origine, JSON.stringify(s.stile), JSON.stringify(s.misura), JSON.stringify(s.dove), JSON.stringify(s.esclusioni), JSON.stringify(s.sa_fare)]
    if (gia) l.db.prepare('UPDATE materiali SET nome = ?, ricetta = ?, origine = ?, stile = ?, misura = ?, dove = ?, esclusioni = ?, sa_fare = ?, cambiato = ? WHERE codice = ?').run(...campi, ora, s.codice)
    else l.db.prepare('INSERT INTO materiali (nome, ricetta, origine, stile, misura, dove, esclusioni, sa_fare, cambiato, creato, codice) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)').run(...campi, ora, ora, s.codice)
    const tieni = s.assi.flatMap((a) => a.valori.map((x) => x.codice))
    l.db.prepare(`DELETE FROM valori_materiale WHERE materiale = ? AND codice NOT IN (${tieni.map(() => '?').join(', ')})`).run(s.codice, ...tieni)
    const metti = l.db.prepare(`INSERT INTO valori_materiale (codice, materiale, asse, ordine_asse, ordine, nome, base, cambia, dove) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT (codice) DO UPDATE SET asse = excluded.asse, ordine_asse = excluded.ordine_asse, ordine = excluded.ordine, nome = excluded.nome,
      base = excluded.base, cambia = excluded.cambia, dove = excluded.dove`)
    // prima si spostano i nomi di tutti, poi si rimettono: due valori che si scambiano il nome non si scontrano
    l.db.prepare("UPDATE valori_materiale SET nome = '~' || codice WHERE materiale = ?").run(s.codice)
    s.assi.forEach((a, i) => a.valori.forEach((x, j) => metti.run(x.codice, s.codice, a.nome, i, j, x.nome, x.base ? 1 : 0, JSON.stringify(x.cambia), JSON.stringify(x.dove))))
    l.db.exec('COMMIT')
  } catch (e) {
    l.db.exec('ROLLBACK')
    if (e instanceof Error && /UNIQUE constraint failed: materiali.nome/.test(e.message)) throw new Errore(`C'è già un materiale «${s.nome}»`)
    throw e
  } finally { rileggi(l) }
  return libreria(l, { materiale: s.codice })
}

// ---------- combinazioni e campo d'uso ----------

const nomeCombinazione = (s: SchedaMateriale, scelti: ValoreMateriale[]) =>
  [s.nome.toLowerCase(), ...scelti.filter((x) => x.nome !== 'nessuna').map((x) => x.nome)].join(' · ')

function esclusa(s: SchedaMateriale, valori: Record<string, string>): string | null {
  const vale = (r: Record<string, string[]>) => Object.entries(r).every(([a, l]) => l.includes(valori[a]))
  return s.esclusioni.find((e) => vale(e.se) && vale(e.con))?.perche ?? null
}

/** Il campo d'uso: per ogni campo, le parole ammesse da TUTTI i valori (e dalla scheda). Vuoto in un campo = senza uso. */
function campo(tutte: Record<CampoDove, string[]>, s: SchedaMateriale, scelti: ValoreMateriale[]): Dove {
  const c: Dove = {}
  for (const k of CAMPI) {
    let p = tutte[k]
    for (const d of [s.dove, ...scelti.map((x) => x.dove)]) if (d[k]) p = p.filter((x) => d[k]!.includes(x))
    c[k] = p
  }
  return c
}

interface Tutte { valide: CombinazioneMateriale[]; escluse: { nome: string; perche: string }[]; senza_uso: number; tutte: number }
function combinazioni(l: Lib, s: SchedaMateriale): Tutte {
  const p = parole(l)
  const r: Tutte = { valide: [], escluse: [], senza_uso: 0, tutte: 0 }
  const giro = (i: number, scelti: ValoreMateriale[]) => {
    if (i < s.assi.length) { for (const x of s.assi[i].valori) giro(i + 1, [...scelti, x]); return }
    r.tutte++
    const valori = Object.fromEntries(s.assi.map((a, j) => [a.nome, scelti[j].nome]))
    const nome = nomeCombinazione(s, scelti)
    const perche = esclusa(s, valori)
    if (perche) { r.escluse.push({ nome, perche }); return }
    const c = campo(p, s, scelti)
    if (CAMPI.some((k) => !c[k]!.length)) { r.senza_uso++; return }
    r.valide.push({ codice: `${s.codice}:${scelti.map((x) => x.codice).join('.')}`, nome, valori, campo: c })
  }
  giro(0, [])
  return r
}

// ---------- la prova della libreria ----------

function campioni(l: Lib, s: string): LibreriaMateriale['campioni'] {
  const righe = l.db.prepare('SELECT * FROM campioni_materiale WHERE materiale = ? ORDER BY asse, valore').all(s) as Riga[]
  const elenco: CampioneMateriale[] = righe.map((r) => {
    const c: CampioneMateriale = { valore: String(r.valore), asse: String(r.asse), combinazione: String(r.combinazione), file: String(r.file) }
    if (r.rilievo !== null) c.rilievo = Number(r.rilievo)
    if (r.colore !== null) c.colore = Number(r.colore)
    return c
  })
  return { elenco, cotti: righe.length ? String(righe[0].cotto) : null }
}

/** Gli errori di catalogazione, i rilievi che la ricetta non sa ancora fare (Da fare) e gli avvisi dei campioni. */
function prova(l: Lib, s: SchedaMateriale, tutte: Tutte): ProvaMateriale {
  const errori: string[] = [], dafare: string[] = [], avvisi: string[] = []
  const p = parole(l)
  const controllaDove = (d: Dove, chi: string) => {
    for (const [k, ps] of Object.entries(d)) {
      if (!CAMPI.includes(k as CampoDove)) { errori.push(`${chi}: il campo «${k}» non esiste`); continue }
      for (const x of ps) if (!p[k as CampoDove].includes(x)) errori.push(`${chi}: «${x}» non è una parola di ${k}`)
    }
  }
  controllaDove(s.dove, s.nome)
  for (const a of s.assi) {
    if (a.valori.filter((x) => x.base).length !== 1) errori.push(`Asse ${a.nome}: serve un solo valore di base`)
    for (const x of a.valori) {
      const chi = `${a.nome} «${x.nome}»`
      if (!x.base && !x.cambia.length) errori.push(`${chi}: non dice cosa cambia rispetto alla base`)
      for (const c of x.cambia) if (!CAMBIA.includes(c)) errori.push(`${chi}: «${c}» non è una voce di cosa cambia`)
      controllaDove(x.dove, chi)
      if (x.cambia.includes('rilievo suo') && !(s.sa_fare[a.nome] ?? []).includes(x.nome)) dafare.push(`${chi}: vuole un rilievo suo e la ricetta non lo sa ancora fare`)
      if (!tutte.valide.some((c) => c.valori[a.nome] === x.nome)) errori.push(`${chi}: nessuna combinazione valida lo usa (dove o esclusioni troppo stretti)`)
    }
  }
  for (const e of s.esclusioni) for (const r of [e.se, e.con]) for (const [a, vs] of Object.entries(r)) {
    const asse = s.assi.find((x) => x.nome === a)
    if (!asse) errori.push(`Esclusione «${e.perche}»: l'asse ${a} non esiste`)
    else for (const v of vs) if (!asse.valori.some((x) => x.nome === v)) errori.push(`Esclusione «${e.perche}»: ${a} «${v}» non esiste`)
  }
  const base = Object.fromEntries(s.assi.map((a) => [a.nome, a.valori.find((x) => x.base)?.nome]))
  if (!tutte.valide.some((c) => s.assi.every((a) => c.valori[a.nome] === base[a.nome]))) errori.push('La combinazione di base (tutti i valori di base) non è valida')
  for (const c of campioni(l, s.codice).elenco) {
    const x = s.assi.find((a) => a.nome === c.asse)?.valori.find((v) => v.nome === c.valore)
    if (!x || c.rilievo === undefined || c.colore === undefined) continue
    const chi = `${c.asse} «${c.valore}»`
    const dice = x.cambia.some((k) => k.startsWith('rilievo') || k === 'misura')   // la misura sposta le fughe: rilievo e colore
    if (!dice && c.rilievo > SOGLIA.rilievo) avvisi.push(`${chi}: il campione cambia il rilievo (${c.rilievo.toFixed(2)}) ma la scheda non lo dice`)
    if (dice && !x.cambia.includes('misura') && c.rilievo < SOGLIA.rilievo) avvisi.push(`${chi}: la scheda dice che cambia il rilievo ma il campione ha il rilievo della base`)
    if (x.cambia.includes('rilievo leggero') && !x.cambia.includes('rilievo suo') && c.rilievo > SOGLIA.rilievo_suo) avvisi.push(`${chi}: il rilievo cambia molto (${c.rilievo.toFixed(2)}): chiede un rilievo suo?`)
    const colore = x.cambia.some((k) => k === 'colore' || k === 'strato sopra' || k === 'misura')
    if (!colore && c.colore > SOGLIA.colore) avvisi.push(`${chi}: il campione cambia il colore (${c.colore.toFixed(2)}) ma la scheda non lo dice`)
    if (colore && c.colore < SOGLIA.colore) avvisi.push(`${chi}: la scheda dice che cambia il colore ma il campione è uguale alla base`)
  }
  return { errori, dafare, avvisi }
}

export function libreria(l: Lib, d: Dati): LibreriaMateriale {
  const s = scheda(l, d.materiale)
  const t = combinazioni(l, s)
  return {
    scheda: s, combinazioni: { tutte: t.tutte, escluse: t.escluse, senza_uso: t.senza_uso, valide: t.valide.length },
    prova: prova(l, s, t), decisioni: indice(l).decisioni.get(s.codice)!, campioni: campioni(l, s.codice),
  }
}

export const elencoCombinazioni = (l: Lib, d: Dati) => combinazioni(l, scheda(l, d.materiale)).valide

// ---------- copertura per uso ----------

/** Quante combinazioni valide servono ogni incrocio di due campi (di base ceto × condizione); 0 = buco da riempire. */
export function copertura(l: Lib, d: Dati): CoperturaMateriale {
  const s = scheda(l, d.materiale)
  const righe = (d.righe ?? 'ceto') as CampoDove, colonne = (d.colonne ?? 'condizione') as CampoDove
  if (!CAMPI.includes(righe) || !CAMPI.includes(colonne) || righe === colonne) throw new Errore('Copertura: due campi diversi del dove')
  const p = parole(l)
  const vr = s.dove[righe] ?? p[righe], vc = s.dove[colonne] ?? p[colonne]
  const valide = combinazioni(l, s).valide
  const conta = vr.map((r) => vc.map((c) => valide.filter((x) => x.campo[righe]!.includes(r) && x.campo[colonne]!.includes(c)).length))
  const piatte = conta.flat()
  return { righe, colonne, valori_righe: vr, valori_colonne: vc, conta, celle: piatte.length, buchi: piatte.filter((n) => !n).length }
}

// ---------- scelta e alternanza ----------

const hash = (t: string) => { let h = 2166136261; for (const c of t) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619) } return h >>> 0 }

/** Il materiale di una forma in un luogo: tra le combinazioni valide per tutti i campi del luogo ne sceglie una fissa
 *  per quel gruppo di forme (il pavimento della stanza è tutto uguale) e alterna la versione A/B/C della ricetta per
 *  forma, così due stanze uguali non si ripetono. Nessuna combinazione adatta = null. */
export function scegli(l: Lib, d: Dati): SceltaMateriale | null {
  const s = scheda(l, d.materiale)
  const luogo: Partial<Record<CampoDove, string>> = { ...SENZA, ...(d.luogo && typeof d.luogo === 'object' ? d.luogo as Partial<Record<CampoDove, string>> : {}) }
  const tra = combinazioni(l, s).valide.filter((c) => CAMPI.every((k) => !luogo[k] || c.campo[k]!.includes(luogo[k]!)))
  if (!tra.length) return null
  const seme = hash(String(d.forma ?? '')) % 3
  return { combinazione: tra[hash(String(d.gruppo ?? '')) % tra.length], versione: (['A', 'B', 'C'] as const)[seme], seme, tra: tra.length }
}

/** La prima scheda il cui «dove» accetta tipo e materiale della forma. */
export function schedaPer(l: Lib, d: Dati): SchedaMateriale | null {
  const tipo = String(d.tipo ?? ''), materiale = String(d.materiale ?? '')
  for (const s of indice(l).schede.values()) if (s.dove.tipo?.includes(tipo) && s.dove.materiale?.includes(materiale)) return scheda(l, s.codice)
  return null
}

// ---------- revisione ----------

export function decidi(l: Lib, d: Dati): LibreriaMateriale {
  const s = grezza(l, d.materiale)
  if (!s.assi.some((a) => a.valori.some((x) => x.codice === d.valore))) throw new Errore('Valore sconosciuto')
  if (!ESITI.includes(d.esito as EsitoMateriale)) throw new Errore(`Esito: ${ESITI.join(', ')}`)
  const nota = typeof d.nota === 'string' ? d.nota.trim().slice(0, 500) : ''
  if (d.esito === 'da rivedere') l.db.prepare("UPDATE valori_materiale SET esito = NULL, nota = '', deciso = NULL WHERE codice = ?").run(String(d.valore))
  else l.db.prepare('UPDATE valori_materiale SET esito = ?, nota = ?, deciso = ? WHERE codice = ?').run(String(d.esito), nota, adesso(), String(d.valore))
  rileggi(l)
  return libreria(l, { materiale: s.codice })
}

// ---------- campioni ----------

/** Il lavoro dei campioni: per ogni valore, la combinazione valida più vicina alla base che lo contiene. */
export function lavoroCampioni(l: Lib, d: Dati) {
  const s = scheda(l, d.materiale)
  const valide = combinazioni(l, s).valide
  const base = Object.fromEntries(s.assi.map((a) => [a.nome, a.valori.find((x) => x.base)?.nome]))
  const lontana = (c: CombinazioneMateriale) => s.assi.filter((a) => c.valori[a.nome] !== base[a.nome]).length
  const dellaBase = valide.find((c) => lontana(c) === 0)
  if (!dellaBase) throw new Errore('La combinazione di base non è valida: niente campioni')
  const lavoro = [{ asse: '', valore: 'base', combinazione: dellaBase }]
  for (const a of s.assi) for (const x of a.valori) {
    if (x.base) continue
    const c = valide.filter((v) => v.valori[a.nome] === x.nome).sort((p, q) => lontana(p) - lontana(q) || p.codice.localeCompare(q.codice))[0]
    if (c) lavoro.push({ asse: a.nome, valore: x.nome, combinazione: c })
  }
  return { ricetta: s.ricetta, campioni: lavoro.map((c) => ({ asse: c.asse, valore: c.valore, combinazione: c.combinazione.codice, valori: c.combinazione.valori })) }
}

/** Cosa hanno misurato i campioni appena cotti: prende il posto dei campioni di prima. */
export function registraCampioni(l: Lib, d: Dati): LibreriaMateriale {
  const s = grezza(l, d.materiale)
  const elenco = d.elenco
  if (!Array.isArray(elenco)) throw new Errore('Serve l\'elenco dei campioni')
  const num = (x: unknown) => (typeof x === 'number' && Number.isFinite(x) ? x : null)
  const ora = adesso()
  l.db.exec('BEGIN')
  try {
    l.db.prepare('DELETE FROM campioni_materiale WHERE materiale = ?').run(s.codice)
    const metti = l.db.prepare('INSERT INTO campioni_materiale (materiale, asse, valore, combinazione, file, rilievo, colore, cotto) VALUES (?, ?, ?, ?, ?, ?, ?, ?)')
    for (const c of elenco as Dati[]) {
      if (typeof c?.valore !== 'string' || typeof c.asse !== 'string' || typeof c.combinazione !== 'string' || typeof c.file !== 'string') throw new Errore('Ogni campione vuole { valore, asse, combinazione, file }')
      metti.run(s.codice, c.asse, c.valore, c.combinazione, c.file, num(c.rilievo), num(c.colore), ora)
    }
    l.db.exec('COMMIT')
  } catch (e) { l.db.exec('ROLLBACK'); throw e }
  return libreria(l, { materiale: s.codice })
}
