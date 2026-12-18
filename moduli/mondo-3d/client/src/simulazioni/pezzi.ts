// PEZZI 3D: LIBRERIA, REVISIONE ED EDITOR (demo approvata da Nico il 18/12/2026, passo 6 della strada).
// Qui sta tutto quello che deciderà il back: la libreria a matrioska, i filtri, le fasce del voto da 1 a 10, la
// priorità di cosa rifare, i gusti imparati dai voti, le varianti ammesse per famiglia, i tocchi correttivi e il
// lavoro dell'IA. I pezzi sono di prova (le sagome vere del cantiere oggetti arrivano col processo vero, F14/F42).
// Il punto di una nota è in % della foto finché il visore 3D comune non dà il punto in metri sul modello.
// SIMULAZIONE: va nel back (cantiere oggetti; il voto con la revisione F13 del core) quando Nico approva la pagina.

import { simula } from './catalogo.ts'
import type {
  Asse, EditorPezzo, ElencoPezzi, Esiti, Famiglia, Fascia, FiltroPezzi, GrigliaPezzo, Gusto, Nota, ParteVariante, PezzoVista,
  Ramo, RigaRifare, Segno, Strumento, TagVariante, Tocco, Variante,
} from '../../../forme/pezzi.ts'

// ---------- materiali (anteprima: nel back li dà la libreria dei materiali del distretto) ----------
const FINITURE: Record<Famiglia, Record<string, string>> = {
  legno: { chiaro: '#b8885a', medio: '#8a5a32', scuro: '#4e321e', dipinto: '#7a2e24', grezzo: '#9c8466' },
  pietra: { grigia: '#8f8c86', chiara: '#cfc6b0', rossiccia: '#9e6a4e', 'marmo bianco': '#d8d4cc', ardesia: '#4a5058' },
  metallo: { ferro: '#55555a', ottone: '#b08a3a', 'ferro arrugginito': '#6e4430' },
}
const TRAME: Record<Famiglia, string[]> = { legno: ['venature', 'venature larghe', 'liscio'], pietra: ['grana', 'marmo', 'liscia'], metallo: ['battuto', 'liscio'] }
/** forme ammesse del pezzo per famiglia: cambiando famiglia cambia anche la forma (pietra = lastra, non assi) */
const FORME: Record<string, Partial<Record<Famiglia, string[]>>> = {
  tavolo: { legno: ['assi', 'assi tonde'], pietra: ['lastra', 'bordo tondo', 'bordo a gradino'] },
  panca: { legno: ['assi'], pietra: ['lastra'] },
}
const PARTI_METALLO = new Set(['cerchi', 'ferramenta', 'rinforzi'])
const LISTA_TAG = ['legno', 'pietra', 'metallo', 'osteria', 'casa', 'villa', 'tempio', 'cantina', 'magazzino', 'porto', 'rovine', 'stalla',
  'prigione', 'cortile', 'festa', 'integro', 'trascurato', 'in rovina', 'ceto basso', 'ceto medio', 'ceto alto', 'medievale', 'universale']

