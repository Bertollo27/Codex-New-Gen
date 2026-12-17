// IL SUONO ADESSO: la schermata Musica della pulsantiera del telecomando (Nico 17/12/2026, specs/013-suono-telecomando).
// Cosa suona, il clima che segue il direttore, la Mano del master (ritocco con durata, ↺ torna al programma), il
// silenzio di scena, il momento clou pronto e i tre strati del mixer.
// SIMULAZIONE: il direttore vero (cantiere direttore, F31) e la regia (F34-F35) la sostituiscono nel back.

import { simula, Errore, type Banco } from './catalogo.ts'
import type {
  ClimaAdesso, ColoreSuono, DoveRapido, DurataMano, FattoRapido, ParolaMood, QuandoRapido, SceltaMomento, StratoAdesso, SuonoAdesso, SuonoRapido,
} from '../../../moduli/suono/forme/adesso.ts'

const area = 'Suono'
const CHIAVE = 'suono-adesso'
const STRATI: StratoAdesso[] = ['orchestra', 'effetti', 'momenti']
const DURATE: DurataMano[] = ['solo-ora', 'fine-scena']
const SCELTE: SceltaMomento[] = ['fine-frase', 'subito', 'non-ora', 'rientra']
// dati di prova: una sera in taverna, con un momento clou che aspetta il master
const SPARTITO = 'Boccali alzati'
const iniziale = (): SuonoAdesso => ({
  suona: { nome: SPARTITO, strato: 'orchestra' }, clima: { umore: 60, tensione: 15 }, programma: { umore: 60, tensione: 15 },
  origine: 'programma', mano: null, silenzio: false, momento: { codice: 'm_0001', nome: 'Verso la breccia', stato: 'pronto' },
  strati: { orchestra: 70, effetti: 60, momenti: 85 },
})
const leggi = async (b: Banco) => (await b.leggi(CHIAVE) as SuonoAdesso | null) ?? iniziale()
const fatto = async (b: Banco, s: SuonoAdesso) => { await b.scrivi(CHIAVE, s); return s }
const oggetto = (x: unknown) => (x && typeof x === 'object' ? x : {}) as Record<string, unknown>
const tra = (x: unknown, min: number, max: number, base: number) => typeof x === 'number' && Number.isFinite(x) ? Math.round(Math.min(max, Math.max(min, x))) : base

simula({ nome: 'suono.adesso.leggi', area, descrizione: 'Cosa suona adesso, il clima, la Mano, il silenzio, il momento pronto e i tre strati', esegui: async (b) => leggi(b) })

simula({
  nome: 'suono.adesso.clima', area, descrizione: 'La Mano del master sposta umore (−100..100) e tensione (0-100); resta finché dura: { umore?, tensione? }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b)
    const c: ClimaAdesso = { umore: tra(x.umore, -100, 100, s.clima.umore), tensione: tra(x.tensione, 0, 100, s.clima.tensione) }
    s.clima = c; s.origine = 'mano'; s.mano = s.mano ?? { durata: 'fine-scena' }
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.adesso.mano', area, descrizione: 'Quanto dura il ritocco: solo ora, fine scena, o «tienilo» (il ritocco diventa il programma): { durata }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b)
    if (s.origine !== 'mano') throw new Errore('Non c\'è un ritocco della Mano')
    if (x.durata === 'tienilo') { s.programma = { ...s.clima }; s.origine = 'programma'; s.mano = null; return fatto(b, s) }
    if (!DURATE.includes(x.durata as DurataMano)) throw new Errore('Durata sconosciuta')
    s.mano = { durata: x.durata as DurataMano }
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.adesso.ritorna', area, descrizione: '↺ Torna al programma: il clima riprende quello automatico, sfumando',
  esegui: async (b) => { const s = await leggi(b); s.clima = { ...s.programma }; s.origine = 'programma'; s.mano = null; return fatto(b, s) },
})
simula({
  nome: 'suono.adesso.silenzio', area, descrizione: 'Silenzio di scena: tutto sfuma e tace finché non si riaccende: { acceso }',
  esegui: async (b, d) => {
    const s = await leggi(b); s.silenzio = !!oggetto(d).acceso
    s.suona = s.silenzio ? { nome: 'Silenzio di scena', strato: 'silenzio' } : s.momento?.stato === 'suona' ? { nome: s.momento.nome, strato: 'momento' } : { nome: SPARTITO, strato: 'orchestra' }
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.adesso.momento', area, descrizione: 'Il momento clou pronto: parte a fine frase o subito, si rimanda (non ora) o finisce col rientro: { scelta }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b), m = s.momento
    if (!SCELTE.includes(x.scelta as SceltaMomento)) throw new Errore('Scelta sconosciuta')
    if (!m) throw new Errore('Nessun momento pronto')
    if (x.scelta === 'non-ora') { if (m.stato === 'suona') throw new Errore('Il momento sta già suonando: usa il rientro'); s.momento = null }
    else if (x.scelta === 'rientra') { if (m.stato !== 'suona') throw new Errore('Il momento non sta suonando'); s.momento = null; if (!s.silenzio) s.suona = { nome: SPARTITO, strato: 'orchestra' } }
    else { m.stato = 'suona'; if (!s.silenzio) s.suona = { nome: m.nome, strato: 'momento' } }
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.adesso.strato', area, descrizione: 'Il volume di uno strato al volo, 0-100: { strato, livello }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b)
    if (!STRATI.includes(x.strato as StratoAdesso)) throw new Errore('Strato sconosciuto')
    s.strati[x.strato as StratoAdesso] = tra(x.livello, 0, 100, s.strati[x.strato as StratoAdesso])
    return fatto(b, s)
  },
})

