// L'ANAGRAFE COMUNE DEGLI ASSET (Nico 15/12/2026, specs/010-anagrafe-asset). Tutte le librerie scrivono qui:
// ogni asset ha un CODICE FISSO (prefisso della libreria + àncora) che non cambia se lo si rinomina o lo si sposta;
// cartella e nome vengono dal NOME DELL'EXPORT («superfici/assi-di-legno/miele-pulite-a»). I motori lo trovano da un
// INDICE in memoria (per codice, per percorso, per scheda), riempito con una sola lettura: le letture non toccano il file.
// Ogni asset nuovo entra «in revisione», usabile subito (RV2); dieci voti decidono a maggioranza, 5 a 5 è pareggio e
// decide il master, che può approvare o bocciare sempre (RV3-RV6). I crediti si scrivono dagli esterni (B12).
// Il CENSIMENTO tiene ciò che resta fuori, col motivo, per impostare il pacchetto base.

import { DatabaseSync } from 'node:sqlite'
import { mkdirSync } from 'node:fs'
import { join } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import { leggiMigrazioni, migra } from '../db/campagna.ts'
import { nuovoCodice } from '../nucleo/codici.ts'
import type { Asset, AsseScheda, CommentoAsset, Credito, Licenza, RiepilogoCensimento, SchedaLibreria, StatoRevisione, VoceCensimentoLibreria } from '../../condiviso/tipi.ts'

/** Le librerie del programma e il prefisso dei loro codici. Una libreria nuova si aggiunge qui. */
export const LIBRERIE: Readonly<Record<string, { nome: string; prefisso: string }>> = {
  superfici: { nome: 'Superfici', prefisso: 'su' },
  spartiti: { nome: 'Spartiti', prefisso: 'sp' },
  'effetti-sonori': { nome: 'Effetti sonori', prefisso: 'es' },
  campioni: { nome: 'Campioni degli strumenti', prefisso: 'ca' },
  brani: { nome: 'Brani', prefisso: 'br' },
}
const LICENZE: Licenza[] = ['CC0', 'Pubblico dominio', 'CC BY 2.5', 'CC BY 3.0', 'CC BY 4.0']
const MIGRAZIONI = leggiMigrazioni(new URL('../db/migrazioni-librerie/', import.meta.url))
export const VOTI_PER_DECIDERE = 10

interface Indice { perCodice: Map<string, Asset>; perPercorso: Map<string, string>; schede: Map<string, SchedaLibreria> }
const APERTE = new Map<string, { db: DatabaseSync; i: Indice }>()
const adesso = () => new Date().toISOString()
const percorso = (a: { cartella: string; nome: string }) => `${a.cartella}/${a.nome}`

type Riga = Record<string, string | number | null>
const asset = (r: Riga): Asset => ({
  codice: String(r.codice), libreria: String(r.libreria), scheda: r.scheda === null ? null : String(r.scheda), cartella: String(r.cartella), nome: String(r.nome),
  estensione: String(r.estensione), valori: JSON.parse(String(r.valori)), tag: JSON.parse(String(r.tag)), origine: r.origine as Asset['origine'],
  fonte: r.fonte === null ? null : String(r.fonte), credito: r.credito === null ? null : JSON.parse(String(r.credito)),
  revisione: { stato: r.stato as StatoRevisione, si: Number(r.si), no: Number(r.no), motivi: JSON.parse(String(r.motivi)) },
  creato: String(r.creato), cambiato: String(r.cambiato),
})
const scheda = (r: Riga): SchedaLibreria => ({ codice: String(r.codice), libreria: String(r.libreria), nome: String(r.nome), cartella: String(r.cartella), assi: JSON.parse(String(r.assi)), creata: String(r.creata) })