// ---------- la libreria di prova ----------
interface Pezzo { id: string; nome: string; tipo: string; sg: string; og: string; parti: string[]; misure: Record<string, [number, number]>; varianti: Variante[] }
const ALBERO: { nome: string; figli: { nome: string; pezzi: string[] }[] }[] = [
  { nome: 'Arredi', figli: [{ nome: 'Tavoli', pezzi: ['tavolo'] }, { nome: 'Sedute', pezzi: ['sedia', 'panca'] }, { nome: 'Contenitori', pezzi: ['botte', 'cassa'] }, { nome: 'Letti', pezzi: ['letto'] }] },
  { nome: 'Strutture', figli: [{ nome: 'Porte', pezzi: ['porta'] }, { nome: 'Scale', pezzi: ['scala'] }, { nome: 'Travi', pezzi: ['trave'] }] },
  { nome: 'Superfici', figli: [{ nome: 'Pavimenti', pezzi: ['pavimento'] }] },
]
type N = [Segno, string, number?, number?]
type V = [string, Famiglia, string, string, string, string, number | null, number, string[], N[]?, string?]
const DATI: [string, string, string, string, string, string[], Record<string, [number, number]>, V[]][] = [
  ['tavolo', 'Tavolo da osteria', 'tavolo', 'sg-0001', 'og-0012', ['piano', 'gambe', 'traverse'], { lunghezza: [1.6, 1.6], larghezza: [0.8, 0.8], altezza: [0.76, 0.75], 'spessore piano': [0.05, 0.05] }, [
    ['Assi chiare', 'legno', 'chiaro', 'assi', 'integro', 'medio', 8, 14, ['osteria', 'casa'], [['+', "Fughe fra le assi leggibili anche dall'alto", 48, 38]]],
    ['Assi scure', 'legno', 'scuro', 'assi', 'integro', 'alto', 10, 6, ['osteria', 'villa'], [['+', 'Le venature scure sono proprio lo stile che voglio', 55, 42]]],
    ['Assi tonde', 'legno', 'medio', 'assi tonde', 'integro', 'medio', null, 3, ['osteria']],
    ['Lastra di pietra', 'pietra', 'grigia', 'lastra', 'integro', 'medio', 5, 2, ['cortile'], [['-', 'Lastra troppo sottile per essere pietra', 70, 55], ['+', 'Contorno spezzato bello', 30, 40]]],
    ['Marmo', 'pietra', 'marmo bianco', 'bordo a gradino', 'integro', 'alto', null, 1, ['villa', 'tempio']],
    ['Assi rovinate', 'legno', 'grezzo', 'assi', 'trascurato', 'basso', 6, 9, ['osteria', 'magazzino'], [['-', 'Crepe troppo regolari, sembrano disegnate', 45, 45]]],
  ]],
  ['sedia', 'Sedia', 'sedia', 'sg-0002', 'og-0014', ['seduta', 'schienale', 'gambe'], { larghezza: [0.45, 0.45], profondità: [0.45, 0.42], altezza: [0.9, 0.9], 'altezza seduta': [0.45, 0.46] }, [
    ['Semplice', 'legno', 'medio', 'schienale basso', 'integro', 'medio', 7, 22, ['osteria', 'casa']],
    ['Schienale alto', 'legno', 'scuro', 'schienale alto', 'integro', 'alto', 8, 5, ['villa']],
    ['Dipinta', 'legno', 'dipinto', 'schienale alto', 'integro', 'alto', null, 0, ['villa', 'festa']],
    ['Rotta', 'legno', 'grezzo', 'schienale basso', 'in rovina', 'basso', 2, 4, ['rovine'], [['-', 'Il legno sembra plastica, niente segni di usura', 55, 60]]],
  ]],
  ['panca', 'Panca', 'panca', 'sg-0004', 'og-0016', ['piano', 'gambe', 'traverse'], { lunghezza: [1.8, 1.8], larghezza: [0.3, 0.32], altezza: [0.45, 0.45] }, [
    ['Assi', 'legno', 'medio', 'assi', 'integro', 'medio', 7, 18, ['osteria', 'tempio']],
    ['Lunga scura', 'legno', 'scuro', 'assi', 'integro', 'medio', null, 2, ['osteria']],
    ['Di pietra', 'pietra', 'chiara', 'lastra', 'integro', 'medio', 3, 1, ['cortile'], [['-', "Dall'alto non si capisce che è una panca", 50, 50]]],
  ]],
  ['botte', 'Botte', 'botte', 'sg-0005', 'og-0031', ['doghe', 'cerchi'], { diametro: [0.7, 0.7], altezza: [0.95, 0.95] }, [
    ['Cerchi di ferro', 'legno', 'medio', 'grande', 'integro', 'medio', 9, 30, ['osteria', 'cantina', 'magazzino'], [], 'ferro'],
    ["Cerchi d'ottone", 'legno', 'scuro', 'grande', 'integro', 'alto', null, 0, ['cantina', 'villa'], [], 'ottone'],
    ['Vecchia', 'legno', 'grezzo', 'grande', 'trascurato', 'basso', 5, 11, ['cantina', 'porto'], [['-', 'Ruggine sui cerchi troppo arancione', 50, 30]], 'ferro arrugginito'],
    ['Piccola', 'legno', 'chiaro', 'piccola', 'integro', 'medio', null, 4, ['osteria'], [], 'ferro'],
  ]],
  ['cassa', 'Cassa', 'cassa', 'sg-0006', 'og-0033', ['assi', 'rinforzi'], { lunghezza: [0.8, 0.8], larghezza: [0.5, 0.5], altezza: [0.5, 0.5] }, [
    ['Semplice', 'legno', 'chiaro', 'angoli', 'integro', 'medio', 6, 25, ['magazzino', 'porto'], [['-', 'Angoli di metallo troppo grossi', 80, 60]], 'ferro'],
    ['Rinforzata', 'legno', 'scuro', 'rinforzata', 'integro', 'alto', null, 3, ['magazzino', 'villa'], [], 'ferro'],
    ['Sfondata', 'legno', 'grezzo', 'angoli', 'in rovina', 'basso', 1, 0, ['rovine'], [['-', 'Il buco è una macchia nera piatta', 62, 45]], 'ferro arrugginito'],
  ]],
  ['letto', 'Letto', 'letto', 'sg-0007', 'og-0040', ['telaio', 'materasso'], { lunghezza: [2.0, 2.0], larghezza: [1.0, 1.0], altezza: [0.5, 0.55] }, [
    ['Di paglia', 'legno', 'grezzo', 'paglia', 'integro', 'basso', 7, 8, ['casa', 'stalla']],
    ['Da locanda', 'legno', 'medio', 'lenzuola', 'integro', 'medio', 4, 12, ['osteria'], [['-', 'Coperta piatta, senza pieghe', 50, 45]]],
    ['A baldacchino', 'legno', 'scuro', 'baldacchino', 'integro', 'alto', null, 1, ['villa']],
  ]],
  ['porta', 'Porta', 'porta', 'sg-0010', 'og-0050', ['telaio', 'assi', 'ferramenta'], { larghezza: [1.0, 1.0], altezza: [2.1, 2.1], spessore: [0.06, 0.06] }, [
    ['Ad assi', 'legno', 'medio', 'semplice', 'integro', 'medio', 8, 40, ['casa', 'osteria'], [], 'ferro'],
    ['Rinforzata', 'legno', 'scuro', 'rinforzata', 'integro', 'alto', null, 6, ['villa', 'prigione'], [], 'ferro'],
    ['Sfondata', 'legno', 'grezzo', 'semplice', 'in rovina', 'basso', 3, 2, ['rovine'], [['-', 'Il buco non ha schegge', 55, 50]], 'ferro arrugginito'],
  ]],
  ['scala', 'Scala a pioli', 'scala', 'sg-0011', 'og-0055', ['cosciali', 'gradini'], { altezza: [2.4, 2.4], larghezza: [0.5, 0.5] }, [
    ['Di legno', 'legno', 'medio', 'pioli', 'integro', 'medio', 7, 9, ['casa', 'magazzino']],
    ['Scura', 'legno', 'scuro', 'pioli', 'integro', 'medio', null, 1, ['villa']],
  ]],
  ['trave', 'Trave', 'trave', 'sg-0012', 'og-0060', ['trave'], { lunghezza: [4.0, 4.0], sezione: [0.25, 0.25] }, [
    ['Squadrata', 'legno', 'medio', 'squadrata', 'integro', 'medio', 9, 35, ['casa', 'osteria', 'magazzino']],
    ['Grezza', 'legno', 'grezzo', 'grezza', 'integro', 'basso', null, 0, ['stalla']],
  ]],
  ['pavimento', 'Pavimento di pietra', 'pavimento', 'sg-0020', '—', ['lastre'], { lastra: [0.6, 0.6], spessore: [0.055, 0.055] }, [
    ['Pietra', 'pietra', 'grigia', 'lastre', 'integro', 'medio', 8, 50, ['osteria', 'tempio', 'villa'], [['+', 'Stile perfetto, è il riferimento', 50, 50]]],
    ['Pietra rovinata', 'pietra', 'grigia', 'lastre', 'trascurato', 'basso', 6, 14, ['rovine', 'cantina'], [['-', 'Troppe crepe uguali', 40, 55]]],
  ]],
]

