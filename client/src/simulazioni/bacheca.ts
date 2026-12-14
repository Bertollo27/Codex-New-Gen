// La BACHECA (demo «Bacheca delle schede» e tool a bolle, approvati da Nico il 14/12/2026): l'ambiente delle schede intere.
// Segue il fuoco e tiene PRONTA la scheda corrente senza aprirla; la apre sopra di sé quando la chiedi; tiene il REGISTRO
// delle schede aperte e lo riordina da sola con una regola unica di fascia (vicinanza a QUESTO e a QUI, minuti senza
// tocchi, cosa ci hai fatto): Tenute · Adesso · Di recente · Dormienti (a mazzetti per filo) · Uscite.
// Non si riordina mentre la guardi; ogni mossa automatica lascia una riga e si può annullare.
// Il tempo e la scena qui sono di prova (⏩ 20 minuti, Cambia scena, Fine sessione): li daranno i motori veri.
// SIMULAZIONE: va nel back quando Nico approva la pagina.

import { simula, Errore, type Banco } from './catalogo.ts'
import { foglieDi, LEGAMI, PER_ID, PERCORSI, mondoBolle } from './bolle.ts'
import type { Bacheca, CartaBacheca, CartaPrep, FamigliaBolla, Fascia, Preparazione, ProfiloPulizia, Scheda } from '../../../condiviso/tipi.ts'

type Carta = { id: string; tocco: number; int: number; pin: boolean; scritto: boolean; sez: string | null; f?: Fascia }
// la scheda aperta sopra la Bacheca: quella del Tavolo sta nello Stato, quella dell'Officina in «off»
type Aperta = { aperta: string | null; sez: string | null; pila: string[] }
type Stato = Aperta & {
  carte: Record<string, Carta>; ora: number; scena: number; prof: ProfiloPulizia; uscite: { id: string; ora: number }[]
  mosse: string[]; storia: string[]; fissati: string[]; guardo: boolean; attesa: string | null
  off: Aperta; prep: { tolte: string[]; aggiunte: string[] } // Officina: la scheda aperta e i ritocchi alla scaletta
}
// soglie in minuti: Di recente, Dormiente, massimo di dormienti (matrioska: stesse regole, soglie diverse)
const PROFILI: Record<ProfiloPulizia, { nome: string; rec: number; dorm: number; max: number }> = {
  spento: { nome: 'Spenta', rec: 1e9, dorm: 1e9, max: 1e9 }, leggero: { nome: 'Leggera', rec: 60, dorm: 240, max: 40 },
  ordinato: { nome: 'Ordinata', rec: 30, dorm: 120, max: 12 }, stretto: { nome: 'Stretta', rec: 15, dorm: 45, max: 5 },
}
const SCENE = ['l-a1', 'l-a2', 'l-a3'] // i luoghi della scena, in ordine (di prova)
const TIPO: Record<FamigliaBolla, string> = { png: 'PNG', pg: 'PG', quest: 'Quest', ogg: 'Oggetto', luogo: 'Luogo' }
const NOMI: Record<Fascia | 'uscita', string> = { tenute: 'Tenute', adesso: 'Adesso', recenti: 'Di recente', dormienti: 'Dormienti', uscita: 'Uscite' }
const nome = (id: string) => PER_ID.get(id)?.nome ?? id
// schede già in bacheca all'avvio: minuti dall'ultimo tocco, interazioni, scritta
const AVVIO: [string, number, number, boolean][] = [['l-a2', -5, 2, false], ['pg-1', -8, 1, false], ['q-1', -25, 3, false], ['png-3', -70, 0, false], ['o-1', -20, 2, true], ['png-4', -140, 0, false], ['png-2', -10, 1, false], ['l-a3', -95, 1, false]]
function nuovo(): Stato {
  const carte: Record<string, Carta> = {}
  for (const [id, tocco, int, scritto] of AVVIO) carte[id] = { id, tocco, int, pin: id === 'q-1', scritto, sez: null }
  return { carte, ora: 0, scena: 0, prof: 'ordinato', uscite: [], mosse: [], storia: [], aperta: null, sez: null, pila: [], fissati: [], guardo: false, attesa: null,
    off: { aperta: null, sez: null, pila: [] }, prep: { tolte: [], aggiunte: [] } }
}
const leggi = async (b: Banco): Promise<Stato> => ({ ...nuovo(), ...((await b.leggi('bacheca')) as Stato | null) })
const fuocoDi = async (b: Banco) => ((await b.leggi('fuoco')) as { id: string | null } | null)?.id ?? null