/** Il file delle librerie (dati/librerie.codex), aperto una volta con il suo indice. */
export function librerie(dati: string) {
  const file = join(dati, 'librerie.codex')
  const gia = APERTE.get(file)
  if (gia) return gia
  mkdirSync(dati, { recursive: true })
  const db = new DatabaseSync(file)
  try {
    db.exec('PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;')
    migra(db, MIGRAZIONI)
  } catch (e) { db.close(); throw e }
  const i: Indice = { perCodice: new Map(), perPercorso: new Map(), schede: new Map() }
  for (const r of db.prepare('SELECT * FROM schede').all() as Riga[]) i.schede.set(String(r.codice), scheda(r))
  for (const r of db.prepare('SELECT * FROM asset').all() as Riga[]) { const a = asset(r); i.perCodice.set(a.codice, a); i.perPercorso.set(percorso(a), a.codice) }
  const aperta = { db, i }
  APERTE.set(file, aperta)
  return aperta
}
export function chiudiLibrerie() { for (const { db } of APERTE.values()) db.close(); APERTE.clear() }
type Aperta = ReturnType<typeof librerie>

// ---------- controlli ----------
const oggetto = (x: unknown) => (x && typeof x === 'object' && !Array.isArray(x) ? x : {}) as Record<string, unknown>
function libreria(x: unknown): string {
  if (typeof x !== 'string' || !LIBRERIE[x]) throw new Errore(`Libreria sconosciuta: ${String(x)} (ci sono: ${Object.keys(LIBRERIE).join(', ')})`)
  return x
}
/** Una parola del nome: minuscole, cifre e trattini; gli accenti si tolgono. */
const pezzo = (t: string) => t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')
/** Il nome dell'export diviso in cartella e nome: la prima cartella è sempre la libreria. */
function dalNome(lib: string, x: unknown): { cartella: string; nome: string } {
  const parti = String(x ?? '').split('/').map(pezzo).filter(Boolean)
  if (parti[0] === lib) parti.shift()
  if (!parti.length) throw new Errore('Nome vuoto')
  if (parti.length > 6 || parti.join('/').length > 160) throw new Errore('Nome troppo lungo')
  return { cartella: [lib, ...parti.slice(0, -1)].join('/'), nome: parti.at(-1)! }
}
function assi(x: unknown): AsseScheda[] {
  if (!Array.isArray(x)) return []
  const visti = new Set<string>()
  return x.map((a) => {
    const o = oggetto(a), nome = pezzo(String(o.nome ?? '')).replace(/-/g, ' ')
    if (!nome || visti.has(nome)) throw new Errore(`Asse senza nome o ripetuto: ${String(o.nome)}`)
    visti.add(nome)
    const valori = [...new Set((Array.isArray(o.valori) ? o.valori : []).map((v) => String(v).trim().toLowerCase()).filter(Boolean))]
    if (!valori.length) throw new Errore(`L'asse ${nome} non ha valori`)
    return { nome, valori }
  })
}
function valori(sc: SchedaLibreria | null, x: unknown): Record<string, string> {
  const v = oggetto(x), fuori: Record<string, string> = {}
  for (const [k, val] of Object.entries(v)) {
    const a = sc?.assi.find((y) => y.nome === k)
    if (!a) throw new Errore(sc ? `«${k}» non è un asse della scheda ${sc.nome}` : 'Un asset senza scheda non ha valori sugli assi')
    if (!a.valori.includes(String(val))) throw new Errore(`«${String(val)}» non è un valore dell'asse ${k}`)
    fuori[k] = String(val)
  }
  return fuori
}
const tag = (x: unknown) => [...new Set((Array.isArray(x) ? x : []).map((t) => pezzo(String(t)).replace(/-/g, ' ')).filter(Boolean))].slice(0, 30)
function credito(x: unknown): Credito {
  const c = oggetto(x)
  if (!LICENZE.includes(c.licenza as Licenza)) throw new Errore(`Licenza non ammessa: ${String(c.licenza)} (solo ${LICENZE.join(', ')})`)
  const s = (k: string) => String(c[k] ?? '').slice(0, 300)
  if (!s('autore') || !s('fonte')) throw new Errore('Il credito vuole autore e fonte')
  return { autore: s('autore'), titolo: s('titolo'), fonte: s('fonte'), licenza: c.licenza as Licenza, urlLicenza: s('urlLicenza'), servizio: s('servizio'), id: s('id'), modificato: c.modificato === true }
}
function trova(l: Aperta, codice: unknown): Asset {
  const a = l.i.perCodice.get(String(codice))
  if (!a) throw new Errore(`Asset sconosciuto: ${String(codice)}`)
  return a
}
function schedaDi(l: Aperta, codice: unknown): SchedaLibreria {
  const s = l.i.schede.get(String(codice))
  if (!s) throw new Errore(`Scheda sconosciuta: ${String(codice)}`)
  return s
}

