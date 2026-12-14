// Il TOOL A BOLLE (approvato da Nico il 14/12/2026, demo «Bolle e petali in Mappa e Glifo»): le stesse bolle con gli
// stessi petali nella Mappa (la scena), nel Glifo (le interconnessioni) e nella Bacheca (le schede), con un fuoco solo.
// Qui sta la parte che deciderà il server: il mondo da disegnare, la RICETTA dei petali (quali nascono, in che ordine,
// secondo ambiente, momento e schermata), lo stato delle voci (attiva, vicina, riserva) e il FUOCO comune.
// Il mondo è NEUTRO, generato qui per provare il tool: niente dal Codex di prima (Nico 14/12/2026).
// SIMULAZIONE: va nel back quando Nico approva la pagina.

import { simula, Errore, type Banco } from './catalogo.ts'
import type { Bolla, ContestoPetali, FamigliaBolla, Foglia, Fuoco, LegameBolle, MondoBolle, Petalo, StatoVoce, VocePetalo } from '../../../condiviso/tipi.ts'

// ---------- il mondo neutro: un luogo grande con tre luoghi dentro, due PG, quattro PNG, due quest, due oggetti ----------
// mappa: posizioni e aree in METRI su una scena di 100 × 70 m; glifo: posto nella tela delle bolle (1000 × 700)
const BOLLE: Bolla[] = [
  { id: 'l-a', nome: 'Luogo A', f: 'luogo', dentro: null, stato: 'sera', mappa: { x: 6, y: 4, w: 88, h: 62 }, glifo: { x: 500, y: 370, r: 330 } },
  { id: 'l-a1', nome: 'Luogo A1', f: 'luogo', dentro: 'l-a', stato: 'nebbia leggera', mappa: { x: 15, y: 40, w: 39, h: 15 }, glifo: { x: 360, y: 430, r: 165 } },
  { id: 'l-a2', nome: 'Luogo A2', f: 'luogo', dentro: 'l-a', stato: 'affollato', mappa: { x: 56, y: 9, w: 23, h: 16 }, glifo: { x: 650, y: 210, r: 110 } },
  { id: 'l-a3', nome: 'Luogo A3', f: 'luogo', dentro: 'l-a', stato: 'chiuso', mappa: { x: 62, y: 38, w: 21, h: 15 }, glifo: { x: 690, y: 500, r: 110 } },
  { id: 'pg-1', nome: 'PG 1', f: 'pg', dentro: 'l-a1', stato: 'nascosto', mappa: { x: 30, y: 47 }, glifo: { x: 300, y: 460 } },
  { id: 'pg-2', nome: 'PG 2', f: 'pg', dentro: 'l-a1', stato: 'in vista', mappa: { x: 34.5, y: 49.5 }, glifo: { x: 350, y: 520 } },
  { id: 'png-1', nome: 'PNG 1', f: 'png', dentro: 'l-a1', stato: 'nervoso', mappa: { x: 42, y: 45 }, glifo: { x: 420, y: 400 } },
  { id: 'png-2', nome: 'PNG 2', f: 'png', dentro: 'l-a1', stato: 'di fretta', mappa: { x: 23, y: 50 }, glifo: { x: 280, y: 370 } },
  { id: 'q-1', nome: 'Quest 1', f: 'quest', dentro: 'l-a1', stato: 'accesa · tappa 2 di 4', mappa: null, glifo: { x: 440, y: 500 } },
  { id: 'png-3', nome: 'PNG 3', f: 'png', dentro: 'l-a2', stato: 'al bancone', mappa: { x: 66, y: 17 }, glifo: { x: 640, y: 220 } },
  { id: 'o-1', nome: 'Oggetto 1', f: 'ogg', dentro: 'l-a3', stato: 'sigillato', mappa: { x: 74, y: 44 }, glifo: { x: 720, y: 520 } },
  { id: 'png-4', nome: 'PNG 4', f: 'png', dentro: 'l-a3', stato: 'di ronda', mappa: { x: 68, y: 49 }, glifo: { x: 660, y: 470 } },
]
const TIPI_LEGAME = [
  { id: 'quest', nome: 'Quest', colore: '#a8322b' }, { id: 'lavoro', nome: 'Lavoro', colore: '#5b6b7a' },
  { id: 'alleanza', nome: 'Alleanza', colore: '#2f5d3a' }, { id: 'famiglia', nome: 'Famiglia', colore: '#8e2f22' },
  { id: 'ostilita', nome: 'Ostilità', colore: '#111111' },
]
// grado d'importanza: 1 minore · 2 utile · 3 importante (sulla Mappa passano solo sopra la soglia o coi filtri)
export const LEGAMI: LegameBolle[] = [
  { a: 'png-1', b: 'q-1', grado: 3, tipo: 'quest' }, { a: 'png-2', b: 'q-1', grado: 3, tipo: 'quest' }, { a: 'png-1', b: 'png-2', grado: 2, tipo: 'lavoro' },
  { a: 'pg-1', b: 'pg-2', grado: 1, tipo: 'alleanza' }, { a: 'q-1', b: 'o-1', grado: 3, tipo: 'quest' }, { a: 'png-3', b: 'png-1', grado: 1, tipo: 'famiglia' },
  { a: 'png-4', b: 'o-1', grado: 2, tipo: 'lavoro' }, { a: 'pg-1', b: 'png-1', grado: 2, tipo: 'ostilita' },
]
const CATEGORIE: MondoBolle['categorie'] = [
  { id: 'pg', nome: 'PG', colore: '#2f7d4f' }, { id: 'png', nome: 'PNG', colore: '#7a5236' }, { id: 'quest', nome: 'Quest', colore: '#a8322b' },
  { id: 'ogg', nome: 'Oggetti', colore: '#6b4a8f' }, { id: 'luogo', nome: 'Luoghi', colore: '#41556b' },
]
// il carattere di ogni tipo: piccole differenze di comportamento della sua bolla
const CARATTERE: Record<FamigliaBolla, string> = {
  png: 'Si sposta con le sue abitudini; i petali di dialogo vengono prima fuori dal combattimento.',
  pg: 'Segue il suo giocatore; in combattimento la scheda e le condizioni passano davanti.',
  quest: 'Non ha un posto: traccia un percorso fra i luoghi delle sue tappe, sia nel Glifo sia sulla Mappa.',
  ogg: 'Sta dove sta, o segue chi lo porta.',
  luogo: 'Contiene altre bolle e altri luoghi; «Chi c\'è» nasce da solo da quello che contiene.',
}
export const PERCORSI: Record<string, string[]> = { 'q-1': ['l-a1', 'l-a2', 'l-a3'] }
export const PER_ID = new Map(BOLLE.map((b) => [b.id, b]))

