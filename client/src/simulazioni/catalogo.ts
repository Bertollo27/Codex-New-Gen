// Le SIMULAZIONI: i processi provvisori che fanno funzionare le pagine mentre Nico le prova e le approva
// (metodo deciso da Nico il 13/12/2026, docs/metodo.md). Rispondono alle stesse azioni, con gli stessi nomi, a cui
// risponderà il back vero. Quando una pagina è approvata, il processo si riscrive nel back (server/azioni/) e la sua
// simulazione si CANCELLA: la pagina non cambia. Una simulazione non deve mai esistere insieme all'azione vera
// (lo controlla test/pagine-senza-logica.test.ts).

import type { VoceCatalogo } from '../../../condiviso/tipi.ts'

/** Dove le simulazioni tengono i loro dati: il banco del server (file in dati/banco/), o la memoria nelle prove. */
export interface Banco { leggi(chiave: string): Promise<unknown>; scrivi(chiave: string, valore: unknown): Promise<void> }
export interface Simulazione extends VoceCatalogo { esegui(banco: Banco, dati: unknown): unknown | Promise<unknown> }

// Errore con la stessa forma di quello del core (condiviso/errori.ts): testo più codice fisso dall'elenco comune.
// Le simulazioni da condiviso/ prendono solo i tipi (test/pagine-senza-logica.test.ts), quindi la classe qui è una
// copia di forma; quando l'azione passa nel back, usa quella del core.
import type { CodiceErrore } from '../../../condiviso/errori.ts'
export class Errore extends Error {
  readonly codice: CodiceErrore
  constructor(messaggio: string, codice: CodiceErrore = 'NG-0000') { super(messaggio); this.name = 'Errore'; this.codice = codice }
}

const SIMULAZIONI = new Map<string, Simulazione>()

export function simula(s: Omit<Simulazione, 'simulata'>) {
  if (!/^[a-z]+(\.[a-z]+)+$/.test(s.nome)) throw new Error(`Nome d'azione non valido: ${s.nome}`)
  if (SIMULAZIONI.has(s.nome)) throw new Error(`Simulazione già registrata: ${s.nome}`)
  SIMULAZIONI.set(s.nome, { ...s, simulata: true })
}

export function catalogoSimulato(): VoceCatalogo[] {
  return [...SIMULAZIONI.values()].map(({ nome, descrizione, area }) => ({ nome, descrizione, area, simulata: true })).sort((a, b) => a.nome.localeCompare(b.nome))
}

export const simulata = (nome: string) => SIMULAZIONI.has(nome)

export async function eseguiSimulata(banco: Banco, nome: string, dati: unknown): Promise<unknown> {
  const s = SIMULAZIONI.get(nome)
  if (!s) throw new Errore(`Azione sconosciuta: ${nome}`, 'NG-0001')
  return s.esegui(banco, dati)
}

/** Un banco in memoria, per le prove. */
export function bancoInMemoria(): Banco {
  const m = new Map<string, string>()
  return { leggi: async (k) => m.has(k) ? JSON.parse(m.get(k)!) : null, scrivi: async (k, v) => { m.set(k, JSON.stringify(v)) } }
}