const qui = (s: Stato) => SCENE[s.scena]
const legati = (id: string) => LEGAMI.filter((l) => l.a === id || l.b === id).map((l) => l.a === id ? l.b : l.a)
const orario = (o: number) => { const t = 21 * 60 + 15 + o; return `${String(Math.floor(t / 60) % 24).padStart(2, '0')}:${String(t % 60).padStart(2, '0')}` }
const questDi = (id: string) => { const e = PER_ID.get(id)!; if (e.f === 'quest') return null; return legati(id).find((x) => PER_ID.get(x)?.f === 'quest') ?? Object.keys(PERCORSI).find((q) => PERCORSI[q].includes(id)) ?? null }
/** Il filo di una dormiente, per i mazzetti: prima la quest, poi il luogo, poi il tipo. */
function filo(id: string) {
  const e = PER_ID.get(id)!, q = questDi(id)
  if (e.f === 'quest') return 'Quest · ' + e.nome
  if (q) return 'Quest · ' + nome(q)
  if (e.dentro) return 'Luogo · ' + nome(e.dentro)
  return TIPO[e.f]
}
/** Quanto è vicina a QUESTO (il fuoco) e a QUI (la scena): 3 è il fuoco o la scena, 2 le loro cose, 0 lontana. */
function vicino(s: Stato, f: string | null, id: string) {
  const e = PER_ID.get(id)!, q = qui(s)
  if (id === f || id === q) return 3
  if (e.dentro === q || PER_ID.get(q)?.dentro === id) return 2
  if (f && (legati(f).includes(id) || e.dentro === f)) return 2
  return 0
}
function fascia(s: Stato, f: string | null, c: Carta): Fascia | 'uscita' {
  const p = PROFILI[s.prof], eta = s.ora - c.tocco
  if (c.pin) return 'tenute'
  if (s.prof !== 'spento' && vicino(s, f, c.id) >= 2 && eta < p.dorm) return 'adesso'
  const k = c.int === 0 && !c.scritto ? 0.5 : 1 // di passaggio: aperta e chiusa senza fare nulla, dorme in metà tempo
  if (eta < p.rec * k) return s.prof === 'spento' ? 'recenti' : vicino(s, f, c.id) ? 'adesso' : 'recenti'
  if (eta < p.dorm * k || c.scritto) return 'dormienti'
  return 'uscita'
}
const istantanea = (s: Stato) => JSON.stringify({ carte: s.carte, uscite: s.uscite })

/** La pulizia: si applica solo quando non stai guardando la Bacheca (se la guardi, aspetta). */
function pulisci(s: Stato, f: string | null, motivo: string) {
  if (s.guardo) { s.attesa = motivo; return }
  const prima = istantanea(s), m: string[] = []
  for (const c of Object.values(s.carte)) {
    const fa = fascia(s, f, c)
    if (fa === 'uscita') { m.push(`${nome(c.id)} è uscita (resta nella cronologia)`); s.uscite.unshift({ id: c.id, ora: s.ora }); delete s.carte[c.id] }
    else { if (c.f && c.f !== fa) m.push(`${nome(c.id)}: ${NOMI[c.f]} → ${NOMI[fa]}`); c.f = fa }
  }
  const dorm = Object.values(s.carte).filter((c) => c.f === 'dormienti').sort((a, b) => (a.int - b.int) || (a.tocco - b.tocco))
  for (let i = 0; dorm.length - i > PROFILI[s.prof].max && i < dorm.length; i++) {
    const c = dorm[i]
    if (c.scritto) continue
    m.push(`${nome(c.id)} è uscita (troppe dormienti, era la più leggera)`); s.uscite.unshift({ id: c.id, ora: s.ora }); delete s.carte[c.id]
  }
  if (m.length) { s.storia.push(prima); s.mosse.unshift(`${orario(s.ora)} · ${motivo}: ${m.join('; ')}`) }
  s.attesa = null
}
function tocca(s: Stato, id: string, int: boolean) {
  const c = s.carte[id] ??= { id, tocco: s.ora, int: 0, pin: false, scritto: false, sez: null }
  c.tocco = s.ora
  if (int) c.int++
}