// ---------- Officina: i tool rapidi (Nico 17/12/2026 11:35) ----------
// Al Tavolo il telecomando fa variazioni sul programma (sopra); in Officina porta tool rapidi che preparano il
// programma in due tocchi sull'entità in fuoco: abbina un effetto, mood e colore, prova d'ascolto, «Non va».

const CHIAVE_R = 'suono-rapido'
const MOOD: ParolaMood[] = ['mo_allegro', 'mo_sereno', 'mo_nostalgico', 'mo_teso', 'mo_minaccioso', 'mo_solenne', 'mo_misterioso', 'mo_festoso', 'mo_triste', 'mo_eroico']
const COLORI_R: ColoreSuono[] = ['rustico', 'naturale', 'sacro', 'arcano', 'marziale', 'nobile', 'cupo']
const ORE = ['alba', 'giorno', 'sera', 'notte'] as const
const METEO = ['sereno', 'pioggia', 'temporale'] as const
const inizialeR = (): SuonoRapido => ({
  fuoco: { codice: 'lu_0001', nome: 'I Lupi di Mare', tipo: 'taverna' },
  recenti: [{ codice: 'es-F0C1', nome: 'Fuoco del camino' }, { codice: 'es-F011', nome: 'Folla in taverna' }, { codice: 'es-P0R7', nome: 'Cardini che cigolano' }, { codice: 'es-C4M9', nome: 'Campana del porto' }],
  mood: { parole: ['mo_festoso'], colore: 'rustico' },
  prova: { ora: 'sera', meteo: 'sereno', pericolo: 0, umore: 60, tensione: 15 },
  fatti: [],
})
const leggiR = async (b: Banco) => (await b.leggi(CHIAVE_R) as SuonoRapido | null) ?? inizialeR()
const fattoR = async (b: Banco, s: SuonoRapido) => { await b.scrivi(CHIAVE_R, s); return s }
const segna = (s: SuonoRapido, tool: FattoRapido['tool'], testo: string, prima?: FattoRapido['prima']) => { s.fatti = [{ id: `f${Date.now().toString(36)}${s.fatti.length}`, tool, testo, ...(prima ? { prima } : {}) }, ...s.fatti].slice(0, 6) }

