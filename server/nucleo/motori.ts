// Il NUCLEO COMUNE DEI MOTORI (specs/003-nucleo-motori; sostanza ripresa da server/mondo/nucleo.ts del Codex di prima,
// PR 475 e 478, riscritta per NG). Ogni motore si iscrive con il suo albero di regole e i profili predefiniti; la
// campagna sceglie un profilo a ogni blocco della matrioska, rifinisce voce per voce e salva profili suoi con un nome.
// Sopra la campagna valgono i due ritocchi a mano decisi da Nico (11/12/2026):
//   - PERMANENTE su una scheda (contenuto): cambia la programmazione di quell'entità, gli automatismi ripartono da lì;
//   - VELOCE al tavolo (stato di gioco): per qualcosa di straordinario, scade da solo e si torna alla programmazione.
// Ogni cambio finisce nel REGISTRO con Annulla. Il motore non conosce nessun gioco. Le letture rispondono da una
// memoria per campagna e motore, rifatta solo quando quel motore cambia.

import type { DatabaseSync } from 'node:sqlite'
import { Errore } from '../azioni/catalogo.ts'
import { nuovoCodice } from './codici.ts'
import { leggi as leggiEntita } from './anagrafe.ts'
import { annida, dentro, erroreValore, etichette, risolvi, spiana } from './matrioska.ts'
import type { FamigliaMotore, OrigineRegola as Origine, ProfiloRegole as Profilo, RegoleMotore, RitoccoVeloce, VoceRegistroMotori, EsitoAnnulla } from '../../condiviso/tipi.ts'

export interface Motore { id: string; nome: string; famiglia: FamigliaMotore; albero: Record<string, unknown>; profili?: Omit<Profilo, 'predefinito'>[] }

const MOTORI = new Map<string, Motore>()

/** Un motore si iscrive al nucleo con il suo albero di regole di base e i profili predefiniti (es. spento, leggero, realistico). */
export function registraMotore(m: Motore) {
  if (!/^[a-z][a-z0-9-]*$/.test(m.id)) throw new Error(`Id di motore non valido: ${m.id}`)
  if (MOTORI.has(m.id)) throw new Error(`Motore già iscritto: ${m.id}`)
  const base = spiana(m.albero)
  for (const p of m.profili ?? []) for (const [k, v] of Object.entries(p.valori)) {
    const e = erroreValore(base, k, v)
    if (e || !dentro(k, p.blocco)) throw new Error(`Profilo ${p.codice} di ${m.id}: ${e ?? `${k} è fuori dal blocco ${p.blocco || '(tutto)'}`}`)
  }
  MOTORI.set(m.id, m)
}
export const motori = () => [...MOTORI.values()].map(({ id, nome, famiglia }) => ({ id, nome, famiglia }))
function motore(id: unknown): Motore {
  const m = MOTORI.get(String(id))
  if (!m) throw new Errore(`Motore sconosciuto: ${String(id)}`)
  return m
}

// ---------- scadenze dei ritocchi veloci ----------
// Il nucleo non sa cosa sia una scena o una sessione: i motori che le gestiscono iscrivono la loro scadenza, cioè come
// si legge il riferimento attuale (la scena aperta, la sessione aperta, il giorno di gioco). Un ritocco vale finché il
// riferimento resta lo stesso. «mano» = finché il master non lo toglie, sempre disponibile.
const SCADENZE = new Map<string, (db: DatabaseSync) => string | null>()
export function registraScadenza(fine: string, riferimento: (db: DatabaseSync) => string | null) {
  if (fine === 'mano' || SCADENZE.has(fine)) throw new Error(`Scadenza già iscritta: ${fine}`)
  SCADENZE.set(fine, riferimento)
}
export const scadenze = () => ['mano', ...SCADENZE.keys()]
/** Il riferimento attuale di una scadenza ("" per «mano»), o null se adesso non c'è. */
export function riferimentoAttuale(db: DatabaseSync, fine: string): string | null {
  if (fine === 'mano') return ''
  const f = SCADENZE.get(fine)
  return f ? f(db) : null
}