export const fascia = (v: number | null): Fascia => v == null ? 'davotare' : v <= 3 ? 'togli' : v <= 6 ? 'rifare' : v <= 9 ? 'ok' : 'esempio'

function tagDi(v: Omit<Variante, 'tag'>, extra: string[]): TagVariante[] {
  // tag di prova: quelli dell'IA hanno la sua sicurezza (sotto 80 = da controllare)
  const l: TagVariante[] = [{ tag: v.famiglia, da: 'mano' }, { tag: v.finitura, da: 'IA', sicurezza: 96 }, { tag: v.forma, da: 'mano' },
    { tag: v.condizione, da: 'IA', sicurezza: v.condizione === 'integro' ? 98 : 81 }, { tag: 'ceto ' + v.ceto, da: 'IA', sicurezza: 74 + (v.nome.length % 20) },
    { tag: 'medievale', da: 'mano' }]
  extra.forEach((t, i) => l.push(i ? { tag: t, da: 'IA', sicurezza: 66 + (t.length * 7) % 30 } : { tag: t, da: 'mano' }))
  return l
}
function costruisci(): Pezzo[] {
  return DATI.map(([id, nome, tipo, sg, og, parti, misure, vs]) => ({
    id, nome, tipo, sg, og, parti, misure,
    varianti: vs.map(([vn, famiglia, finitura, forma, condizione, ceto, voto, usi, extra, note, metallo], i) => {
      const base = {
        codice: `${sg}-${String(i + 1).padStart(2, '0')}`, pezzo: id, nome: vn, famiglia, finitura, metallo, forma, condizione, ceto, voto,
        fascia: fascia(voto), usi, colore: FINITURE[famiglia][finitura], coloreMetallo: FINITURE.metallo[metallo ?? 'ferro'],
        note: (note ?? []).map(([segno, testo, x, y], k): Nota => ({ segno, testo, punto: x == null ? null : { x, y: y! }, parte: null, numero: k + 1 })),
      }
      return { ...base, tag: tagDi(base, extra) }
    }),
  }))
}

// ---------- lo stato (nel back: il database della libreria; qui nel browser, se c'è) ----------
interface Stato { pezzi: Pezzo[]; tolte: { variante: Variante; indice: number }[]; coda: string[]; tocchi: Record<string, Tocco[]>; superficie: Record<string, Record<string, number>>; versioni: Record<string, number>; noteIA: Record<string, EditorPezzo['noteIA']>; trame?: Record<string, Record<string, string>>; storia: Record<string, string[]> }
const CHIAVE = 'ng.mondo3d.pezzi.simulazione.1'
function carica(): Stato {
  try { const s = globalThis.localStorage?.getItem(CHIAVE); if (s) return JSON.parse(s) as Stato } catch { /* niente memoria: si riparte */ }
  return { pezzi: costruisci(), tolte: [], coda: [], tocchi: { 'sg-0001-01': [{ strumento: 't-luce', grado: 0.6, zona: 'piano' }, { strumento: 't-contatto', grado: 0.4, zona: 'gambe' }] }, superficie: {}, versioni: {}, noteIA: {}, storia: {} }
}
let S = carica()
function salva() { try { globalThis.localStorage?.setItem(CHIAVE, JSON.stringify(S)) } catch { /* pazienza */ } }
/** Riporta la libreria di prova all'inizio (per le prove). */
export function ricomincia() { try { globalThis.localStorage?.removeItem(CHIAVE) } catch { /* */ } S = carica() }

const tutte = () => S.pezzi.flatMap((p) => p.varianti)
function trova(codice: unknown): { v: Variante; p: Pezzo } {
  for (const p of S.pezzi) { const v = p.varianti.find((x) => x.codice === codice); if (v) return { v, p } }
  throw new Error(`Variante sconosciuta: ${String(codice)}`)
}
const pezzo = (id: unknown) => { const p = S.pezzi.find((x) => x.id === id); if (!p) throw new Error(`Pezzo sconosciuto: ${String(id)}`); return p }
const media = (l: number[]) => l.length ? Math.round(l.reduce((a, b) => a + b, 0) / l.length * 10) / 10 : null
function ricorda(v: Variante) { (S.storia[v.codice] ??= []).push(JSON.stringify(v)); if (S.storia[v.codice].length > 50) S.storia[v.codice].shift() }

