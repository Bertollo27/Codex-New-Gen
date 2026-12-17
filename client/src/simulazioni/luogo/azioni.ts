// Le azioni dell'editor del Luogo (Officina › Luogo; distretto Mappe, cantiere Luogo, passi F10-F13; demo approvata da
// Nico il 17/12/2026). Ogni azione che cambia la pianta risponde col luogo intero (LuogoBM) e si può annullare.
// Dopo ogni cambiamento l'arredo proposto si rifà da solo (seme fisso: quello che non cambia resta uguale).
// Il luogo sta nel banco sotto «luogo»; lo storico per Annulla resta in memoria finché la pagina vive.
import type { PuntoM } from '../../../../condiviso/tipi.ts'
import type { ElementoLuogo, LuogoBM } from '../../../../condiviso/luogo.ts'
import { Errore, simula, type Banco } from '../catalogo.ts'
import { arreda, RICETTE } from './arredo.ts'
import { blocchi, controlli, richieste, statoRichiesta } from './controlli.ts'
import { COLORI, LUCI, MATERIALI, METRI_CASELLA, MODELLI, PAVIMENTI, PEZZI, PORTE, STILI, TIPI_STANZA, R, bordoVicino, box, lati, vicinoSegmento, dentro, esempio, metà, modello, quarto, type Stato } from './pianta.ts'
import { PEZZI_BASE } from './pezzi-base.ts'

const CHIAVE = 'luogo'
const stati = new WeakMap<Banco, Stato>(), storici = new WeakMap<Banco, string[]>()
const LOTTI = [{ id: 'L1', x: 20, y: 20, w: 40, h: 30, inProgetto: false }, { id: 'L2', x: 80, y: 16, w: 40, h: 30, inProgetto: true }, { id: 'L3', x: 150, y: 70, w: 36, h: 26, inProgetto: false }]

async function carica(b: Banco): Promise<Stato> {
  let S = stati.get(b)
  if (!S) { S = (await b.leggi(CHIAVE) as Stato | null) ?? (() => { const e = esempio(); arreda(e); return e })(); stati.set(b, S) }
  return S
}
/** Un cambiamento: salva lo storico, applica, rifà l'arredo proposto, salva e risponde con la vista. */
async function cambia(b: Banco, fai: (S: Stato) => string[] | void): Promise<LuogoBM> {
  const S = await carica(b), st = storici.get(b) ?? [], prima = JSON.stringify(S)
  const nuovi = fai(S) ?? undefined
  arreda(S)
  st.push(prima); if (st.length > 50) st.shift(); storici.set(b, st)
  await b.scrivi(CHIAVE, S)
  return { ...vista(S, st.length), ...(nuovi ? { nuovi } : {}) }
}

const pavimentoDi = (S: Stato, s: ElementoLuogo) => s.pavimento ?? STILI[S.stile]?.[s.tipo ?? ''] ?? STILI[S.stile]?.def ?? 'legno'
function vista(S: Stato, annullabili: number): LuogoBM {
  const c = controlli(S), terra = S.piani.find((p) => p.id === 'terra')?.id ?? S.piani[S.piani.length - 1]?.id
  const elementi = S.elementi.map((e) => ({
    ...e, box: box(e),
    ...(e.cosa === 'stanza' ? { colore: COLORI[e.tipo ?? ''] ?? '#efe9dd', pavimento: pavimentoDi(S, e) } : e.cosa === 'terreno' ? { colore: MATERIALI[e.materiale ?? 'terra'] } : {}),
  }))
  return {
    nome: S.nome, larghezza: S.larghezza, altezza: S.altezza, metriCasella: METRI_CASELLA, piani: S.piani, elementi,
    controlli: c, richieste: richieste(S), blocchi: blocchi(S, c), composta: S.composta,
    impostazioni: { stile: S.stile, arredo: S.arredo, controlli: S.controlli, livelli: { stile: S.stile === 'rustico' ? 'gioco' : 'campagna', arredo: S.arredo === 1 ? 'gioco' : 'campagna', controlli: S.controlli === 'leggero' ? 'gioco' : 'campagna' } },
    aggancio: {
      lotto: S.aggancio.lotto, rot: S.aggancio.rot, zona: 'Borgo del guado', lotti: LOTTI,
      ingressi: S.elementi.filter((e) => e.cosa === 'porta' && e.piano === terra && e.tipo !== 'finestra' && (e.x! <= .01 || e.x! >= S.larghezza - 2.01 || e.y! >= S.altezza - 2.01 || e.y! <= 1.01 || e.x! <= 1.01))
        .map((e) => ({ id: e.id, nome: `${PORTE[e.tipo ?? 'chiusa']} a ${(e.x! * METRI_CASELLA).toLocaleString('it')} m, ${(e.y! * METRI_CASELLA).toLocaleString('it')} m`, innesto: !!S.aggancio.ingressi[e.id] })),
      usi: [{ tipo: 'scena', testo: "Scena «L'arrivo alla locanda» · Sala comune" }, { tipo: 'scontro', testo: 'Scontro «Agguato in cantina» · 2 punti di comparsa' }],
    },
    vocabolario: { tipiStanza: TIPI_STANZA, conArredo: Object.keys(RICETTE).filter((k) => RICETTE[k].length), porte: Object.entries(PORTE).map(([id, nome]) => ({ id, nome })), pezzi: Object.keys(PEZZI), luci: Object.keys(LUCI), materiali: Object.keys(MATERIALI), pavimenti: PAVIMENTI, stili: Object.keys(STILI), modelli: MODELLI },
    annullabili,
  }
}

