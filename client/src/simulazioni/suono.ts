// L'EDITOR DEL SUONO (decisioni di Nico del 14-15/12/2026, demo «Editor del suono di NG», specs/008-editor-suono).
// Tre strati: l'ORCHESTRA col direttore adattativo (strumenti campionati, spartiti, carattere), gli EFFETTI SONORI
// legati alle entità (carte QUANDO · COSA · DOVE · COME) e i MOMENTI CLOU coi brani registrati, con il passaggio
// graduale dentro e fuori dal brano. Ogni asset preso fuori entra «in revisione» (RV2-RV6), usabile subito, col suo
// credito (B12). La ricerca la fa il centralino vero (centralino.cerca, spina suoni): qui arriva il risultato scelto.
// SIMULAZIONE: va nel back quando Nico approva la pagina.

import { simula, Errore, type Banco } from './catalogo.ts'
import type {
  Brano, CartaSonora, Clima, ColoreMusica, Credito, Direttore, EffettoSonoro, FamigliaStrumento, FasePassaggio, Licenza, Manopola,
  MomentoClou, NotaCoperta, NotaProva, ProfiloDirettore, ProvaStrumento, Revisione, RisultatoRicerca, RuoloSpartito, Specificita, Spartito, Strumento, StratoSuono, Suono, TagScena,
} from '../../../condiviso/tipi.ts'

type StatoSuono = Omit<Suono, 'crediti' | 'tagScena' | 'strumenti'> & { strumenti: Omit<Strumento, 'copertura'>[]; conta: Record<string, number> }

const LICENZE: Licenza[] = ['CC0', 'Pubblico dominio', 'CC BY 2.5', 'CC BY 3.0', 'CC BY 4.0']
const FAMIGLIE: FamigliaStrumento[] = ['archi', 'legni', 'ottoni', 'percussioni', 'pizzico', 'tastiere', 'voci']
const COLORI: ColoreMusica[] = ['rustico', 'naturale', 'sacro', 'arcano', 'marziale', 'nobile', 'cupo']
const RUOLI: RuoloSpartito[] = ['melodia', 'accordi', 'basso', 'percussioni', 'tappeto', 'contrappunto']
const SPECIFICITA: Specificita[] = ['gioco', 'campagna', 'tipo', 'area', 'scheda', 'nodo', 'mano']
const STRATI: StratoSuono[] = ['orchestra', 'effetti', 'momenti']

