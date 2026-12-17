// Le azioni dell'editor dei dungeon (distretto Mappe, cantiere Dungeon, passi F19-F22; demo approvata da Nico il
// 17/12/2026). Ogni azione risponde col dungeon intero (DungeonBM) del livello in vista e quelle che cambiano si
// possono annullare. Il dungeon sta nel banco sotto «dungeon»; lo storico per Annulla resta in memoria.
import type { DungeonBM, FormaStanzaD, PassaggioD, PortaD, StanzaD } from '../../../../condiviso/dungeon.ts'
import { Errore, simula, type Banco } from '../catalogo.ts'
import { aggiungiLivello, arreda, contorno, esempio, genera, percorso, profondita, stanza, toccano, uscita, vicina, type Livello, type Stato } from './genera.ts'
import { FORME, FUN, H, INGRESSI, METRI_CASELLA, PORTE, PROFILI, QUEST, TIPI, TRAPPOLE, VOCI, W } from './tabelle.ts'

const CHIAVE = 'dungeon'
interface Tenuto extends Stato { corrente?: number }
const stati = new WeakMap<Banco, Tenuto>(), storici = new WeakMap<Banco, string[]>()

async function carica(b: Banco): Promise<Tenuto> {
  let S = stati.get(b)
  if (!S) { S = (await b.leggi(CHIAVE) as Tenuto | null) ?? esempio(); stati.set(b, S) }
  return S
}
async function cambia(b: Banco, fai: (S: Tenuto, l: Livello) => void): Promise<DungeonBM> {
  const S = await carica(b), st = storici.get(b) ?? [], prima = JSON.stringify(S)
  fai(S, liv(S))
  st.push(prima); if (st.length > 50) st.shift(); storici.set(b, st)
  await b.scrivi(CHIAVE, S)
  return vista(S, st.length)
}
const obj = (d: unknown) => (d && typeof d === 'object' ? d : {}) as Record<string, unknown>
const liv = (S: Tenuto) => S.livelli[Math.min(S.corrente ?? 0, S.livelli.length - 1)]
const numero = (v: unknown, cosa: string) => { if (typeof v !== 'number' || !isFinite(v)) throw new Errore(`Manca ${cosa}`); return v }
const trovaStanza = (l: Livello, id: unknown) => stanza(l, numero(id, 'la stanza')) ?? (() => { throw new Errore('Stanza sconosciuta') })()
function trovaPassaggio(l: Livello, d: Record<string, unknown>) {
  const a = numero(d.a, 'la prima stanza'), b = numero(d.b, 'la seconda stanza')
  return l.passaggi.find((g) => toccano(g, a) && toccano(g, b)) ?? (() => { throw new Errore('Passaggio sconosciuto') })()
}
const r1 = (v: number) => Math.round(v * 10) / 10