export function mondoBolle(): MondoBolle {
  return { bolle: BOLLE, legami: LEGAMI, tipiLegame: TIPI_LEGAME, categorie: CATEGORIE, percorsi: PERCORSI, carattere: CARATTERE }
}

// ---------- la situazione di prova: decide lo stato delle voci (il pannello Situazione vero è da progettare) ----------
const QUEST: Record<string, { nome: string; colore: string; aperta: boolean }> = {
  'q-1': { nome: 'Quest 1', colore: '#a8322b', aperta: true }, 'q-2': { nome: 'Quest 2', colore: '#2d6fa8', aperta: true }, 'q-3': { nome: 'Quest 3', colore: '#7a4fa8', aperta: false },
}
const SITUAZIONE = { tracciate: new Set(['q-1']), notte: true }

type VoceBase = { nome: string; ambito: string; testo: string; fondamentale?: boolean }
// le voci (sottovoci di una foglia): testo, ambito e importanza; lo stato lo decide la situazione
const VOCI: Record<string, VoceBase[]> = {
  'png-1.dial': [
    { nome: 'Se chiedono della Quest 1', ambito: 'quest:q-1', testo: 'Risposta di prova sulla Quest 1.', fondamentale: true },
    { nome: 'Se mostrano l\'Oggetto 1', ambito: 'quest:q-1', testo: 'Reazione di prova all\'Oggetto 1.' },
    { nome: 'Sulla Quest 2', ambito: 'quest:q-2', testo: 'Risposta di prova sulla Quest 2.' },
    { nome: 'Sulla Quest 3', ambito: 'quest:q-3', testo: 'Cambia discorso.' },
    { nome: 'Chi è', ambito: 'contesto', testo: 'Descrizione di prova del personaggio.' },
    { nome: 'Se lo seguono di notte', ambito: 'notte', testo: 'Va al Luogo A3.' },
    { nome: 'Se scoppia una rissa', ambito: 'evento', testo: 'Si nasconde.' },
  ],
  'png-2.quest': [
    { nome: 'Quest 1', ambito: 'quest:q-1', testo: 'Il suo ruolo di prova nella Quest 1.', fondamentale: true },
    { nome: 'Quest 2', ambito: 'quest:q-2', testo: 'Il suo ruolo di prova nella Quest 2.' },
    { nome: 'Quest 3', ambito: 'quest:q-3', testo: 'Il suo ruolo di prova nella Quest 3.' },
  ],
  'l-a2.leggi': [
    { nome: 'La prima volta', ambito: 'prima volta', testo: 'Testo di prova da leggere la prima volta.', fondamentale: true },
    { nome: 'Di giorno', ambito: 'giorno', testo: 'Testo di prova per il giorno.' },
    { nome: 'Di notte', ambito: 'notte', testo: 'Testo di prova per la notte.' },
    { nome: 'Durante una rissa', ambito: 'evento', testo: 'Testo di prova per una rissa.' },
  ],
}
const NOMI_AMBITO: Record<string, string> = { contesto: 'Contesto', notte: 'Di notte', giorno: 'Di giorno', evento: 'Eventualità', 'prima volta': 'Prima volta' }
export const nomeAmbito = (a: string) => a.startsWith('quest:') ? 'Quest · ' + (QUEST[a.slice(6)]?.nome ?? '?') : NOMI_AMBITO[a] ?? a

