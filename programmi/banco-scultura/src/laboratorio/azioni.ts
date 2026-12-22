// LE AZIONI DEL BANCO DI SCULTURA (porta unica fra la pagina e il programma): ogni dato in ingresso si controlla qui,
// prima di toccare il disco. La pagina chiama solo per nome, con gli spazi «scultura.», «tavolo.» e «studio.».
import type { Autore, Messaggio, V3 } from '../forme/ricetta.ts'
import { oggetto, testo, type Dati } from '../../../comune/src/azioni.ts'
import * as A from './archivio.ts'
import * as K from './controlli.ts'
import { ErroreComune } from './errori.ts'
import { rispondi } from './regole.ts'
import * as T from './tavolo.ts'
import * as M from './modelli.ts'
import * as L from './libreria.ts'
import * as SO from './solidi.ts'
import { mkdirSync, writeFileSync, renameSync } from 'node:fs'
import { join } from 'node:path'
import { grigliaPer } from '../motore/griglia.ts'

const codice = (d: Dati) => testo(d, 'codice', A.CODICE_SCULTURA)
const intero = (d: Dati, k: string) => { const v = d[k]; if (typeof v !== 'number' || !Number.isInteger(v) || v < 1) throw new ErroreComune(`«${k}» non valido`, 'BC-0001'); return v }
const AUTORI: Autore[] = ['scultore', 'regole', 'claude', 'nico', 'tradotta']
const v3 = (x: unknown): V3 | undefined => {
  if (x == null) return undefined
  if (!Array.isArray(x) || x.length !== 3 || !x.every((v) => typeof v === 'number' && Number.isFinite(v) && Math.abs(v) < 10)) throw new ErroreComune('Punto non valido', 'BC-0001')
  return x as V3
}

/** Un messaggio di Nico come arriva dalla pagina: testo, e se c'è un punto, una freccia o le masse di cui parla. */
function messaggio (d: Dati): Omit<Messaggio, 'id' | 'quando'> {
  const t = typeof d.testo === 'string' ? d.testo.slice(0, 2000) : ''
  const m: Omit<Messaggio, 'id' | 'quando'> = { chi: 'nico', testo: t }
  if (d.versione != null) m.versione = intero(d, 'versione')
  m.punto = v3(d.punto); m.normale = v3(d.normale)
  if (d.freccia != null) { if (!Array.isArray(d.freccia) || d.freccia.length !== 2) throw new ErroreComune('Freccia non valida', 'BC-0001'); m.freccia = [v3(d.freccia[0])!, v3(d.freccia[1])!] }
  if (d.masse != null) { if (!Array.isArray(d.masse) || d.masse.length > 50 || !d.masse.every((x) => typeof x === 'string')) throw new ErroreComune('Masse non valide', 'BC-0001'); m.masse = d.masse as string[] }
  if (typeof d.famiglia === 'boolean') m.famiglia = d.famiglia
  if (!t.trim() && !m.punto && !m.freccia) throw new ErroreComune('Messaggio vuoto', 'BS-0007')
  for (const k of Object.keys(m) as (keyof typeof m)[]) if (m[k] === undefined) delete m[k]
  return m
}

/** Gli spazi di nomi che la finestra può chiamare (il programma rifiuta gli altri). Ogni azione deve stare in uno di
 *  questi: lo controlla test/porta.test.ts, così un'azione nuova non resta fuori dalla finestra (errore della 0.5.0). */
