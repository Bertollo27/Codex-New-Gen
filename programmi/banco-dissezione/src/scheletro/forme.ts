// FORME DELLO SCHELETRO DALLE FOTO (specifiche/003-scheletro-foto.md). Il formato dei dati è quello del cantiere
// («foto» nel .banco.json, chiave 'foto-scheletro:<modello>'): {modello, metodo, punti:{nome:{xyz, viste, scarto_cm}}}.
// Coordinate: quelle del file del modello (y in su, metri; ×0,01 se il file è in centimetri), mai ricentrate.

export type Xyz = [number, number, number]
/** Matrice 4×4 per colonne, come gli «elements» di three.js. */
export type Matrice = number[]

export interface PuntoScheletro {
  xyz: Xyz
  /** gli angoli delle viste che lo hanno visto e sono rimaste nell'incrocio */
  viste: number[]
  /** distanza più grande fra il punto e i raggi delle viste rimaste, in centimetri */
  scarto_cm: number
  /** perché non viene dalle foto (es. «dalle orecchie»), se è stimato */
  stimato?: string
  /** cliccato da Nico con «✋ Segna a mano» */
  segnato?: boolean
}

export interface ScheletroFoto { modello: string; metodo: string; base: number; punti: Record<string, PuntoScheletro> }

/** Un punto riconosciuto in una foto: coordinate 0-1 dall'angolo in alto a sinistra e visibilità 0-1. */
export interface PuntoFoto { x: number; y: number; visibilita: number }

/** Una foto del modello: da che angolo, con che camera e cosa ha riconosciuto MediaPipe (33 punti, o niente). */
export interface Vista {
  angolo: number
  /** proiezione inversa e posizione della camera nel mondo (three.js: projectionMatrixInverse, matrixWorld) */
  proiezioneInversa: Matrice
  mondo: Matrice
  punti: PuntoFoto[]
}

/** Ciò che l'officina (la finestra nascosta che fa le foto) restituisce per un modello. */
export interface FotoModello { base: number; viste: Vista[]; riconoscitore: string }

/** Un punto dello scheletro ritoccabile: «orig» è dove l'hanno messo le foto, «xyz» dove sta adesso. */
export interface PuntoRitoccato extends PuntoScheletro { orig: Xyz; ritoccato: boolean }

/** La voce «scheletro» del fascicolo: lo scheletro che Nico controlla, ritocca e approva come ufficiale. */
export interface Scheletro { punti: Record<string, PuntoRitoccato> }