function passa(v: Variante, f: FiltroPezzi, nomePezzo: string) {
  if (f.ramo?.length && !f.ramo.includes(v.pezzo)) return false
  if (f.fascia && f.fascia !== 'tutti' && !(f.fascia === v.fascia || (f.fascia === 'ok-esempio' && (v.fascia === 'ok' || v.fascia === 'esempio')))) return false
  for (const t of f.tag ?? []) if (!v.tag.some((x) => x.tag === t)) return false
  if (f.cerca && !`${nomePezzo} ${v.nome}`.toLowerCase().includes(f.cerca.toLowerCase())) return false
  return true
}
function vistaPezzo(p: Pezzo): PezzoVista {
  return {
    id: p.id, nome: p.nome, tipo: p.tipo, sg: p.sg, og: p.og, parti: p.parti, varianti: p.varianti,
    misure: Object.entries(p.misure).map(([nome, [catalogo, valore]]) => ({ nome, catalogo, valore, fuori: Math.abs(valore - catalogo) / catalogo > 0.15 })),
  }
}

// ---------- libreria e revisione ----------
export function albero(): Ramo[] {
  const r = (nome: string, pezzi: string[], livello: number): Ramo => ({
    nome, pezzi, livello, totale: pezzi.reduce((a, id) => a + pezzo(id).varianti.length, 0),
    davotare: pezzi.reduce((a, id) => a + pezzo(id).varianti.filter((v) => v.voto == null).length, 0),
  })
  const out = [r('Tutta la libreria 3D', S.pezzi.map((p) => p.id), 0)]
  for (const g of ALBERO) {
    out.push(r(g.nome, g.figli.flatMap((f) => f.pezzi), 1))
    for (const f of g.figli) { out.push(r(f.nome, f.pezzi, 2)); for (const id of f.pezzi) out.push(r(pezzo(id).nome, [id], 3)) }
  }
  return out
}
export function elenco(f: FiltroPezzi): ElencoPezzi {
  const conta = new Map<string, number>()
  tutte().forEach((v) => v.tag.forEach((t) => conta.set(t.tag, (conta.get(t.tag) ?? 0) + 1)))
  const gruppi = S.pezzi.map((p) => {
    const vs = p.varianti.filter((v) => passa(v, f, p.nome))
    return { pezzo: p.id, nome: p.nome, sg: p.sg, media: media(p.varianti.flatMap((v) => v.voto == null ? [] : [v.voto])), davotare: p.varianti.filter((v) => v.voto == null).length, totale: p.varianti.length, varianti: vs }
  }).filter((g) => g.varianti.length)
  const tag = [...conta].sort((a, b) => b[1] - a[1]).slice(0, 18).map(([tag, quante]) => ({ tag, quante }))
  for (const t of f.tag ?? []) if (!tag.some((x) => x.tag === t)) tag.push({ tag: t, quante: conta.get(t) ?? 0 })
  return { gruppi, tag, totale: gruppi.reduce((a, g) => a + g.varianti.length, 0) }
}
const ASSI: Record<Asse, (v: Variante) => string> = { materiale: (v) => `${v.famiglia} ${v.finitura}`, forma: (v) => v.forma, condizione: (v) => v.condizione, ceto: (v) => v.ceto }
export function griglia(id: unknown, righe: Asse, colonne: Asse, f: FiltroPezzi = {}): GrigliaPezzo {
  const p = pezzo(id), R = [...new Set(p.varianti.map(ASSI[righe]))], C = [...new Set(p.varianti.map(ASSI[colonne]))]
  const ammesse = FORME[p.tipo]
  const celle = R.flatMap((riga) => C.map((colonna) => {
    const varianti = p.varianti.filter((v) => ASSI[righe](v) === riga && ASSI[colonne](v) === colonna && passa(v, f, p.nome))
    let esclusa: string | null = null
    if (ammesse && !varianti.length) {
      const fam = (righe === 'materiale' ? riga : colonne === 'materiale' ? colonna : '').split(' ')[0] as Famiglia
      const forma = righe === 'forma' ? riga : colonne === 'forma' ? colonna : ''
      if (fam && forma && ammesse[fam] && !ammesse[fam]!.includes(forma)) esclusa = fam === 'pietra' ? 'la pietra non fa assi' : `il ${fam} non fa «${forma}»`
    }
    return { riga, colonna, varianti, esclusa }
  }))
  return { righe: R, colonne: C, celle }
}
export function vota(codice: unknown, voto: unknown): Variante {
  const { v } = trova(codice)
  if (voto !== null && !(Number.isInteger(voto) && (voto as number) >= 1 && (voto as number) <= 10)) throw new Error('Il voto va da 1 a 10')
  ricorda(v); v.voto = voto as number | null; v.fascia = fascia(v.voto); salva(); return v
}
export function nota(codice: unknown, segno: unknown, testo: unknown, punto: unknown, parte: unknown): Variante {
  const { v } = trova(codice)
  const t = String(testo ?? '').trim(); if (!t) throw new Error('La nota è vuota')
  const pt = punto && typeof punto === 'object' ? punto as { x: number; y: number } : null
  ricorda(v)
  v.note.push({ segno: segno === '+' ? '+' : '-', testo: t, punto: pt ? { x: Math.round(pt.x), y: Math.round(pt.y) } : null, parte: parte ? String(parte) : null, numero: v.note.length + 1 })
  salva(); return v
}
export function tag(codice: unknown, aggiungi: unknown, togli: unknown): Variante {
  const { v } = trova(codice)
  ricorda(v)
  if (typeof togli === 'string') v.tag = v.tag.filter((t) => t.tag !== togli)
  if (typeof aggiungi === 'string') {
    if (!LISTA_TAG.includes(aggiungi)) throw new Error(`«${aggiungi}» non è nella lista dei tag`)
    const c = v.tag.find((t) => t.tag === aggiungi)
    // toccare un tag dell'IA lo rende «a mano»: diventa un esempio per lei
    if (c) { c.da = 'mano'; delete c.sicurezza } else v.tag.push({ tag: aggiungi, da: 'mano' })
  }
  salva(); return v
}
export function esiti(): Esiti {
  const rifare: RigaRifare[] = S.pezzi.flatMap((p) => p.varianti.filter((v) => v.fascia === 'rifare').map((v) => {
    const neg = v.note.filter((n) => n.segno === '-')
    // priorità: voto basso + quanto è usata + note negative (prima si rifà ciò che si vede di più ed è venuto peggio)
    const punti = (7 - v.voto!) * 3 + Math.min(v.usi, 20) / 2 + neg.length * 2
    return { variante: v, nomePezzo: p.nome, punti, priorita: punti >= 12 ? 'alta' : punti >= 7 ? 'media' : 'bassa',
      perche: `${neg.map((n) => n.testo).join(' · ') || "nessuna nota: l'IA chiederà cosa non va"} · usata in ${v.usi}`, } as RigaRifare
  })).sort((a, b) => b.punti - a.punti)
  const togliere = S.pezzi.flatMap((p) => p.varianti.filter((v) => v.fascia === 'togli').map((v) => ({ variante: v, nomePezzo: p.nome })))
  const gusti: Gusto[] = []
  for (const asse of Object.keys(ASSI) as Asse[]) {
    const g = new Map<string, number[]>()
    tutte().filter((v) => v.voto != null).forEach((v) => { const k = asse === 'ceto' ? 'ceto ' + v.ceto : ASSI[asse](v); g.set(k, [...(g.get(k) ?? []), v.voto!]) })
    ;[...g].map(([valore, l]) => ({ asse, valore, media: media(l)!, voti: l.length, fascia: fascia(Math.round(media(l)!)) }))
      .sort((a, b) => b.media - a.media).forEach((x) => gusti.push(x))
  }
  const note = tutte().flatMap((v) => v.note)
  return { rifare, togliere, gusti, piace: note.filter((n) => n.segno === '+').map((n) => n.testo), nonPiace: note.filter((n) => n.segno === '-').map((n) => n.testo) }
}
export function togliVariante(codice: unknown): { tolta: string } {
  const { v, p } = trova(codice)
  // nel back: va negli scarti permanenti, così l'IA non la ripropone; dove era usata resta il segno «manca»
  S.tolte.push({ variante: v, indice: p.varianti.indexOf(v) }); p.varianti = p.varianti.filter((x) => x !== v); salva()
  return { tolta: v.codice }
}
export function rimetti(codice: unknown): Variante {
  const i = S.tolte.findIndex((t) => t.variante.codice === codice); if (i < 0) throw new Error('Non c\u2019è niente da rimettere')
  const [{ variante, indice }] = S.tolte.splice(i, 1); pezzo(variante.pezzo).varianti.splice(indice, 0, variante); salva(); return variante
}