async function vista(b: Banco, s: Stato): Promise<Bacheca> {
  const f = await fuocoDi(b)
  await b.scrivi('bacheca', s)
  const carta = (c: Carta): CartaBacheca => {
    const e = PER_ID.get(c.id)!
    return { id: c.id, nome: e.nome, f: e.f, tipo: TIPO[e.f], stato: e.stato ?? '', pin: c.pin, scritta: c.scritto, passaggio: c.int === 0,
      fa: s.ora - c.tocco <= 0 ? 'adesso' : `${s.ora - c.tocco} min fa`, ...(c.sez ? { riapre: c.sez } : {}) }
  }
  const per: Record<Fascia, Carta[]> = { tenute: [], adesso: [], recenti: [], dormienti: [] }
  for (const c of Object.values(s.carte)) { const fa = c.f ?? fascia(s, f, c); per[fa === 'uscita' ? 'dormienti' : fa].push(c) }
  per.adesso.sort((a, c) => vicino(s, f, c.id) - vicino(s, f, a.id) || c.tocco - a.tocco)
  per.recenti.sort((a, c) => c.tocco - a.tocco)
  const mazzetti: Record<string, CartaBacheca[]> = {}
  for (const c of per.dormienti) (mazzetti[filo(c.id)] ??= []).push(carta(c))
  const fe = f ? PER_ID.get(f) : undefined
  return {
    pronta: fe ? { id: fe.id, nome: fe.nome, f: fe.f, giaDentro: !!s.carte[fe.id] } : null,
    scena: nome(qui(s)), ora: orario(s.ora), profilo: s.prof, profili: Object.entries(PROFILI).map(([id, p]) => ({ id: id as ProfiloPulizia, nome: p.nome })),
    fissati: s.fissati.map((k) => {
      const [e, pk, v] = k.split('.')
      return { id: k, f: PER_ID.get(e)?.f ?? 'png', nome: [nome(e), pk, v].filter(Boolean).join(' › ') }
    }),
    tenute: per.tenute.map(carta), adesso: per.adesso.map(carta), recenti: per.recenti.map(carta),
    dormienti: Object.entries(mazzetti).map(([filo, carte]) => ({ filo, carte })),
    uscite: s.uscite.map((u) => ({ id: u.id, nome: nome(u.id), ora: orario(u.ora) })),
    mosse: s.mosse.slice(0, 6), annullabile: s.storia.length > 0, attesa: s.attesa,
    aperta: s.aperta, sezione: s.sez, pila: s.pila.length,
  }
}

const idValido = (x: unknown) => { const id = String(x ?? ''); if (!PER_ID.has(id)) throw new Errore('Scheda sconosciuta'); return id }
const ambiente = (x: unknown) => ((x ?? {}) as Record<string, unknown>).ambiente === 'officina' ? 'officina' as const : 'tavolo' as const
/** La scheda aperta dell'ambiente: in Officina si prepara e basta (niente registro, niente pulizia). */
const apertaDi = (s: Stato, d: unknown): [Aperta, boolean] => ambiente(d) === 'officina' ? [s.off, true] : [s, false]

simula({ nome: 'bacheca.leggi', area: 'Bacheca', descrizione: 'La Bacheca: la scheda pronta, le fasce, i fissati, le uscite e il registro delle mosse',
  esegui: async (b) => { const s = await leggi(b); pulisci(s, await fuocoDi(b), 'il focus è cambiato'); return vista(b, s) } })

