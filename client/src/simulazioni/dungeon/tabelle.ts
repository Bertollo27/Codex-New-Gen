// Le tabelle dell'editor dei dungeon: funzioni delle stanze, tipi di dungeon e voci a matrioska. Vengono dallo studio
// di ottobre 2026 su 57 mappe (regole D1-D30, Doc «Regole dei dungeon»): misure in caselle da 1,5 m (D14), programma
// per tipo (D13), corridoi (D4-D5), porte (D20-D22), acqua e luci (D23-D24). Fogne, miniere e labirinti vengono dai
// manuali e sono «da verificare» (D27-D29).
/** Forme delle stanze e porte dei passaggi (le stesse parole della pagina, client/src/dungeon/forme.ts). */
export type FormaStanzaD = 'rett' | 'tonda' | 'ott' | 'grotta'
export type PortaD = 'varco' | 'arco' | 'porta' | 'chiusa' | 'cancello' | 'segreta' | 'crollo' | 'strozzatura'

export const W = 64, H = 46, METRI_CASELLA = 1.5

interface Funzione { nome: string; area: [number, number]; importante?: boolean; arredo: string[] }
export const FUN: Record<string, Funzione> = {
  ingresso: { nome: 'Ingresso', area: [12, 20], arredo: ['macerie', 'torcia'] },
  vuota: { nome: 'Stanza vuota', area: [16, 36], arredo: ['macerie', 'ragnatele'] },
  decorata: { nome: 'Grotta decorata', area: [28, 56], arredo: ['funghi', 'macerie', 'pozza'] },
  magazzino: { nome: 'Magazzino', area: [18, 32], arredo: ['casse', 'botti', 'ragnatele'] },
  dormitorio: { nome: 'Dormitorio', area: [28, 44], arredo: ['giacigli', 'casse', 'torcia'] },
  accampamento: { nome: 'Accampamento', area: [36, 60], arredo: ['fuoco', 'giacigli', 'casse'] },
  nido: { nome: 'Nido', area: [40, 70], arredo: ['giacigli', 'ossa'] },
  tesoro: { nome: 'Stanza del tesoro', area: [36, 60], importante: true, arredo: ['tesoro', 'casse', 'ossa'] },
  santuario: { nome: 'Santuario', area: [60, 110], importante: true, arredo: ['altare', 'statue', 'torcia'] },
  funeraria: { nome: 'Camera funeraria', area: [60, 120], importante: true, arredo: ['sarcofagi', 'ragnatele'] },
  loculi: { nome: 'Loculi', area: [14, 24], arredo: ['loculi', 'ossa'] },
  ossario: { nome: 'Ossario', area: [22, 40], arredo: ['ossa', 'ossa', 'ragnatele'] },
  colonne: { nome: 'Sala delle colonne', area: [48, 90], arredo: ['colonne', 'statue'] },
  celle: { nome: 'Celle', area: [24, 40], arredo: ['celle', 'ossa'] },
  guardia: { nome: 'Corpo di guardia', area: [20, 32], arredo: ['tavolo', 'torcia', 'casse'] },
  scale: { nome: 'Scale', area: [9, 14], arredo: ['scale'] },
  mostro: { nome: 'Sala del mostro', area: [100, 170], importante: true, arredo: ['ossa', 'tesoro', 'giacigli'] },
  rituale: { nome: 'Sala del rituale', area: [60, 100], importante: true, arredo: ['altare', 'cerchio', 'torcia'] },
  cisterna: { nome: 'Cisterna', area: [40, 80], arredo: ['pozza', 'grate'] },
  raccolta: { nome: 'Sala di raccolta', area: [30, 56], arredo: ['pozza', 'macerie'] },
  rifugio: { nome: 'Rifugio', area: [24, 40], arredo: ['giacigli', 'tavolo', 'casse', 'torcia'] },
  scavo: { nome: 'Camera di scavo', area: [24, 50], arredo: ['macerie', 'carrello', 'travi'] },
  deposito: { nome: 'Deposito', area: [18, 30], arredo: ['casse', 'carrello'] },
  pozzo: { nome: 'Pozzo', area: [10, 16], arredo: ['scale', 'travi'] },
  nicchia: { nome: 'Nicchia', area: [6, 10], arredo: ['sarcofagi'] },
}
/** Funzioni dove l'acqua non va mai da sola. */
export const ASCIUTTE = ['celle', 'scale', 'tesoro', 'magazzino', 'dormitorio', 'guardia', 'rituale', 'santuario', 'funeraria', 'ingresso', 'deposito']
/** Funzioni dove di solito c'è qualcuno e quindi una luce (D23). */
export const ABITATE = ['dormitorio', 'accampamento', 'santuario', 'rituale', 'guardia', 'rifugio']