function statoVoce(v: VoceBase, momento: ContestoPetali['momento']): StatoVoce {
  const a = v.ambito
  let st: StatoVoce = a === 'contesto' || a === 'prima volta' ? 'attiva'
    : a === 'evento' ? 'riserva'
    : a === 'notte' ? (SITUAZIONE.notte ? 'attiva' : 'riserva')
    : a === 'giorno' ? (SITUAZIONE.notte ? 'riserva' : 'attiva')
    : a.startsWith('quest:') ? (SITUAZIONE.tracciate.has(a.slice(6)) ? 'attiva' : QUEST[a.slice(6)]?.aperta ? 'vicina' : 'riserva') : 'riserva'
  // in combattimento le voci scendono, tranne le fondamentali
  if (momento === 'combattimento' && st === 'attiva' && !v.fondamentale) st = 'vicina'
  return st
}
const ORDINE: Record<StatoVoce, number> = { attiva: 0, vicina: 1, riserva: 2 }

// ---------- la ricetta dei petali: una regola per tipo, il contesto decide se il petalo nasce e quanto pesa ----------
// k = il genere del petalo, che ne dà il colore: q quest, nar narrativo, sap sapere, reg regole, seg segreto, not note, ogg oggetto, fare da preparare, luo luogo
const COLORI: Record<string, string> = { q: '#a8322b', nar: '#b88a2c', sap: '#2d7d8a', reg: '#5d6b7a', seg: '#2a2a2a', not: '#8b7f70', ogg: '#6b4a8f', fare: '#c06a1a', nuovo: '#a8322b', luo: '#41556b' }
// l'icona di ogni petalo: il codice fisso della legenda delle icone di NG (un concetto = un'icona, la stessa ovunque)
const ICONA: Record<string, string> = {
  leggi: 'gi-3097', dial: 'gi-3622', quest: 'gi-0950', sa: 'gi-0554', stat: 'gi-2561', scheda: 'gi-2561', reg: 'gi-2561', cond: 'gi-2103',
  seg: 'gi-3111', fare: 'gi-1817', note: 'gi-2519', obi: 'gi-0230', tappa: 'gi-1585', nodi: 'gi-1424', ind: 'gi-2182', prove: 'gi-2989',
  ric: 'gi-2566', descr: 'gi-2921', chi: 'gi-2352', atm: 'gi-0681', dove: 'gi-2815',
}
type Regola = { chiave: string; nome: string; k: string; testo: string; peso: number; quando: string; nasce: boolean; figli: [string, string, string][] }

