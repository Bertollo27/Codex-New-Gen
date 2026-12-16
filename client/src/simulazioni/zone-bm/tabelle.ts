// Le tabelle del progetto delle zone: tipi di zona, funzioni degli edifici con il programma delle stanze, tetti,
// materiali delle mura, torri, porte, acque, isole delle quest. Provvisorie: quando l'azione passa al back diventano
// dati del pacchetto (il motore non conosce nessun gioco) e si ritoccano a matrioska.
import type { PuntoM } from '../../../../condiviso/tipi.ts'

export type Stanze = [string, number][]
export interface TipoZona {
  nome: string; col: string; ab?: boolean; nat?: string; sotto: string[]; f?: Record<string, number>; piani?: [number, number]
  dens: number; curve: number; vicoli: number; ceto?: string; piazza?: boolean; giardini?: boolean; accesso?: 'sentiero'
}
export const TIPI: Record<string, TipoZona> = {
  citta: { nome: 'Città', col: '#c99a62', ab: true, sotto: ['alto', 'artigiani', 'mercato', 'povero', 'tempio'], f: { casa: 6, bottega: 3, locanda: 1, magazzino: 1 }, piani: [1, 3], dens: .75, curve: .45, vicoli: .5, ceto: 'medio' },
  borgo: { nome: 'Borgo', col: '#d4b07a', ab: true, sotto: ['mercato', 'artigiani', 'tempio'], f: { casa: 7, bottega: 2, stalla: 1, fienile: 1 }, piani: [1, 2], dens: .5, curve: .6, vicoli: .3, ceto: 'medio' },
  alto: { nome: 'Quartiere alto', col: '#9c7fc8', ab: true, sotto: ['tempio'], f: { villa: 3, 'casa ricca': 4, tempio: .4 }, piani: [2, 3], dens: .45, curve: .3, vicoli: .2, ceto: 'ricco', giardini: true },
  artigiani: { nome: 'Quartiere degli artigiani', col: '#d27a3a', ab: true, sotto: [], f: { fabbro: 2, falegname: 2, conceria: 1, bottega: 2, casa: 2 }, piani: [1, 2], dens: .85, curve: .5, vicoli: .6, ceto: 'medio' },
  mercato: { nome: 'Piazza del mercato', col: '#e0b832', ab: true, piazza: true, sotto: [], f: { bancarella: 1 }, piani: [1, 1], dens: .8, curve: .3, vicoli: 0, ceto: 'medio' },
  povero: { nome: 'Quartiere povero', col: '#8a7a66', ab: true, sotto: [], f: { casa: 8, magazzino: 1 }, piani: [1, 2], dens: 1, curve: .75, vicoli: .9, ceto: 'povero' },
  tempio: { nome: 'Quartiere del tempio', col: '#d9d2c0', ab: true, sotto: [], f: { tempio: 1, 'casa ricca': 2, casa: 2 }, piani: [1, 2], dens: .5, curve: .25, vicoli: .2, ceto: 'ricco' },
  bosco: { nome: 'Bosco', col: '#4f8a43', nat: 'albero', sotto: ['radura', 'fitto', 'capanno'], dens: .6, curve: .8, vicoli: 0 },
  fitto: { nome: 'Bosco fitto', col: '#2f6a2c', nat: 'albero', sotto: ['radura'], dens: 1, curve: .9, vicoli: 0 },
  radura: { nome: 'Radura', col: '#a9c77c', nat: 'erba', sotto: ['capanno'], dens: .1, curve: .5, vicoli: 0 },
  capanno: { nome: 'Capanno nel bosco', col: '#8b6b45', ab: true, sotto: [], f: { capanno: 1 }, piani: [1, 1], dens: .25, curve: .8, vicoli: 0, ceto: 'povero', accesso: 'sentiero' },
  campi: { nome: 'Campi', col: '#d8c55a', nat: 'campi', sotto: ['fattoria', 'frutteto'], dens: .5, curve: .4, vicoli: 0 },
  fattoria: { nome: 'Fattoria', col: '#b88a4a', ab: true, sotto: [], f: { casa: 2, stalla: 2, fienile: 2 }, piani: [1, 2], dens: .35, curve: .6, vicoli: 0, ceto: 'povero', accesso: 'sentiero' },
  frutteto: { nome: 'Frutteto', col: '#8fb24f', nat: 'filari', sotto: [], dens: .7, curve: 0, vicoli: 0 },
  palude: { nome: 'Palude', col: '#5e8f86', nat: 'canne', sotto: ['capanno'], dens: .7, curve: .8, vicoli: 0 },
  cimitero: { nome: 'Cimitero', col: '#9aa0a6', nat: 'tombe', sotto: [], f: { cappella: 1 }, dens: .7, curve: .2, vicoli: 0 },
}
export const RADICE = ['citta', 'borgo', 'bosco', 'campi', 'palude', 'cimitero']