// ---------- la vista che la pagina disegna ----------
function vista(S: Tenuto, annullabili: number): DungeonBM {
  const l = liv(S), iLiv = S.livelli.indexOf(l), pr = profondita(l), ultimo = S.livelli[S.livelli.length - 1]
  const massima = Math.max(0, ...Object.values(pr))
  const stanze: StanzaD[] = l.stanze.map((s, i) => ({
    id: s.id, num: i + 1, fun: s.fun, nome: s.nome ?? '', nomeFun: FUN[s.fun]?.nome ?? s.fun, x: s.x, y: s.y, w: s.w, h: s.h, forma: s.forma,
    contorno: contorno(s)?.map(([x, y]) => [r1(x), r1(y)]) ?? null, tua: !!s.tua, radice: !!s.radice, importante: !!FUN[s.fun]?.importante,
    segreta: !!s.segreta, luce: !!s.luce, acqua: !!s.acqua, crollo: !!s.crollo, nota: s.nota ?? '', richiesta: s.richiesta ?? null,
    scala: s.scala ?? null, profondita: pr[s.id] ?? -1, arredo: s.arredo.map((o) => ({ ...o, x: r1(o.x), y: r1(o.y) })),
  }))
  const passaggi: PassaggioD[] = l.passaggi.flatMap((g) => {
    const a = stanza(l, g.a), b = stanza(l, g.b); if (!a || !b) return []
    const p = percorso(l, a, b, g), u = uscita(p, b, true), t = l.trappole.find((x) => toccano(g, x.a) && toccano(g, x.b))
    const k = Math.max(1, Math.floor((p.length - 1) * (t?.t ?? 0)))
    return [{ a: g.a, b: g.b, porta: g.porta ?? 'varco', percorso: p.map(([x, y]) => [r1(x), r1(y)]), uscita: { x: r1(u.x), y: r1(u.y), angolo: Math.round(u.angolo) },
      largo: g.largo ?? 1, giro: !!g.giro, tuo: !!g.tuo, canale: !!g.canale, trappola: t?.tipo ?? null, trappolaIn: t ? [r1(p[k][0]), r1(p[k][1])] : null }]
  })
  const prU = profondita(ultimo), maxU = Math.max(0, ...Object.values(prU))
  const richieste = QUEST.richieste.map((q) => {
    const s = ultimo.stanze.find((x) => x.richiesta === q.id)
    const inFondo = !!s && (q.dove !== 'in fondo' || (prU[s.id] ?? 0) >= maxU - 1)
    return { id: q.id, nome: q.nome, testo: q.testo, dove: q.dove, obbligata: q.obbligata, stanza: s?.id ?? null, ok: !!s, inFondo }
  })
  const pf = PROFILI[S.profilo]
  return {
    nome: S.nome, tipo: S.tipo, profilo: S.profilo, larghezza: W, altezza: H, metriCasella: METRI_CASELLA,
    livelli: S.livelli.map((x) => ({ nome: x.nome, tipo: x.tipo ?? '', stanze: x.stanze.length, profondita: Math.max(0, ...Object.values(profondita(x))) })), livello: iLiv,
    stanze, passaggi,
    voci: VOCI.map((v) => ({ k: v.k, nome: v.nome, min: v.min, max: v.max, passo: v.passo, suffisso: v.suffisso, valore: S.voci[v.k] ?? v.da(TIPI[l.tipo ?? S.tipo], pf), qui: S.voci[v.k] != null })),
    ingresso: S.ingresso, ingressi: INGRESSI.map((x) => ({ ...x })),
    quest: { nome: QUEST.nome, attiva: S.quest, livello: ultimo.nome, richieste },
    grafo: { ciechi: l.stanze.filter((s) => l.passaggi.filter((g) => toccano(g, s.id)).length === 1).length, giri: Math.max(0, l.passaggi.length - (l.stanze.length - 1)), massima },
    vocabolario: {
      tipi: Object.entries(TIPI).map(([id, t]) => ({ id, nome: t.nome, daVerificare: !!t.daVerificare })), profili: Object.keys(PROFILI),
      funzioni: Object.entries(FUN).map(([id, f]) => ({ id, nome: f.nome })), porte: (Object.keys(PORTE) as PortaD[]).map((id) => ({ id, nome: PORTE[id] })),
      forme: (Object.keys(FORME) as FormaStanzaD[]).map((id) => ({ id, nome: FORME[id] })),
    },
    annullabili,
  }
}

function togliStanza(l: Livello, id: number) {
  l.stanze = l.stanze.filter((s) => s.id !== id)
  l.passaggi = l.passaggi.filter((g) => !toccano(g, id))
  l.trappole = l.trappole.filter((t) => t.a !== id && t.b !== id)
}
const rigeneraTutto = (S: Stato) => { for (const l of S.livelli) genera(S, l, true) }

