// FORME DELLA FASE COLORE: le zone che Nico registra sul modello (nome, materiale, triangoli) e i passi che le hanno
// fatte (per rifarle e per insegnare agli automatismi). Un bit per triangolo, nell'ordine dei triangoli del file.
import type { Lab } from './lab.ts'

export const MATERIALI = ['da taggare', 'metallo', 'armatura', 'legno', 'osso', 'tessuto', 'cuoio', 'pelle', 'capelli', 'pietra', 'gemma', 'altro'] as const
export type Materiale = typeof MATERIALI[number]

/** Un gesto che ha fatto la zona: colore (centro, raggio, cola), pennello o gomma (raggio), unione. */
export type Passo = Record<string, string | number | boolean | null | number[]>

export interface ZonaColore {
  id: string
  nome: string
  materiale: Materiale
  /** il colore di partenza, se la zona è nata da un colore */
  colore_lab?: Lab
  /** tolta dal modello (per vedere sotto: il bastone, il mantello) */
  nascosta: boolean
  /** il suo colore non si disegna sopra il modello */
  spenta: boolean
  passi: Passo[]
  /** quanti triangoli e quali (base64, un bit per triangolo) */
  n: number
  facce: string
}

export interface ZoneColore {
  formato: 'zone-colore/1'; triangoli: number; zone: ZonaColore[]
  /** gli automatismi già messi in zone (es. «riconoscitore:<impronta>», «pezzi»): non tornano anche se Nico toglie le loro zone */
  applicate?: string[]
}

/** I pattern salvati: le famiglie (centro, nome, materiale proposto) e la famiglia di ogni triangolo (255 = già in zona). */
export interface PatternSalvati {
  formato: 'pattern-banco/1'; triangoli: number; k: number
  centri: number[][]; media: number[]; scala: number[]
  voci: { nome: string; materiale: Materiale }[]
  facce: string
}

/** Le pieghe della forma (per i margini): un byte per punto saldato (0-255 = 0-180°), nell'ordine dei punti di salda. */
export interface PiegheSalvate { formato: 'pieghe-banco/1'; triangoli: number; punti: number; valori: string }