// ---------- schede di variante ----------
export function creaScheda(l: Aperta, d: Record<string, unknown>): SchedaLibreria {
  const lib = libreria(d.libreria), nome = String(d.nome ?? '').trim()
  if (!nome || nome.length > 80) throw new Errore('Dai un nome alla scheda (al massimo 80 segni)')
  if ([...l.i.schede.values()].some((s) => s.libreria === lib && s.nome.toLowerCase() === nome.toLowerCase())) throw new Errore(`C'è già la scheda «${nome}»`)
  const s: SchedaLibreria = { codice: nuovoCodice('sv', l.i.schede.keys()), libreria: lib, nome, cartella: `${lib}/${pezzo(nome)}`, assi: assi(d.assi), creata: adesso() }
  l.db.prepare('INSERT INTO schede (codice, libreria, nome, cartella, assi, creata) VALUES (?, ?, ?, ?, ?, ?)').run(s.codice, s.libreria, s.nome, s.cartella, JSON.stringify(s.assi), s.creata)
  l.i.schede.set(s.codice, s)
  return s
}
/** Cambia gli assi di una scheda; i valori tolti spariscono dagli asset che li avevano. */
export function cambiaAssi(l: Aperta, d: Record<string, unknown>): SchedaLibreria {
  const s = schedaDi(l, d.codice), nuovi = assi(d.assi)
  const tocca = [...l.i.perCodice.values()].filter((a) => a.scheda === s.codice)
  l.db.exec('BEGIN')
  try {
    l.db.prepare('UPDATE schede SET assi = ? WHERE codice = ?').run(JSON.stringify(nuovi), s.codice)
    for (const a of tocca) {
      const v = Object.fromEntries(Object.entries(a.valori).filter(([k, val]) => nuovi.some((x) => x.nome === k && x.valori.includes(val))))
      if (Object.keys(v).length !== Object.keys(a.valori).length) { a.valori = v; l.db.prepare('UPDATE asset SET valori = ? WHERE codice = ?').run(JSON.stringify(v), a.codice) }
    }
    l.db.exec('COMMIT')
  } catch (e) { l.db.exec('ROLLBACK'); throw e }
  s.assi = nuovi
  return s
}
export const schede = (l: Aperta, d: Record<string, unknown>) => [...l.i.schede.values()].filter((s) => s.libreria === libreria(d.libreria)).sort((a, b) => a.nome.localeCompare(b.nome))