// ---------- il dungeon ----------
simula({ nome: 'mappe.dungeon.leggi', area: 'mappe', descrizione: 'Il dungeon e il livello in vista (livello = numero da 0 per cambiarlo)', esegui: async (b, dati) => {
  const S = await carica(b), d = obj(dati)
  if (d.livello != null) { const n = numero(d.livello, 'il livello'); if (n < 0 || n >= S.livelli.length) throw new Errore('Livello sconosciuto'); S.corrente = n; await b.scrivi(CHIAVE, S) }
  return vista(S, storici.get(b)?.length ?? 0)
} })
simula({ nome: 'mappe.dungeon.imposta', area: 'mappe', descrizione: 'Nome, tipo, profilo, ingresso, quest o una voce a matrioska ({voce, valore|null}); poi rigenera tenendo il tuo', esegui: (b, dati) => cambia(b, (S) => {
  const d = obj(dati); let rigenera = false
  if (typeof d.nome === 'string') { if (!d.nome.trim()) throw new Errore('Manca il nome'); S.nome = d.nome.trim() }
  if (d.tipo != null) { if (!TIPI[String(d.tipo)]) throw new Errore('Tipo sconosciuto'); S.tipo = String(d.tipo); S.voci = {}; rigenera = true }
  if (d.profilo != null) { if (!PROFILI[String(d.profilo)]) throw new Errore('Profilo sconosciuto'); S.profilo = String(d.profilo); S.voci = {}; rigenera = true }
  if (d.ingresso != null) { if (!INGRESSI.some((x) => x.id === d.ingresso)) throw new Errore('Ingresso sconosciuto'); S.ingresso = String(d.ingresso) }
  if (typeof d.quest === 'boolean') {
    S.quest = d.quest
    if (!d.quest) for (const l of S.livelli) for (const s of l.stanze.filter((x) => x.richiesta && !x.tua)) togliStanza(l, s.id)
    rigenera = true
  }
  if (d.voce != null) {
    const v = VOCI.find((x) => x.k === d.voce); if (!v) throw new Errore('Voce sconosciuta')
    if (d.valore === null) delete S.voci[v.k]
    else { const n = numero(d.valore, 'il valore'); S.voci[v.k] = Math.max(v.min, Math.min(v.max, Math.round(n / v.passo) * v.passo)) }
    rigenera = true
  }
  if (rigenera) rigeneraTutto(S)
}) })
simula({ nome: 'mappe.dungeon.rigenera', area: 'mappe', descrizione: 'Rigenera il livello in vista tenendo il tuo (altro = un seme nuovo, tutto = anche il tuo)', esegui: (b, dati) => cambia(b, (S, l) => {
  const d = obj(dati)
  if (d.altro) l.seme = (l.seme * 31 + 17) % 100000
  genera(S, l, !d.tutto)
}) })
simula({ nome: 'mappe.dungeon.annulla', area: 'mappe', descrizione: "Torna indietro di un'azione", esegui: async (b) => {
  const st = storici.get(b) ?? [], prima = st.pop(); if (!prima) throw new Errore('Niente da annullare')
  const S = JSON.parse(prima) as Tenuto; stati.set(b, S); await b.scrivi(CHIAVE, S)
  return vista(S, st.length)
} })

// ---------- livelli ----------
simula({ nome: 'mappe.dungeon.livello.aggiungi', area: 'mappe', descrizione: 'Un livello sotto: la scala arriva sotto quella di sopra', esegui: (b) => cambia(b, (S) => {
  if (S.livelli.length >= 6) throw new Errore('Al massimo 6 livelli')
  aggiungiLivello(S); S.corrente = S.livelli.length - 1
}) })
simula({ nome: 'mappe.dungeon.livello.togli', area: 'mappe', descrizione: "Toglie l'ultimo livello e la scala che ci scendeva", esegui: (b) => cambia(b, (S) => {
  if (S.livelli.length < 2) throw new Errore('Il dungeon ha almeno un livello')
  S.livelli.pop()
  const u = S.livelli[S.livelli.length - 1]
  for (const s of u.stanze.filter((x) => x.scala === 'giu')) togliStanza(u, s.id)
  S.corrente = Math.min(S.corrente ?? 0, S.livelli.length - 1)
  genera(S, u, true)
}) })
simula({ nome: 'mappe.dungeon.livello.imposta', area: 'mappe', descrizione: 'Nome o tipo del livello in vista (tipo null = quello del dungeon)', esegui: (b, dati) => cambia(b, (S, l) => {
  const d = obj(dati)
  if (typeof d.nome === 'string' && d.nome.trim()) l.nome = d.nome.trim()
  if (d.tipo !== undefined) { if (d.tipo !== null && !TIPI[String(d.tipo)]) throw new Errore('Tipo sconosciuto'); l.tipo = d.tipo === null ? null : String(d.tipo); genera(S, l, true) }
}) })