// ---------- memoria per campagna e motore ----------
interface Memoria {
  base: Record<string, unknown>; profili: Profilo[]; scelte: Record<string, string>; ritocchi: Record<string, unknown>
  valori: Record<string, unknown>; origine: Record<string, Origine>
  schede: Map<string, Map<string, { valore: unknown; motivo: string }>>
  veloci: RitoccoVeloce[] // non tolti, dal più recente; la scadenza si controlla a ogni lettura
}
const MEMORIE = new WeakMap<DatabaseSync, Map<string, Memoria>>()
const dimentica = (db: DatabaseSync, id: string) => MEMORIE.get(db)?.delete(id)
const j = (x: string) => JSON.parse(x) as unknown

function memoria(db: DatabaseSync, id: string): Memoria {
  let tutte = MEMORIE.get(db)
  if (!tutte) MEMORIE.set(db, tutte = new Map())
  const gia = tutte.get(id)
  if (gia) return gia
  const m = motore(id)
  const base = spiana(m.albero)
  const r = db.prepare('SELECT scelte, ritocchi FROM mondo_regole WHERE motore = ?').get(id) as { scelte: string; ritocchi: string } | undefined
  const scelte = r ? j(r.scelte) as Record<string, string> : {}
  const ritocchi = r ? j(r.ritocchi) as Record<string, unknown> : {}
  const profili: Profilo[] = [
    ...(m.profili ?? []).map((p) => ({ ...p, predefinito: true })),
    ...(db.prepare('SELECT codice, nome, blocco, valori, descrizione FROM mondo_profili WHERE motore = ? ORDER BY creato').all(id) as { codice: string; nome: string; blocco: string; valori: string; descrizione: string }[])
      .map((p) => ({ codice: p.codice, nome: p.nome, blocco: p.blocco, valori: j(p.valori) as Record<string, unknown>, ...(p.descrizione ? { descrizione: p.descrizione } : {}) })),
  ]
  const { valori, origine } = risolvi(base, profili, scelte, ritocchi)
  const schede = new Map<string, Map<string, { valore: unknown; motivo: string }>>()
  for (const s of db.prepare('SELECT voce, percorso, valore, motivo FROM mondo_ritocchi WHERE motore = ?').all(id) as { voce: string; percorso: string; valore: string; motivo: string }[]) {
    if (!schede.has(s.voce)) schede.set(s.voce, new Map())
    schede.get(s.voce)!.set(s.percorso, { valore: j(s.valore), motivo: s.motivo })
  }
  const veloci = (db.prepare('SELECT codice, motore, voce, percorso, valore, fine, rif, motivo, creato FROM gioco_ritocchi WHERE motore = ? AND tolto = 0 ORDER BY creato DESC, rowid DESC').all(id) as (Omit<RitoccoVeloce, 'valore' | 'voce'> & { valore: string; voce: string })[])
    .map((v) => ({ ...v, voce: v.voce || null, valore: j(v.valore) }))
  const mem: Memoria = { base, profili, scelte, ritocchi, valori, origine, schede, veloci }
  tutte.set(id, mem)
  return mem
}

const valeAncora = (db: DatabaseSync, v: RitoccoVeloce) => riferimentoAttuale(db, v.fine) === v.rif

// ---------- letture ----------
/** Le regole di un motore com'è adesso; con una voce valgono anche il suo ritocco permanente e i ritocchi veloci della scheda. */
export function regoleDi(db: DatabaseSync, id: unknown, o: { voce?: unknown } = {}): RegoleMotore {
  const m = motore(id)
  const mem = memoria(db, m.id)
  const voce = o.voce === undefined || o.voce === null || o.voce === '' ? null : leggiEntita(db, o.voce).codice
  const valori = { ...mem.valori }
  const origine = { ...mem.origine }
  if (voce) for (const [k, r] of mem.schede.get(voce) ?? []) if (k in valori) { valori[k] = r.valore; origine[k] = 'scheda' }
  const veloci = mem.veloci.filter((v) => (v.voce === null || v.voce === voce) && valeAncora(db, v))
  for (const v of [...veloci].reverse()) if (v.percorso in valori) { valori[v.percorso] = v.valore; origine[v.percorso] = 'tavolo' }
  return {
    motore: m.id, nome: m.nome, famiglia: m.famiglia, voce, albero: annida(valori), valori, origine, base: mem.base, etichette: etichette(m.albero),
    profili: mem.profili, scelte: mem.scelte, ritocchi: mem.ritocchi,
    scheda: voce ? Object.fromEntries([...(mem.schede.get(voce) ?? [])].map(([k, r]) => [k, r.valore])) : {}, veloci,
  }
}