// la libreria di partenza: gli strumenti con la loro estensione (MIDI), ancora senza campioni
// (le parole della ricerca sono in inglese: le librerie di campioni sono scritte così)
const STRUMENTI_BASE: [string, string, FamigliaStrumento, number, number][] = [
  ['Violino', 'violin', 'archi', 55, 88], ['Viola', 'viola', 'archi', 48, 81], ['Violoncello', 'cello', 'archi', 36, 69], ['Contrabbasso', 'double bass', 'archi', 28, 55],
  ['Flauto', 'flute', 'legni', 60, 93], ['Oboe', 'oboe', 'legni', 58, 88], ['Clarinetto', 'clarinet', 'legni', 50, 89], ['Fagotto', 'bassoon', 'legni', 34, 72],
  ['Corno', 'french horn', 'ottoni', 41, 77], ['Tromba', 'trumpet', 'ottoni', 54, 82], ['Trombone', 'trombone', 'ottoni', 40, 72],
  ['Timpani', 'timpani', 'percussioni', 40, 57], ['Tamburo', 'snare drum', 'percussioni', 60, 60],
  ['Arpa', 'harp', 'pizzico', 24, 103], ['Liuto', 'lute', 'pizzico', 40, 72], ['Organo', 'pipe organ', 'tastiere', 36, 96], ['Coro', 'choir', 'voci', 43, 81],
]
// gli spartiti di prova (dati nostri, senza audio): zona di clima, sezioni, ruoli con gli strumenti ammessi
const sp = (codice: string, nome: string, tonalita: string, tempo: number, metro: string, umore: [number, number], tensione: [number, number], colori: ColoreMusica[],
  sezioni: [string, string, number][], ruoli: [RuoloSpartito, string[], number][]): Spartito => ({
  codice, nome, tonalita, tempo, metro, clima: { umore, tensione, colori },
  sezioni: sezioni.map(([n, cadenza, energia]) => ({ nome: n, battute: 8, cadenza, energia })), ruoli: ruoli.map(([ruolo, strumenti, soglia]) => ({ ruolo, strumenti, soglia })),
})
const SPARTITI_BASE: Spartito[] = [
  sp('sp_0001', 'Boccali alzati', 'Re maggiore', 116, '6/8', [30, 100], [0, 40], ['rustico'], [['A', 'perfetta', 60], ['B', 'sospesa', 75], ['A2', 'perfetta', 70]],
    [['melodia', ['st_0005', 'st_0001'], 0], ['accordi', ['st_0015'], 0], ['basso', ['st_0003'], 20], ['percussioni', ['st_0013'], 30]]),
  sp('sp_0002', 'Sentieri tra gli alberi', 'Sol maggiore', 84, '4/4', [0, 70], [0, 35], ['naturale'], [['A', 'perfetta', 35], ['B', 'plagale', 45]],
    [['melodia', ['st_0005', 'st_0006'], 0], ['tappeto', ['st_0002', 'st_0003'], 0], ['contrappunto', ['st_0007'], 25]]),
  sp('sp_0003', 'Ombre nella cripta', 'Re minore', 66, '4/4', [-100, -20], [40, 85], ['cupo', 'arcano'], [['A', 'sospesa', 40], ['B', 'd\'inganno', 65], ['C', 'sospesa', 80]],
    [['tappeto', ['st_0004', 'st_0003'], 0], ['melodia', ['st_0008', 'st_0009'], 30], ['percussioni', ['st_0012'], 60]]),
  sp('sp_0004', 'Lame sguainate', 'Do minore', 138, '4/4', [-60, 20], [70, 100], ['marziale'], [['A', 'sospesa', 85], ['B', 'perfetta', 95]],
    [['melodia', ['st_0010', 'st_0009'], 0], ['basso', ['st_0011', 'st_0004'], 0], ['percussioni', ['st_0012', 'st_0013'], 0], ['accordi', ['st_0001', 'st_0002'], 50]]),
  sp('sp_0005', 'Navata di pietra', 'Fa maggiore', 60, '3/4', [0, 80], [0, 40], ['sacro', 'nobile'], [['A', 'plagale', 30], ['B', 'perfetta', 45]],
    [['tappeto', ['st_0016'], 0], ['melodia', ['st_0017'], 0], ['basso', ['st_0004'], 20]]),
]
// i tag di scena (provvisori: il vocabolario dei mood lo decide il thread del direttore, DO7-DO9)
const TAG: TagScena[] = [
  { nome: 'taverna', umore: 60, tensione: 15, colore: 'rustico', peso: 1, strappo: false },
  { nome: 'festa', umore: 85, tensione: 25, colore: 'rustico', peso: 1.2, strappo: false },
  { nome: 'viaggio', umore: 30, tensione: 20, colore: 'naturale', peso: 0.8, strappo: false },
  { nome: 'foresta', umore: 20, tensione: 20, colore: 'naturale', peso: 1, strappo: false },
  { nome: 'notte', umore: -20, tensione: 30, colore: null, peso: 0.6, strappo: false },
  { nome: 'mistero', umore: -30, tensione: 50, colore: 'arcano', peso: 1, strappo: false },
  { nome: 'cripta', umore: -70, tensione: 60, colore: 'cupo', peso: 1.2, strappo: false },
  { nome: 'pericolo', umore: -50, tensione: 75, colore: null, peso: 1.3, strappo: false },
  { nome: 'inizio scontro', umore: -30, tensione: 90, colore: 'marziale', peso: 2, strappo: true },
  { nome: 'colpo di scena', umore: -40, tensione: 85, colore: null, peso: 2, strappo: true },
  { nome: 'tempio', umore: 30, tensione: 15, colore: 'sacro', peso: 1, strappo: false },
  { nome: 'corte', umore: 40, tensione: 30, colore: 'nobile', peso: 1, strappo: false },
  { nome: 'lutto', umore: -80, tensione: 20, colore: 'cupo', peso: 1.1, strappo: false },
  { nome: 'vittoria', umore: 80, tensione: 40, colore: 'nobile', peso: 1.3, strappo: false },
]
// i profili del carattere (Pazienza, Sensibilità, Fantasia, Rispetto dei momenti)
const PROFILI: Record<Exclude<ProfiloDirettore, 'mio'>, Record<Manopola, number>> = {
  discreto: { pazienza: 80, sensibilita: 30, fantasia: 30, rispetto: 85 },
  cinematografico: { pazienza: 55, sensibilita: 55, fantasia: 50, rispetto: 70 },
  teatrale: { pazienza: 25, sensibilita: 80, fantasia: 75, rispetto: 45 },
}
const MANOPOLE: Manopola[] = ['pazienza', 'sensibilita', 'fantasia', 'rispetto']

const tra = (a: number, b: number, v: number) => a + (b - a) * v / 100
const tondo = (x: number) => Math.round(x)
const stretto = (x: unknown, min: number, max: number, base: number) => typeof x === 'number' && Number.isFinite(x) ? Math.min(max, Math.max(min, x)) : base
// le voci di ogni manopola (DO4): da qui il direttore prende le sue soglie
function voci(m: Record<Manopola, number>) {
  return {
    sezioniMinime: tondo(tra(1, 4, m.pazienza)), frasiTraCambi: tondo(tra(1, 3, m.pazienza)),
    tagAscoltati: tondo(tra(2, 6, m.sensibilita)), scartoTensione: tondo(tra(26, 8, m.sensibilita)), battuteColore: tondo(tra(6, 1, m.sensibilita)), vantaggio: tondo(tra(40, 12, m.sensibilita)),
    ripetizioni: tondo(tra(4, 1, m.fantasia)), strumentiPerVolta: tondo(tra(1, 3, m.fantasia)),
    avvicinamento: tondo(tra(2, 8, m.rispetto)), rientro: tondo(tra(4, 12, m.rispetto)),
  }
}
const dettagli = (m: Record<Manopola, number>) => {
  const v = voci(m)
  return [
    { nome: 'Sezioni minime prima di cambiare spartito', valore: `${v.sezioniMinime}` }, { nome: 'Frasi minime fra due cambi di strumenti', valore: `${v.frasiTraCambi}` },
    { nome: 'Tag ascoltati (i più forti)', valore: `${v.tagAscoltati}` }, { nome: 'Scarto di tensione che conta', valore: `${v.scartoTensione}` },
    { nome: 'Battute per credere a un colore nuovo', valore: `${v.battuteColore}` }, { nome: 'Vantaggio per cambiare spartito', valore: `${v.vantaggio}` },
    { nome: 'Ripetizioni prima di variare', valore: `${v.ripetizioni}` }, { nome: 'Strumenti cambiati per volta', valore: `${v.strumentiPerVolta}` },
    { nome: 'Battute di avvicinamento a un brano', valore: `${v.avvicinamento}` }, { nome: 'Battute di rientro', valore: `${v.rientro}` },
  ]
}