/** Tutte le regole del tipo, anche quelle che nel contesto non nascono (servono a spiegare la ricetta). */
export function ricetta(id: string, cx: ContestoPetali): Regola[] {
  const e = PER_ID.get(id)
  if (!e) throw new Errore('Bolla sconosciuta')
  const c = cx.momento === 'combattimento', off = cx.ambiente === 'officina', R: Regola[] = []
  const add = (chiave: string, nome: string, k: string, testo: string, peso: number, quando: string, nasce = true, figli: [string, string, string][] = []) =>
    R.push({ chiave, nome, k, testo, peso, quando, nasce, figli })
  if (e.f === 'png') {
    add('leggi', 'Da leggere', 'nar', `Testo di prova da leggere per ${e.nome}.`, c ? 3 : 9, 'sempre')
    add('dial', 'Dialoghi', 'nar', 'Cosa dice, per argomento.', c ? 1 : 8, 'al Tavolo fuori dal combattimento', !c, [['Se chiedono della quest', 'nar', 'Risposta di prova.'], ['Se minacciato', 'nar', 'Reazione di prova.']])
    if (VOCI[id + '.quest']) add('quest', 'Quest', 'q', 'In più quest.', c ? 2 : 8, 'se è legato a più quest')
    add('sa', 'Cosa sa', 'sap', 'Un\'informazione di prova.', 5, 'sempre', true, [['Lo dice subito', 'sap', 'Informazione facile.'], ['Persuasione CD 13', 'sap', 'Informazione difficile.']])
    add('stat', 'Statistiche', 'reg', 'CA 13 · PF 16', c ? 10 : 3, 'sempre, prima in combattimento')
    add('cond', 'Condizioni', 'reg', 'Nessuna. Tocca per aggiungere.', c ? 9 : 0, 'solo in combattimento', c)
    add('seg', 'Segreti', 'seg', 'Un segreto di prova.', 4, 'solo per il master (mai su TV e telefoni)')
    add('fare', 'Da preparare', 'fare', 'Manca l\'immagine. Manca la voce.', 7, 'solo in Officina', off)
    add('note', 'Note', 'not', 'Una nota di prova.', 2, 'sempre')
  }
  if (e.f === 'pg') {
    add('scheda', 'Scheda', 'reg', 'Liv. 3 · PF 17/25 · CA 14', c ? 10 : 6, 'sempre, prima in combattimento')
    add('cond', 'Condizioni', 'reg', 'Nessuna.', c ? 9 : 0, 'solo in combattimento', c)
    add('obi', 'Obiettivi', 'nar', 'Un obiettivo di prova.', c ? 1 : 7, 'fuori dal combattimento', !c)
    add('sa', 'Cosa sa', 'sap', 'Un\'informazione di prova.', 5, 'sempre')
    add('note', 'Note', 'not', 'Una nota di prova.', 2, 'sempre')
  }
  if (e.f === 'quest') {
    add('tappa', 'Tappa attuale', 'nar', 'La tappa di prova in corso.', 9, 'al Tavolo, se la quest è accesa', !off, [['Se riescono', 'nar', 'Si apre la Quest 2.'], ['Se falliscono', 'nar', 'La quest si chiude.']])
    add('nodi', 'Struttura', 'reg', 'Quattro nodi, due finali.', 9, 'solo in Officina', off)
    add('ind', 'Indizi', 'sap', 'Tre gradini: voce, prova, confessione.', 6, 'sempre', true, [['Voce', 'sap', 'Indizio di prova.'], ['Prova', 'sap', 'Prova di prova.']])
    add('prove', 'Prove', 'reg', 'Indagare CD 12 · Scassinare CD 15', c ? 8 : 5, 'sempre')
    add('ric', 'Ricompense', 'ogg', 'Una ricompensa di prova.', 3, 'sempre')
  }
  if (e.f === 'ogg') {
    add('descr', 'Descrizione', 'nar', 'Descrizione di prova.', 8, 'sempre')
    add('reg', 'Regole', 'reg', 'Serratura CD 15 · 40 kg', c ? 9 : 5, 'sempre')
    add('seg', 'Segreti', 'seg', 'Un segreto di prova.', 4, 'solo per il master')
  }
  if (e.f === 'luogo') {
    const dentro = BOLLE.filter((x) => x.dentro === id)
    add('leggi', 'Da leggere', 'nar', `Testo di prova da leggere per ${e.nome}.`, 9, 'sempre')
    add('chi', 'Chi c\'è', 'luo', 'Nasce da chi sta dentro questo luogo, adesso.', 6, 'si genera da solo dal contenuto', true,
      dentro.map((x) => [x.nome, 'luo', x.f === 'luogo' ? 'Luogo dentro a questo.' : 'È qui adesso.']))
    add('atm', 'Atmosfera', 'nar', 'Nebbia leggera, ore 21:15.', cx.ambiente === 'tavolo' ? 5 : 0, 'al Tavolo', cx.ambiente === 'tavolo')
    add('fare', 'Da preparare', 'fare', 'Manca la mappa dell\'interno.', 7, 'solo in Officina', off)
  }
  if (cx.schermata === 'glifo' && e.mappa) add('dove', 'Dove sta', 'luo', 'Ha un posto sulla Mappa: Tab ci porta lì.', 1, 'solo nel Glifo (sulla Mappa lo vedi già)')
  return R.sort((a, b) => b.peso - a.peso)
}