/** Un valore solo, per i motori: risponde dalla memoria. */
export function regola<T>(db: DatabaseSync, id: string, percorso: string, voce?: string): T {
  const r = regoleDi(db, id, { voce })
  if (!(percorso in r.valori)) throw new Errore(`Regola sconosciuta: ${id} › ${percorso}`)
  return r.valori[percorso] as T
}

// ---------- scritture, tutte nel registro ----------
// Le tabelle che passano dal registro: quelle del nucleo, più quelle che altri moduli iscrivono (registraTabella)
// con le loro colonne chiave e, se tengono una memoria, come dimenticarla dopo un cambio.
type Tabella = string
const CHIAVI = new Map<Tabella, { chiavi: string[]; alCambio?: (db: DatabaseSync) => void }>([
  ['mondo_regole', { chiavi: ['motore'] }], ['mondo_profili', { chiavi: ['codice'] }], ['mondo_ritocchi', { chiavi: ['motore', 'voce', 'percorso'] }], ['gioco_ritocchi', { chiavi: ['codice'] }],
])
export function registraTabella(nome: string, chiavi: string[], alCambio?: (db: DatabaseSync) => void) {
  if (CHIAVI.has(nome)) throw new Error(`Tabella già iscritta: ${nome}`)
  CHIAVI.set(nome, { chiavi, alCambio })
}
const chiaviDi = (t: Tabella) => CHIAVI.get(t)!.chiavi
export type Riga = Record<string, string | number | null>
interface Cambio { tabella: Tabella; chiave: (string | number)[]; prima: Riga | null; dopo: Riga | null }

function leggiRiga(db: DatabaseSync, t: Tabella, chiave: (string | number)[]): Riga | null {
  return (db.prepare(`SELECT * FROM ${t} WHERE ${chiaviDi(t).map((c) => `${c} = ?`).join(' AND ')}`).get(...chiave) as Riga | undefined) ?? null
}
function scriviRiga(db: DatabaseSync, t: Tabella, chiave: (string | number)[], riga: Riga | null) {
  db.prepare(`DELETE FROM ${t} WHERE ${chiaviDi(t).map((c) => `${c} = ?`).join(' AND ')}`).run(...chiave)
  if (riga) db.prepare(`INSERT INTO ${t} (${Object.keys(riga).join(', ')}) VALUES (${Object.keys(riga).map(() => '?').join(', ')})`).run(...Object.values(riga))
}

/** Fa i cambi in una transazione e li annota come un'azione sola del registro (motore = chi cambia: un motore o un modulo del nucleo). */
export function cambia(db: DatabaseSync, motoreId: string, voce: string | null, descrizione: string, righe: { tabella: Tabella; chiave: (string | number)[]; dopo: Riga | null }[], annullaDi: number | null = null) {
  db.exec('BEGIN')
  try {
    const cambi: Cambio[] = righe.map((r) => {
      const prima = leggiRiga(db, r.tabella, r.chiave)
      scriviRiga(db, r.tabella, r.chiave, r.dopo)
      return { ...r, prima, dopo: leggiRiga(db, r.tabella, r.chiave) }
    })
    db.prepare('INSERT INTO mondo_registro (quando, motore, voce, descrizione, righe, annulla_di) VALUES (?, ?, ?, ?, ?, ?)').run(new Date().toISOString(), motoreId, voce ?? '', descrizione, JSON.stringify(cambi), annullaDi)
    db.exec('COMMIT')
  } catch (e) { db.exec('ROLLBACK'); throw e }
  dimentica(db, motoreId)
  for (const t of new Set(righe.map((r) => r.tabella))) CHIAVI.get(t)!.alCambio?.(db)
}