const nuovaRevisione = (): Revisione => ({ stato: 'in revisione', si: 0, no: 0, motivi: [] })
function iniziale(): StatoSuono {
  const m = PROFILI.discreto
  return {
    strumenti: STRUMENTI_BASE.map(([nome, parole, famiglia, da, a], i) => ({ codice: `st_${String(i + 1).padStart(4, '0')}`, nome, parole: `${parole} note`, famiglia, estensione: [da, a] as [number, number], pezzi: [] })),
    spartiti: SPARTITI_BASE,
    direttore: { profilo: 'discreto', manopole: { ...m }, dettagli: dettagli(m), tag: [], clima: { umore: 0, tensione: 20, colore: null }, spartito: null, sezione: 0, battuta: 0, dalCambio: 0, ripetizioni: 0, registro: [] },
    effetti: [], carte: [], brani: [], momenti: [], mixer: { orchestra: 70, effetti: 80, momenti: 90 },
    conta: { st: STRUMENTI_BASE.length, p: 0, s: 0, b: 0, c: 0, m: 0, sp: SPARTITI_BASE.length },
  }
}
async function leggi(banco: Banco): Promise<StatoSuono> { return (await banco.leggi('suono') as StatoSuono | null) ?? iniziale() }
const codice = (s: StatoSuono, pre: string) => `${pre}_${String(s.conta[pre] = (s.conta[pre] ?? 0) + 1).padStart(4, '0')}`

// ---------- quello che vede la pagina ----------
function copertura(st: Omit<Strumento, 'copertura'>): NotaCoperta[] {
  const vivi = st.pezzi.filter((p) => p.revisione.stato !== 'bocciato')
  const out: NotaCoperta[] = []
  for (let n = st.estensione[0]; n <= st.estensione[1]; n++) {
    const vicino = vivi.reduce<{ p: string; d: number } | null>((m, p) => { const d = n - p.nota; return !m || Math.abs(d) < Math.abs(m.d) ? { p: p.codice, d } : m }, null)
    out.push(!vicino || Math.abs(vicino.d) > 3 ? { nota: n, nome: nomeNota(n), stato: 'buco', pezzo: null, semitoni: 0 } : { nota: n, nome: nomeNota(n), stato: vicino.d === 0 ? 'vero' : 'trasp', pezzo: vicino.p, semitoni: vicino.d })
  }
  return out
}
function vista(s: StatoSuono): Suono {
  const strumenti = s.strumenti.map((st) => ({ ...st, copertura: copertura(st) }))
  const asset = [
    ...strumenti.flatMap((st) => st.pezzi.map((p) => ({ codice: p.codice, nome: `${st.nome} ${p.nome}`, credito: p.credito, revisione: p.revisione }))),
    ...s.effetti, ...s.brani,
  ]
  const crediti = asset.filter((a) => a.revisione.stato !== 'bocciato').map((a) => ({ ...a.credito, codice: a.codice, nome: a.nome }))
  const { conta: _, ...resto } = s
  return { ...resto, strumenti, tagScena: TAG, crediti }
}
async function fatto(banco: Banco, s: StatoSuono) { await banco.scrivi('suono', s); return vista(s) }

const NOTE = ['Do', 'Do#', 'Re', 'Re#', 'Mi', 'Fa', 'Fa#', 'Sol', 'Sol#', 'La', 'La#', 'Si']
const nomeNota = (n: number) => `${NOTE[n % 12]}${Math.floor(n / 12) - 1}`
// la nota scritta nel titolo di un campione (es. «violin_A#4», «Cello C3 pizz»), all'inglese
function notaDalTitolo(t: string): number | null {
  const m = /(?:^|[^A-Za-z])([A-G])(#|b|s)?(-?\d)(?![0-9])/.exec(t)
  if (!m) return null
  const base = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }[m[1] as 'C'] + (m[2] === '#' || m[2] === 's' ? 1 : m[2] === 'b' ? -1 : 0)
  return (Number(m[3]) + 1) * 12 + base
}