// le sezioni ancora da scrivere nel mondo di prova: la preparazione in Officina le mostra come «manca»
const VUOTE = new Set(['png-2.leggi', 'png-2.seg', 'png-3.sa', 'png-4.stat', 'l-a2.leggi', 'l-a3.leggi', 'q-1.ric', 'o-1.descr'])

type Scritti = { testi: Record<string, string>; aggiunti: Record<string, { id: string; nome: string; testo: string }[]> }
const scritti = async (b: Banco) => ((await b.leggi('bolle-scritti')) as Scritti | null) ?? { testi: {}, aggiunti: {} }

/** Tutte le foglie della scheda (anche quelle che nel contesto non nascono come petalo), con id fissi
 *  (lo stesso petalo ha lo stesso id in Mappa, Glifo e Bacheca) e i testi scritti a mano. */
export async function foglieDi(banco: Banco, id: string, cx: ContestoPetali): Promise<Foglia[]> {
  const s = await scritti(banco)
  const n = (pid: string, base: string) => s.testi[pid + ':n'] ?? base, t = (pid: string, base: string) => s.testi[pid + ':t'] ?? base
  return ricetta(id, cx).map((r) => {
    const pid = `${id}.${r.chiave}`, colore = COLORI[r.k] ?? COLORI.nuovo
    const p: Foglia = { id: pid, nome: n(pid, r.nome), k: r.k, icona: ICONA[r.chiave], colore, testo: t(pid, VUOTE.has(pid) ? '' : r.testo), figli: [], nasce: r.nasce, quando: r.quando }
    if (VOCI[pid]) {
      const voci: VocePetalo[] = VOCI[pid].map((v, i) => ({ v, i, st: statoVoce(v, cx.momento) }))
        .sort((a, b) => (ORDINE[a.st] - ORDINE[b.st]) || ((b.v.fondamentale ? 1 : 0) - (a.v.fondamentale ? 1 : 0)) || a.i - b.i)
        .map(({ v, i, st }) => {
          const vid = `${pid}.v${i}`, q = v.ambito.startsWith('quest:') ? QUEST[v.ambito.slice(6)]?.colore : undefined
          return { id: vid, nome: n(vid, v.nome), testo: t(vid, v.testo), stato: st, ambito: nomeAmbito(v.ambito), ...(q ? { colore: q } : {}), ...(v.fondamentale ? { fondamentale: true } : {}) }
        })
      const conta = { attiva: 0, vicina: 0, riserva: 0 }
      voci.forEach((v) => conta[v.stato]++)
      return { ...p, nome: `${p.nome} · ${conta.attiva}`, testo: voci[0]?.testo ?? '', voci, conta,
        figli: voci.map((v) => ({ id: v.id, nome: v.nome, k: r.k, icona: ICONA[r.chiave], colore: v.colore ?? colore, testo: v.testo, figli: [], stato: v.stato })) }
    }
    p.figli = [
      ...r.figli.map(([fn, fk, ft], i) => { const fid = `${pid}.${i}`; return { id: fid, nome: n(fid, fn), k: fk, icona: ICONA[r.chiave], colore: COLORI[fk] ?? colore, testo: t(fid, ft), figli: [] } }),
      ...(s.aggiunti[pid] ?? []).map((a) => ({ id: a.id, nome: n(a.id, a.nome), k: 'nuovo', icona: ICONA.note, colore: COLORI.nuovo, testo: t(a.id, a.testo), figli: [] })),
    ]
    return p
  })
}