export interface TipoD {
  nome: string; n: [number, number]; forme: Partial<Record<FormaStanzaD, number>>; corr: number; porte: number; giri: number
  acqua: number; luci: number; prog: string[]; ingresso: 'grotta' | 'scale' | 'pozzo'; archi?: boolean; crolli?: boolean
  canale?: boolean; largo?: number; daVerificare?: boolean
}
export const TIPI: Record<string, TipoD> = {
  caverna: { nome: 'Caverna', n: [2, 6], forme: { grotta: 8, tonda: 2 }, corr: .12, porte: 0, giri: 1, acqua: .6, luci: .2, prog: ['decorata', 'decorata', 'vuota', 'accampamento', 'colonne', 'santuario'], ingresso: 'grotta' },
  tana: { nome: 'Tana di mostri', n: [4, 8], forme: { grotta: 9, rett: 1 }, corr: .1, porte: .05, giri: .4, acqua: .4, luci: .2, prog: ['mostro', 'vuota', 'nido', 'vuota', 'tesoro', 'ossario', 'vuota'], ingresso: 'grotta' },
  cripta: { nome: 'Cripta', n: [5, 8], forme: { rett: 5, tonda: 2, ott: 2, grotta: 1 }, corr: .14, porte: .9, giri: .6, acqua: .1, luci: .3, prog: ['santuario', 'funeraria', 'loculi', 'vuota', 'ossario', 'vuota', 'tesoro', 'loculi'], ingresso: 'scale' },
  tempio: { nome: 'Tempio sotterraneo', n: [7, 12], forme: { rett: 4, ott: 3, tonda: 2, grotta: 1 }, corr: .24, porte: .4, archi: true, giri: .5, acqua: .15, luci: .5, prog: ['santuario', 'colonne', 'funeraria', 'ossario', 'decorata', 'santuario', 'vuota', 'decorata', 'loculi', 'decorata', 'funeraria'], ingresso: 'scale' },
  sotterraneo: { nome: 'Sotterraneo costruito', n: [4, 11], forme: { rett: 6, tonda: 1.5, ott: 1, grotta: 1.5 }, corr: .33, porte: .8, giri: 1, acqua: .1, luci: .35, prog: ['guardia', 'vuota', 'magazzino', 'dormitorio', 'tesoro', 'celle', 'vuota', 'vuota', 'colonne', 'magazzino', 'vuota'], ingresso: 'scale' },
  rovine: { nome: 'Rovine', n: [3, 10], forme: { rett: 4, tonda: 3, grotta: 3 }, corr: .3, porte: .3, giri: .5, acqua: .25, luci: .1, prog: ['vuota', 'colonne', 'vuota', 'santuario', 'vuota', 'vuota', 'decorata', 'vuota'], ingresso: 'scale', crolli: true },
  fogna: { nome: 'Fogna', n: [4, 8], forme: { rett: 8, tonda: 2 }, corr: .45, porte: .3, giri: 1.5, acqua: 1, canale: true, luci: .1, prog: ['cisterna', 'raccolta', 'rifugio', 'vuota', 'raccolta', 'magazzino', 'vuota', 'cisterna'], ingresso: 'pozzo', daVerificare: true },
  miniera: { nome: 'Miniera', n: [4, 9], forme: { grotta: 8, rett: 2 }, corr: .4, porte: 0, giri: .3, acqua: .2, luci: .3, largo: 1.5, prog: ['scavo', 'deposito', 'scavo', 'vuota', 'scavo', 'accampamento', 'scavo', 'deposito'], ingresso: 'pozzo', daVerificare: true },
  labirinto: { nome: 'Labirinto', n: [8, 14], forme: { rett: 10 }, corr: .5, porte: .2, giri: 0, acqua: 0, luci: 0, largo: 1, prog: ['nicchia', 'nicchia', 'nicchia', 'vuota', 'nicchia', 'funeraria', 'nicchia', 'nicchia', 'tesoro', 'nicchia', 'nicchia', 'nicchia'], ingresso: 'scale', daVerificare: true },
}
export const PROFILI: Record<string, { n: number; corr: number; giri?: number }> = { normale: { n: 1, corr: 1 }, piccolo: { n: .6, corr: .8 }, grande: { n: 1.5, corr: 1.1 }, intricato: { n: 1.2, corr: 1.4, giri: 2 } }