simula({ nome: 'suono.rapido.leggi', area, descrizione: 'I tool rapidi del suono in Officina: entità in fuoco, effetti recenti, mood, prova d\'ascolto, ultimi gesti', esegui: async (b) => leggiR(b) })
simula({
  nome: 'suono.rapido.abbina', area, descrizione: 'Abbina un effetto all\'entità in fuoco (solo lei o tutto il suo tipo), con il quando: crea la carta sonora: { effetto, dove, quando }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggiR(b), e = s.recenti.find((r) => r.codice === x.effetto)
    if (!e) throw new Errore('Scegli un effetto (o cercalo)')
    if (!['scheda', 'tipo'].includes(x.dove as DoveRapido)) throw new Errore('Dove: solo questa scheda o tutto il tipo')
    if (!['sempre', 'evento', 'intervalli'].includes(x.quando as QuandoRapido)) throw new Errore('Quando sconosciuto')
    segna(s, 'abbina', `${e.nome} → ${x.dove === 'tipo' ? `tutte le ${s.fuoco.tipo}` : s.fuoco.nome} · ${x.quando}`)
    return fattoR(b, s)
  },
})
simula({
  nome: 'suono.rapido.mood', area, descrizione: 'Mood dell\'entità in fuoco: al massimo 2 parole del vocabolario chiuso e un colore: { parole, colore }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggiR(b)
    const parole = (Array.isArray(x.parole) ? x.parole : []).filter((p): p is ParolaMood => MOOD.includes(p as ParolaMood))
    if (parole.length > 2) throw new Errore('Al massimo due parole')
    const colore = x.colore == null ? null : COLORI_R.includes(x.colore as ColoreSuono) ? x.colore as ColoreSuono : null
    const prima = s.mood
    s.mood = { parole, colore }
    segna(s, 'mood', `${s.fuoco.nome}: ${parole.join(', ') || 'nessuna parola'}${colore ? ` · ${colore}` : ''}`, prima)
    return fattoR(b, s)
  },
})
simula({
  nome: 'suono.rapido.prova', area, descrizione: 'Prova d\'ascolto: come suonerebbe l\'entità in fuoco a quell\'ora, con quel meteo e quel pericolo (0-100): { ora?, meteo?, pericolo? }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggiR(b), p = s.prova
    if (ORE.includes(x.ora as typeof ORE[number])) p.ora = x.ora as typeof ORE[number]
    if (METEO.includes(x.meteo as typeof METEO[number])) p.meteo = x.meteo as typeof METEO[number]
    p.pericolo = tra(x.pericolo, 0, 100, p.pericolo)
    // conti di prova: il mood dà la base, ora e meteo sono solo sfumature, il pericolo pesa di più
    const base = s.mood.parole.includes('mo_festoso') || s.mood.parole.includes('mo_allegro') ? 60 : s.mood.parole.some((w) => ['mo_teso', 'mo_minaccioso', 'mo_triste'].includes(w)) ? -40 : 20
    p.umore = tra(base - (p.ora === 'notte' ? 10 : 0) - (p.meteo === 'temporale' ? 15 : p.meteo === 'pioggia' ? 5 : 0) - p.pericolo * .8, -100, 100, 0)
    p.tensione = tra(10 + (p.ora === 'notte' ? 10 : 0) + (p.meteo === 'temporale' ? 15 : 0) + p.pericolo * .8, 0, 100, 0)
    return fattoR(b, s)
  },
})
simula({
  nome: 'suono.rapido.nonva', area, descrizione: '«Non va» su un suono: finisce nella coda di revisione con il motivo: { cosa, motivo }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggiR(b)
    if (typeof x.cosa !== 'string' || !x.cosa) throw new Errore('Cosa non va?')
    segna(s, 'nonva', `Non va: ${x.cosa.slice(0, 40)}${typeof x.motivo === 'string' && x.motivo ? ` (${x.motivo.slice(0, 40)})` : ''}`)
    return fattoR(b, s)
  },
})
simula({
  nome: 'suono.rapido.annulla', area, descrizione: 'Annulla un gesto dei tool rapidi: { id }',
  esegui: async (b, d) => {
    const s = await leggiR(b), f = s.fatti.find((x) => x.id === oggetto(d).id)
    if (!f) throw new Errore('Gesto sconosciuto')
    if (f.prima) s.mood = f.prima // il mood torna com'era; carte e «Non va» spariscono con la loro riga
    s.fatti = s.fatti.filter((x) => x.id !== f.id)
    return fattoR(b, s)
  },
})