// ---------- asset ----------
/** Registra un asset: entra «in revisione», usabile subito. Il nome è quello dell'export (cartelle comprese). */
export function registra(l: Aperta, d: Record<string, unknown>): Asset {
  const lib = libreria(d.libreria)
  const sc = d.scheda === undefined || d.scheda === null ? null : schedaDi(l, d.scheda)
  if (sc && sc.libreria !== lib) throw new Errore(`La scheda ${sc.nome} è di un'altra libreria`)
  const dove = dalNome(lib, sc && !String(d.nome ?? '').includes('/') ? `${sc.cartella}/${String(d.nome ?? '')}` : d.nome)
  if (l.i.perPercorso.has(percorso(dove))) throw new Errore(`C'è già un asset in ${percorso(dove)}`)
  const estensione = pezzo(String(d.estensione ?? ''))
  if (!estensione || estensione.length > 8) throw new Errore('Manca l\'estensione del file (es. webp, ogg, glb)')
  const origine = d.origine === 'esterno' || d.origine === 'vecchio' ? d.origine : 'nostro'
  const a: Asset = {
    codice: nuovoCodice(LIBRERIE[lib].prefisso, l.i.perCodice.keys()), libreria: lib, scheda: sc?.codice ?? null, ...dove, estensione,
    valori: valori(sc, d.valori), tag: tag(d.tag), origine, fonte: d.fonte === undefined || d.fonte === null ? null : String(d.fonte).slice(0, 300),
    credito: origine === 'esterno' ? credito(d.credito) : null, revisione: { stato: 'in revisione', si: 0, no: 0, motivi: [] }, creato: adesso(), cambiato: adesso(),
  }
  if (origine === 'vecchio' && !a.fonte) throw new Errore('Un asset ripreso dal Codex di prima vuole la sua fonte (l\'id vecchio)')
  l.db.prepare(`INSERT INTO asset (codice, libreria, scheda, cartella, nome, estensione, valori, tag, origine, fonte, credito, creato, cambiato)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`).run(a.codice, a.libreria, a.scheda, a.cartella, a.nome, a.estensione, JSON.stringify(a.valori), JSON.stringify(a.tag),
    a.origine, a.fonte, a.credito && JSON.stringify(a.credito), a.creato, a.cambiato)
  l.i.perCodice.set(a.codice, a); l.i.perPercorso.set(percorso(a), a.codice)
  return a
}
export const leggi = (l: Aperta, codice: unknown) => trova(l, codice)
/** Trova un asset dal suo percorso (cartella/nome), senza cercare: l'indice ce l'ha già. */
export const daPercorso = (l: Aperta, p: unknown) => { const c = l.i.perPercorso.get(String(p)); if (!c) throw new Errore(`Nessun asset in ${String(p)}`); return trova(l, c) }

/** Gli asset di una libreria, filtrati; i bocciati solo se chiesti (non si propongono più). */
export function elenco(l: Aperta, d: Record<string, unknown>): Asset[] {
  const lib = libreria(d.libreria), t = tag(d.tag)
  return [...l.i.perCodice.values()].filter((a) => a.libreria === lib && (d.scheda === undefined || a.scheda === d.scheda)
    && (d.stato === undefined ? a.revisione.stato !== 'bocciato' : a.revisione.stato === d.stato) && t.every((x) => a.tag.includes(x)))
    .sort((a, b) => percorso(a).localeCompare(percorso(b)))
}

/** Rinomina o sposta (nome dell'export nuovo), cambia valori o tag; il codice resta. */
export function cambia(l: Aperta, d: Record<string, unknown>): Asset {
  const a = trova(l, d.codice), sc = a.scheda ? schedaDi(l, a.scheda) : null
  const dove = d.nome === undefined ? { cartella: a.cartella, nome: a.nome } : dalNome(a.libreria, sc && !String(d.nome).includes('/') ? `${a.cartella}/${String(d.nome)}` : d.nome)
  const altro = l.i.perPercorso.get(percorso(dove))
  if (altro && altro !== a.codice) throw new Errore(`C'è già un asset in ${percorso(dove)}`)
  const v = d.valori === undefined ? a.valori : { ...a.valori, ...valori(sc, d.valori) }, t = d.tag === undefined ? a.tag : tag(d.tag)
  const quando = adesso()
  l.db.prepare('UPDATE asset SET cartella = ?, nome = ?, valori = ?, tag = ?, cambiato = ? WHERE codice = ?').run(dove.cartella, dove.nome, JSON.stringify(v), JSON.stringify(t), quando, a.codice)
  l.i.perPercorso.delete(percorso(a))
  Object.assign(a, dove, { valori: v, tag: t, cambiato: quando })
  l.i.perPercorso.set(percorso(a), a.codice)
  return a
}