export interface Funzione { nome: string; w: [number, number]; h: [number, number]; tetto: string; pt: Stanze; sup: Stanze; cantina: Stanze; sott?: Stanze }
export const FUNZ: Record<string, Funzione> = {
  casa: { nome: 'Casa', w: [6, 8], h: [6, 8], tetto: 'coppi', pt: [['Cucina e focolare', 3], ['Camera', 2]], sup: [['Camere', 1]], cantina: [['Dispensa', 2], ['Legnaia', 1]] },
  'casa ricca': { nome: 'Casa ricca', w: [9, 12], h: [8, 10], tetto: 'ardesia', pt: [['Ingresso', 1], ['Sala', 3], ['Cucina', 2], ['Studio', 1.5]], sup: [['Camere', 1], ['Guardaroba', .6]], cantina: [['Cantina dei vini', 2], ['Dispensa', 1]] },
  villa: { nome: 'Villa', w: [13, 17], h: [11, 14], tetto: 'ardesia', pt: [['Atrio', 1.2], ['Salone', 3.5], ['Cucina', 2], ['Biblioteca', 2], ['Alloggi servitù', 1.5]], sup: [['Camera padronale', 2.5], ['Camere', 1], ['Bagno', .8]], cantina: [['Cantina dei vini', 2], ['Tesoro', .7], ['Dispensa', 1.5]] },
  bottega: { nome: 'Bottega', w: [7, 9], h: [7, 9], tetto: 'coppi', pt: [['Bottega con vetrina', 3], ['Retrobottega', 1.5], ['Cucina', 1.5]], sup: [['Camere', 1]], cantina: [['Magazzino merci', 2]] },
  fabbro: { nome: 'Bottega del fabbro', w: [8, 10], h: [8, 10], tetto: 'coppi', pt: [['Fucina sotto il portico', 3], ['Magazzino dei ferri', 1.5], ['Abitazione', 2]], sup: [['Camere', 1]], cantina: [['Carbonaia', 2]] },
  falegname: { nome: 'Bottega del falegname', w: [8, 10], h: [7, 9], tetto: 'coppi', pt: [['Laboratorio', 3], ['Deposito legname', 2], ['Abitazione', 1.5]], sup: [['Camere', 1]], cantina: [['Stagionatura', 1]] },
  conceria: { nome: 'Conceria', w: [9, 11], h: [7, 9], tetto: 'paglia', pt: [['Vasche', 3], ['Essiccatoio', 2], ['Abitazione', 1.2]], sup: [['Camere', 1]], cantina: [['Deposito pelli', 1]] },
  locanda: { nome: 'Locanda', w: [12, 15], h: [10, 12], tetto: 'coppi', pt: [['Sala comune', 4], ['Cucina', 2], ['Dispensa', 1], ["Stanza dell'oste", 1.2]], sup: [['Camere', 1]], cantina: [['Botti', 2], ['Dispensa fredda', 1]] },
  magazzino: { nome: 'Magazzino', w: [10, 14], h: [8, 10], tetto: 'legno', pt: [['Deposito', 4], ['Scrittoio', 1]], sup: [['Soppalco', 1]], cantina: [['Deposito interrato', 1]] },
  tempio: { nome: 'Tempio', w: [11, 14], h: [15, 19], tetto: 'ardesia', pt: [['Navata', 5], ['Altare', 1.5], ['Sacrestia', 1]], sup: [['Alloggi dei chierici', 1], ['Archivio', 1]], cantina: [['Reliquiario', 1]], sott: [['Cripta', 3], ['Ossario', 1.2]] },
  cappella: { nome: 'Cappella', w: [6, 8], h: [8, 10], tetto: 'ardesia', pt: [['Aula', 4], ['Sacrestia', 1]], sup: [['Campanile', 1]], cantina: [['Cripta', 1]], sott: [['Cripta', 3], ['Ossario', 1.2]] },
  stalla: { nome: 'Stalla', w: [10, 13], h: [6, 8], tetto: 'legno', pt: [['Box', 3], ['Selleria', 1], ['Fieno', 1.5]], sup: [['Fienile', 1]], cantina: [['Letamaio coperto', 1]] },
  fienile: { nome: 'Fienile', w: [8, 11], h: [6, 7], tetto: 'paglia', pt: [['Fieno', 4], ['Attrezzi', 1]], sup: [['Soppalco', 1]], cantina: [['Granaio interrato', 1]] },
  capanno: { nome: 'Capanno', w: [4, 6], h: [4, 5], tetto: 'paglia', pt: [['Unico locale', 3]], sup: [['Soppalco', 1]], cantina: [['Buca', 1]] },
  mulino: { nome: 'Mulino', w: [10, 12], h: [8, 10], tetto: 'coppi', pt: [['Macina', 3], ['Sacchi', 2], ['Ruota', 1]], sup: [['Abitazione del mugnaio', 2], ['Granaio', 1.5]], cantina: [['Ingranaggi', 1]] },
  torre: { nome: 'Torre', w: [7, 9], h: [7, 9], tetto: 'ardesia', pt: [['Ingresso', 1], ['Guardia', 1.5]], sup: [['Studio', 2], ['Biblioteca', 1.5]], cantina: [['Laboratorio', 1]], sott: [['Prigione', 2], ['Pozzo', 1]] },
  corpo: { nome: 'Corpo di guardia', w: [7, 9], h: [6, 8], tetto: 'ardesia', pt: [['Guardiola', 2], ['Armeria', 1.5]], sup: [['Camerata', 2]], cantina: [['Cella', 1]] },
  bancarella: { nome: 'Bancarella', w: [3, 4], h: [2, 2.5], tetto: 'telo', pt: [['Banco', 1]], sup: [['—', 1]], cantina: [['—', 1]] },
}
export const TETTI: Record<string, string> = { coppi: '#b5653f', ardesia: '#5d6670', paglia: '#c9a75a', legno: '#8a6a48', telo: '#d9c9a3' }
export const CETI = ['povero', 'medio', 'ricco']
export const VOCI: Record<string, [string, string, string]> = { dens: ['Densità', 'rado', 'fitto'], curve: ['Strade', 'dritte', 'organiche'], vicoli: ['Vicoli', 'pochi', 'tanti'], altezza: ['Altezza', 'bassa', 'alta'] }
export const PROFILI: Record<string, Record<string, number>> = {
  rado: { dens: .35, curve: .6, vicoli: .2, altezza: .2 }, normale: { dens: .65, curve: .45, vicoli: .5, altezza: .5 }, fitto: { dens: 1, curve: .3, vicoli: .9, altezza: .8 },
}