// ---------- dati in ingresso ----------
const oggetto = (d: unknown) => (d && typeof d === 'object' ? d : {}) as Record<string, unknown>
const testo = (x: unknown, cosa: string) => { if (typeof x !== 'string' || !x.trim()) throw new Errore(`Manca ${cosa}`); return x.trim().slice(0, 120) }
function credito(r: unknown): { credito: Credito; anteprima: string | null; titolo: string } {
  const x = oggetto(r) as Partial<RisultatoRicerca>
  if (!x.id || !x.servizio || !x.titolo) throw new Errore('Manca il risultato della ricerca')
  if (!LICENZE.includes(x.licenza as Licenza)) throw new Errore(`Licenza non ammessa: ${x.licenza ?? 'nessuna'} (solo CC0, pubblico dominio, CC BY 2.5, 3.0 e 4.0)`)
  return {
    titolo: String(x.titolo), anteprima: typeof x.anteprima === 'string' ? x.anteprima : null,
    credito: { autore: String(x.autore ?? 'sconosciuto'), titolo: String(x.titolo), fonte: String(x.fonte ?? ''), licenza: x.licenza as Licenza, urlLicenza: String(x.urlLicenza ?? ''), servizio: String(x.servizio), id: String(x.id), modificato: false },
  }
}
// un bocciato è fuori dalla libreria: lo stesso file può rientrare altrove (es. il clavicembalo tolto dall'Arpa)
const giaPreso = (s: StatoSuono, c: Credito) => [...s.strumenti.flatMap((st) => st.pezzi), ...s.effetti, ...s.brani].some((a) => a.revisione.stato !== 'bocciato' && a.credito.servizio === c.servizio && a.credito.id === c.id)
const intensita = (x: unknown, base: number) => tondo(stretto(x, 0, 100, base))

// ---------- il direttore ----------
function climaDai(tag: string[], quanti: number): Clima {
  const scelti = tag.map((n) => TAG.find((t) => t.nome === n)).filter((t): t is TagScena => !!t).sort((a, b) => b.peso - a.peso).slice(0, quanti)
  if (!scelti.length) return { umore: 0, tensione: 20, colore: null }
  const peso = scelti.reduce((a, t) => a + t.peso, 0)
  const colori = new Map<ColoreMusica, number>()
  for (const t of scelti) if (t.colore) colori.set(t.colore, (colori.get(t.colore) ?? 0) + t.peso)
  return {
    umore: tondo(scelti.reduce((a, t) => a + t.umore * t.peso, 0) / peso), tensione: tondo(scelti.reduce((a, t) => a + t.tensione * t.peso, 0) / peso),
    colore: [...colori].sort((a, b) => b[1] - a[1])[0]?.[0] ?? null,
  }
}
// quanto uno spartito sta lontano dal clima (0 = dentro la sua zona); il colore giusto lo avvicina
function distanza(sp: Spartito, c: Clima) {
  const fuori = (v: number, [a, b]: [number, number]) => v < a ? a - v : v > b ? v - b : 0
  return fuori(c.umore, sp.clima.umore) / 2 + fuori(c.tensione, sp.clima.tensione) + (c.colore && !sp.clima.colori.includes(c.colore) ? 30 : 0)
}
function ascolta(d: Direttore, spartiti: Spartito[], tag: string[], battute: number): Direttore {
  const v = voci(d.manopole)
  const strappo = tag.some((n) => TAG.find((t) => t.nome === n)?.strappo && !d.tag.includes(n))
  const prima = d.clima
  const clima = climaDai(tag, v.tagAscoltati)
  const registro = [...d.registro]
  const battuta = d.battuta + battute
  const riga = (cosa: string, perche: string, f = true) => registro.push({ battuta, cosa, perche, fatto: f })
  let { spartito, sezione, dalCambio, ripetizioni } = d
  dalCambio += battute
  const attuale = spartiti.find((x) => x.codice === spartito) ?? null
  const migliore = [...spartiti].sort((a, b) => distanza(a, clima) - distanza(b, clima))[0] ?? null
  if (Math.abs(clima.tensione - prima.tensione) >= v.scartoTensione) riga(`Intensità ${prima.tensione} → ${clima.tensione}`, 'la tensione della scena è cambiata abbastanza: l\'intensità segue a ogni battuta')
  else if (clima.tensione !== prima.tensione) riga('Intensità ferma', `scarto di tensione ${Math.abs(clima.tensione - prima.tensione)}, sotto la soglia di ${v.scartoTensione}`, false)
  if (migliore && migliore.codice !== spartito) {
    const guadagno = attuale ? tondo(distanza(attuale, clima) - distanza(migliore, clima)) : Infinity
    const sezioniFatte = Math.floor(dalCambio / 8)
    if (!attuale) { spartito = migliore.codice; sezione = 0; dalCambio = 0; ripetizioni = 0; riga(`Attacca «${migliore.nome}»`, 'è lo spartito più vicino al clima della scena') }
    else if (strappo) { spartito = migliore.codice; sezione = 0; dalCambio = 0; ripetizioni = 0; riga(`Cambio subito: «${migliore.nome}»`, 'strappo della scena: ponte di 2 battute verso la nuova tonalità') }
    else if (sezioniFatte < v.sezioniMinime) riga(`Resta su «${attuale.nome}»`, `«${migliore.nome}» sarebbe più adatto, ma le sezioni passate sono ${sezioniFatte} su ${v.sezioniMinime}`, false)
    else if (guadagno < v.vantaggio) riga(`Resta su «${attuale.nome}»`, `«${migliore.nome}» guadagna solo ${guadagno} (serve ${v.vantaggio})`, false)
    else { spartito = migliore.codice; sezione = 0; dalCambio = 0; ripetizioni = 0; riga(`A fine sezione passa a «${migliore.nome}»`, `guadagna ${guadagno} sul clima; ponte di 2 battute (IV poi V7 della nuova tonalità)`) }
  } else if (attuale) {
    // stesso spartito: si va avanti di sezione, e la Fantasia varia quando le ripetizioni sono troppe
    const passi = Math.floor(battute / 8)
    for (let i = 0; i < passi; i++) {
      const prossima = (sezione + 1) % attuale.sezioni.length
      if (prossima === 0) ripetizioni++
      sezione = prossima
    }
    if (ripetizioni >= v.ripetizioni) { ripetizioni = 0; riga(`Varia «${attuale.nome}»`, `ripetuto ${v.ripetizioni} volte: cambia ${v.strumentiPerVolta} strumento/i nella melodia`) }
  }
  if (clima.colore !== prima.colore && clima.colore) riga(`Colore ${clima.colore}`, `creduto dopo ${v.battuteColore} battute`, battute >= v.battuteColore)
  return { ...d, tag, clima, spartito, sezione, battuta, dalCambio, ripetizioni, registro: registro.slice(-40) }
}