// ---------- revisione coi voti ----------
function salvaRevisione(l: Aperta, a: Asset) {
  a.cambiato = adesso()
  l.db.prepare('UPDATE asset SET stato = ?, si = ?, no = ?, motivi = ?, cambiato = ? WHERE codice = ?').run(a.revisione.stato, a.revisione.si, a.revisione.no, JSON.stringify(a.revisione.motivi), a.cambiato, a.codice)
  return a
}
/** Un pollice su o giù (il giù con un motivo); al decimo voto decide la maggioranza, 5 a 5 è pareggio. */
export function vota(l: Aperta, d: Record<string, unknown>): Asset {
  const a = trova(l, d.codice), r = a.revisione
  if (r.stato !== 'in revisione') throw new Errore(r.stato === 'pareggio' ? 'Pareggio: ora decide il master' : 'La revisione è chiusa')
  if (d.voto === 'si') r.si++
  else if (d.voto === 'no') { r.no++; const m = String(d.motivo ?? '').trim().slice(0, 60); if (m) r.motivi.push(m) }
  else throw new Errore('Il voto è «si» o «no»')
  if (r.si + r.no >= VOTI_PER_DECIDERE) r.stato = r.si > r.no ? 'approvato' : r.no > r.si ? 'bocciato' : 'pareggio'
  return salvaRevisione(l, a)
}
/** Il master approva o boccia subito, o rimette in revisione (i voti ripartono da zero). */
export function decidi(l: Aperta, d: Record<string, unknown>): Asset {
  const a = trova(l, d.codice)
  if (d.esito === 'approvato' || d.esito === 'bocciato') a.revisione.stato = d.esito
  else if (d.esito === 'in revisione') a.revisione = { stato: 'in revisione', si: 0, no: 0, motivi: [] }
  else throw new Errore('L\'esito è «approvato», «bocciato» o «in revisione»')
  return salvaRevisione(l, a)
}

/** I crediti (B12): gli asset presi fuori e non bocciati, con autore, fonte e licenza. */
export const crediti = (l: Aperta, d: Record<string, unknown>) => [...l.i.perCodice.values()]
  .filter((a) => a.credito && a.revisione.stato !== 'bocciato' && (d.libreria === undefined || a.libreria === libreria(d.libreria)))
  .map((a) => ({ codice: a.codice, nome: percorso(a), ...a.credito! }))

// ---------- commenti ----------
const commento = (r: Riga): CommentoAsset => ({ numero: Number(r.numero), asset: String(r.asset), secondi: r.secondi === null ? null : Number(r.secondi), battuta: r.battuta === null ? null : Number(r.battuta), testo: String(r.testo), autore: String(r.autore), quando: String(r.quando) })
/** Le note di un asset, in ordine: prima quelle all'asset intero, poi per punto. */
export const commenti = (l: Aperta, d: Record<string, unknown>): CommentoAsset[] => (l.db.prepare('SELECT * FROM commenti WHERE asset = ? ORDER BY secondi IS NOT NULL OR battuta IS NOT NULL, battuta IS NULL, battuta, secondi, numero').all(trova(l, d.codice).codice) as Riga[]).map(commento)
/** Una nota all'asset intero, o a un punto: { codice, testo, secondi? | battuta?, autore? }. */
export function commenta(l: Aperta, d: Record<string, unknown>): CommentoAsset[] {
  const a = trova(l, d.codice), testo = String(d.testo ?? '').trim().slice(0, 2000)
  if (!testo) throw new Errore('Scrivi la nota')
  const secondi = d.secondi === undefined || d.secondi === null ? null : Number(d.secondi)
  const battuta = d.battuta === undefined || d.battuta === null ? null : Number(d.battuta)
  if (secondi !== null && !(secondi >= 0 && secondi < 86400)) throw new Errore('Il punto va in secondi, da 0 in su')
  if (battuta !== null && !(Number.isInteger(battuta) && battuta >= 1)) throw new Errore('La battuta è un numero da 1 in su')
  const autore = String(d.autore ?? 'master').trim().slice(0, 60) || 'master'
  l.db.prepare('INSERT INTO commenti (asset, secondi, battuta, testo, autore, quando) VALUES (?, ?, ?, ?, ?, ?)').run(a.codice, secondi === null ? null : Math.round(secondi * 100) / 100, battuta, testo, autore, adesso())
  return commenti(l, { codice: a.codice })
}
export function togliCommento(l: Aperta, d: Record<string, unknown>): CommentoAsset[] {
  const r = l.db.prepare('SELECT asset FROM commenti WHERE numero = ?').get(Number(d.numero)) as Riga | undefined
  if (!r) throw new Errore('Nota sconosciuta')
  l.db.prepare('DELETE FROM commenti WHERE numero = ?').run(Number(d.numero))
  return commenti(l, { codice: r.asset })
}

