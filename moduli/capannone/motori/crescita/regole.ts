// LE REGOLE DELLA CRESCITA DEI PNG: albero della matrioska, profili e catalogo dei tag. Il motore si iscrive al nucleo
// dalla porta, così la campagna sceglie un profilo a ogni blocco, rifinisce voce per voce e ritocca la singola scheda
// (Nico 11/12: onniscienza del master). I numeri sono quelli proposti l'11/12 e già scritti nel Codex di prima
// (giochi/dnd5e-2014/personaggi.json): restano «da tarare» e li tara il banco (regola 3 del capannone).

import { registraMotore } from '../../../../server/porta.ts'
import type { Grado, ModoTag } from '../../forme/crescita.ts'

export const ID = 'crescita'
export const GRADI: readonly Grado[] = ['dormiente', 'comprimario', 'importante', 'principale']

/** I gradini di stima del motore delle relazioni (11/12, ogni 20 punti), dal più basso. Le condizioni si scrivono per gradino. */
export const GRADINI = ['Nemico giurato', 'Ostile', 'Diffidente', 'Freddo', 'Neutrale', 'Cordiale', 'Amichevole', 'Fidato', 'Devoto'] as const

/** Un tag del catalogo: i numeri stanno nell'albero (tag.<id>.*), qui solo forma e significato. */
export interface DefinizioneTag {
  id: string
  nome: string
  modo: ModoTag
  /** Vale solo se la stima del PNG verso il PG del tag (o i PG presenti) sta nel gradino. */
  richiede?: { fino?: string; da?: string }
  descrizione: string
}

export const CATALOGO: readonly DefinizioneTag[] = [
  { id: 'talento-naturale', nome: 'Talento naturale', modo: 'acceso', descrizione: 'Portato per la sua classe: tetto più alto e scatti più grandi.' },
  { id: 'prodigio', nome: 'Prodigio', modo: 'acceso', descrizione: 'Giovane e dotato: scatti doppi.' },
  { id: 'ambizioso', nome: 'Ambizioso', modo: 'acceso', descrizione: 'Cresce anche senza i PG: ha un suo ritmo, se è almeno Comprimario.' },
  { id: 'anziano', nome: 'Anziano', modo: 'acceso', descrizione: 'Oltre la mezza età della sua razza: non cresce più di classe.' },
  { id: 'appagato', nome: 'Appagato', modo: 'acceso', descrizione: 'Non cerca di migliorare: scatti a metà.' },
  { id: 'ferito', nome: 'Ferito', modo: 'acceso', descrizione: 'Crescita bloccata finché non guarisce.' },
  { id: 'prigioniero', nome: 'Prigioniero', modo: 'acceso', descrizione: 'Crescita bloccata finché non è libero.' },
  { id: 'maledetto', nome: 'Maledetto', modo: 'acceso', descrizione: 'Crescita bloccata finché la maledizione non si spezza.' },
  { id: 'temprato', nome: 'Temprato', modo: 'scadenza', descrizione: 'Ha combattuto con i PG o contro di loro ed è sopravvissuto.' },
  { id: 'umiliato', nome: 'Umiliato', modo: 'scadenza', descrizione: 'È fuggito o è stato sconfitto e lasciato vivo.' },
  { id: 'nemesi', nome: 'Nemesi', modo: 'acceso', richiede: { fino: 'Ostile' }, descrizione: 'Nemico giurato di un PG: cresce con lui, finché resta almeno ostile.' },
  { id: 'volto-noto', nome: 'Volto noto', modo: 'contatore', descrizione: 'Quante volte è stato in scena con i PG.' },
]
export const definizione = (id: string) => CATALOGO.find((d) => d.id === id)

/** I fatti del giornale che il motore ascolta da solo (catalogo del Codex di prima, 11/12): il PNG è in «chi». */
export const FATTI_DI_SCENA = ['scena', 'ruolo-nodo', 'scontro-sopravvissuto', 'costretto-fuga', 'sconfitto-vivo'] as const