// ---------- controlli dei dati ----------
const obj = (d: unknown) => (d && typeof d === 'object' ? d : {}) as Record<string, unknown>
const num = (v: unknown, cosa: string) => { if (typeof v !== 'number' || !isFinite(v)) throw new Errore(`Manca ${cosa}`); return v }
const testo = (v: unknown, cosa: string) => { if (typeof v !== 'string' || !v.trim()) throw new Errore(`Manca ${cosa}`); return v.trim() }
function punti(v: unknown, min: number): PuntoM[] {
  if (!Array.isArray(v) || v.length < min || !v.every((p) => Array.isArray(p) && p.length === 2 && p.every((n) => typeof n === 'number' && isFinite(n)))) throw new Errore(`Servono almeno ${min} punti`)
  return (v as PuntoM[]).map(([x, y]): PuntoM => [metà(x), metà(y)]).filter((p, i, a) => !i || p[0] !== a[i - 1][0] || p[1] !== a[i - 1][1])
}
const piano = (S: Stato, v: unknown) => { const id = testo(v, 'il piano'); if (!S.piani.some((p) => p.id === id)) throw new Errore('Piano sconosciuto'); return id }
const trova = (S: Stato, id: unknown) => S.elementi.find((e) => e.id === id) ?? (() => { throw new Errore('Elemento sconosciuto') })()
const nuovoId = (S: Stato, cosa: string) => `${cosa}-${S.prossimo++}`
/** Gli id scelti, allargati ai loro gruppi. */
function scelti(S: Stato, v: unknown): ElementoLuogo[] {
  if (!Array.isArray(v) || !v.length) throw new Errore('Nessun elemento scelto')
  const id = new Set(v.map(String)), gruppi = new Set(S.elementi.filter((e) => id.has(e.id) && e.gruppo).map((e) => e.gruppo))
  const el = S.elementi.filter((e) => id.has(e.id) || (e.gruppo && gruppi.has(e.gruppo)))
  if (!el.length) throw new Errore('Elemento sconosciuto')
  return el
}
const tuo = (e: ElementoLuogo) => { if (e.auto) { e.auto = false; e.mano = true } }
const centro = (el: ElementoLuogo[]) => { const b = el.map(box); return [(Math.min(...b.map((x) => x[0])) + Math.max(...b.map((x) => x[2]))) / 2, (Math.min(...b.map((x) => x[1])) + Math.max(...b.map((x) => x[3]))) / 2] }
function trasforma(e: ElementoLuogo, f: (p: PuntoM) => PuntoM) {
  if (e.punti) e.punti = e.punti.map((p) => f(p).map(metà) as PuntoM)
  else { const [x, y] = f([e.x!, e.y!]); e.x = quarto(x); e.y = quarto(y) }
}