simula({
  nome: 'bacheca.apri', area: 'Bacheca', descrizione: 'Apre una scheda sopra la Bacheca (alla sua sezione, se data); da un collegato la precedente si ritrova con ←',
  esegui: async (b, d) => {
    const o = (d ?? {}) as Record<string, unknown>, id = idValido(o.id), s = await leggi(b), [a, off] = apertaDi(s, d)
    if (o.collegato === true && a.aperta) a.pila.push(a.aperta); else if (o.collegato !== true) a.pila = []
    if (!off) { if (s.aperta && s.carte[s.aperta]) s.carte[s.aperta].sez = s.sez; tocca(s, id, false) }
    a.aperta = id; a.sez = typeof o.sezione === 'string' && o.sezione.startsWith(id + '.') ? o.sezione : null
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.sezione', area: 'Bacheca', descrizione: 'Nella scheda aperta passa a una sezione (vuota = la pagina generale)',
  esegui: async (b, d) => {
    const s = await leggi(b), [a, off] = apertaDi(s, d), z = String((d as Record<string, unknown>)?.sezione ?? '')
    if (!a.aperta) throw new Errore('Nessuna scheda aperta')
    a.sez = z && z.startsWith(a.aperta + '.') ? z : null
    if (!off && s.carte[a.aperta]) s.carte[a.aperta].int++
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.chiudi', area: 'Bacheca', descrizione: 'Chiude la scheda aperta: la carta si posa nel registro',
  esegui: async (b, d) => {
    const s = await leggi(b), [a, off] = apertaDi(s, d)
    if (!off && s.aperta && s.carte[s.aperta]) s.carte[s.aperta].sez = s.sez
    a.aperta = null; a.sez = null; a.pila = []
    if (!off) pulisci(s, await fuocoDi(b), 'scheda chiusa')
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.indietro', area: 'Bacheca', descrizione: 'Torna alla scheda di prima nella catena dei collegati (o la chiude)',
  esegui: async (b, d) => {
    const s = await leggi(b), [a, off] = apertaDi(s, d)
    if (off) { a.aperta = a.pila.pop() ?? null; a.sez = null }
    else if (!s.pila.length) { s.aperta = null; s.sez = null; pulisci(s, await fuocoDi(b), 'scheda chiusa') }
    else { if (s.aperta && s.carte[s.aperta]) s.carte[s.aperta].sez = s.sez; s.aperta = s.pila.pop()!; s.sez = s.carte[s.aperta]?.sez ?? null }
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.tieni', area: 'Bacheca', descrizione: 'Tiene una scheda (📌): non dorme e non esce mai; di nuovo, torna a seguire le regole',
  esegui: async (b, d) => {
    const id = idValido((d as Record<string, unknown>)?.id), s = await leggi(b), f = await fuocoDi(b)
    tocca(s, id, true)
    const c = s.carte[id]; c.pin = !c.pin; const fa = fascia(s, f, c); c.f = fa === 'uscita' ? 'dormienti' : fa
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.fissa', area: 'Bacheca', descrizione: 'Fissa (📌) una foglia o una voce: la riprendi al volo da Mappa e Glifo',
  esegui: async (b, d) => {
    const k = String((d as Record<string, unknown>)?.voce ?? '')
    if (!PER_ID.has(k.split('.')[0]) || k.split('.').length < 2) throw new Errore('Voce sconosciuta')
    const s = await leggi(b)
    s.fissati = s.fissati.includes(k) ? s.fissati.filter((x) => x !== k) : [...s.fissati, k]
    if (s.aperta && s.carte[s.aperta]) s.carte[s.aperta].int++
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.scritto', area: 'Bacheca', descrizione: 'Segna che nella scheda hai scritto: al Tavolo non esce mai da sola',
  esegui: async (b, d) => {
    const id = idValido((d as Record<string, unknown>)?.id), s = await leggi(b)
    if (!apertaDi(s, d)[1]) { tocca(s, id, true); s.carte[id].scritto = true } // in Officina il registro non si tocca
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.guardo', area: 'Bacheca', descrizione: 'Stai guardando la Bacheca (non si riordina) o no (riordina quello che aspettava)',
  esegui: async (b, d) => {
    const s = await leggi(b)
    s.guardo = (d as Record<string, unknown>)?.si === true
    if (!s.guardo && s.attesa) pulisci(s, await fuocoDi(b), s.attesa)
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.pulizia', area: 'Bacheca', descrizione: 'Sceglie il profilo di pulizia (Spenta, Leggera, Ordinata, Stretta)',
  esegui: async (b, d) => {
    const p = String((d as Record<string, unknown>)?.profilo ?? '') as ProfiloPulizia
    if (!PROFILI[p]) throw new Errore('Profilo sconosciuto')
    const s = await leggi(b); s.prof = p
    const g = s.guardo; s.guardo = false; pulisci(s, await fuocoDi(b), 'pulizia ' + PROFILI[p].nome); s.guardo = g
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.tempo', area: 'Bacheca', descrizione: 'Prova del tempo: passano 20 minuti',
  esegui: async (b) => { const s = await leggi(b); s.ora += 20; pulisci(s, await fuocoDi(b), 'passati 20 minuti'); return vista(b, s) },
})

simula({
  nome: 'bacheca.scena', area: 'Bacheca', descrizione: 'Prova della scena: si passa al luogo dopo (le sue schede salgono in Adesso)',
  esegui: async (b) => {
    const s = await leggi(b); s.scena = (s.scena + 1) % SCENE.length; s.ora += 10
    const g = s.guardo; s.guardo = false; pulisci(s, await fuocoDi(b), 'scena cambiata: ' + nome(qui(s))); s.guardo = g
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.fine', area: 'Bacheca', descrizione: 'Fine sessione: escono le schede di passaggio, le altre dormono, le tenute restano',
  esegui: async (b) => {
    const s = await leggi(b), f = await fuocoDi(b), prima = istantanea(s), via: string[] = []
    for (const c of Object.values(s.carte)) {
      if (!c.pin && !c.scritto && c.int === 0) { via.push(nome(c.id)); s.uscite.unshift({ id: c.id, ora: s.ora }); delete s.carte[c.id] }
      else if (!c.pin) c.tocco = Math.min(c.tocco, s.ora - PROFILI[s.prof].rec)
    }
    s.storia.push(prima); s.mosse.unshift(`${orario(s.ora)} · fine sessione: escono quelle di passaggio (${via.join(', ') || 'nessuna'}); le altre dormono, le tenute restano`)
    for (const c of Object.values(s.carte)) { const fa = fascia(s, f, c); c.f = fa === 'uscita' ? 'dormienti' : fa }
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.annulla', area: 'Bacheca', descrizione: 'Annulla l\'ultima mossa automatica della Bacheca',
  esegui: async (b) => {
    const s = await leggi(b), p = s.storia.pop()
    if (!p) throw new Errore('Niente da annullare')
    const o = JSON.parse(p) as Pick<Stato, 'carte' | 'uscite'>; s.carte = o.carte; s.uscite = o.uscite
    s.mosse.unshift(`${orario(s.ora)} · annullata l'ultima mossa automatica`)
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.rimetti', area: 'Bacheca', descrizione: 'Riapre una scheda uscita dalla cronologia',
  esegui: async (b, d) => {
    const id = idValido((d as Record<string, unknown>)?.id), s = await leggi(b)
    s.uscite = s.uscite.filter((u) => u.id !== id); tocca(s, id, false); s.aperta = id; s.sez = null; s.pila = []
    return vista(b, s)
  },
})

simula({
  nome: 'bacheca.scheda', area: 'Bacheca', descrizione: 'La scheda intera aperta: tutte le foglie (anche quelle che adesso non sono petali) e i collegati',
  esegui: async (b, d) => {
    const s = await leggi(b), [a, off] = apertaDi(s, d)
    if (!a.aperta) return null
    const e = PER_ID.get(a.aperta)!
    const foglie = (await foglieDi(b, e.id, { ambiente: ambiente(d), momento: 'esplorazione', schermata: 'bacheca' })).sort((a, c) => a.nasce === c.nasce ? 0 : a.nasce ? -1 : 1)
    return { id: e.id, nome: e.nome, f: e.f, tipo: TIPO[e.f], stato: e.stato ?? '', tenuta: off ? null : !!s.carte[e.id]?.pin, sezione: a.sez, indietro: a.pila.length > 0,
      foglie, fissati: s.fissati, collegati: legati(e.id).map((x) => ({ id: x, nome: nome(x), f: PER_ID.get(x)!.f })) } satisfies Scheda
  },
})

// ---------- Officina: la Bacheca prepara la prossima sessione (la scaletta) ----------
// La scaletta nasce da dove sono i PG, dalle quest accese e dal calendario; il master toglie, aggiunge e completa.
// In preparazione la pulizia è ferma: niente dorme e niente esce. «Porta al tavolo» precarica la Bacheca del Tavolo.

const NOMI_GRUPPI = {
  apertura: ['Apertura', 'dove sono i PG adesso e chi c\'è'], probabili: ['Probabili', 'i prossimi passi delle quest accese e i loro posti'],
  arrivo: ['In arrivo', 'gli eventi che cadono nel tempo della sessione'], riserva: ['Di riserva', 'aggiunte da te, per sicurezza'],
} as const
type Gruppo = keyof typeof NOMI_GRUPPI

function scaletta(s: Stato): Record<Gruppo, string[]> {
  const bolle = mondoBolle().bolle, visti = new Set<string>(), via = new Set(s.prep.tolte)
  const prendi = (ids: string[]) => ids.filter((id) => !via.has(id) && PER_ID.get(id)!.f !== 'pg' && !visti.has(id) && visti.add(id))
  const luoghi = [...new Set(bolle.filter((x) => x.f === 'pg' && x.dentro).map((x) => x.dentro!))]
  const apertura = prendi([...luoghi, ...bolle.filter((x) => luoghi.includes(x.dentro ?? '') && x.f !== 'quest').map((x) => x.id)])
  const accese = bolle.filter((x) => x.f === 'quest' && x.stato?.startsWith('accesa')).map((x) => x.id)
  const probabili = prendi(accese.flatMap((q) => [q, ...legati(q), ...(PERCORSI[q] ?? [])]))
  return { apertura, probabili, arrivo: [], riserva: prendi(s.prep.aggiunte) }
}

async function cartaPrep(b: Banco, id: string): Promise<CartaPrep> {
  const e = PER_ID.get(id)!
  const foglie = await foglieDi(b, id, { ambiente: 'officina', momento: 'esplorazione', schermata: 'bacheca' })
  return { id, nome: e.nome, f: e.f, tipo: TIPO[e.f], stato: e.stato ?? '',
    manca: foglie.filter((f) => !f.voci && !f.testo.trim()).map((f) => ({ sezione: f.id, nome: f.nome })) }
}

async function preparazione(b: Banco, s: Stato): Promise<Preparazione> {
  await b.scrivi('bacheca', s)
  const g = scaletta(s), dentro = new Set(Object.values(g).flat())
  const gruppi = await Promise.all((Object.keys(NOMI_GRUPPI) as Gruppo[]).map(async (k) =>
    ({ id: k, nome: NOMI_GRUPPI[k][0], spiega: NOMI_GRUPPI[k][1], carte: await Promise.all(g[k].map((id) => cartaPrep(b, id))) })))
  const carte = gruppi.flatMap((x) => x.carte)
  return {
    gruppi, totale: carte.length, pronte: carte.filter((c) => !c.manca.length).length,
    fuori: mondoBolle().bolle.filter((x) => x.f !== 'pg' && !dentro.has(x.id)).map((x) => ({ id: x.id, nome: x.nome, f: x.f })),
    aperta: s.off.aperta, sezione: s.off.sez, pila: s.off.pila.length,
  }
}

simula({ nome: 'preparazione.leggi', area: 'Bacheca', descrizione: 'Officina: la scaletta della prossima sessione (Apertura, Probabili, In arrivo, Di riserva) con cosa manca a ogni scheda',
  esegui: async (b) => preparazione(b, await leggi(b)) })

simula({
  nome: 'preparazione.togli', area: 'Bacheca', descrizione: 'Officina: toglie una scheda dalla scaletta',
  esegui: async (b, d) => {
    const id = idValido((d as Record<string, unknown>)?.id), s = await leggi(b)
    s.prep.aggiunte = s.prep.aggiunte.filter((x) => x !== id); if (!s.prep.tolte.includes(id)) s.prep.tolte.push(id)
    return preparazione(b, s)
  },
})

simula({
  nome: 'preparazione.aggiungi', area: 'Bacheca', descrizione: 'Officina: aggiunge una scheda alla scaletta, Di riserva',
  esegui: async (b, d) => {
    const id = idValido((d as Record<string, unknown>)?.id), s = await leggi(b)
    if (PER_ID.get(id)!.f === 'pg') throw new Errore('I PG ci sono sempre: non si aggiungono alla scaletta')
    s.prep.tolte = s.prep.tolte.filter((x) => x !== id); if (!s.prep.aggiunte.includes(id)) s.prep.aggiunte.push(id)
    return preparazione(b, s)
  },
})

simula({
  nome: 'preparazione.porta', area: 'Bacheca', descrizione: 'Porta al tavolo: la Bacheca del Tavolo riparte dalla scaletta, già precaricata (Probabili tenute, Apertura in Adesso)',
  esegui: async (b) => {
    const s = await leggi(b), f = await fuocoDi(b), g = scaletta(s), prima = istantanea(s)
    const qui = SCENE.indexOf(g.apertura.find((id) => PER_ID.get(id)!.f === 'luogo') ?? '')
    if (qui >= 0) s.scena = qui
    for (const [k, ids] of Object.entries(g) as [Gruppo, string[]][]) for (const id of ids) {
      tocca(s, id, false); const c = s.carte[id]; c.int = Math.max(c.int, 1)
      if (k === 'probabili') c.pin = true
    }
    for (const c of Object.values(s.carte)) { const fa = fascia(s, f, c); c.f = fa === 'uscita' ? 'dormienti' : fa }
    s.storia.push(prima)
    s.mosse.unshift(`${orario(s.ora)} · portata al tavolo la scaletta: le Probabili diventano Tenute, l'Apertura va in Adesso, tutte già precaricate`)
    return vista(b, s)
  },
})