const tag = (molt: number, tetto = 0, blocco = false, giorni = 0) => ({ moltiplicatore: molt, tetto, blocco, ...(giorni ? { giorni } : {}) })

export const ALBERO = {
  _nome: 'Crescita dei PNG',
  acceso: true,
  gradi: {
    _nome: 'Gradi primari (tetto di classe; 0 = fermo al livello attuale)',
    dormiente: 0, comprimario: 5, importante: 10, principale: 20,
  },
  ritmo: {
    _nome: 'Ritmo di base nel tempo (percento della fascia del PNG ogni tanti giorni)',
    comprimario: { percento: 5, giorni: 90 },
    importante: { percento: 5, giorni: 60 },
    principale: { percento: 10, giorni: 60 },
    ambizioso: { percento: 10, giorni: 60 },
    ceto: { _nome: 'Ceto', ricco: 1.25, medio: 1, povero: 0.75 },
  },
  tag: {
    _nome: 'Tag di crescita',
    'talento-naturale': tag(1.5, 2),
    prodigio: tag(2),
    anziano: tag(1, 0, true),
    appagato: tag(0.5),
    ferito: tag(1, 0, true),
    prigioniero: tag(1, 0, true),
    maledetto: tag(1, 0, true),
    temprato: tag(1.5, 0, false, 30),
    umiliato: tag(3, 2, false, 90),
    nemesi: { moltiplicatore: 2, tetto: 0, blocco: false, sopraRivale: 2 },
  },
  scene: {
    _nome: 'Scene al tavolo',
    voltoNoto: { _nome: 'Volto noto', scena: 1, 'ruolo-nodo': 2, scontro: 2, comprimario: 3, importante: 8, principale: 15 },
    megaboost: { _nome: 'Fuga o sconfitta lasciato vivo', livelli: 1 },
  },
  conferma: {
    _nome: 'Cosa aspetta la conferma del master (icona sul PNG con gli scatti pronti)',
    ritmo: true, ambizione: true, scatti: true, scene: true, megaboost: true,
  },
  eta: { _nome: 'Età', mezza: 45, giovane: 16, giorniAnno: 360 },
  partenza: {
    _nome: 'Partenza automatica',
    varieta: 50,
    popolamento: {
      _nome: 'Popolamento per grandezza del luogo (percento)',
      borgo: { fino: 500, comprimario: 13, importante: 2, principale: 0 },
      villaggio: { fino: 2000, comprimario: 16, importante: 4, principale: 0 },
      cittadina: { fino: 10000, comprimario: 19, importante: 5, principale: 1 },
      citta: { fino: 50000, comprimario: 22, importante: 7, principale: 1 },
      metropoli: { fino: 0, comprimario: 21, importante: 7, principale: 2 },
    },
  },
}

/** Le regole spianate che il motore legge (la stessa forma di motore.regole: { 'ritmo.importante.giorni': 60 }). */
export type Regole = Record<string, unknown>

registraMotore({
  id: ID, nome: 'Crescita dei PNG', famiglia: 'simulazione', albero: ALBERO,
  profili: [
    { codice: 'crescita-spenta', nome: 'Spento', blocco: '', valori: { acceso: false }, descrizione: 'Nessun PNG cresce.' },
    { codice: 'ritmo-lento', nome: 'Lento', blocco: 'ritmo', valori: { 'ritmo.comprimario.giorni': 180, 'ritmo.importante.giorni': 120, 'ritmo.principale.giorni': 90, 'ritmo.ambizioso.giorni': 120 } },
    { codice: 'ritmo-veloce', nome: 'Veloce', blocco: 'ritmo', valori: { 'ritmo.comprimario.giorni': 45, 'ritmo.importante.giorni': 30, 'ritmo.principale.giorni': 30, 'ritmo.ambizioso.giorni': 30 } },
    { codice: 'conferma-niente', nome: 'Tutto automatico', blocco: 'conferma', valori: { 'conferma.ritmo': false, 'conferma.ambizione': false, 'conferma.scatti': false, 'conferma.scene': false, 'conferma.megaboost': false } },
  ],
})