// ---------- lettura ----------
simula({ nome: 'mappe.luogo.leggi', area: 'Mappe', descrizione: 'Il luogo: piani, pianta, arredo, controlli, richieste delle quest, aggancio e vocabolario.', esegui: async (b) => vista(await carica(b), storici.get(b)?.length ?? 0) })
simula({ nome: 'mappe.luogo.pezzi', area: 'Mappe', descrizione: "I disegni dall'alto dei pezzi (libreria di base in bianco e nero), per tipo.", esegui: () => PEZZI_BASE })
simula({ nome: 'mappe.luogo.annulla', area: 'Mappe', descrizione: 'Torna indietro di un cambiamento.', esegui: async (b) => {
  const st = storici.get(b) ?? [], prima = st.pop()
  if (!prima) throw new Errore('Niente da annullare')
  const S = JSON.parse(prima) as Stato; stati.set(b, S); await b.scrivi(CHIAVE, S); return vista(S, st.length)
} })
simula({ nome: 'mappe.luogo.ricomincia', area: 'Mappe', descrizione: "Rimette il luogo d'esempio com'era all'inizio (si può annullare).", esegui: (b) => cambia(b, (S) => { Object.assign(S, esempio()) }) })
simula({ nome: 'mappe.luogo.modello', area: 'Mappe', descrizione: 'Il 🎲 della Pianta: propone il luogo da un modello (tutto proposto, si ritocca).', esegui: (b, d) => cambia(b, (S) => {
  if (!modello(S, testo(obj(d).modello, 'il modello'))) throw new Errore('Modello sconosciuto')
  S.composta = false
}) })

// ---------- pianta e oggetti ----------
simula({ nome: 'mappe.luogo.crea', area: 'Mappe', descrizione: 'Mette un elemento: stanza, muro, terreno, porta o finestra (si aggancia al muro), scala o botola (crea il suo arrivo), oggetto, luce o nota.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), cosa = testo(o.cosa, 'cosa mettere'), pi = piano(S, o.piano)
  const rett = () => { const x = metà(num(o.x, 'x')), y = metà(num(o.y, 'y')), w = Math.max(.5, metà(num(o.w, 'la larghezza'))), h = Math.max(.5, metà(num(o.h, "l'altezza"))); return R(x, y, w, h) }
  const p = (): PuntoM => [num(o.x, 'x'), num(o.y, 'y')]
  const metti = (e: Omit<ElementoLuogo, 'id'>) => { const n = { ...e, id: nuovoId(S, e.cosa) } as ElementoLuogo; S.elementi.push(n); return n.id }
  if (cosa === 'stanza') {
    const tipo = TIPI_STANZA.includes(String(o.tipo)) ? String(o.tipo) : 'camera'
    return [metti({ cosa: 'stanza', piano: pi, punti: o.punti ? punti(o.punti, 3) : rett(), tipo, nome: '', mano: true })]
  }
  if (cosa === 'muro') return [metti({ cosa: 'muro', piano: pi, punti: punti(o.punti, 2), spessore: .3, mano: true })]
  if (cosa === 'terreno') return [metti({ cosa: 'terreno', piano: pi, punti: rett(), materiale: String(o.materiale) in MATERIALI ? String(o.materiale) : 'terra', mano: true })]
  if (cosa === 'porta') {
    const m = bordoVicino(S, pi, p()); if (!m) throw new Errore('Porte e finestre vanno su un muro')
    const tipo = String(o.tipo) in PORTE ? String(o.tipo) : 'chiusa'
    return [metti({ cosa: 'porta', piano: pi, x: m.x, y: m.y, ang: m.ang, tipo, mano: true })]
  }
  if (cosa === 'passaggio') {
    const tipo = o.tipo === 'botola' ? 'botola' : 'scala', i = S.piani.findIndex((x) => x.id === pi), dest = S.piani[tipo === 'botola' ? i + 1 : i - 1]
    if (!dest) throw new Errore(tipo === 'botola' ? "Non c'è un piano sotto: aggiungilo nel blocco Pianta" : "Non c'è un piano sopra: aggiungilo nel blocco Pianta")
    const [px, py] = p(), x = Math.floor(px) + .5, y = tipo === 'botola' ? Math.floor(py) + .5 : Math.floor(py) + 1
    return [metti({ cosa: 'passaggio', piano: pi, x, y, tipo, verso: tipo === 'botola' ? 'giu' : 'su', mano: true }), metti({ cosa: 'passaggio', piano: dest.id, x, y, tipo: 'scala', verso: tipo === 'botola' ? 'su' : 'giu', mano: true })]
  }
  if (cosa === 'oggetto') {
    const tipo = String(o.tipo) in PEZZI ? String(o.tipo) : 'cassa', [w, h, tondo] = PEZZI[tipo], [x, y] = p()
    const e: Omit<ElementoLuogo, 'id'> = { cosa: 'oggetto', piano: pi, x: quarto(x), y: quarto(y), w, h, rot: 0, tipo, grado: 'fuso', mano: true, tondo: !!tondo }
    if (o.richiesta) {
      const r = S.richieste.find((x) => x.id === o.richiesta); if (!r?.posa) throw new Errore('Richiesta sconosciuta')
      Object.assign(e, r.posa, { legame: r.id }); if (r.posa.tipo) Object.assign(e, { w: PEZZI[r.posa.tipo][0], h: PEZZI[r.posa.tipo][1] })
    }
    return [metti(e)]
  }
  if (cosa === 'luce') { const tipo = String(o.tipo) in LUCI ? String(o.tipo) : 'lanterna', [x, y] = p(); return [metti({ cosa: 'luce', piano: pi, x: metà(x), y: metà(y), tipo, raggio: LUCI[tipo], mano: true })] }
  if (cosa === 'nota') { const [x, y] = p(); return [metti({ cosa: 'nota', piano: pi, x: metà(x), y: metà(y), testo: '', num: S.elementi.filter((e) => e.cosa === 'nota').length + 1, mano: true })] }
  throw new Errore('Elemento sconosciuto')
}) })