/** I petali: le foglie che nel contesto nascono, già in ordine di peso. */
export async function petaliDi(banco: Banco, id: string, cx: ContestoPetali): Promise<Petalo[]> {
  return (await foglieDi(banco, id, cx)).filter((f) => f.nasce).map(({ nasce: _n, quando: _q, ...p }) => p)
}

const contesto = (x: unknown): ContestoPetali => {
  const o = (x ?? {}) as Record<string, unknown>
  return { ambiente: o.ambiente === 'officina' ? 'officina' : 'tavolo', momento: o.momento === 'combattimento' ? 'combattimento' : 'esplorazione', schermata: o.schermata === 'mappa' ? 'mappa' : o.schermata === 'bacheca' ? 'bacheca' : 'glifo' }
}
const bollaValida = (x: unknown) => { const id = String(x ?? ''); if (!PER_ID.has(id)) throw new Errore('Bolla sconosciuta'); return id }

simula({ nome: 'bolle.mondo', area: 'Bolle', descrizione: 'Le bolle da disegnare: luoghi, entità, legami, categorie, percorsi delle quest', esegui: () => mondoBolle() })

simula({
  nome: 'bolle.petali', area: 'Bolle', descrizione: 'I petali di una bolla nel contesto (ambiente, momento, schermata), già in ordine di peso',
  esegui: (banco, d) => { const o = (d ?? {}) as Record<string, unknown>; return petaliDi(banco, bollaValida(o.id), contesto(o.contesto)) },
})

simula({
  nome: 'bolle.scrivi', area: 'Bolle', descrizione: 'Scrive sul posto il nome o il testo di un petalo (vale in Mappa, Glifo e Bacheca)',
  esegui: async (banco, d) => {
    const o = (d ?? {}) as Record<string, unknown>
    const pid = String(o.petalo ?? ''), campo = o.campo === 'n' ? 'n' : 't', testo = typeof o.testo === 'string' ? o.testo.slice(0, 4000) : ''
    if (!PER_ID.has(pid.split('.')[0])) throw new Errore('Petalo sconosciuto')
    const s = await scritti(banco)
    s.testi[`${pid}:${campo}`] = testo
    await banco.scrivi('bolle-scritti', s)
    return true
  },
})

simula({
  nome: 'bolle.aggiungi', area: 'Bolle', descrizione: 'Aggiunge un petalo nuovo sotto un petalo',
  esegui: async (banco, d) => {
    const pid = String((d as Record<string, unknown>)?.petalo ?? '')
    if (!PER_ID.has(pid.split('.')[0])) throw new Errore('Petalo sconosciuto')
    const s = await scritti(banco), l = s.aggiunti[pid] ??= []
    const nuovo = { id: `${pid}.n${l.length + 1}`, nome: 'Nuovo petalo', testo: 'Scrivi qui…' }
    l.push(nuovo)
    await banco.scrivi('bolle-scritti', s)
    return nuovo.id
  },
})