// ---------- stanze ----------
simula({ nome: 'mappe.dungeon.stanza.crea', area: 'mappe', descrizione: 'Una stanza tua (x, y, w, h in caselle; grotta = forma a grotta), collegata alla più vicina', esegui: (b, dati) => cambia(b, (_S, l) => {
  const d = obj(dati), grotta = d.grotta === true
  const x = Math.round(numero(d.x, 'x')), y = Math.round(numero(d.y, 'y')), w = Math.round(numero(d.w, 'la larghezza')), h = Math.round(numero(d.h, "l'altezza"))
  if (w < 3 || h < 3) throw new Errore('Una stanza è almeno 3 × 3 caselle')
  if (x < 0 || y < 0 || x + w > W || y + h > H) throw new Errore('La stanza esce dal livello')
  const id = Math.max(0, ...l.stanze.map((s) => s.id)) + 1
  const s = { id, fun: grotta ? 'decorata' : 'vuota', x, y, w, h, forma: (grotta ? 'grotta' : 'rett') as FormaStanzaD, sg: id * 31, tua: true, arredo: [] }
  arreda(s)
  const v = vicina(l, s, (o) => !o.segreta)
  l.stanze.push(s)
  if (v) l.passaggi.push({ a: v.id, b: id, porta: grotta ? 'strozzatura' : 'porta', storto: grotta, sg: id, tuo: true })
}) })
simula({ nome: 'mappe.dungeon.stanza.modifica', area: 'mappe', descrizione: 'Funzione, nome, forma, misure, luce, acqua, crollo, segreta o nota di una stanza: diventa tua', esegui: (b, dati) => cambia(b, (_S, l) => {
  const d = obj(dati), s = trovaStanza(l, d.id)
  if (d.fun != null) { if (!FUN[String(d.fun)]) throw new Errore('Funzione sconosciuta'); s.fun = String(d.fun) }
  if (typeof d.nome === 'string') s.nome = d.nome.trim() || undefined
  if (d.forma != null) { if (!FORME[d.forma as FormaStanzaD]) throw new Errore('Forma sconosciuta'); s.forma = d.forma as FormaStanzaD }
  if (d.w != null) s.w = Math.max(3, Math.min(W - s.x, Math.round(numero(d.w, 'la larghezza'))))
  if (d.h != null) s.h = Math.max(3, Math.min(H - s.y, Math.round(numero(d.h, "l'altezza"))))
  for (const k of ['luce', 'acqua', 'crollo', 'segreta'] as const) if (typeof d[k] === 'boolean') s[k] = d[k] as boolean
  if (typeof d.nota === 'string') s.nota = d.nota
  s.tua = true
  if (d.fun != null || d.forma != null || d.w != null || d.h != null || d.crollo != null || d.luce != null) arreda(s)
}) })
simula({ nome: 'mappe.dungeon.stanza.sposta', area: 'mappe', descrizione: 'Sposta una stanza (x, y in caselle) col suo arredo: diventa tua', esegui: (b, dati) => cambia(b, (_S, l) => {
  const d = obj(dati), s = trovaStanza(l, d.id)
  const nx = Math.max(1, Math.min(W - 1 - s.w, Math.round(numero(d.x, 'x')))), ny = Math.max(1, Math.min(H - 1 - s.h, Math.round(numero(d.y, 'y'))))
  for (const o of s.arredo) { o.x += nx - s.x; o.y += ny - s.y }
  s.x = nx; s.y = ny; s.tua = true
}) })
simula({ nome: 'mappe.dungeon.stanza.togli', area: 'mappe', descrizione: "Toglie una stanza e i suoi passaggi (non l'ingresso)", esegui: (b, dati) => cambia(b, (_S, l) => {
  const s = trovaStanza(l, obj(dati).id); if (s.radice) throw new Errore("L'ingresso non si toglie: spostalo")
  togliStanza(l, s.id)
}) })
simula({ nome: 'mappe.dungeon.stanza.torna', area: 'mappe', descrizione: 'La stanza torna nelle mani del Codex: rigenera il livello attorno al resto del tuo', esegui: (b, dati) => cambia(b, (S, l) => {
  const s = trovaStanza(l, obj(dati).id); s.tua = false; s.nome = undefined; s.nota = undefined
  genera(S, l, true)
}) })
simula({ nome: 'mappe.dungeon.stanza.arreda', area: 'mappe', descrizione: "Un arredo nuovo per la stanza (seme diverso), secondo la funzione", esegui: (b, dati) => cambia(b, (_S, l) => {
  const s = trovaStanza(l, obj(dati).id); s.sg = (s.sg * 7 + 13) % 1000003 || 1; arreda(s); s.tua = true
}) })