// ---------- censimento ----------
const voce = (r: Riga): VoceCensimentoLibreria => ({ numero: Number(r.numero), libreria: String(r.libreria), scheda: r.scheda === null ? null : String(r.scheda), fonte: String(r.fonte), nome: String(r.nome), motivo: String(r.motivo), quando: String(r.quando) })
/** Mette nel censimento un asset rimasto fuori, col motivo; la stessa fonte una volta sola (si aggiorna il motivo). */
export function escludi(l: Aperta, d: Record<string, unknown>): VoceCensimentoLibreria {
  const lib = libreria(d.libreria), sc = d.scheda === undefined || d.scheda === null ? null : schedaDi(l, d.scheda).codice
  const fonte = String(d.fonte ?? '').trim().slice(0, 300), nome = String(d.nome ?? '').trim().slice(0, 200), motivo = String(d.motivo ?? '').trim().slice(0, 80)
  if (!fonte || !nome || !motivo) throw new Errore('Il censimento vuole fonte, nome e motivo')
  l.db.prepare(`INSERT INTO censimento (libreria, scheda, fonte, nome, motivo, quando) VALUES (?, ?, ?, ?, ?, ?)
    ON CONFLICT (libreria, fonte) DO UPDATE SET scheda = excluded.scheda, nome = excluded.nome, motivo = excluded.motivo, quando = excluded.quando`).run(lib, sc, fonte, nome, motivo, adesso())
  return voce(l.db.prepare('SELECT * FROM censimento WHERE libreria = ? AND fonte = ?').get(lib, fonte) as Riga)
}
/** Il censimento con il riepilogo per motivo e per scheda, e quanti sono entrati per confronto. */
export function censimento(l: Aperta, d: Record<string, unknown>): RiepilogoCensimento {
  const lib = d.libreria === undefined ? null : libreria(d.libreria)
  const voci = (lib ? l.db.prepare('SELECT * FROM censimento WHERE libreria = ? ORDER BY numero').all(lib) : l.db.prepare('SELECT * FROM censimento ORDER BY numero').all()).map((r) => voce(r as Riga))
  const conta = (f: (v: VoceCensimentoLibreria) => string) => voci.reduce<Record<string, number>>((m, v) => { m[f(v)] = (m[f(v)] ?? 0) + 1; return m }, {})
  const entrati = [...l.i.perCodice.values()].filter((a) => (!lib || a.libreria === lib) && a.origine === 'vecchio' && a.revisione.stato !== 'bocciato').length
  return { voci, perMotivo: conta((v) => v.motivo), perScheda: conta((v) => v.scheda ? l.i.schede.get(v.scheda)?.nome ?? v.scheda : 'senza scheda'), entrati }
}