// ---------- il FUOCO comune: uno solo, viaggia fra Mappa, Glifo e Bacheca ----------
type StatoFuoco = { id: string | null; aperti: string[]; ricordo: Record<string, string[]> }
const statoFuoco = async (b: Banco) => ((await b.leggi('fuoco')) as StatoFuoco | null) ?? { id: null, aperti: [], ricordo: {} }

/** Chi è vicino al fuoco (gli altri si smorzano): chi è dentro il luogo in focus, chi è legato, il luogo che lo contiene. */
function vicini(f: string | null): string[] {
  if (!f) return BOLLE.map((b) => b.id)
  const fl = PER_ID.get(f)!
  return BOLLE.filter((e) => e.id === f || (fl.f === 'luogo' ? (e.dentro === f || fl.dentro === null) : LEGAMI.some((l) => (l.a === f && l.b === e.id) || (l.b === f && l.a === e.id)) || (e.f === 'luogo' && fl.dentro === e.id))).map((e) => e.id)
}
async function salvaFuoco(b: Banco, s: StatoFuoco): Promise<Fuoco> {
  await b.scrivi('fuoco', s)
  return { id: s.id, aperti: s.aperti, vicini: vicini(s.id), ...(s.id ? { carattere: CARATTERE[PER_ID.get(s.id)!.f] } : {}) }
}

simula({ nome: 'fuoco.leggi', area: 'Fuoco', descrizione: 'Il fuoco comune: la bolla in focus, i petali aperti, chi le è vicino',
  esegui: async (b) => { const s = await statoFuoco(b); return salvaFuoco(b, s.id && !PER_ID.has(s.id) ? { id: null, aperti: [], ricordo: {} } : s) } })

simula({
  nome: 'fuoco.metti', area: 'Fuoco', descrizione: 'Mette una bolla in focus (riapre i petali che avevi aperto l\'ultima volta)',
  esegui: async (b, d) => {
    const id = bollaValida((d as Record<string, unknown>)?.id), s = await statoFuoco(b)
    if (s.id === id) return salvaFuoco(b, s)
    if (s.id) s.ricordo[s.id] = s.aperti
    return salvaFuoco(b, { ...s, id, aperti: s.ricordo[id] ?? [] })
  },
})

simula({
  nome: 'fuoco.apri', area: 'Fuoco', descrizione: 'Apre un petalo al suo giro (toccare di nuovo il genitore chiude i figli)',
  esegui: async (b, d) => {
    const o = (d ?? {}) as Record<string, unknown>, s = await statoFuoco(b)
    const id = String(o.petalo ?? ''), giro = Math.max(0, Math.min(5, Math.floor(Number(o.giro) || 0)))
    if (!s.id || !id.startsWith(s.id + '.')) throw new Errore('Il petalo non è della bolla in focus')
    let aperti = s.aperti
    if (o.chiudi === true) aperti = aperti.slice(0, giro)
    else if (aperti[giro] === id && giro === aperti.length - 1) return salvaFuoco(b, s)
    else if (aperti[giro] === id) aperti = aperti.slice(0, giro + 1)
    else { aperti = aperti.slice(0, giro); aperti[giro] = id }
    return salvaFuoco(b, { ...s, aperti })
  },
})

simula({
  nome: 'fuoco.indietro', area: 'Fuoco', descrizione: 'Un passo indietro: chiude l\'ultimo petalo aperto, poi toglie il fuoco',
  esegui: async (b) => {
    const s = await statoFuoco(b)
    if (s.aperti.length) return salvaFuoco(b, { ...s, aperti: s.aperti.slice(0, -1) })
    if (s.id) s.ricordo[s.id] = []
    return salvaFuoco(b, { ...s, id: null, aperti: [] })
  },
})
