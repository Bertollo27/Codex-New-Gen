// IL VOCABOLARIO DELLE PROPRIETÀ: cosa si può scrivere su una forma del progetto grezzo.
// Le CHIAVI sono del motore e fisse (tipo, materiale, tinta, ordine, condizione, ceto, uso, animazione, suono, dettaglio): la cottura
// sa cosa farne. I VALORI sono dati della campagna e crescono col lavoro: ognuno ha un codice fisso pv-XXXX che
// non cambia se lo si rinomina, così le forme lo richiamano senza cercare. Il motore non conosce nessun gioco:
// la base qui sotto è neutra (materiali e usi comuni), il resto lo aggiunge il master o il pacchetto del gioco.

import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { Errore, type Contesto } from './catalogo.ts'
import type { Proprieta, Valore, Vocabolario } from '../condiviso.ts'

export const PROPRIETA: Proprieta[] = [
  { chiave: 'tipo', nome: 'Tipo', spiegazione: 'Che cosa è la forma (tavolo, muro, albero): dice alla cottura quale modello della libreria metterci.', tipo: 'valori' },
  { chiave: 'materiale', nome: 'Materiale', spiegazione: 'Di che cosa è fatta: dà il colore del grezzo e il materiale dipinto.', tipo: 'valori', colore: true },
  { chiave: 'tinta', nome: 'Tinta', spiegazione: 'Un colore che cambia quello del materiale (stoffa rossa, legno sbiancato).', tipo: 'valori', colore: true },
  // ordine e condizione hanno le stesse parole degli assi della situazione di NG (vocabolario unico, Nico 15/12/2026)
  { chiave: 'ordine', nome: 'Ordine', spiegazione: 'Com\'è tenuto: curato, vissuto, in disordine, devastato. Senza: vissuto.', tipo: 'valori' },
  { chiave: 'condizione', nome: 'Condizione', spiegazione: 'Come sta: integro, trascurato, abbandonato, in rovina, bruciato. Senza: integro.', tipo: 'valori' },
  { chiave: 'ceto', nome: 'Ceto', spiegazione: 'Di chi è: povero, comune, ricco. Sceglie materiali e finiture. Senza: comune.', tipo: 'valori' },
  { chiave: 'uso', nome: 'Uso', spiegazione: 'Che cosa ci fanno le figure: sedersi, dormire, aprire. Diventa un posto d\'uso nelle maschere.', tipo: 'valori' },
  { chiave: 'animazione', nome: 'Animazione', spiegazione: 'Il movimento che la forma porta con sé (fiamma, acqua che scorre).', tipo: 'valori' },
  { chiave: 'suono', nome: 'Suono', spiegazione: 'La sorgente sonora attaccata alla forma (camino, fontana).', tipo: 'valori' },
  { chiave: 'dettaglio', nome: 'Dettaglio', spiegazione: 'Da quale livello di dettaglio la forma compare: 0 sempre, 3 solo da vicinissimo.', tipo: 'numero', min: 0, max: 3 },
]