const CAMPI: Record<string, string[]> = {
  stanza: ['nome', 'tipo', 'pavimento', 'punti'], muro: ['spessore', 'punti'], terreno: ['materiale', 'punti'], porta: ['tipo', 'cd'],
  oggetto: ['tipo', 'taglia', 'grado', 'stati', 'nascosto'], luce: ['tipo', 'raggio'], passaggio: ['nascosto', 'cd'], nota: ['testo'],
}
simula({ nome: 'mappe.luogo.modifica', area: 'Mappe', descrizione: "Cambia un campo di un elemento (nome, tipo, grado, stati, maniglie…): diventa del master.", esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), e = trova(S, o.id), campi = obj(o.campi)
  for (const [k, v] of Object.entries(campi)) {
    if (!CAMPI[e.cosa]?.includes(k)) throw new Errore(`Campo non modificabile: ${k}`)
    if (k === 'punti') e.punti = punti(v, e.cosa === 'muro' ? 2 : 3)
    else if (k === 'grado') { if (!['fuso', 'stati', 'libero'].includes(String(v))) throw new Errore('Grado sconosciuto'); if (v === 'fuso' && e.legame) throw new Errore('Un oggetto della storia non può essere «fuso»'); e.grado = v as ElementoLuogo['grado'] }
    else if (k === 'tipo' && e.cosa === 'oggetto') { const t = String(v); if (!(t in PEZZI)) throw new Errore('Pezzo sconosciuto'); e.tipo = t; e.w = PEZZI[t][0]; e.h = PEZZI[t][1]; e.tondo = !!PEZZI[t][2] }
    else if (k === 'tipo' && e.cosa === 'luce') { const t = String(v); if (!(t in LUCI)) throw new Errore('Luce sconosciuta'); e.tipo = t; e.raggio = LUCI[t] }
    else if (k === 'tipo' && e.cosa === 'stanza' && !TIPI_STANZA.includes(String(v))) throw new Errore('Tipo di stanza sconosciuto')
    else if (k === 'tipo' && e.cosa === 'porta' && !(String(v) in PORTE)) throw new Errore('Tipo di porta sconosciuto')
    else if (k === 'raggio' || k === 'cd' || k === 'spessore') e[k] = Math.max(0, num(v, k))
    else if (k === 'nascosto') e.nascosto = !!v
    else (e as unknown as Record<string, unknown>)[k] = typeof v === 'string' ? v : String(v ?? '')
  }
  tuo(e); if (e.origine === 'arredo') e.mano = true
}) })
simula({ nome: 'mappe.luogo.sposta', area: 'Mappe', descrizione: 'Sposta gli elementi scelti (una stanza porta con sé quello che contiene): diventano del master.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), el = scelti(S, o.ids), dx = metà(num(o.dx, 'dx')), dy = metà(num(o.dy, 'dy'))
  const muovi = new Set(el)
  for (const s of el.filter((e) => e.cosa === 'stanza')) for (const e of S.elementi) if (e.piano === s.piano && e.x != null && !muovi.has(e) && (e.cosa === 'porta' ? lati(s.punti!).some(([a, c]) => vicinoSegmento([e.x!, e.y!], a, c).d < .08) : dentro([e.x, e.y!], s.punti!))) muovi.add(e)
  for (const e of muovi) { trasforma(e, ([x, y]) => [x + dx, y + dy]); if (el.includes(e)) tuo(e) }
}) })
simula({ nome: 'mappe.luogo.togli', area: 'Mappe', descrizione: 'Toglie gli elementi scelti.', esegui: (b, d) => cambia(b, (S) => { const via = new Set(scelti(S, obj(d).ids)); S.elementi = S.elementi.filter((e) => !via.has(e)) }) })
simula({ nome: 'mappe.luogo.ruota', area: 'Mappe', descrizione: 'Ruota di 90° gli elementi scelti attorno al loro centro.', esegui: (b, d) => cambia(b, (S) => {
  const el = scelti(S, obj(d).ids), [cx, cy] = centro(el)
  for (const e of el) { trasforma(e, ([x, y]) => [cx - (y - cy), cy + (x - cx)]); if (e.rot != null) e.rot = (e.rot + 90) % 360; if (e.ang != null) e.ang = (e.ang + 90) % 180; tuo(e) }
}) })
simula({ nome: 'mappe.luogo.specchia', area: 'Mappe', descrizione: 'Specchia gli elementi scelti da sinistra a destra.', esegui: (b, d) => cambia(b, (S) => {
  const el = scelti(S, obj(d).ids), [cx] = centro(el)
  for (const e of el) { trasforma(e, ([x, y]) => [2 * cx - x, y]); if (e.rot != null) e.rot = (360 - e.rot) % 360; tuo(e) }
}) })
simula({ nome: 'mappe.luogo.duplica', area: 'Mappe', descrizione: 'Duplica gli elementi scelti, una casella più in là.', esegui: (b, d) => cambia(b, (S) => {
  return scelti(S, obj(d).ids).map((e) => {
    const n: ElementoLuogo = { ...structuredClone(e), id: nuovoId(S, e.cosa), auto: false, mano: true, legame: undefined, gruppo: undefined, origine: undefined }
    trasforma(n, ([x, y]) => [x + 1, y + 1]); S.elementi.push(n); return n.id
  })
}) })
simula({ nome: 'mappe.luogo.raggruppa', area: 'Mappe', descrizione: 'Raggruppa gli elementi scelti (si scelgono e si spostano insieme); con «separa» li divide.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), el = scelti(S, o.ids)
  if (o.separa) { for (const e of el) delete e.gruppo; return }
  if (el.length < 2) throw new Errore('Servono almeno due elementi')
  const g = nuovoId(S, 'gruppo'); for (const e of el) e.gruppo = g
}) })
simula({ nome: 'mappe.luogo.torna', area: 'Mappe', descrizione: 'Ridà un elemento al programma (↺): un pezzo dell\'arredo torna alla ricetta.', esegui: (b, d) => cambia(b, (S) => {
  const e = trova(S, obj(d).id)
  if (e.origine === 'arredo') S.elementi = S.elementi.filter((x) => x !== e)
  else { e.auto = true; e.mano = false }
}) })
simula({ nome: 'mappe.luogo.piano', area: 'Mappe', descrizione: 'Aggiunge un piano sopra (in cima) o un sotterraneo (in fondo).', esegui: (b, d) => cambia(b, (S) => {
  const su = obj(d).dove === 'su', id = nuovoId(S, 'piano')
  if (su) S.piani.unshift({ id, nome: S.piani.length > 2 ? 'Piano alto' : 'Primo piano' }); else S.piani.push({ id, nome: 'Sotterraneo' })
  return [id]
}) })