// il passaggio dall'orchestra al brano e ritorno (DO5): avvicinamento, attacco, brano, rientro
function passaggio(d: Direttore, b: Brano, subito: boolean, spartiti: Spartito[]): FasePassaggio[] {
  const v = voci(d.manopole)
  const sp = spartiti.find((x) => x.codice === d.spartito)
  const da = d.clima.tensione
  return [
    { fase: 'avvicinamento', battute: subito ? 1 : v.avvicinamento, da, a: b.attacco.intensita,
      spiega: subito ? 'momento «subito»: una battuta di stacco e si entra sul battere' : `toglie strumenti, tempo ${sp?.tempo ?? b.tempo} → ${b.tempo}, cadenza in ${b.tonalita}, entra sul battere` },
    { fase: 'attacco', battute: b.attacco.battute, da: b.attacco.intensita, a: b.attacco.intensita, spiega: 'l\'attacco del brano come lo conosce il direttore' },
    { fase: 'brano', battute: b.battute, da: b.attacco.intensita, a: b.coda.intensita, spiega: `il brano registrato, ${b.tempo} bpm` },
    { fase: 'rientro', battute: v.rientro, da: b.coda.intensita, a: da, spiega: `riparte in ${b.tonalita} a ${b.tempo} bpm dall'intensità della coda, poi ponte verso «${sp?.nome ?? 'il suo spartito'}»` },
  ]
}

// ---------- azioni ----------
const area = 'Suono'
simula({ nome: 'suono.leggi', area, descrizione: "Tutto l'editor del suono: strumenti con la copertura delle note, spartiti, direttore, effetti, carte, brani, momenti, mixer, crediti", esegui: async (b) => vista(await leggi(b)) })

