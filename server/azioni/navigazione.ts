// Il PANNELLO DI NAVIGAZIONE a sigillo: l'albero delle schermate (deciso da Nico il 13/12/2026).
// Primo giro: Storia, Officina, Tavolo. Ogni voce può portarsi dietro un sottogruppo (secondo giro, terzo, ...):
// basta aggiungerlo a `figli`. L'interfaccia disegna l'albero così com'è, senza sapere quali schermate esistono.

import { registraAzione, Errore } from './catalogo.ts'
import type { Schermata, VoceNavigazione } from '../../condiviso/tipi.ts'

export const ALBERO: VoceNavigazione[] = [
  // Storia: l'ambiente dove nasce la trama, dal breve al generico. Per ora vuoto (in road map).
  { id: 'storia', nome: 'Storia', icona: '✒', figli: [] },
  { id: 'officina', nome: 'Officina', icona: '⚒', figli: [] },
  { id: 'tavolo', nome: 'Tavolo', icona: '⚄', figli: [] },
]

/** Tutti gli id dell'albero, a ogni giro. */
export function idSchermate(albero: VoceNavigazione[] = ALBERO): Schermata[] {
  return albero.flatMap((v) => [v.id, ...idSchermate(v.figli)])
}

/** Il controllo di una schermata che arriva dall'interfaccia: deve stare nell'albero. */
export function schermataValida(x: unknown): Schermata {
  if (typeof x !== 'string' || !idSchermate().includes(x)) throw new Errore('Schermata sconosciuta')
  return x
}

registraAzione({
  nome: 'navigazione.albero', area: 'Navigazione', descrizione: 'L\'albero delle schermate del pannello a sigillo, giro per giro',
  esegui: () => ALBERO,
})