// ---------- editor ----------
const STRUMENTI: Strumento[] = [
  { id: 'gira', gruppo: 'Guardare', segno: '✋', nome: 'Gira e avvicina', cosa: 'Trascina per girare intorno al pezzo, rotella per avvicinarti. Non cambia niente del pezzo.', consigli: ['F inquadra tutto il pezzo', 'le camere in alto mostrano il pezzo come lo vedrà il Codex'] },
  { id: 'parte', gruppo: 'Scegliere', segno: '▣', nome: 'Scegli una parte', cosa: 'Il clic sul modello sceglie una parte (piano, gambe…). I pannelli a destra mostrano solo i campi di quella parte; i cambi valgono per lei.', consigli: ['clic nel vuoto = di nuovo tutto il pezzo'] },
  { id: 'punto', gruppo: 'Scegliere', segno: '📍', nome: 'Nota in un punto', cosa: "Il clic appunta una puntina numerata nel punto del modello e apre la nota. La nota va all'IA come richiesta (lei cambia la forma) o resta come promemoria.", consigli: ['la puntina resta attaccata alla parte anche se la forma cambia', 'le note aperte si vedono in «Note per l\u2019IA»'] },
  { id: 'misura', gruppo: 'Modificare', segno: '📏', nome: 'Misura', cosa: 'Mostra le quote in metri sul modello; cambiandole cambi il pezzo. Oltre il 15% dalla misura del catalogo la quota diventa arancione.', consigli: ['le stesse misure sono nella linguetta «Misure»', 'le parti collegate seguono (gambe col piano)'] },
  { id: 'pennello', gruppo: 'Modificare', segno: '🖌', nome: 'Pennello', opzioni: 'pennello', cosa: 'Dipinge sulla parte scelta, direttamente sul modello. Colore aggiunge tinta; Incidi scava un segno fino a 4 mm; Alza fa un piccolo rilievo; Gomma toglie i tratti.', consigli: ['serve per segni, macchie, scritte, graffi', 'fino a 256 tratti per parte; per lavori grossi «Apri in ArmorPaint»'] },
  { id: 'piastra', gruppo: 'Modificare', segno: '🛡', nome: 'Piastra', opzioni: 'piastra', cosa: 'Il clic posa una piastra (ferro, ottone, cuoio) sulla superficie della parte, con spessore e ombra vera: rinforzi, borchie, toppe.', consigli: ['una parte alla volta', '«Togli tutte» rimette la parte com\u2019era'] },
  { id: 't-luce', gruppo: 'Tocchi correttivi', segno: '✦', nome: 'Filo di luce', opzioni: 'tocco', cosa: 'Accende un filo di luce sugli spigoli della zona scelta, come se lo smusso prendesse il sole: il bordo si stacca dal resto e si legge anche da lontano.', consigli: ['lo smusso deve esistere davvero nel modello: il tocco lo fa risaltare, non lo inventa'] },
  { id: 't-ingrossa', gruppo: 'Tocchi correttivi', segno: '⊕', nome: 'Ingrossa parte', opzioni: 'tocco', cosa: "Ingrossa la parte scelta (gambe, cerchi, maniglie) quanto dice il grado, così resta leggibile dall'alto anche quando è sottile.", consigli: ['le parti collegate seguono: niente pezzi che si staccano'] },
  { id: 't-venatura', gruppo: 'Tocchi correttivi', segno: '≈', nome: 'Venatura mossa', opzioni: 'tocco', cosa: 'Muove le venature del legno nella zona: meno righe dritte e uguali, più onde e nodi naturali.', consigli: ['solo famiglia legno'] },
  { id: 't-scheggia', gruppo: 'Tocchi correttivi', segno: '◣', nome: 'Scheggia', opzioni: 'tocco', cosa: 'Rompe gli spigoli della zona con piccole scheggiature irregolari, ognuna diversa; il grado dice quante e quanto profonde.', consigli: ['per pezzi trascurati o in rovina'] },
  { id: 't-contatto', gruppo: 'Tocchi correttivi', segno: '◒', nome: 'Ombra di contatto', opzioni: 'tocco', cosa: 'Scurisce dove il pezzo tocca il pavimento o dove due parti si incontrano, così il pezzo poggia e non sembra sospeso.', consigli: ['vale per tutto il pezzo o per un punto d\u2019appoggio'] },
  { id: 'foto', gruppo: 'Portare fuori', segno: '📷', nome: 'Foto dal modello', cosa: 'Scatta la foto del pezzo con la camera del livello scelto (Luogo 90°, Zona 80°), fondo trasparente. È la foto che usano libreria, mappe e revisione.', consigli: ['si rifà da sola quando salvi una versione nuova'] },
  { id: 'esterno', gruppo: 'Portare fuori', segno: '↗', nome: 'Apri in Blender / ArmorPaint', cosa: 'Per lavori che qui non si fanno (scolpire, pittura seria): apre il pezzo nel programma dal centralino; quando salvi lì il pezzo torna qui come versione nuova.', consigli: ['programmi del modulo Mondo 3D, facoltativi all\u2019installazione'] },
]
const FASI_IA = ['Leggo le note', 'Cambio la forma', 'Ricalcolo', 'Controllo', 'Pronto']
const SUPERFICIE0 = { tinta: 0, saturazione: 100, luce: 100, contrasto: 100, scala: 100, smussi: 30, polvere: 10, sporco: 20 }