simula({
  nome: 'suono.strumento.aggiungi', area, descrizione: 'Aggiunge allo strumento scelto un campione trovato con la ricerca, in revisione: { strumento, risultato, nota? }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b)
    const st = s.strumenti.find((t) => t.codice === x.strumento)
    if (!st) throw new Errore('Strumento sconosciuto')
    const { credito: c, anteprima, titolo } = credito(x.risultato)
    if (giaPreso(s, c)) throw new Errore('Questo campione è già nella libreria')
    const nota = typeof x.nota === 'number' ? tondo(x.nota) : notaDalTitolo(titolo)
    if (nota === null) throw new Errore('Non trovo la nota nel titolo: scegli tu quale nota suona')
    if (nota < st.estensione[0] - 12 || nota > st.estensione[1] + 12) throw new Errore(`${nomeNota(nota)} è fuori dall'estensione di ${st.nome}`)
    st.pezzi.push({ codice: codice(s, 'p'), nota, nome: nomeNota(nota), anteprima, credito: c, revisione: nuovaRevisione() })
    st.pezzi.sort((a, b2) => a.nota - b2.nota)
    return fatto(b, s)
  },
})
// IL TEST DELLO STRUMENTO (Nico 15/12): un brano universale, sempre uguale, trasportato nell'estensione di ogni
// strumento: scala lenta, note lunghe piano e forte, staccato, frase cantabile, estremi. Le percussioni hanno la
// variante a colpi. Si sentono subito i campioni stonati, troppo spostati o di volume diverso.
// [semitoni sopra la tonica, in Do maggiore; durata in secondi; forza 0-1]
const PARTI: [string, [number, number, number][]][] = [
  ['Scala lenta', [0, 2, 4, 5, 7, 9, 11, 12, 11, 9, 7, 5, 4, 2, 0].map((g) => [g, 0.5, 0.6])],
  ['Note lunghe piano e forte', [[0, 1.6, 0.25], [0, 1.6, 0.95], [7, 1.6, 0.25], [7, 1.6, 0.95], [12, 1.6, 0.25], [12, 1.6, 0.95]]],
  ['Staccato', [0, 4, 7, 12, 7, 4, 0, 4, 7, 12, 7, 4, 0].map((g) => [g, 0.22, 0.8])],
  ['Frase cantabile', [[4, 0.5, 0.55], [5, 0.5, 0.6], [7, 1, 0.7], [9, 0.5, 0.75], [7, 0.5, 0.7], [5, 0.5, 0.6], [4, 1, 0.55], [2, 1, 0.5], [4, 0.5, 0.55], [2, 0.5, 0.5], [0, 1, 0.5], [-1, 0.5, 0.45], [0, 1.6, 0.4]]],
]
const COLPI: [number, number][] = [[0.25, 0.95], [0.25, 0.35], [0.25, 0.6], [0.25, 0.35], [0.5, 0.95], [0.5, 0.5], [0.25, 0.3], [0.25, 0.3], [0.25, 0.6], [0.25, 0.9], [1, 0.95]]
export function provaStrumento(st: Strumento): ProvaStrumento {
  const [lo, hi] = st.estensione
  const coperte = st.copertura.filter((n) => n.stato !== 'buco').map((n) => n.nota)
  const note: NotaProva[] = []
  let t = 0
  const metti = (nota: number, durata: number, forza: number, parte: string) => {
    const c = st.copertura.find((n) => n.nota === nota), p = c?.pezzo ? st.pezzi.find((x) => x.codice === c.pezzo) : undefined
    note.push({ nota, nome: nomeNota(nota), inizio: Math.round(t * 100) / 100, durata, forza, anteprima: p?.anteprima ?? null, semitoni: p ? c!.semitoni : 0, parte })
    t += durata
  }
  if (st.famiglia === 'percussioni') {
    const altezze = coperte.length ? coperte : [lo]
    COLPI.forEach(([d, f], i) => metti(altezze[i % altezze.length], d, f, 'Colpi'))
    for (const n of altezze) metti(n, 0.6, 0.7, 'Ogni suono')
  } else {
    // la tonica: il Do che mette l'ottava di prova al centro dell'estensione; se l'estensione è più corta, la nota più bassa
    const dentro = (n: number) => Math.min(hi, Math.max(lo, n))
    const centro = (lo + hi) / 2 - 6
    let tonica = lo
    for (let n = lo + 1; n + 12 <= hi; n++) if (n % 12 === 0 && (tonica === lo || Math.abs(n - centro) < Math.abs(tonica - centro))) tonica = n
    for (const [parte, frasi] of PARTI) for (const [g, d, f] of frasi) {
      let n = tonica + g
      while (n > hi) n -= 12
      while (n < lo) n += 12
      metti(dentro(n), d, f, parte)
    }
    if (coperte.length) { metti(coperte[0], 1.2, 0.7, 'Estremi'); metti(coperte.at(-1)!, 1.2, 0.7, 'Estremi') }
  }
  return { strumento: st.codice, note, durata: Math.round(t * 100) / 100, buchi: note.filter((n) => !n.anteprima).length }
}
simula({
  nome: 'suono.strumento.prova', area, descrizione: 'Il test dello strumento: lo stesso brano universale (scala, note lunghe piano e forte, staccato, frase cantabile, estremi; colpi per le percussioni) trasportato nella sua estensione: { strumento }',
  esegui: async (b, d) => {
    const st = vista(await leggi(b)).strumenti.find((x) => x.codice === oggetto(d).strumento)
    if (!st) throw new Errore('Strumento sconosciuto')
    return provaStrumento(st)
  },
})
simula({
  nome: 'suono.strumento.crea', area, descrizione: 'Uno strumento nuovo nella libreria, ancora senza campioni: { nome, famiglia, parole?, da?, a? } (parole = come cercarlo, in inglese)',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b), nome = testo(x.nome, 'il nome')
    if (!FAMIGLIE.includes(x.famiglia as FamigliaStrumento)) throw new Errore('Famiglia sconosciuta')
    if (s.strumenti.some((t) => t.nome.toLowerCase() === nome.toLowerCase())) throw new Errore('C\'è già uno strumento con questo nome')
    const da = tondo(stretto(x.da, 21, 108, 48)), a = tondo(stretto(x.a, da, 108, da + 24))
    const parole = typeof x.parole === 'string' && x.parole.trim() ? x.parole.trim().slice(0, 60) : nome
    s.strumenti.push({ codice: codice(s, 'st'), nome, parole, famiglia: x.famiglia as FamigliaStrumento, estensione: [da, a], pezzi: [] })
    return fatto(b, s)
  },
})

simula({
  nome: 'suono.spartito.salva', area, descrizione: 'Crea o cambia uno spartito (zona di clima, sezioni, ruoli con gli strumenti ammessi): { spartito }',
  esegui: async (b, d) => {
    const s = await leggi(b), x = oggetto(oggetto(d).spartito)
    const clima = oggetto(x.clima)
    const coppia = (v: unknown, min: number, max: number): [number, number] => { const a = Array.isArray(v) ? v : []; const p = tondo(stretto(a[0], min, max, min)), q = tondo(stretto(a[1], min, max, max)); return [Math.min(p, q), Math.max(p, q)] }
    const sezioni = (Array.isArray(x.sezioni) ? x.sezioni : []).map(oggetto).map((z) => ({ nome: testo(z.nome, 'il nome della sezione').slice(0, 12), battute: tondo(stretto(z.battute, 2, 32, 8)), cadenza: typeof z.cadenza === 'string' ? z.cadenza : 'perfetta', energia: intensita(z.energia, 50) }))
    if (!sezioni.length) throw new Errore('Uno spartito ha almeno una sezione')
    const codici = new Set(s.strumenti.map((t) => t.codice))
    const ruoli = (Array.isArray(x.ruoli) ? x.ruoli : []).map(oggetto).map((r) => {
      if (!RUOLI.includes(r.ruolo as RuoloSpartito)) throw new Errore(`Ruolo sconosciuto: ${String(r.ruolo)}`)
      const strumenti = (Array.isArray(r.strumenti) ? r.strumenti : []).filter((c): c is string => typeof c === 'string' && codici.has(c))
      if (!strumenti.length) throw new Errore(`Il ruolo ${String(r.ruolo)} non ha strumenti ammessi`)
      return { ruolo: r.ruolo as RuoloSpartito, strumenti, soglia: intensita(r.soglia, 0) }
    })
    if (!ruoli.length) throw new Errore('Uno spartito ha almeno un ruolo')
    const nuovo: Spartito = {
      codice: typeof x.codice === 'string' && s.spartiti.some((p) => p.codice === x.codice) ? x.codice : codice(s, 'sp'),
      nome: testo(x.nome, 'il nome'), tonalita: testo(x.tonalita, 'la tonalità'), tempo: tondo(stretto(x.tempo, 40, 200, 90)), metro: typeof x.metro === 'string' && /^\d+\/\d+$/.test(x.metro) ? x.metro : '4/4',
      clima: { umore: coppia(clima.umore, -100, 100), tensione: coppia(clima.tensione, 0, 100), colori: (Array.isArray(clima.colori) ? clima.colori : []).filter((c): c is ColoreMusica => COLORI.includes(c as ColoreMusica)) },
      sezioni, ruoli,
    }
    s.spartiti = s.spartiti.some((p) => p.codice === nuovo.codice) ? s.spartiti.map((p) => p.codice === nuovo.codice ? nuovo : p) : [...s.spartiti, nuovo]
    return fatto(b, s)
  },
})