const rigaRegole = (id: string, scelte: Record<string, string>, ritocchi: Record<string, unknown>): Riga => ({ motore: id, scelte: JSON.stringify(scelte), ritocchi: JSON.stringify(ritocchi) })
/** Toglie le scelte e i ritocchi della campagna sotto un blocco (il selettore di un blocco cambia tutto il contenuto). */
function pulisci(mem: Memoria, blocco: string) {
  const scelte = Object.fromEntries(Object.entries(mem.scelte).filter(([b]) => !dentro(b, blocco)))
  const ritocchi = Object.fromEntries(Object.entries(mem.ritocchi).filter(([k]) => !dentro(k, blocco)))
  return { scelte, ritocchi }
}
function bloccoValido(mem: Memoria, blocco: unknown): string {
  const b = String(blocco ?? '')
  if (b && !Object.keys(mem.base).some((k) => dentro(k, b))) throw new Errore(`Blocco sconosciuto: ${b}`)
  return b
}
const testo = (x: unknown) => typeof x === 'string' ? x.trim() : ''

/** Il selettore di un blocco: sceglie il profilo per tutto il blocco e toglie scelte e ritocchi più piccoli sotto di lui. '' = torna alla base. */
export function scegliProfilo(db: DatabaseSync, d: { motore?: unknown; blocco?: unknown; profilo?: unknown }) {
  const m = motore(d.motore), mem = memoria(db, m.id), blocco = bloccoValido(mem, d.blocco)
  const codice = testo(d.profilo)
  const p = codice ? mem.profili.find((x) => x.codice === codice) : null
  if (codice && !p) throw new Errore(`Profilo sconosciuto: ${codice}`)
  if (p && blocco !== p.blocco && !dentro(p.blocco, blocco) && !dentro(blocco, p.blocco)) throw new Errore(`Il profilo «${p.nome}» è del blocco ${p.blocco || '(tutto)'}`)
  const { scelte, ritocchi } = pulisci(mem, blocco)
  if (p) scelte[blocco] = p.codice
  cambia(db, m.id, null, p ? `Profilo «${p.nome}» su ${blocco || m.nome}` : `Base su ${blocco || m.nome}`, [{ tabella: 'mondo_regole', chiave: [m.id], dopo: rigaRegole(m.id, scelte, ritocchi) }])
  return regoleDi(db, m.id)
}

/** Rifinitura voce per voce della campagna (valore null = torna a quello del profilo o della base). */
export function ritoccaCampagna(db: DatabaseSync, d: { motore?: unknown; percorso?: unknown; valore?: unknown }) {
  const m = motore(d.motore), mem = memoria(db, m.id), percorso = String(d.percorso ?? '')
  const ritocchi = { ...mem.ritocchi }
  if (d.valore === null || d.valore === undefined) {
    if (!(percorso in mem.base)) throw new Errore(`Regola sconosciuta: ${percorso}`)
    delete ritocchi[percorso]
  } else {
    const e = erroreValore(mem.base, percorso, d.valore)
    if (e) throw new Errore(e)
    ritocchi[percorso] = d.valore
  }
  cambia(db, m.id, null, `${percorso} della campagna`, [{ tabella: 'mondo_regole', chiave: [m.id], dopo: rigaRegole(m.id, mem.scelte, ritocchi) }])
  return regoleDi(db, m.id)
}

/** Salva come profilo nuovo, con un nome, i valori che valgono adesso in un blocco; da lì in poi il blocco usa quello. */
export function salvaProfilo(db: DatabaseSync, d: { motore?: unknown; blocco?: unknown; nome?: unknown; descrizione?: unknown }) {
  const m = motore(d.motore), mem = memoria(db, m.id), blocco = bloccoValido(mem, d.blocco)
  const nome = testo(d.nome)
  if (!nome) throw new Errore('Dai un nome al profilo')
  const codice = nuovoCodice('pr', mem.profili.map((p) => p.codice))
  const valori = Object.fromEntries(Object.entries(mem.valori).filter(([k]) => dentro(k, blocco)))
  const { scelte, ritocchi } = pulisci(mem, blocco)
  scelte[blocco] = codice
  cambia(db, m.id, null, `Nuovo profilo «${nome}»`, [
    { tabella: 'mondo_profili', chiave: [codice], dopo: { codice, motore: m.id, nome, blocco, valori: JSON.stringify(valori), descrizione: testo(d.descrizione), creato: new Date().toISOString() } },
    { tabella: 'mondo_regole', chiave: [m.id], dopo: rigaRegole(m.id, scelte, ritocchi) },
  ])
  return regoleDi(db, m.id)
}