// la base neutra con cui nasce il vocabolario di una campagna
const BASE: Omit<Valore, 'codice'>[] = [
  ...[['pietra', '#8d8a82'], ['mattoni', '#9c5a43'], ['intonaco', '#d9cfba'], ['legno chiaro', '#b88a57'], ['legno scuro', '#6b4a2f'],
    ['paglia', '#d4b86a'], ['tegole', '#a4553b'], ['ferro', '#5b5e63'], ['terra battuta', '#8a6d4c'], ['erba', '#6f8f45'],
    ['acqua', '#4f7fa3'], ['stoffa', '#a89c88'], ['vetro', '#a9c7cf']].map(([nome, colore]) => ({ proprieta: 'materiale', nome, colore })),
  ...[['rosso', '#9b3b32'], ['verde', '#4d6e3b'], ['blu', '#3b5375'], ['nero', '#2b2a28'], ['bianco', '#ece6d8']].map(([nome, colore]) => ({ proprieta: 'tinta', nome, colore })),
  ...['muro', 'pavimento', 'tetto', 'porta', 'finestra', 'scala', 'tavolo', 'sedia', 'panca', 'letto', 'armadio', 'scaffale', 'cassa', 'botte', 'camino', 'albero', 'roccia']
    .map((nome) => ({ proprieta: 'tipo', nome })),
  // qui c'era la vecchia proprietà «stato»: stessi posti, quindi stessi codici, passati a ordine e condizione
  { proprieta: 'ordine', nome: 'curato' }, { proprieta: 'ordine', nome: 'in disordine' },
  { proprieta: 'condizione', nome: 'in rovina' }, { proprieta: 'condizione', nome: 'abbandonato' },
  ...['sedersi', 'dormire', 'aprire', 'appoggiare', 'salire'].map((nome) => ({ proprieta: 'uso', nome })),
  ...['fiamma', 'acqua che scorre', 'fumo', 'foglie al vento'].map((nome) => ({ proprieta: 'animazione', nome })),
  ...['fuoco che scoppietta', 'acqua', 'vento'].map((nome) => ({ proprieta: 'suono', nome })),
  ...['vissuto', 'devastato'].map((nome) => ({ proprieta: 'ordine', nome })),
  ...['integro', 'trascurato', 'bruciato', 'in ricostruzione'].map((nome) => ({ proprieta: 'condizione', nome })),
  ...['povero', 'comune', 'ricco'].map((nome) => ({ proprieta: 'ceto', nome })),
  // la libreria dei materiali (Nico 15/12/2026): parole nuove sempre in fondo, così i codici di prima non cambiano
  ...['trave', 'palo', 'tronco'].map((nome) => ({ proprieta: 'tipo', nome })),
  ...[['marmo', '#e6e1d6'], ['ardesia', '#4a5058'], ['cotto', '#b8654a']].map(([nome, colore]) => ({ proprieta: 'materiale', nome, colore })),
  ...[['bronzo', '#8c6a3c'], ['oro', '#c9a23c']].map(([nome, colore]) => ({ proprieta: 'materiale', nome, colore })),
  ...['grata', 'cancello', 'lanterna', 'pentola', 'statua', 'arma', 'scudo'].map((nome) => ({ proprieta: 'tipo', nome })),
  ...[['cuoio', '#7a5234'], ['pelliccia', '#8a7058']].map(([nome, colore]) => ({ proprieta: 'materiale', nome, colore })),
  ...['tappeto', 'tenda', 'sacco', 'bandiera', 'corda'].map((nome) => ({ proprieta: 'tipo', nome })),
  ...[['fango', '#5a4530'], ['sabbia', '#d6c08e'], ['ghiaia', '#9a958b'], ['erba secca', '#b49e5c'], ['sottobosco', '#5e4a30'], ['neve', '#eef1f5'], ['ghiaccio', '#bcd6e2']]
    .map(([nome, colore]) => ({ proprieta: 'materiale', nome, colore })),
  ...['terreno', 'strada', 'mare', 'fiume', 'lago', 'palude', 'cespuglio', 'siepe'].map((nome) => ({ proprieta: 'tipo', nome })),
  ...[['cristallo', '#dfe8f2'], ['ceramica', '#c98a5e'], ['cera', '#e8d8a8'], ['osso', '#e2d8c0']].map(([nome, colore]) => ({ proprieta: 'materiale', nome, colore })),
  ...['bottiglia', 'vaso', 'piatto', 'candela', 'ossa'].map((nome) => ({ proprieta: 'tipo', nome })),
  // le sagome degli oggetti (Nico 15/12/2026)
  ...['sgabello'].map((nome) => ({ proprieta: 'tipo', nome })),
]
/** La parola che vale quando la forma non ne scrive una (come la base degli assi della situazione). */
export const SENZA: Record<string, string> = { ordine: 'vissuto', condizione: 'integro', ceto: 'comune' }
/** I codici che erano della vecchia «stato» (posti 32-35 della base) e dove sono andati. */
const VECCHIO_STATO: Record<string, string> = { ordinato: 'curato', 'in disordine': 'in disordine', rotto: 'in rovina', abbandonato: 'abbandonato' }

interface FileVocabolario { prossimo: number; valori: Valore[] }
const MEMORIA = new Map<string, FileVocabolario>()
const percorso = (ctx: Contesto) => join(ctx.dati, 'mondo-3d', 'vocabolario.json')
export const codiceValore = (n: number) => `pv-${String(n).padStart(4, '0')}`
/** Il codice fisso di un valore della base neutra (resta lo stesso anche se il master lo rinomina). */
export const codiceBase = (proprieta: string, nome: string) => {
  const i = BASE.findIndex((b) => b.proprieta === proprieta && b.nome === nome)
  return i < 0 ? undefined : codiceValore(i + 1)
}