// ---------- arredo, resa, impostazioni ----------
simula({ nome: 'mappe.luogo.arreda', area: 'Mappe', descrizione: 'Il 🎲 dell\'Arredo: riarreda le stanze non fissate; quello che il master ha toccato resta.', esegui: (b) => cambia(b, () => {}) })
simula({ nome: 'mappe.luogo.fissa', area: 'Mappe', descrizione: "«Fissa l'arredo» di una stanza (diventa del master) o lo scioglie (torna automatico).", esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), s = trova(S, o.stanza)
  if (s.cosa !== 'stanza' || !(RICETTE[s.tipo ?? ''] ?? []).length) throw new Errore('Questa stanza non ha arredo')
  if (o.fissa) { s.fissa = true; for (const e of S.elementi) if (e.origine === 'arredo' && e.stanza === s.id) { e.auto = false; e.mano = true } }
  else { s.fissa = false; S.elementi = S.elementi.filter((e) => !(e.origine === 'arredo' && e.stanza === s.id)) }
}) })
simula({ nome: 'mappe.luogo.imposta', area: 'Mappe', descrizione: 'Profili a matrioska del luogo: stile (pavimenti di partenza), arredo (Spoglio, Comune, Ricco), controlli (leggero, severo).', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d)
  if (o.stile !== undefined) { const s = String(o.stile); if (!(s in STILI)) throw new Errore('Stile sconosciuto'); S.stile = s; for (const e of S.elementi) if (e.cosa === 'stanza' && !e.mano) delete e.pavimento }
  if (o.arredo !== undefined) { const a = num(o.arredo, "il profilo dell'arredo"); if (![0, 1, 2].includes(a)) throw new Errore('Profilo sconosciuto'); S.arredo = a }
  if (o.controlli !== undefined) { if (o.controlli !== 'leggero' && o.controlli !== 'severo') throw new Errore('Profilo sconosciuto'); S.controlli = o.controlli }
}) })
simula({ nome: 'mappe.luogo.componi', area: 'Mappe', descrizione: 'Il 🎲 della Resa: compone la resa dipinta (nel programma vero la fa il compositore, una volta sola).', esegui: (b) => cambia(b, (S) => { S.composta = true }) })