simula({
  nome: 'suono.direttore.imposta', area, descrizione: 'Il carattere del direttore: un profilo (discreto, cinematografico, teatrale) o le 4 manopole a mano: { profilo? , manopole? }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b), dir = s.direttore
    if (typeof x.profilo === 'string' && x.profilo in PROFILI) { dir.profilo = x.profilo as ProfiloDirettore; dir.manopole = { ...PROFILI[x.profilo as keyof typeof PROFILI] } }
    const m = oggetto(x.manopole)
    for (const k of MANOPOLE) if (k in m) { dir.manopole[k] = intensita(m[k], dir.manopole[k]); dir.profilo = 'mio' }
    dir.dettagli = dettagli(dir.manopole)
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.direttore.ascolta', area, descrizione: 'Prova del direttore: la scena ha questi tag e sono passate tante battute; lui decide cosa cambiare e scrive il perché: { tag, battute? }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b)
    const tag = (Array.isArray(x.tag) ? x.tag : []).filter((t): t is string => typeof t === 'string' && TAG.some((g) => g.nome === t))
    s.direttore = ascolta(s.direttore, s.spartiti, tag, tondo(stretto(x.battute, 1, 64, 8)))
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.direttore.ricomincia', area, descrizione: 'Svuota la prova del direttore (tag, spartito, registro); il carattere resta',
  esegui: async (b) => { const s = await leggi(b); s.direttore = { ...iniziale().direttore, profilo: s.direttore.profilo, manopole: s.direttore.manopole, dettagli: dettagli(s.direttore.manopole) }; return fatto(b, s) },
})