// ---------- passaggi ----------
simula({ nome: 'mappe.dungeon.passaggio.crea', area: 'mappe', descrizione: 'Un passaggio tuo fra due stanze (a, b), con una porta', esegui: (b, dati) => cambia(b, (_S, l) => {
  const d = obj(dati), sa = trovaStanza(l, d.a), sb = trovaStanza(l, d.b)
  if (sa === sb) throw new Errore('Servono due stanze diverse')
  if (l.passaggi.some((g) => toccano(g, sa.id) && toccano(g, sb.id))) throw new Errore('Le due stanze sono già collegate')
  l.passaggi.push({ a: sa.id, b: sb.id, porta: 'porta', tuo: true })
}) })
simula({ nome: 'mappe.dungeon.passaggio.modifica', area: 'mappe', descrizione: 'Porta (o «prossima» per la successiva) e trappola (tipo, o null) di un passaggio: diventa tuo', esegui: (b, dati) => cambia(b, (_S, l) => {
  const d = obj(dati), g = trovaPassaggio(l, d), tipi = Object.keys(PORTE) as PortaD[]
  if (d.porta === 'prossima') g.porta = tipi[(tipi.indexOf(g.porta ?? 'varco') + 1) % tipi.length]
  else if (d.porta != null) { if (!tipi.includes(d.porta as PortaD)) throw new Errore('Porta sconosciuta'); g.porta = d.porta as PortaD }
  if (d.trappola !== undefined) {
    l.trappole = l.trappole.filter((t) => !(toccano(g, t.a) && toccano(g, t.b)))
    if (d.trappola !== null) { if (!TRAPPOLE.includes(String(d.trappola))) throw new Errore('Trappola sconosciuta'); l.trappole.push({ a: g.a, b: g.b, t: .5, tipo: String(d.trappola) }) }
  }
  g.tuo = true
}) })
simula({ nome: 'mappe.dungeon.passaggio.togli', area: 'mappe', descrizione: 'Toglie un passaggio (a, b) e la sua trappola', esegui: (b, dati) => cambia(b, (_S, l) => {
  const g = trovaPassaggio(l, obj(dati))
  l.passaggi = l.passaggi.filter((x) => x !== g)
  l.trappole = l.trappole.filter((t) => !(toccano(g, t.a) && toccano(g, t.b)))
}) })