// ---------- acque (Nico 16/12: «anche il fiume deve essere dipingibile qui») ----------
export const ACQUE: Record<string, { nome: string; area: boolean; larghezza: number }> = {
  fiume: { nome: 'Fiume', area: false, larghezza: 16 }, ruscello: { nome: 'Ruscello', area: false, larghezza: 4 }, canale: { nome: 'Canale', area: false, larghezza: 8 },
  lago: { nome: 'Lago', area: true, larghezza: 0 }, stagno: { nome: 'Stagno', area: true, larghezza: 0 },
}

// ---------- mura difensive (Nico 16/12: muri di vari materiali, torri e torrette, porte) ----------
export const MATERIALI: Record<string, { nome: string; colore: string; spessore: number; altezza: number }> = {
  pietra: { nome: 'Pietra squadrata', colore: '#8d8a83', spessore: 2.5, altezza: 8 },
  mattoni: { nome: 'Mattoni', colore: '#a5573c', spessore: 2, altezza: 7 },
  secco: { nome: 'Muro a secco', colore: '#a59d8c', spessore: 1.2, altezza: 2 },
  palizzata: { nome: 'Palizzata di legno', colore: '#7a5a38', spessore: 1, altezza: 4 },
  terrapieno: { nome: 'Terrapieno', colore: '#8b7b55', spessore: 5, altezza: 3 },
}
/** Raggio di ogni tipo di torre, in metri; «nessuna» = muro senza torri. */
export const TORRI: Record<string, number> = { nessuna: 0, torrette: 1.8, tonde: 3, quadre: 3, bastioni: 5 }
export const PORTE = ['porta', 'porta fortificata', 'portone', 'postierla']

// ---------- l'Atlante (provvisorio: la macrozona di prova) ----------
export const MACRO = { nome: 'Dintorni del Guado', larghezza: 480, altezza: 340 }
export const FIUME: PuntoM[] = [[302, -10], [294, 60], [302, 120], [284, 180], [270, 250], [280, 350]]
export const MAESTRA: PuntoM[] = [[-10, 206], [60, 200], [130, 190], [200, 178], [262, 172], [310, 166], [360, 150], [420, 140], [495, 130]]
export const SENTIERO: PuntoM[] = [[362, 150], [372, 110], [392, 70], [400, 25], [396, -10]]

// ---------- isole delle quest (preset delle BM di quest) ----------
export interface Isola { id: string; nome: string; quest: string; w: number; h: number; ed: { dx: number; dy: number; w: number; h: number; f: string; piani: number; cantina?: boolean; sott?: number }[]; inn: PuntoM[]; nota: string }
export const ISOLE: Isola[] = [
  { id: 'q-mulino', nome: 'Mulino del Guado', quest: 'La ruota che non gira', w: 22, h: 16, ed: [{ dx: -2, dy: 0, w: 12, h: 10, f: 'mulino', piani: 2, cantina: true }], inn: [[0, 8], [-11, 0]], nota: "Vuole la riva: la ruota sta sull'acqua." },
  { id: 'q-torre', nome: 'Torre del cartografo', quest: 'Le mappe rubate', w: 14, h: 14, ed: [{ dx: 0, dy: 0, w: 8, h: 8, f: 'torre', piani: 4, sott: 2 }], inn: [[0, 7], [7, 0]], nota: 'Quattro piani e due sotterranei, fissati nel Luogo.' },
  { id: 'q-locanda', nome: 'Locanda della Lanterna', quest: "L'ospite senza nome", w: 22, h: 18, ed: [{ dx: 0, dy: -1, w: 15, h: 11, f: 'locanda', piani: 2, cantina: true }], inn: [[0, 9], [-11, 3]], nota: 'Cortile e due ingressi: carri e vicolo.' },
]