interface Voce { k: string; nome: string; min: number; max: number; passo: number; suffisso: string; da: (t: TipoD, p: { n: number; corr: number; giri?: number }) => number }
export const VOCI: Voce[] = [
  { k: 'stanze', nome: 'Stanze', min: 2, max: 16, passo: 1, suffisso: '', da: (t, p) => Math.round((t.n[0] + t.n[1]) / 2 * p.n) },
  { k: 'corr', nome: 'Corridoi', min: 0, max: 100, passo: 5, suffisso: '%', da: (t, p) => Math.round(t.corr * p.corr * 100) },
  { k: 'giri', nome: 'Giri (percorsi alternativi)', min: 0, max: 4, passo: 1, suffisso: '', da: (t, p) => Math.round(t.giri * (p.giri ?? 1)) },
  { k: 'porte', nome: 'Porte sui passaggi', min: 0, max: 100, passo: 5, suffisso: '%', da: (t) => Math.round(t.porte * 100) },
  { k: 'segrete', nome: 'Porte segrete', min: 0, max: 3, passo: 1, suffisso: '', da: () => 1 },
  { k: 'trappole', nome: 'Trappole', min: 0, max: 6, passo: 1, suffisso: '', da: (t) => (t.forme.grotta ?? 0) >= 8 ? 1 : 2 },
  { k: 'acqua', nome: 'Acqua', min: 0, max: 100, passo: 5, suffisso: '%', da: (t) => Math.round(t.acqua * 100) },
  { k: 'luci', nome: 'Luci', min: 0, max: 100, passo: 5, suffisso: '%', da: (t) => Math.round(t.luci * 100) },
  { k: 'crolli', nome: 'Crolli e macerie', min: 0, max: 100, passo: 5, suffisso: '%', da: (t) => t.crolli ? 50 : 15 },
]
export const PORTE: Record<PortaD, string> = { varco: 'Varco', arco: 'Arco', porta: 'Porta', chiusa: 'Porta chiusa a chiave', cancello: 'Cancello', segreta: 'Porta segreta', crollo: 'Crollo (passaggio bloccato)', strozzatura: 'Strozzatura' }
export const FORME: Record<FormaStanzaD, string> = { rett: 'Squadrata', tonda: 'Tonda', ott: 'Ottagonale', grotta: 'A grotta' }
export const TRAPPOLE = ['fossa', 'dardi', 'lama', 'runa', 'gas']
/** Da dove si entra: vengono dall'editor di zone (cantina di un edificio, grotta, pozzo, botola). Esempi finché le due pagine non si parlano. */
export const INGRESSI = [
  { id: 'cantina', nome: 'Cantina di un edificio della Zona', da: 'editor di zone · Sotterraneo 1 di un edificio' },
  { id: 'grotta', nome: 'Grotta nel bosco', da: 'editor di zone · zona Bosco' },
  { id: 'pozzo', nome: 'Pozzo in un cortile', da: 'editor di zone · isola di una quest' },
  { id: 'botola', nome: 'Botola sotto un altare', da: 'editor di zone · Quartiere del tempio' },
]
/** Le richieste di una quest d'esempio, finché l'editor delle quest non le manda (formato delle richieste dei luoghi). */
export const QUEST = {
  nome: 'Il culto sotto il guado', richieste: [
    { id: 'r1', nome: 'Sala del rituale', fun: 'rituale', dove: 'in fondo', testo: 'Il capo del culto e il rituale finale.', obbligata: true },
    { id: 'r2', nome: 'Il prigioniero', fun: 'celle', dove: 'qualsiasi', testo: 'Il prigioniero da liberare, nelle celle.', obbligata: true },
    { id: 'r3', nome: 'Uscita segreta verso il fiume', fun: null, dove: 'bordo', testo: 'Una porta segreta che porta fuori.', obbligata: false },
    { id: 'r4', nome: 'Il diario del sacerdote', fun: 'santuario', dove: 'qualsiasi', testo: "Un oggetto della storia: sull'altare.", obbligata: false },
  ],
}
