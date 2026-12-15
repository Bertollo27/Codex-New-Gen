// Il CENTRALINO del nucleo (regola A34, specs/001-cassaforte-centralino): tutti i collegamenti passano di qui,
// servizi online e programmi locali. Tiene il REGISTRO delle connessioni (servizio, spine servite = permessi,
// chiave in cassaforte, indirizzo, acceso/spento, ultimo uso) e il REGISTRO delle operazioni; offre una RICERCA
// COMUNE per spina (suoni, immagini, modelli 3D) che interroga insieme tutte le connessioni accese di quella spina,
// scarta le licenze non ammesse (B12) e scrive i crediti. Gli editor usano la spina del loro tipo e non vedono chiavi.
// SCARTI PERMANENTI (Nico 15/12/2026): un asset scartato «per sempre» (servizio + codice esterno) non torna più nelle
// ricerche; lo scarto «solo per questa ricerca» è della pagina e non si salva.
// File: <dati>/centralino/connessioni.json, scarti.json e registro.jsonl (mai valori di chiavi).

import { appendFileSync, existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { Errore } from '../azioni/catalogo.ts'
import { nuovoCodice } from '../nucleo/codici.ts'
import * as cassaforte from '../nucleo/cassaforte.ts'
import { credito, licenzaAmmessa, URL_LICENZA } from './licenze.ts'
import { SERVIZI, type Chiamata, type DefServizio, type Tecnica } from './servizi.ts'
import type { Mail } from './smtp.ts'
import type { ChiaveCustodita, Connessione, EsitoRicerca, RisultatoRicerca, Scarto, Servizio, Spina, VoceRegistro } from '../../condiviso/tipi.ts'

/** Le spine della ricerca comune (la posta spedisce soltanto). */
export const SPINE: readonly Spina[] = ['suoni', 'spartiti', 'immagini', 'modelli-3d']
const TEMPO_MASSIMO = 8000

/** Dove lavora il centralino: la cartella dei dati e, solo nelle prove, servizi e rete finti. */
export interface LuogoCentralino extends cassaforte.LuogoCassaforte { servizi?: ReadonlyMap<string, DefServizio>; fetch?: typeof fetch; tempoMassimo?: number }

const fileConnessioni = (l: LuogoCentralino) => join(l.dati, 'centralino', 'connessioni.json')
const fileRegistro = (l: LuogoCentralino) => join(l.dati, 'centralino', 'registro.jsonl')
const fileScarti = (l: LuogoCentralino) => join(l.dati, 'centralino', 'scarti.json')
const servizi = (l: LuogoCentralino) => l.servizi ?? SERVIZI
const adesso = () => new Date().toISOString()

function leggiConnessioni(l: LuogoCentralino): Connessione[] {
  const f = fileConnessioni(l)
  return existsSync(f) ? (JSON.parse(readFileSync(f, 'utf8')) as { voci: Connessione[] }).voci : []
}
function scriviConnessioni(l: LuogoCentralino, voci: Connessione[]) {
  const f = fileConnessioni(l)
  mkdirSync(dirname(f), { recursive: true })
  writeFileSync(f + '.tmp', JSON.stringify({ voci }, null, 1)); renameSync(f + '.tmp', f)
}
export function annota(l: LuogoCentralino, operazione: string, connessione: string | null, esito: string) {
  const f = fileRegistro(l)
  mkdirSync(dirname(f), { recursive: true })
  appendFileSync(f, JSON.stringify({ quando: adesso(), operazione, connessione, esito } satisfies VoceRegistro) + '\n')
}

/** Copre la chiave in qualunque testo stia per uscire (messaggi d'errore dei servizi). */
function copri(testo: string, chiave: string | null): string {
  if (!chiave) return testo
  return [chiave, encodeURIComponent(chiave)].reduce((t, k) => t.split(k).join('•••'), testo)
}

function trovaServizio(l: LuogoCentralino, id: unknown): DefServizio {
  const s = servizi(l).get(String(id))
  if (!s) throw new Errore(`Servizio sconosciuto: ${String(id)}`)
  return s
}
function trovaConnessione(voci: Connessione[], codice: unknown): Connessione {
  const c = voci.find((v) => v.codice === codice)
  if (!c) throw new Errore(`Connessione sconosciuta: ${String(codice)}`)
  return c
}
function spineValide(s: DefServizio, spine: unknown): Spina[] {
  if (spine === undefined) return [...s.spine]
  if (!Array.isArray(spine) || !spine.length || spine.some((x) => !s.spine.includes(x as Spina))) throw new Errore(`${s.nome} serve solo: ${s.spine.join(', ')}`)
  return [...new Set(spine as Spina[])]
}
function testoChiave(x: unknown): string {
  const k = typeof x === 'string' ? x.trim() : ''
  if (!k) throw new Errore('La chiave è vuota')
  return k
}
function indirizzoValido(x: unknown): string {
  const s = String(x ?? '').trim()
  if (!/^https?:\/\/[^\s]+$/.test(s)) throw new Errore(`Indirizzo non valido: ${s || '(vuoto)'}`)
  return s.replace(/\/$/, '')
}

export function elencoServizi(l: LuogoCentralino): Servizio[] {
  return [...servizi(l).values()].map(({ id, nome, tipo, spine, chiedeChiave, indirizzo, cerca }) => ({ id, nome, tipo, spine: [...spine], chiedeChiave, ...(indirizzo ? { indirizzo } : {}), cerca: !!cerca }))
}

export const connessioni = (l: LuogoCentralino): Connessione[] => leggiConnessioni(l)

/** Le chiavi della cassaforte con la connessione che le usa: mai il valore. */
export function chiavi(l: LuogoCentralino): ChiaveCustodita[] {
  const voci = leggiConnessioni(l)
  return cassaforte.elenco(l).map((k) => ({ ...k, connessione: voci.find((c) => c.chiave === k.codice)?.codice ?? null }))
}

export function collega(l: LuogoCentralino, d: { servizio?: unknown; nome?: unknown; chiave?: unknown; indirizzo?: unknown; spine?: unknown }): Connessione {
  const s = trovaServizio(l, d.servizio)
  const voci = leggiConnessioni(l)
  const spine = spineValide(s, d.spine)
  const indirizzo = s.leggiIndirizzo ? s.leggiIndirizzo(d.indirizzo ?? s.indirizzo) : s.tipo === 'locale' ? indirizzoValido(d.indirizzo ?? s.indirizzo) : null
  const valore = s.chiedeChiave ? testoChiave(d.chiave) : null
  const codice = nuovoCodice('cn', voci.map((v) => v.codice))
  const nome = String(d.nome ?? '').trim() || s.nome
  const chiave = valore ? cassaforte.custodisci(l, `Chiave di ${nome}`, valore) : null
  const c: Connessione = { codice, servizio: s.id, nome, spine, chiave, indirizzo, accesa: true, creata: adesso(), ultimoUso: null, ultimoEsito: null }
  scriviConnessioni(l, [...voci, c])
  annota(l, 'collega', codice, `${s.nome}: ${spine.join(', ')}`)
  return c
}

export function cambia(l: LuogoCentralino, d: { codice?: unknown; nome?: unknown; accesa?: unknown; chiave?: unknown; indirizzo?: unknown; spine?: unknown }): Connessione {
  const voci = leggiConnessioni(l)
  const c = trovaConnessione(voci, d.codice)
  const s = trovaServizio(l, c.servizio)
  const cosa: string[] = []
  if (d.nome !== undefined) { c.nome = String(d.nome).trim() || s.nome; cosa.push('nome') }
  if (d.accesa !== undefined) { c.accesa = !!d.accesa; cosa.push(c.accesa ? 'accesa' : 'spenta') }
  if (d.spine !== undefined) { c.spine = spineValide(s, d.spine); cosa.push(`spine ${c.spine.join(', ')}`) }
  if (d.indirizzo !== undefined) {
    if (s.tipo !== 'locale' && !s.leggiIndirizzo) throw new Errore(`${s.nome} non ha un indirizzo da cambiare`)
    c.indirizzo = s.leggiIndirizzo ? s.leggiIndirizzo(d.indirizzo) : indirizzoValido(d.indirizzo); cosa.push('indirizzo')
  }
  if (d.chiave !== undefined) {
    if (!s.chiedeChiave) throw new Errore(`${s.nome} non usa chiavi`)
    const presente = c.chiave && cassaforte.elenco(l).some((k) => k.codice === c.chiave)
    c.chiave = cassaforte.custodisci(l, `Chiave di ${c.nome}`, testoChiave(d.chiave), presente ? c.chiave! : undefined)
    cosa.push('chiave')
  }
  scriviConnessioni(l, voci)
  annota(l, 'cambia', c.codice, cosa.join(', ') || 'niente')
  return c
}

export function scollega(l: LuogoCentralino, codice: unknown): Connessione[] {
  const voci = leggiConnessioni(l)
  const c = trovaConnessione(voci, codice)
  if (c.chiave) cassaforte.togli(l, c.chiave)
  const resto = voci.filter((v) => v !== c)
  scriviConnessioni(l, resto)
  annota(l, 'scollega', c.codice, c.chiave ? 'tolta anche la chiave' : 'fatto')
  return resto
}

/** Prepara la chiamata a un servizio: qui, e solo qui, la chiave esce dalla cassaforte. */
function chiamata(l: LuogoCentralino, c: Connessione, parole: string, spina: Spina, segnale: AbortSignal): Chiamata {
  const chiave = c.chiave ? cassaforte.usa(l, c.chiave) : null
  if (c.chiave && chiave === null) throw new Errore('la chiave non si apre più: va reinserita')
  return { parole, spina, chiave, indirizzo: c.indirizzo, fetch: l.fetch ?? fetch, segnale }
}

async function conTempo<T>(l: LuogoCentralino, fai: (segnale: AbortSignal) => Promise<T>): Promise<T> {
  const ms = l.tempoMassimo ?? TEMPO_MASSIMO
  const ferma = new AbortController()
  let timer: ReturnType<typeof setTimeout> | undefined
  const scaduto = new Promise<never>((_, no) => { timer = setTimeout(() => { ferma.abort(); no(new Error(`nessuna risposta in ${ms / 1000} s`)) }, ms) })
  try { return await Promise.race([fai(ferma.signal), scaduto]) } finally { clearTimeout(timer) }
}

function ricorda(l: LuogoCentralino, codice: string, esito: string) {
  const voci = leggiConnessioni(l)
  const c = voci.find((v) => v.codice === codice)
  if (!c) return
  c.ultimoUso = adesso(); c.ultimoEsito = esito
  scriviConnessioni(l, voci)
}

export async function prova(l: LuogoCentralino, codice: unknown): Promise<Connessione> {
  const c = trovaConnessione(leggiConnessioni(l), codice)
  const s = trovaServizio(l, c.servizio)
  let esito: string
  let chiave: string | null = null
  try {
    esito = await conTempo(l, (segnale) => { const ch = chiamata(l, c, '', s.spine[0], segnale); chiave = ch.chiave; return s.prova(ch) })
  } catch (e) { esito = `errore: ${copri((e as Error).message, chiave)}` }
  ricorda(l, c.codice, esito)
  annota(l, 'prova', c.codice, esito)
  return trovaConnessione(leggiConnessioni(l), c.codice)
}

/** Un risultato rifatto dal suo servizio, con la licenza ricontrollata e il file da scaricare (per archiviarlo). */
export async function dettagli(l: LuogoCentralino, codice: unknown, id: string, spina?: Spina): Promise<{ servizio: DefServizio; risultato: RisultatoRicerca; file: string; direttore?: unknown; tecnica: Tecnica }> {
  const c = trovaConnessione(leggiConnessioni(l), codice)
  const s = trovaServizio(l, c.servizio)
  if (!c.accesa) throw new Errore(`${c.nome} è spenta`)
  if (!s.dettagli) throw new Errore(`${s.nome} non sa dare i file`)
  if (spina && !c.spine.includes(spina)) throw new Errore(`${c.nome} non serve la spina ${spina}`)
  const g = await conTempo(l, (segnale) => s.dettagli!(chiamata(l, c, '', spina ?? c.spine[0], segnale), id))
  const licenza = licenzaAmmessa(g.licenza, g.versione)
  if (!licenza) throw new Errore(`Licenza non ammessa: ${g.licenza}`)
  const base = { id: g.id, titolo: g.titolo, autore: g.autore, licenza, urlLicenza: URL_LICENZA[licenza], fonte: g.fonte, anteprima: g.anteprima, tag: g.tag.map((t) => t.toLowerCase()) }
  annota(l, 'dettagli', c.codice, g.id)
  return { servizio: s, risultato: { ...base, credito: credito(base, s.nome), connessione: c.codice, servizio: s.id }, file: g.file, tecnica: g.tecnica ?? {}, ...(g.direttore === undefined ? {} : { direttore: g.direttore }) }
}

/** La ricerca comune di una spina: tutte le connessioni accese che la servono, insieme; solo licenze ammesse, crediti scritti. */
export async function cerca(l: LuogoCentralino, d: { spina?: unknown; parole?: unknown; tag?: unknown }): Promise<EsitoRicerca> {
  const spina = d.spina as Spina
  if (!SPINE.includes(spina)) throw new Errore(`Spina sconosciuta: ${String(d.spina)} (ci sono: ${SPINE.join(', ')})`)
  const tag = (Array.isArray(d.tag) ? d.tag : []).map((t) => String(t).trim().toLowerCase()).filter(Boolean)
  const parole = [String(d.parole ?? '').trim(), ...tag].filter(Boolean).join(' ')
  if (!parole) throw new Errore('Scrivi almeno una parola o un tag')
  const scartati = new Set(leggiScarti(l).map(chiaveScarto))
  const attive = leggiConnessioni(l).filter((c) => c.accesa && c.spine.includes(spina) && servizi(l).get(c.servizio)?.cerca)
  const esiti = await Promise.all(attive.map(async (c) => {
    const s = servizi(l).get(c.servizio)!
    let chiave: string | null = null
    try {
      const grezzi = await conTempo(l, (segnale) => { const ch = chiamata(l, c, parole, spina, segnale); chiave = ch.chiave; return s.cerca!(ch) })
      const risultati: RisultatoRicerca[] = []
      for (const g of grezzi) {
        const licenza = licenzaAmmessa(g.licenza, g.versione)
        const tagRisultato = g.tag.map((t) => t.toLowerCase())
        if (!licenza || !tag.every((t) => tagRisultato.includes(t)) || scartati.has(chiaveScarto({ servizio: s.id, id: g.id }))) continue
        const base = { id: g.id, titolo: g.titolo, autore: g.autore, licenza, urlLicenza: URL_LICENZA[licenza], fonte: g.fonte, anteprima: g.anteprima, tag: tagRisultato }
        risultati.push({ ...base, credito: credito(base, s.nome), connessione: c.codice, servizio: s.id })
      }
      return { c, risultati, esito: 'ok' as const }
    } catch (e) {
      return { c, risultati: [], esito: 'errore' as const, messaggio: copri((e as Error).message, chiave) }
    }
  }))
  for (const e of esiti) {
    const riga = e.esito === 'ok' ? `ok, ${e.risultati.length} risultati` : `errore: ${e.messaggio}`
    ricorda(l, e.c.codice, riga)
    annota(l, `cerca ${spina}`, e.c.codice, riga)
  }
  if (!attive.length) annota(l, `cerca ${spina}`, null, 'nessuna connessione accesa per questa spina')
  return {
    risultati: esiti.flatMap((e) => e.risultati),
    fonti: esiti.map((e) => ({ connessione: e.c.codice, nome: e.c.nome, esito: e.esito, quanti: e.risultati.length, ...(e.esito === 'errore' ? { messaggio: e.messaggio } : {}) })),
  }
}

/** Le ultime operazioni del centralino, dalla più recente. */
export function registro(l: LuogoCentralino, quante = 200): VoceRegistro[] {
  const f = fileRegistro(l)
  if (!existsSync(f)) return []
  return readFileSync(f, 'utf8').trim().split('\n').filter(Boolean).slice(-quante).reverse().map((r) => JSON.parse(r) as VoceRegistro)
}

// ---------- scarti permanenti ----------
const chiaveScarto = (x: { servizio: string; id: string }) => `${x.servizio}:${x.id}`
function leggiScarti(l: LuogoCentralino): Scarto[] {
  const f = fileScarti(l)
  return existsSync(f) ? (JSON.parse(readFileSync(f, 'utf8')) as { voci: Scarto[] }).voci : []
}
function scriviScarti(l: LuogoCentralino, voci: Scarto[]) {
  const f = fileScarti(l)
  mkdirSync(dirname(f), { recursive: true })
  writeFileSync(f + '.tmp', JSON.stringify({ voci }, null, 1)); renameSync(f + '.tmp', f)
}

export const scarti = (l: LuogoCentralino): Scarto[] => leggiScarti(l)

/** Scarta per sempre un asset di un servizio: le ricerche future non lo restituiscono più. */
export function scarta(l: LuogoCentralino, d: { servizio?: unknown; id?: unknown; titolo?: unknown }): Scarto {
  const s = trovaServizio(l, d.servizio)
  const id = String(d.id ?? '').trim()
  if (!id) throw new Errore("Manca il codice dell'asset da scartare")
  const voci = leggiScarti(l)
  const gia = voci.find((v) => v.servizio === s.id && v.id === id)
  if (gia) return gia
  const nuovo: Scarto = { servizio: s.id, id, titolo: String(d.titolo ?? '').trim() || id, quando: adesso() }
  scriviScarti(l, [...voci, nuovo])
  annota(l, 'scarta', null, `${s.nome}: ${nuovo.titolo}`)
  return nuovo
}

/** Toglie uno scarto: l'asset torna a comparire nelle ricerche. */
export function riprendi(l: LuogoCentralino, d: { servizio?: unknown; id?: unknown }): Scarto[] {
  const voci = leggiScarti(l)
  const resto = voci.filter((v) => !(v.servizio === d.servizio && v.id === String(d.id ?? '')))
  if (resto.length === voci.length) throw new Errore('Questo asset non era scartato')
  scriviScarti(l, resto)
  annota(l, 'riprendi', null, `${String(d.servizio)}: ${String(d.id)}`)
  return resto
}

// ---------- posta (Nico 15/12/2026, specs/004-telefoni-al-tavolo) ----------
/** C'è una connessione accesa sulla spina della posta? */
export const postaPronta = (l: LuogoCentralino) => leggiConnessioni(l).some((c) => c.accesa && c.spine.includes('posta') && servizi(l).get(c.servizio)?.invia)

/** Spedisce una mail dalla prima connessione accesa della posta; il registro annota destinatario ed esito, mai il testo. */
export async function spedisci(l: LuogoCentralino, mail: Mail): Promise<string> {
  const c = leggiConnessioni(l).find((x) => x.accesa && x.spine.includes('posta') && servizi(l).get(x.servizio)?.invia)
  if (!c) throw new Errore('Nessuna posta collegata: collegala dalle Connessioni')
  const s = trovaServizio(l, c.servizio)
  let chiave: string | null = null
  let esito: string
  try {
    esito = await conTempo({ ...l, tempoMassimo: l.tempoMassimo ?? 20_000 }, (segnale) => { const ch = chiamata(l, c, '', 'posta', segnale); chiave = ch.chiave; return s.invia!(ch, mail) })
  } catch (e) { esito = `errore: ${copri((e as Error).message, chiave)}` }
  ricorda(l, c.codice, esito)
  annota(l, 'spedisci', c.codice, esito)
  if (esito.startsWith('errore: ')) throw new Errore(`La mail non è partita: ${esito.slice(8)}`)
  return esito
}