/** Toglie un profilo della campagna (quelli predefiniti del motore non si tolgono); i blocchi che lo usavano tornano alla base. */
export function togliProfilo(db: DatabaseSync, d: { motore?: unknown; profilo?: unknown }) {
  const m = motore(d.motore), mem = memoria(db, m.id)
  const p = mem.profili.find((x) => x.codice === d.profilo)
  if (!p) throw new Errore(`Profilo sconosciuto: ${String(d.profilo)}`)
  if (p.predefinito) throw new Errore('I profili predefiniti del motore non si tolgono')
  const scelte = Object.fromEntries(Object.entries(mem.scelte).filter(([, c]) => c !== p.codice))
  cambia(db, m.id, null, `Tolto il profilo «${p.nome}»`, [
    { tabella: 'mondo_profili', chiave: [p.codice], dopo: null },
    { tabella: 'mondo_regole', chiave: [m.id], dopo: rigaRegole(m.id, scelte, mem.ritocchi) },
  ])
  return regoleDi(db, m.id)
}

/** Ritocco PERMANENTE di una scheda: cambia la programmazione di quell'entità (valore null = torna a quella della campagna). */
export function ritoccaScheda(db: DatabaseSync, d: { motore?: unknown; voce?: unknown; percorso?: unknown; valore?: unknown; motivo?: unknown }) {
  const m = motore(d.motore), mem = memoria(db, m.id), voce = leggiEntita(db, d.voce).codice, percorso = String(d.percorso ?? '')
  if (d.valore === null || d.valore === undefined) {
    if (!mem.schede.get(voce)?.has(percorso)) throw new Errore('Su questa scheda non c\'è un ritocco da togliere')
    cambia(db, m.id, voce, `${percorso} torna alla campagna`, [{ tabella: 'mondo_ritocchi', chiave: [m.id, voce, percorso], dopo: null }])
  } else {
    const e = erroreValore(mem.base, percorso, d.valore)
    if (e) throw new Errore(e)
    cambia(db, m.id, voce, `${percorso} della scheda`, [{ tabella: 'mondo_ritocchi', chiave: [m.id, voce, percorso], dopo: { motore: m.id, voce, percorso, valore: JSON.stringify(d.valore), motivo: testo(d.motivo), creato: new Date().toISOString() } }])
  }
  return regoleDi(db, m.id, { voce })
}

/** Ritocco VELOCE al tavolo: vale finché la sua scadenza non cambia (fine della scena, della sessione, del giorno…, o «mano»). */
export function ritoccoVeloce(db: DatabaseSync, d: { motore?: unknown; voce?: unknown; percorso?: unknown; valore?: unknown; fine?: unknown; motivo?: unknown }) {
  const m = motore(d.motore), mem = memoria(db, m.id), percorso = String(d.percorso ?? '')
  const voce = d.voce === undefined || d.voce === null || d.voce === '' ? null : leggiEntita(db, d.voce).codice
  if (d.valore === null || d.valore === undefined) throw new Errore('Manca il valore del ritocco')
  const e = erroreValore(mem.base, percorso, d.valore)
  if (e) throw new Errore(e)
  const fine = testo(d.fine) || 'mano'
  const rif = riferimentoAttuale(db, fine)
  if (rif === null) throw new Errore(`Scadenza non disponibile adesso: ${fine} (ci sono: ${scadenze().join(', ')})`)
  const codice = nuovoCodice('rv', (db.prepare('SELECT codice FROM gioco_ritocchi').all() as { codice: string }[]).map((r) => r.codice))
  cambia(db, m.id, voce, `${percorso} al tavolo fino a: ${fine}`, [{ tabella: 'gioco_ritocchi', chiave: [codice], dopo: { codice, motore: m.id, voce: voce ?? '', percorso, valore: JSON.stringify(d.valore), fine, rif, motivo: testo(d.motivo), creato: new Date().toISOString(), tolto: 0 } }])
  return regoleDi(db, m.id, { voce })
}

/** «↺ Torna al programma»: toglie un ritocco veloce prima della sua scadenza. */
export function togliVeloce(db: DatabaseSync, d: { codice?: unknown }) {
  const r = leggiRiga(db, 'gioco_ritocchi', [String(d.codice ?? '')])
  if (!r || r.tolto) throw new Errore(`Ritocco sconosciuto: ${String(d.codice)}`)
  cambia(db, String(r.motore), String(r.voce) || null, `${r.percorso} torna al programma`, [{ tabella: 'gioco_ritocchi', chiave: [String(r.codice)], dopo: { ...r, tolto: 1 } }])
  return regoleDi(db, r.motore, { voce: r.voce || undefined })
}