function famigliaParte(v: Variante, parte: string): Famiglia { return PARTI_METALLO.has(parte) ? 'metallo' : v.famiglia }
function parti(v: Variante, p: Pezzo): ParteVariante[] {
  return p.parti.map((parte, i) => {
    const famiglia = famigliaParte(v, parte), forme = i === 0 ? FORME[p.tipo]?.[famiglia] ?? [v.forma] : ['base']
    return { parte, famiglia, finitura: famiglia === v.famiglia ? v.finitura : v.metallo ?? 'ferro', trama: S.trame?.[v.codice]?.[parte] ?? TRAME[famiglia][0], forma: i === 0 ? v.forma : 'base', finiture: Object.keys(FINITURE[famiglia]), trame: TRAME[famiglia], forme }
  })
}
function combinazioni(p: Pezzo) {
  const fam = [...new Set(p.varianti.map((v) => v.famiglia))]
  let tutte = 0, escluse = 0
  for (const f of (Object.keys(FINITURE) as Famiglia[]).filter((x) => x !== 'metallo')) {
    const forme = Object.values(FORME[p.tipo] ?? {}).flat().length || 1
    const ok = FORME[p.tipo]?.[f]?.length ?? (fam.includes(f) ? 1 : 0)
    tutte += Object.keys(FINITURE[f]).length * forme; escluse += Object.keys(FINITURE[f]).length * (forme - ok)
  }
  const fatte = p.varianti.length
  return { tutte, escluse, fatte, mancanti: Math.max(0, tutte - escluse - fatte) }
}
export function editor(codice: unknown): EditorPezzo {
  const { v, p } = trova(codice)
  const ora = v.voto == null ? 4 : 5
  const fasi = ['Forma', 'Parti e varianti', 'Superficie', 'Scheda NG', 'In revisione'].map((nome, i) => ({ nome, stato: (i < ora ? 'fatta' : i === ora ? 'ora' : 'dopo') as 'fatta' | 'ora' | 'dopo' }))
  const n = S.versioni[v.codice] ?? 4
  return {
    variante: v, pezzo: vistaPezzo(p), parti: parti(v, p), tocchi: S.tocchi[v.codice] ?? [], fasi,
    minimo: 'Minimo per mandare in revisione: forma, almeno una variante, scheda con codice e misure',
    combinazioni: combinazioni(p), versioni: Array.from({ length: n }, (_, i) => `Versione ${n - i}${i === 0 ? ' · ora' : ''}`),
    ia: { fase: S.coda.includes(v.codice) ? 1 : 4, fasi: FASI_IA, lavoro: S.coda.includes(v.codice) ? 'rifaccio la variante dalle note' : 'niente in corso' },
    noteIA: S.noteIA[v.codice] ?? [], superficie: { ...SUPERFICIE0, ...S.superficie[v.codice] },
  }
}
export function cambiaParte(codice: unknown, parte: unknown, x: Record<string, unknown>): EditorPezzo & { avviso?: string } {
  const { v, p } = trova(codice)
  const pa = String(parte); if (!p.parti.includes(pa)) throw new Error(`Parte sconosciuta: ${pa}`)
  // un cambio rifiutato non lascia niente a metà e non entra nella storia dell'Annulla
  const prima = JSON.stringify(v)
  try { const avviso = cambia(v, p, pa, x); S.storia[v.codice] = [...(S.storia[v.codice] ?? []), prima].slice(-50); salva(); return { ...editor(codice), avviso } }
  catch (e) { Object.assign(v, JSON.parse(prima)); throw e }
}
function cambia(v: Variante, p: Pezzo, pa: string, x: Record<string, unknown>): string | undefined {
  let avviso: string | undefined
  const metallica = PARTI_METALLO.has(pa)
  if (typeof x.famiglia === 'string' && !metallica && x.famiglia !== v.famiglia) {
    const f = x.famiglia as Famiglia; if (!FINITURE[f]) throw new Error(`Famiglia sconosciuta: ${f}`)
    // cambiando famiglia cambia tutto il pacchetto: finitura, trama e forma passano alle prime ammesse
    v.famiglia = f; v.finitura = Object.keys(FINITURE[f])[0]
    const forme = FORME[p.tipo]?.[f]; if (forme && !forme.includes(v.forma)) v.forma = forme[0]
    avviso = `Famiglia ${f}: finitura «${v.finitura}», trama «${TRAME[f][0]}»${forme ? `, forma «${v.forma}»` : ''}`
  }
  if (typeof x.finitura === 'string') {
    if (metallica) { if (!FINITURE.metallo[x.finitura]) throw new Error('Finitura non ammessa'); v.metallo = x.finitura; v.coloreMetallo = FINITURE.metallo[x.finitura] }
    else { if (!FINITURE[v.famiglia][x.finitura]) throw new Error('Finitura non ammessa per la famiglia'); v.finitura = x.finitura }
  }
  if (typeof x.forma === 'string' && pa === p.parti[0]) {
    const forme = FORME[p.tipo]?.[v.famiglia] ?? [v.forma]; if (!forme.includes(x.forma)) throw new Error('Forma non ammessa per la famiglia'); v.forma = x.forma
  }
  if (typeof x.trama === 'string') {
    if (!TRAME[famigliaParte(v, pa)].includes(x.trama)) throw new Error('Trama non ammessa per la famiglia')
    ;((S.trame ??= {})[v.codice] ??= {})[pa] = x.trama
  }
  if (typeof x.famiglia === 'string' && S.trame?.[v.codice]) delete S.trame[v.codice][pa]
  v.colore = FINITURE[v.famiglia][v.finitura]
  return avviso
}
export function misura(codice: unknown, nome: unknown, valore: unknown): EditorPezzo {
  const { p } = trova(codice); const m = p.misure[String(nome)]; const n = Number(valore)
  if (!m) throw new Error('Misura sconosciuta'); if (!(n > 0)) throw new Error('La misura va in metri, più di zero')
  m[1] = Math.round(n * 1000) / 1000; salva(); return editor(codice)
}
export function superficie(codice: unknown, chiave: unknown, valore: unknown): EditorPezzo {
  trova(codice); const k = String(chiave); if (!(k in SUPERFICIE0)) throw new Error('Cursore sconosciuto')
  ;(S.superficie[String(codice)] ??= {})[k] = Number(valore); salva(); return editor(codice)
}
export function tocco(codice: unknown, strumento: unknown, grado: unknown, zona: unknown): EditorPezzo {
  const { v, p } = trova(codice); const s = STRUMENTI.find((x) => x.id === strumento && x.opzioni === 'tocco')
  if (!s) throw new Error('Non è un tocco correttivo'); const g = Number(grado); if (!(g >= 0 && g <= 1)) throw new Error('Il grado va da 0 a 1')
  const z = String(zona); if (!p.parti.includes(z)) throw new Error(`Zona sconosciuta: ${z}`)
  if (s.id === 't-venatura' && famigliaParte(v, z) !== 'legno') throw new Error('La venatura mossa vale solo sul legno')
  const l = (S.tocchi[v.codice] ??= []).filter((t) => t.strumento !== s.id); l.push({ strumento: s.id, grado: Math.round(g * 100) / 100, zona: z }); S.tocchi[v.codice] = l
  salva(); return editor(codice)
}
export function togliTocco(codice: unknown, strumento: unknown): EditorPezzo {
  trova(codice); S.tocchi[String(codice)] = (S.tocchi[String(codice)] ?? []).filter((t) => t.strumento !== strumento); salva(); return editor(codice)
}
export function notaIA(codice: unknown, testo: unknown, tipo: unknown, punto: unknown, parte: unknown): EditorPezzo {
  const { v } = trova(codice); const t = String(testo ?? '').trim(); if (!t) throw new Error('La nota è vuota')
  if (punto) nota(codice, '-', t, punto, parte)
  const l = (S.noteIA[v.codice] ??= [])
  l.push({ numero: l.length + 1, testo: t, stato: tipo === 'nota' ? 'fatta' : 'in corso', risposta: tipo === 'nota' ? 'la terrò presente' : 'ci sto lavorando' })
  if (tipo !== 'nota' && !S.coda.includes(v.codice)) S.coda.push(v.codice)
  salva(); return editor(codice)
}
export function annulla(codice: unknown): EditorPezzo {
  const { v, p } = trova(codice); const st = S.storia[v.codice]; if (!st?.length) throw new Error('Niente da annullare')
  const prima = JSON.parse(st.pop()!) as Variante; p.varianti[p.varianti.indexOf(v)] = prima; salva(); return editor(codice)
}