// ---------- richieste delle quest ----------
simula({ nome: 'mappe.luogo.richiesta.dove', area: 'Mappe', descrizione: 'Dice in quale stanza va una richiesta della quest dal «dove» vago.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), r = S.richieste.find((x) => x.id === o.id) ?? (() => { throw new Errore('Richiesta sconosciuta') })(), s = trova(S, o.stanza)
  if (s.cosa !== 'stanza') throw new Errore('Scegli una stanza')
  r.dove = s.nome || s.tipo || ''
}) })
simula({ nome: 'mappe.luogo.richiesta.correggi', area: 'Mappe', descrizione: "Corregge l'elemento come chiede la quest (per esempio la porta chiusa a chiave).", esegui: (b, d) => cambia(b, (S) => {
  const r = S.richieste.find((x) => x.id === obj(d).id) ?? (() => { throw new Errore('Richiesta sconosciuta') })(), st = statoRichiesta(S, r)
  if (st.stato !== 'incongrua' || !st.e || !r.chiede) throw new Errore('Niente da correggere')
  Object.assign(st.e, r.chiede); tuo(st.e); return [st.e.id]
}) })

// ---------- aggancio alla Zona ----------
simula({ nome: 'mappe.luogo.aggancio', area: 'Mappe', descrizione: 'Aggancia il luogo a un lotto della Zona (o lo stacca con lotto vuoto) e lo gira di 0, 90, 180 o 270 gradi.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d)
  if (o.lotto !== undefined) { if (o.lotto !== null && !LOTTI.some((l) => l.id === o.lotto)) throw new Errore('Lotto sconosciuto'); S.aggancio.lotto = o.lotto as string | null; if (o.lotto === null) S.aggancio.rot = 0 }
  if (o.rot !== undefined) { const r = num(o.rot, 'la rotazione'); if (![0, 90, 180, 270].includes(r)) throw new Errore('Si gira di 90° per volta'); S.aggancio.rot = r }
}) })
simula({ nome: 'mappe.luogo.aggancio.proponi', area: 'Mappe', descrizione: 'Il 🎲 dell\'Aggancio: propone il lotto della Zona della misura giusta, con la strada davanti all\'ingresso.', esegui: (b) => cambia(b, (S) => { S.aggancio.lotto = 'L2'; S.aggancio.rot = 0 }) })
simula({ nome: 'mappe.luogo.ingresso', area: 'Mappe', descrizione: 'Dice se una porta verso fuori è un innesto della strada della Zona.', esegui: (b, d) => cambia(b, (S) => {
  const o = obj(d), e = trova(S, o.id); if (e.cosa !== 'porta') throw new Errore('Solo le porte sono ingressi')
  S.aggancio.ingressi[e.id] = !!o.innesto
}) })