function carica(ctx: Contesto): FileVocabolario {
  const m = MEMORIA.get(ctx.dati)
  if (m) return m
  const f = percorso(ctx)
  const v: FileVocabolario = existsSync(f) ? JSON.parse(readFileSync(f, 'utf8'))
    : { prossimo: BASE.length + 1, valori: BASE.map((b, i) => ({ codice: codiceValore(i + 1), ...b })) }
  if (!existsSync(f) || aggiorna(v)) scrivi(ctx, v)
  MEMORIA.set(ctx.dati, v)
  return v
}

/** Un vocabolario di prima: la vecchia «stato» passa a ordine e condizione, le parole nuove della base entrano
 *  (col loro codice della base se è libero). Dice se ha cambiato qualcosa. */
function aggiorna(v: FileVocabolario): boolean {
  let cambiato = false
  for (const x of v.valori) if (x.proprieta === 'stato') {
    const nome = VECCHIO_STATO[x.nome] ?? x.nome
    x.proprieta = ['curato', 'in disordine'].includes(nome) ? 'ordine' : 'condizione'
    x.nome = nome
    cambiato = true
  }
  BASE.forEach((b, i) => {
    const suo = v.valori.find((x) => x.codice === codiceValore(i + 1))
    if (suo?.proprieta === b.proprieta || v.valori.some((x) => x.proprieta === b.proprieta && x.nome.toLowerCase() === b.nome.toLowerCase())) return
    const libero = !suo
    v.valori.push({ codice: codiceValore(libero ? i + 1 : v.prossimo++), ...b })
    cambiato = true
  })
  const alto = Math.max(...v.valori.map((x) => Number(x.codice.slice(3))))
  if (v.prossimo <= alto) { v.prossimo = alto + 1; cambiato = true }
  return cambiato
}

function scrivi(ctx: Contesto, v: FileVocabolario) {
  const f = percorso(ctx)
  mkdirSync(join(ctx.dati, 'mondo-3d'), { recursive: true })
  writeFileSync(f + '.tmp', JSON.stringify(v, null, 1))
  renameSync(f + '.tmp', f)
}

export function vocabolario(ctx: Contesto): Vocabolario {
  return { proprieta: PROPRIETA, valori: carica(ctx).valori }
}

export function valore(ctx: Contesto, codice: string): Valore | undefined {
  return carica(ctx).valori.find((v) => v.codice === codice)
}

const COLORE = /^#[0-9a-f]{6}$/i
const nomePulito = (x: unknown) => {
  const n = typeof x === 'string' ? x.trim().replace(/\s+/g, ' ') : ''
  if (!n || n.length > 60) throw new Errore('Il nome va da 1 a 60 caratteri')
  return n
}

export function aggiungiValore(ctx: Contesto, d: { proprieta?: unknown; nome?: unknown; colore?: unknown }): Valore {
  const p = PROPRIETA.find((x) => x.chiave === d.proprieta)
  if (!p || p.tipo !== 'valori') throw new Errore('Proprietà sconosciuta o senza valori')
  const nome = nomePulito(d.nome)
  const v = carica(ctx)
  if (v.valori.some((x) => x.proprieta === p.chiave && x.nome.toLowerCase() === nome.toLowerCase())) throw new Errore(`«${nome}» c'è già in ${p.nome}`)
  if (p.colore && !(typeof d.colore === 'string' && COLORE.test(d.colore))) throw new Errore(`${p.nome} vuole un colore (#rrggbb)`)
  const nuovo: Valore = { codice: codiceValore(v.prossimo), proprieta: p.chiave, nome, ...(p.colore ? { colore: String(d.colore).toLowerCase() } : {}) }
  v.prossimo++
  v.valori.push(nuovo)
  scrivi(ctx, v)
  return nuovo
}

export function cambiaValore(ctx: Contesto, d: { codice?: unknown; nome?: unknown; colore?: unknown }): Valore {
  const v = carica(ctx)
  const x = v.valori.find((y) => y.codice === d.codice)
  if (!x) throw new Errore('Valore sconosciuto')
  if (d.nome !== undefined) {
    const nome = nomePulito(d.nome)
    if (v.valori.some((y) => y !== x && y.proprieta === x.proprieta && y.nome.toLowerCase() === nome.toLowerCase())) throw new Errore(`«${nome}» c'è già`)
    x.nome = nome
  }
  if (d.colore !== undefined) {
    if (x.colore === undefined || !(typeof d.colore === 'string' && COLORE.test(d.colore))) throw new Errore('Colore non valido o proprietà senza colore')
    x.colore = d.colore.toLowerCase()
  }
  scrivi(ctx, v)
  return x
}

/** Per le prove: dimentica la memoria (come un riavvio). */
export function dimenticaVocabolario() { MEMORIA.clear() }