// ---------- le azioni (stessi nomi che avrà il back) ----------
type D = Record<string, unknown>
const area = 'Mondo 3D · Pezzi'
const sim = (nome: string, descrizione: string, esegui: (x: D) => unknown) => simula({ nome, area, descrizione, esegui })
const filtro = (x: D): FiltroPezzi => ({ ramo: Array.isArray(x.ramo) ? x.ramo as string[] : null, fascia: (x.fascia as FiltroPezzi['fascia']) ?? 'tutti', tag: Array.isArray(x.tag) ? x.tag as string[] : [], cerca: typeof x.cerca === 'string' ? x.cerca : '' })

sim('mondo3d.pezzi.albero', 'La libreria 3D a matrioska (gruppo › famiglia › pezzo) con quante varianti aspettano il voto.', () => albero())
sim('mondo3d.pezzi.elenco', 'Le varianti che passano i filtri (ramo, fascia del voto, tag, ricerca), raggruppate per pezzo, e i tag più usati.', (x) => elenco(filtro(x)))
sim('mondo3d.pezzi.tag', 'La lista chiusa dei tag che si possono dare a un pezzo.', () => LISTA_TAG)
sim('mondo3d.pezzi.esiti', 'Cosa nasce dai voti: da rifare per priorità, da togliere, gusti imparati.', () => esiti())
sim('mondo3d.pezzi.strumenti', "Gli strumenti dell'editor del pezzo, ognuno con cosa fa per iscritto.", () => STRUMENTI)
sim('mondo3d.pezzo.leggi', 'Un pezzo con misure, parti e varianti.', (x) => vistaPezzo(pezzo(x.pezzo)))
sim('mondo3d.pezzo.griglia', 'Le varianti di un pezzo in una griglia a due assi, con le combinazioni mancanti ed escluse.', (x) => griglia(x.pezzo, (x.righe as Asse) ?? 'materiale', (x.colonne as Asse) ?? 'forma', filtro(x)))
sim('mondo3d.variante.vota', 'Il voto da 1 a 10 (null = di nuovo da votare): 1-3 si toglie, 4-6 da rifare, 7-9 va bene, 10 esempio.', (x) => vota(x.variante, x.voto ?? null))
sim('mondo3d.variante.nota', 'Una nota col segno (+ mi piace, - non mi piace), facoltativa la puntina in un punto del modello.', (x) => nota(x.variante, x.segno, x.testo, x.punto, x.parte))
sim('mondo3d.variante.tag', 'Aggiunge un tag dalla lista o ne toglie uno; toccare un tag dell\u2019IA lo rende a mano.', (x) => tag(x.variante, x.aggiungi, x.togli))
sim('mondo3d.variante.togli', 'Toglie la variante dalla libreria (scarti permanenti); si rimette con mondo3d.variante.rimetti.', (x) => togliVariante(x.variante))
sim('mondo3d.variante.rimetti', 'Rimette una variante appena tolta (Annulla).', (x) => rimetti(x.variante))
sim('mondo3d.variante.rifai', "Mette la variante in coda all'IA per rifarla dalle note.", (x) => { const { v } = trova(x.variante); if (!S.coda.includes(v.codice)) S.coda.push(v.codice); salva(); return { coda: S.coda.length } })
sim('mondo3d.pezzo.combinazione', "Chiede all'IA una combinazione che manca nella griglia.", (x) => { pezzo(x.pezzo); return { richiesta: `${String(x.riga)} × ${String(x.colonna)}` } })
sim('mondo3d.editor.leggi', "Tutto quello che serve all'editor del pezzo per una variante.", (x) => editor(x.variante))
sim('mondo3d.editor.parte', 'Cambia famiglia, finitura, trama o forma di una parte; il cambio di famiglia porta con sé finitura, trama e forma.', (x) => cambiaParte(x.variante, x.parte, x))
sim('mondo3d.editor.misura', 'Cambia una misura in metri del pezzo.', (x) => misura(x.variante, x.nome, x.valore))
sim('mondo3d.editor.superficie', 'Un cursore della superficie (tinta, saturazione, luce, contrasto, scala, smussi, polvere, sporco).', (x) => superficie(x.variante, x.chiave, x.valore))
sim('mondo3d.editor.tocco', 'Applica o aggiorna un tocco correttivo (grado 0-1 su una zona), salvato col pezzo.', (x) => tocco(x.variante, x.strumento, x.grado, x.zona))
sim('mondo3d.editor.tocco.togli', 'Toglie un tocco correttivo dal pezzo.', (x) => togliTocco(x.variante, x.strumento))
sim('mondo3d.editor.nota', "Una nota o una richiesta all'IA, con parte e punto se c'è.", (x) => notaIA(x.variante, x.testo, x.tipo, x.punto, x.parte))
sim('mondo3d.editor.annulla', "Torna al passo di prima della variante.", (x) => annulla(x.variante))
sim('mondo3d.editor.salva', 'Salva come versione nuova: la precedente resta, la foto si rifà da sola.', (x) => { const { v } = trova(x.variante); S.versioni[v.codice] = (S.versioni[v.codice] ?? 4) + 1; salva(); return editor(x.variante) })
sim('mondo3d.editor.revisione', 'Manda la variante in revisione: torna «da votare».', (x) => vota(x.variante, null))
sim('mondo3d.editor.combinazioni', "L'IA crea le combinazioni ammesse che mancano e le mette in revisione.", (x) => ({ create: combinazioni(pezzo(x.pezzo)).mancanti }))