export const SPAZI_PAGINA = /^(scultura|tavolo|studio|libreria|solidi)\./
export const AZIONI: Record<string, (ctx: A.Contesto, x: unknown) => unknown> = {
  'scultura.elenco': (ctx) => A.elenco(ctx),
  'scultura.archivia': (ctx, x) => { const d = oggetto(x, 'scultura.archivia'); return A.archivia(ctx, codice(d), d.archiviata !== false) },
  'scultura.nuova': (ctx, x) => { const d = oggetto(x, 'scultura.nuova'); const r = K.ricetta(d.ricetta); return A.nuova(ctx, r, typeof d.nome === 'string' && d.nome.trim() ? d.nome.slice(0, 120) : r.nome) },
  'scultura.apri': (ctx, x) => A.apri(ctx, codice(oggetto(x, 'scultura.apri'))),
  'scultura.salvaVersione': (ctx, x) => {
    const d = oggetto(x, 'scultura.salvaVersione'), da = d.da as Autore
    if (!AUTORI.includes(da)) throw new ErroreComune('Autore non valido', 'BC-0001')
    return A.salvaVersione(ctx, codice(d), { da, nota: typeof d.nota === 'string' ? d.nota : '', ricetta: K.ricetta(d.ricetta), tratti: K.tratti(d.tratti) })
  },
  'scultura.bozza': (ctx, x) => A.bozza(ctx, codice(oggetto(x, 'scultura.bozza'))),
  'scultura.salvaBozza': (ctx, x) => {
    const d = oggetto(x, 'scultura.salvaBozza')
    if (!Array.isArray(d.storico) || d.storico.length > 200) throw new ErroreComune('Storico non valido', 'BC-0001')
    const storico = d.storico.slice(-A.STORICO).map((p) => { const q = oggetto(p, 'storico'); return { ricetta: K.ricetta(q.ricetta), nTratti: intero({ n: (q.nTratti as number) + 1 }, 'n') - 1 } })
    return A.salvaBozza(ctx, codice(d), { base: intero(d, 'base'), ricetta: K.ricetta(d.ricetta), tratti: K.tratti(d.tratti), storico })
  },
  'scultura.scartaBozza': (ctx, x) => A.scartaBozza(ctx, codice(oggetto(x, 'scultura.scartaBozza'))),
  'scultura.annullaVersione': (ctx, x) => { const d = oggetto(x, 'scultura.annullaVersione'); return A.annullaVersione(ctx, codice(d), intero(d, 'n')) },
  /** Nico scrive: il messaggio si salva e le regole dello scultore rispondono subito (proposta o passaggio a Claude). */
  'scultura.scrivi': (ctx, x) => {
    const d = oggetto(x, 'scultura.scrivi'), c = codice(d), m = A.scrivi(ctx, c, messaggio(d))
    const r = rispondi(ctx, c, m.id, intero(d, 'base'))
    return { messaggio: m, ...r }
  },
  'scultura.esito': (ctx, x) => {
    const d = oggetto(x, 'scultura.esito'), c = codice(d), esito = d.esito
    if (esito !== 'Tenuta' && esito !== 'Annullata' && esito !== 'Passata a Claude') throw new ErroreComune('Esito non valido', 'BC-0001')
    const m = A.cambiaMessaggio(ctx, c, testo(d, 'id', /^m\d{4}$/), (y) => { y.esito = esito })
    if (esito === 'Annullata' && m.proposta) A.annullaVersione(ctx, c, m.proposta)
    if (esito === 'Passata a Claude' && m.risponde) A.cambiaMessaggio(ctx, c, m.risponde, (y) => { y.perClaude = true })
    A.registra(ctx, 'messaggio.esito', { codice: c, id: m.id, esito })
    return m
  },
  /** Un messaggio dello scultore o di Claude (es. dopo «Trasforma in ricetta»). */
  'scultura.nota': (ctx, x) => {
    const d = oggetto(x, 'scultura.nota'), chi = d.chi
    if (chi !== 'regole' && chi !== 'claude') throw new ErroreComune('Chi scrive non è valido', 'BC-0001')
    const lista = Array.isArray(d.lista) ? d.lista.filter((y): y is string => typeof y === 'string').slice(0, 60) : undefined
    return A.scrivi(ctx, codice(d), { chi, testo: testo(d, 'testo'), ...(lista ? { lista } : {}), ...(d.versione != null ? { versione: intero(d, 'versione') } : {}) })
  },
  // ---------- modelli nuovi: un blocco da scolpire, l'argilla da un modello importato, la fusione di due sculture
  'scultura.nuovoModello': (ctx, x) => {
    const d = oggetto(x, 'scultura.nuovoModello'), nome = testo(d, 'nome').trim().slice(0, 120)
    if (typeof d.altezza !== 'number') throw new ErroreComune('Altezza mancante', 'BC-0001')
    return A.nuova(ctx, M.ricettaNuova(nome, d.altezza, d.simmetrica !== false, d.forma === 'sfera' ? 'sfera' : 'blocco'))
  },
  'scultura.daModello': (ctx, x) => {
    const d = oggetto(x, 'scultura.daModello'), nome = testo(d, 'nome').trim().slice(0, 120)
    const lo = v3(d.lo), hi = v3(d.hi), byte = d.volume
    if (!lo || !hi || !(byte instanceof Uint8Array)) throw new ErroreComune('Scatola o volume mancanti', 'BS-0016')
    const g = grigliaPer(lo, hi, typeof d.passo === 'number' ? Math.max(0.003, Math.min(0.05, d.passo)) : 0.005)
    if (byte.length !== g.n[0] * g.n[1] * g.n[2] * 2) throw new ErroreComune('Il volume non è della misura della griglia', 'BS-0016')
    const r = K.ricetta({ formato: 'scultura-ricetta/1', nome, simmetrica: false, griglia: g, volume: { file: 'volume.bin', ...(typeof d.da === 'string' ? { da: d.da.slice(0, 300) } : {}) }, raccordo: 0.01, base: [], masse: [] })
    const s = A.nuova(ctx, r); A.scriviVolume(ctx, s.codice, 'volume.bin', byte); return s
  },
  'scultura.volume': (ctx, x) => { const d = oggetto(x, 'scultura.volume'); return A.leggiVolume(ctx, codice(d), testo(d, 'file')) },
  'scultura.fondi': (ctx, x) => { const d = oggetto(x, 'scultura.fondi'); return M.fondi(ctx, codice(d), testo(d, 'altra', A.CODICE_SCULTURA)) },
  'tavolo.pezzi': (ctx, x) => { const d = oggetto(x, 'tavolo.pezzi'); return T.pezzi(ctx, d.tavolo, d.pezzi) },
  // ---------- il tavolo dei modelli da guardare accanto alla scultura
  'tavolo.elenco': (ctx) => T.tavoli(ctx),
  'tavolo.riassunto': (ctx) => T.riassunto(ctx),
  'tavolo.nuovo': (ctx, x) => T.nuovo(ctx, x && typeof x === 'object' ? (x as { nome?: unknown }).nome : undefined),
  'tavolo.nome': (ctx, x) => { const d = oggetto(x, 'tavolo.nome'); return T.nomina(ctx, d.tavolo, d.nome) },
  'tavolo.chat': (ctx, x) => T.chat(ctx, oggetto(x, 'tavolo.chat').tavolo),
  // lo stato degli avvisi a Claude delle note di un tavolo (in attesa, inviata, letta, risposta)
  'tavolo.avvisi': async (ctx, x) => {
    const c = T.leggi(ctx, oggetto(x, 'tavolo.avvisi').tavolo).codice
    const tutti = ctx.avvisi ? await ctx.avvisi.elenco() : []
    return { acceso: ctx.avvisi?.acceso() ?? false, note: tutti.filter((a) => a.id.startsWith(c + '-')) }
  },
  'tavolo.scrivi': (ctx, x) => { const d = oggetto(x, 'tavolo.scrivi'); return T.scriviChat(ctx, d.tavolo, messaggio(d)) },
  'tavolo.leggi': (ctx, x) => T.leggi(ctx, oggetto(x, 'tavolo.leggi').tavolo),
  'tavolo.scultura': (ctx, x) => { const d = oggetto(x, 'tavolo.scultura'); return T.apriScultura(ctx, d.tavolo, d.codice) },
  'tavolo.file': (ctx, x) => { const d = oggetto(x, 'tavolo.file'); return T.fileDelModello(ctx, d.tavolo, d.codice) },
  'tavolo.metti': async (ctx, x) => { const d = oggetto(x, 'tavolo.metti'); return T.metti(ctx, d.tavolo, d.file, d.nome) },
  'tavolo.cambia': (ctx, x) => { const d = oggetto(x, 'tavolo.cambia'); return T.cambia(ctx, d.tavolo, d.codice, d) },
  'tavolo.togli': (ctx, x) => { const d = oggetto(x, 'tavolo.togli'); return T.togli(ctx, d.tavolo, d.codice) },
  'tavolo.ritocco': (ctx, x) => { const d = oggetto(x, 'tavolo.ritocco'); return T.ritocco(ctx, d.tavolo, d.codice, d.byte) },
  'tavolo.originale': (ctx, x) => { const d = oggetto(x, 'tavolo.originale'); return T.originale(ctx, d.tavolo, d.codice) },
  'tavolo.sposta': (ctx, x) => { const d = oggetto(x, 'tavolo.sposta'); return T.sposta(ctx, d.tavolo, d.codice, d.verso) },
  // ---------- la libreria dei modelli (originali nostri, studio esterni)
  'libreria.sfoglia': (ctx, x) => L.sfoglia(ctx, x == null ? 'originali' : oggetto(x, 'libreria.sfoglia').parte),
  'libreria.scheda': (ctx, x) => L.leggiScheda(ctx, oggetto(x, 'libreria.scheda').cartella),
  'libreria.commenta': (ctx, x) => { const d = oggetto(x, 'libreria.commenta'); return L.commenta(ctx, d.cartella, d) },
  'libreria.togliCommento': (ctx, x) => { const d = oggetto(x, 'libreria.togliCommento'); return L.togliCommento(ctx, d.cartella, d.id) },
  'libreria.vota': (ctx, x) => { const d = oggetto(x, 'libreria.vota'); return L.vota(ctx, d.cartella, d.voto) },
  'libreria.archivia': (ctx, x) => { const d = oggetto(x, 'libreria.archivia'); return L.archivia(ctx, d.cartella, d.archiviato) },
  'libreria.anteprima': (ctx, x) => L.leggiAnteprima(ctx, oggetto(x, 'libreria.anteprima').cartella),
  'libreria.salvaAnteprima': (ctx, x) => { const d = oggetto(x, 'libreria.salvaAnteprima'); return L.salvaAnteprima(ctx, d.cartella, d.byte) },
  'libreria.file': (ctx, x) => L.file(ctx, oggetto(x, 'libreria.file').cartella),
  'libreria.metti': async (ctx, x) => {
    const d = oggetto(x, 'libreria.metti'), ff = L.percorsi(ctx, d.cartella)
    return T.metti(ctx, d.tavolo, ff, String(d.cartella).split('/').pop(), d.cartella as string)
  },
  // ---------- ricette a solidi (manifold-3d): solidi esatti per armi, armature, oggetti; risposta asincrona
  /** Solo le misure, senza scrivere niente: per provare una ricetta. */
  'solidi.prova': async (_ctx, x) => { const r = await SO.costruisci(oggetto(x, 'solidi.prova').ricetta); return SO.misure(r.pezzi, r.ms) },
  /** Costruisce, scrive nella libreria (originali/<tipo>/<nome>/) il .glb, la ricetta e le misure, e se c'è un tavolo ce lo mette. */
  'solidi.crea': async (ctx, x) => {
    const d = oggetto(x, 'solidi.crea'), tipo = d.tipo ?? 'oggetti-e-armi'
    if (!(SO.TIPI_LIBRERIA as readonly unknown[]).includes(tipo)) throw new ErroreComune('Tipo della libreria non valido', 'BS-0018')
    const r = await SO.costruisci(d.ricetta), nome = SO.nomeCartella(r.ricetta.nome), rel = `originali/${tipo as string}/${nome}`
    const c = join(L.radice(ctx), ...rel.split('/')); mkdirSync(c, { recursive: true })
    const scrivi = (f: string, b: Uint8Array | string) => { const t = join(c, f + '.tmp'); writeFileSync(t, b); renameSync(t, join(c, f)) }
    scrivi(`${nome}.glb`, SO.glb(r.ricetta.nome, r.pezzi))
    scrivi(`${nome}.solidi.json`, JSON.stringify(r.ricetta, null, 1))
    const m = SO.misure(r.pezzi, r.ms); scrivi('misure.json', JSON.stringify(m, null, 1))
    A.registra(ctx, 'solidi.crea', { cartella: rel, pezzi: r.pezzi.length })
    const modello = typeof d.tavolo === 'string' ? await T.metti(ctx, d.tavolo, L.percorsi(ctx, rel), r.ricetta.nome, rel) : undefined
    return { cartella: rel, ...m, ...(modello ? { modello } : {}) }
  },
  'studio.cartelle': (ctx) => T.cartelleStudio(ctx),
  'studio.sfoglia': (ctx) => T.sfoglia(ctx),
  'studio.togli': (ctx, x) => T.togliStudio(ctx, oggetto(x, 'studio.togli').cartella),
}

export function esegui (ctx: A.Contesto, nome: string, dati?: unknown): unknown {
  const a = Object.hasOwn(AZIONI, nome) ? AZIONI[nome] : undefined
  if (!a) throw new ErroreComune(`Azione sconosciuta: ${nome}`, 'BC-0009')
  return a(ctx, dati)
}