// ---------- registro e Annulla ----------
const uguale = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b)

export function registro(db: DatabaseSync, d: { motore?: unknown; voce?: unknown; limite?: unknown } = {}): VoceRegistroMotori[] {
  const filtri: string[] = [], par: string[] = []
  if (d.motore) { filtri.push('motore = ?'); par.push(String(d.motore)) }
  if (d.voce) { filtri.push('voce = ?'); par.push(String(d.voce)) }
  const limite = Math.min(Math.max(Number(d.limite) || 50, 1), 500)
  return (db.prepare(`SELECT numero, quando, motore, voce, descrizione, annullata, dove FROM mondo_registro ${filtri.length ? `WHERE ${filtri.join(' AND ')}` : ''} ORDER BY numero DESC LIMIT ${limite}`).all(...par) as (Omit<VoceRegistroMotori, 'voce' | 'dove'> & { voce: string; dove: string })[])
    .map((r) => ({ ...r, voce: r.voce || null, annullata: r.annullata ?? null, dove: r.dove || null }))
}

/** Annulla un'azione del registro: le righe tornano com'erano, se nessuno le ha cambiate dopo. L'Annulla stesso finisce nel registro. */
export function annulla(db: DatabaseSync, d: { numero?: unknown }) {
  const r = db.prepare('SELECT numero, motore, voce, descrizione, righe, annullata FROM mondo_registro WHERE numero = ?').get(Number(d.numero)) as { numero: number; motore: string; voce: string; descrizione: string; righe: string; annullata: string | null } | undefined
  if (!r) throw new Errore(`Nel registro non c'è il numero ${String(d.numero)}`)
  if (r.annullata) throw new Errore('Questa azione è già stata annullata')
  const cambi = JSON.parse(r.righe) as Cambio[]
  const cambiate = cambi.filter((c) => !uguale(leggiRiga(db, c.tabella, c.chiave), c.dopo))
  if (cambiate.length) throw new Errore('Dopo questa azione le stesse regole sono cambiate ancora: annulla prima i cambi più recenti')
  cambia(db, r.motore, r.voce || null, `Annulla: ${r.descrizione}`, [...cambi].reverse().map((c) => ({ tabella: c.tabella, chiave: c.chiave, dopo: c.prima })), r.numero)
  db.prepare('UPDATE mondo_registro SET annullata = ? WHERE numero = ?').run(new Date().toISOString(), r.numero)
  return MOTORI.has(r.motore) ? regoleDi(db, r.motore, { voce: r.voce || undefined }) : true
}

// ---------- Indietro e Annulla comuni (Nico 17/12/2026, docs/schede/indietro-annulla.md) ----------
const ultimoNumero = (db: DatabaseSync) => (db.prepare('SELECT COALESCE(MAX(numero), 0) AS n FROM mondo_registro').get() as { n: number }).n

/** Esegue un'azione e segna sulle righe del registro nate intanto la schermata da cui è partita (dove = '' non segna). */
export async function segnaDove<T>(db: DatabaseSync, dove: string, fai: () => T | Promise<T>): Promise<T> {
  const prima = ultimoNumero(db)
  const esito = await fai()
  if (dove) db.prepare("UPDATE mondo_registro SET dove = ? WHERE numero > ? AND dove = ''").run(dove, prima)
  return esito
}

/** Maiusc+⌫: annulla l'ultima azione ancora attiva (mai un Annulla) e dice da quale schermata era partita. */
export function annullaUltima(db: DatabaseSync): EsitoAnnulla {
  const r = db.prepare('SELECT numero, descrizione, dove FROM mondo_registro WHERE annullata IS NULL AND annulla_di IS NULL ORDER BY numero DESC LIMIT 1').get() as { numero: number; descrizione: string; dove: string } | undefined
  if (!r) throw new Errore('Niente da annullare', 'NG-0005')
  annulla(db, { numero: r.numero })
  return { numero: r.numero, descrizione: r.descrizione, dove: r.dove || null }
}