simula({
  nome: 'suono.effetto.aggiungi', area, descrizione: 'Aggiunge alla libreria un effetto sonoro trovato con la ricerca, in revisione; se c\'è la carta, glielo assegna: { risultato, categoria, carta? }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b)
    const { credito: c, anteprima, titolo } = credito(x.risultato)
    if (giaPreso(s, c)) throw new Errore('Questo suono è già nella libreria')
    const e: EffettoSonoro = { codice: codice(s, 's'), nome: titolo.slice(0, 80), categoria: typeof x.categoria === 'string' && x.categoria ? x.categoria : 'varie', anteprima, credito: c, revisione: nuovaRevisione() }
    s.effetti.push(e)
    const carta = s.carte.find((k) => k.codice === x.carta)
    if (carta) carta.effetto = e.codice
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.carta.salva', area, descrizione: 'Crea o cambia una carta sonora QUANDO · COSA · DOVE · COME (distanza in metri): { carta }',
  esegui: async (b, d) => {
    const s = await leggi(b), x = oggetto(oggetto(d).carta)
    if (x.effetto && !s.effetti.some((e) => e.codice === x.effetto)) throw new Errore('Effetto sconosciuto')
    if (!SPECIFICITA.includes(x.specificita as Specificita)) throw new Errore('Dove: scegli quanto è precisa la carta')
    const carta: CartaSonora = {
      codice: typeof x.codice === 'string' && s.carte.some((k) => k.codice === x.codice) ? x.codice : codice(s, 'c'),
      quando: testo(x.quando, 'il quando'), effetto: typeof x.effetto === 'string' ? x.effetto : '', specificita: x.specificita as Specificita,
      a: x.specificita === 'gioco' ? 'tutto il gioco' : testo(x.a, 'a cosa è legata'), volume: intensita(x.volume, 70), ciclo: !!x.ciclo, distanza: tondo(stretto(x.distanza, 1, 200, 6)),
    }
    s.carte = s.carte.some((k) => k.codice === carta.codice) ? s.carte.map((k) => k.codice === carta.codice ? carta : k) : [...s.carte, carta]
    s.carte.sort((p, q) => SPECIFICITA.indexOf(p.specificita) - SPECIFICITA.indexOf(q.specificita))
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.carta.togli', area, descrizione: 'Toglie una carta sonora (l\'effetto resta in libreria): { codice }',
  esegui: async (b, d) => { const s = await leggi(b); s.carte = s.carte.filter((k) => k.codice !== oggetto(d).codice); return fatto(b, s) },
})

simula({
  nome: 'suono.brano.aggiungi', area, descrizione: 'Aggiunge un brano trovato con la ricerca, in revisione, con tonalità, tempo, attacco e coda: { risultato, tonalita, tempo, battute, attacco, coda }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b)
    const { credito: c, anteprima, titolo } = credito(x.risultato)
    if (giaPreso(s, c)) throw new Errore('Questo brano è già nella libreria')
    const at = oggetto(x.attacco), co = oggetto(x.coda)
    s.brani.push({
      codice: codice(s, 'b'), nome: titolo.slice(0, 80), anteprima, credito: c, revisione: nuovaRevisione(),
      tonalita: testo(x.tonalita, 'la tonalità (serve al ponte)'), tempo: tondo(stretto(x.tempo, 40, 200, 90)), battute: tondo(stretto(x.battute, 4, 400, 32)),
      attacco: { intensita: intensita(at.intensita, 60), battute: tondo(stretto(at.battute, 1, 16, 2)) }, coda: { intensita: intensita(co.intensita, 40), battute: tondo(stretto(co.battute, 1, 16, 2)) },
    })
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.momento.salva', area, descrizione: 'Crea o cambia un momento clou: il brano, a cosa è legato e quanto è preciso, quando parte, se parte subito: { momento }',
  esegui: async (b, d) => {
    const s = await leggi(b), x = oggetto(oggetto(d).momento)
    if (!s.brani.some((k) => k.codice === x.brano)) throw new Errore('Scegli il brano')
    if (!SPECIFICITA.includes(x.specificita as Specificita)) throw new Errore('Scegli quanto è preciso il momento')
    const m: MomentoClou = {
      codice: typeof x.codice === 'string' && s.momenti.some((k) => k.codice === x.codice) ? x.codice : codice(s, 'm'),
      nome: testo(x.nome, 'il nome'), brano: x.brano as string, specificita: x.specificita as Specificita, a: x.specificita === 'gioco' ? 'tutto il gioco' : testo(x.a, 'a cosa è legato'),
      quando: testo(x.quando, 'il quando'), subito: !!x.subito,
    }
    s.momenti = s.momenti.some((k) => k.codice === m.codice) ? s.momenti.map((k) => k.codice === m.codice ? m : k) : [...s.momenti, m]
    return fatto(b, s)
  },
})
simula({
  nome: 'suono.momento.togli', area, descrizione: 'Toglie un momento clou (il brano resta in libreria): { codice }',
  esegui: async (b, d) => { const s = await leggi(b); s.momenti = s.momenti.filter((k) => k.codice !== oggetto(d).codice); return fatto(b, s) },
})
simula({
  nome: 'suono.momento.passaggio', area, descrizione: 'Come il direttore entra nel brano del momento e come ne esce, fase per fase: { codice }',
  esegui: async (b, d) => {
    const s = await leggi(b), m = s.momenti.find((k) => k.codice === oggetto(d).codice)
    const br = m && s.brani.find((k) => k.codice === m.brano)
    if (!m || !br) throw new Errore('Momento sconosciuto')
    return passaggio(s.direttore, br, m.subito, s.spartiti)
  },
})
simula({
  nome: 'suono.mixer.imposta', area, descrizione: 'Il volume di uno strato (orchestra, effetti, momenti), 0-100: { strato, livello }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b)
    if (!STRATI.includes(x.strato as StratoSuono)) throw new Errore('Strato sconosciuto')
    s.mixer[x.strato as StratoSuono] = intensita(x.livello, s.mixer[x.strato as StratoSuono])
    return fatto(b, s)
  },
})

// ---------- revisione degli asset del suono (RV2-RV6) ----------
function trovaAsset(s: StatoSuono, c: unknown) {
  const a = [...s.strumenti.flatMap((st) => st.pezzi), ...s.effetti, ...s.brani].find((x) => x.codice === c)
  if (!a) throw new Errore('Asset sconosciuto')
  return a
}
simula({
  nome: 'revisione.vota', area: 'Revisione', descrizione: 'Un pollice su o giù a un asset in revisione (il giù con un motivo); al decimo voto decide la maggioranza, 5 a 5 è pareggio: { codice, voto, motivo? }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b), r = trovaAsset(s, x.codice).revisione
    if (r.stato !== 'in revisione') throw new Errore(r.stato === 'pareggio' ? 'Pareggio: ora decide il master' : 'La revisione è chiusa')
    if (x.voto === 'si') r.si++
    else if (x.voto === 'no') { r.no++; if (typeof x.motivo === 'string' && x.motivo) r.motivi.push(x.motivo.slice(0, 60)) }
    else throw new Errore('Il voto è «si» o «no»')
    if (r.si + r.no >= 10) r.stato = r.si > r.no ? 'approvato' : r.no > r.si ? 'bocciato' : 'pareggio'
    return fatto(b, s)
  },
})
simula({
  nome: 'revisione.decidi', area: 'Revisione', descrizione: 'Il master approva o boccia subito un asset, o lo rimette in revisione: { codice, esito }',
  esegui: async (b, d) => {
    const x = oggetto(d), s = await leggi(b), a = trovaAsset(s, x.codice)
    if (x.esito === 'approvato' || x.esito === 'bocciato') a.revisione.stato = x.esito
    else if (x.esito === 'in revisione') a.revisione = nuovaRevisione()
    else throw new Errore('Esito sconosciuto')
    return fatto(b, s)
  },
})
