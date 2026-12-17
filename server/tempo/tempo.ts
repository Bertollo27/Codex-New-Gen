// Il MOTORE DEL TEMPO (specs/007-motore-tempo; decisioni di Nico 10/12 e 15/12/2026; sostanza da server/mondo/tempo.ts del
// Codex di prima, PR 482). Primo motore vero iscritto al nucleo. Una sola porta per far passare il tempo (scorri), con
// l'anteprima prima di confermare; il master con la sua Mano mette l'ora che vuole, anche indietro (imposta); ogni passo
// va nel registro del nucleo e «Riporta indietro» è il suo Annulla. Orologio del mondo + orologi dei PG in differita.
// È l'ORA DEL MONDO (regole A35-A37): il tempo della scena (musica, animazioni) è un metronomo sui dispositivi, non qui.
// Dà alla scheda delle variabili stagione e ora (per PG), iscrive la scadenza «giorno» dei ritocchi veloci e chiama i
// ganci di chi vuole sapere che il tempo è passato (fasce attraversate comprese, es. le recite dei PNG).

import type { DatabaseSync } from 'node:sqlite'
import { Errore } from '../azioni/catalogo.ts'
import * as anagrafe from '../nucleo/anagrafe.ts'
import { cambia, registraMotore, registraScadenza, registraTabella, regoleDi, type Riga } from '../nucleo/motori.ts'
import { registraFonteTempo } from '../nucleo/situazione.ts'
import { data, fasceAttraversate, GIORNO, minutiDi, prossimaFascia, scriviDurata, type Calendario } from './calendario.ts'
import type { AnteprimaTempo, Orologio } from '../../condiviso/tipi.ts'
import { annuncia, dichiaraEvento } from '../nucleo/eventi.ts'

const ID = 'tempo'
const GENERI = ['libero', 'riposo', 'viaggio', 'lavoro', 'scontro'] as const

registraMotore({
  id: ID, nome: 'Tempo', famiglia: 'simulazione',
  albero: {
    _nome: 'Tempo',
    scatto: 15,
    conferma: { _nome: 'Quando chiedere conferma', oltre: 60, riposo: true, viaggio: true, lavoro: true, scontro: false },
    calendario: {
      _nome: 'Calendario',
      mesi: ['Mese 1', 'Mese 2', 'Mese 3', 'Mese 4', 'Mese 5', 'Mese 6', 'Mese 7', 'Mese 8', 'Mese 9', 'Mese 10', 'Mese 11', 'Mese 12'],
      giorni: [30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30],
      stagioni: ['inverno', 'inverno', 'primavera', 'primavera', 'primavera', 'estate', 'estate', 'estate', 'autunno', 'autunno', 'autunno', 'inverno'],
      fasce: { _nome: 'Fasce del giorno (ora d\'inizio)', alba: 5, mattina: 7, pomeriggio: 12, tramonto: 18, notte: 20 },
    },
  },
  profili: [
    { codice: 'chiedi-sempre', nome: 'Chiedi sempre', blocco: 'conferma', valori: { 'conferma.oltre': 0, 'conferma.riposo': true, 'conferma.viaggio': true, 'conferma.lavoro': true, 'conferma.scontro': true } },
    { codice: 'salti-lunghi', nome: 'Solo i salti lunghi', blocco: 'conferma', valori: { 'conferma.oltre': 240, 'conferma.riposo': false, 'conferma.viaggio': true, 'conferma.lavoro': false, 'conferma.scontro': false } },
    { codice: 'automatico', nome: 'Automatico', blocco: 'conferma', valori: { 'conferma.oltre': 1_000_000, 'conferma.riposo': false, 'conferma.viaggio': false, 'conferma.lavoro': false, 'conferma.scontro': false } },
  ],
})
registraTabella('gioco_orologi', ['chi'])

/** Il calendario della campagna, dalle regole del motore. */
export function calendario(db: DatabaseSync): Calendario {
  const v = regoleDi(db, ID).valori
  const fasce = Object.fromEntries(Object.entries(v).filter(([k]) => k.startsWith('calendario.fasce.')).map(([k, h]) => [k.slice(17), Number(h)]))
  const cal: Calendario = { mesi: v['calendario.mesi'] as string[], giorni: v['calendario.giorni'] as number[], stagioni: v['calendario.stagioni'] as string[], fasce }
  if (!Array.isArray(cal.giorni) || !cal.giorni.length || cal.giorni.some((g) => !Number.isInteger(g) || g < 1)) throw new Errore('Calendario non valido: ogni mese vuole almeno un giorno')
  return cal
}

// ---------- orologi ----------
const righe = (db: DatabaseSync) => new Map((db.prepare('SELECT chi, minuti FROM gioco_orologi').all() as { chi: string; minuti: number }[]).map((r) => [r.chi, r.minuti]))
const mondo = (db: DatabaseSync) => righe(db).get('mondo') ?? 0
function pg(db: DatabaseSync, codice: unknown): string {
  const e = anagrafe.leggi(db, codice)
  if (e.tipo !== 'pg') throw new Errore(`${e.nome} non è un PG`)
  return e.codice
}
/** I minuti di chi: il mondo, o un PG (che senza orologio suo segue il mondo). */
export function minutiDiChi(db: DatabaseSync, chi: string | null): number {
  const r = righe(db)
  return chi && chi !== 'mondo' ? r.get(chi) ?? r.get('mondo') ?? 0 : r.get('mondo') ?? 0
}
/** L'orologio del mondo e quelli dei PG in differita. */
export function orologi(db: DatabaseSync): { orologi: Orologio[]; calendario: Calendario; scatto: number } {
  const cal = calendario(db)
  return {
    orologi: [...righe(db)].sort(([a], [b]) => (a === 'mondo' ? -1 : b === 'mondo' ? 1 : a.localeCompare(b))).map(([chi, m]) => ({ chi, data: data(cal, m), segueMondo: false })),
    calendario: cal, scatto: Number(regoleDi(db, ID).valori.scatto),
  }
}

// ---------- ganci ----------
export interface Passaggio { chi: string[]; da: number; a: number; genere: string; prova: boolean; fasce: ReturnType<typeof fasceAttraversate> }
const GANCI = new Map<string, (db: DatabaseSync, p: Passaggio) => string | null>()
/** Chi vuole sapere che il tempo passa si aggancia qui: riceve da, a e fasce attraversate; con prova = true solo l'anteprima. */
export function alPassareDelTempo(nome: string, fn: (db: DatabaseSync, p: Passaggio) => string | null) {
  if (GANCI.has(nome)) throw new Error(`Gancio già iscritto: ${nome}`)
  GANCI.set(nome, fn)
}

// ---------- la porta unica ----------
interface Richiesta { chi?: unknown; minuti?: unknown; fino?: unknown; genere?: unknown; motivo?: unknown }

function calcola(db: DatabaseSync, d: Richiesta): { chi: string[]; da: number; a: number; genere: string } {
  const chi = Array.isArray(d.chi) ? [...new Set(d.chi.map((x) => pg(db, x)))] : []
  const tempi = new Set(chi.map((c) => minutiDiChi(db, c)))
  if (tempi.size > 1) throw new Errore('Questi PG hanno orologi diversi: fai passare il tempo a un gruppo alla volta')
  const da = chi.length ? [...tempi][0] : mondo(db)
  const cal = calendario(db)
  let a: number | null = null
  if (d.minuti !== undefined) {
    const m = Number(d.minuti)
    if (!Number.isFinite(m) || m <= 0) throw new Errore('La durata va data in minuti, più di zero (per tornare indietro: Riporta o metti l\'ora a mano)')
    a = da + Math.round(m)
  } else if (d.fino && typeof d.fino === 'object') {
    const f = d.fino as Record<string, unknown>
    if (f.fase !== undefined && f.anno === undefined && f.mese === undefined && f.giorno === undefined) a = prossimaFascia(cal, da, String(f.fase))
    else {
      const giorno = minutiDi(cal, { ...data(cal, da), ora: 0, minuto: 0, ...f })
      if (giorno === null) throw new Errore('Questa data non c\'è nel calendario')
      a = f.fase !== undefined ? (cal.fasce[String(f.fase)] === undefined ? null : Math.floor(giorno / GIORNO) * GIORNO + cal.fasce[String(f.fase)] * 60) : giorno
    }
    if (a === null) throw new Errore(`Fascia sconosciuta: ${String(f.fase)} (ci sono: ${Object.keys(cal.fasce).join(', ')})`)
    if (a <= da) throw new Errore('Quel momento è già passato: per tornare indietro usa Riporta o metti l\'ora a mano')
  } else throw new Errore('Di\' quanto tempo passa (minuti) o fino a quando (fino: { fase } o una data)')
  const genere = String(d.genere ?? 'libero')
  if (!(GENERI as readonly string[]).includes(genere)) throw new Errore(`Genere sconosciuto: ${genere} (${GENERI.join(', ')})`)
  return { chi, da, a, genere }
}

/** Cosa succederà facendo passare il tempo, senza scrivere niente: è il pop-up di conferma del master. */
export function anteprima(db: DatabaseSync, d: Richiesta): AnteprimaTempo {
  const { chi, da, a, genere } = calcola(db, d)
  const cal = calendario(db)
  const v = regoleDi(db, ID).valori
  const fasce = fasceAttraversate(cal, da, a)
  const stagioni: string[] = []
  for (let g = Math.floor(da / GIORNO); g <= Math.floor(a / GIORNO) && stagioni.length < 12; g += 1) {
    const s = data(cal, g * GIORNO).stagione
    if (stagioni.at(-1) !== s) stagioni.push(s)
    const prossimo = data(cal, g * GIORNO)
    g += cal.giorni[prossimo.mese - 1] - prossimo.giorno // al mese dopo
  }
  const durata = a - da
  const chiedi = genere === 'libero' ? durata > Number(v['conferma.oltre']) : !!v[`conferma.${genere}`]
  const p: Passaggio = { chi, da, a, genere, prova: true, fasce }
  const ganci = [...GANCI].map(([nome, fn]) => ({ nome, testo: fn(db, p) ?? '' })).filter((x) => x.testo)
  return { chi, da: data(cal, da), a: data(cal, a), durata, testo: scriviDurata(durata), genere, chiedi, giorni: Math.floor(a / GIORNO) - Math.floor(da / GIORNO), stagioni: stagioni.length > 1 ? stagioni : [], fasce, ganci }
}

/** Fa passare il tempo (al mondo, o a un gruppo di PG in differita). Un PG che arriva all'ora del mondo torna a seguirlo. */
export function scorri(db: DatabaseSync, d: Richiesta): AnteprimaTempo {
  const ant = anteprima(db, d)
  scrivi(db, ant.chi, ant.a.minuti, `${ant.testo} (${ant.genere}${typeof d.motivo === 'string' && d.motivo.trim() ? `: ${d.motivo.trim()}` : ''})`)
  const p: Passaggio = { chi: ant.chi, da: ant.da.minuti, a: ant.a.minuti, genere: ant.genere, prova: false, fasce: ant.fasce }
  for (const fn of GANCI.values()) fn(db, p)
  annuncia('tempo.passato.avanti', { chi: ant.chi, da: ant.da.minuti, a: ant.a.minuti, genere: ant.genere, fasce: ant.fasce })
  if (ant.stagioni.length) stagioneCambiata(ant.chi, ant.stagioni[0], ant.stagioni.at(-1)!, ant.a.minuti)
  return ant
}

/** Avvisa i moduli in ascolto che per il mondo (chi vuoto) o per alcuni PG la stagione è cambiata. */
function stagioneCambiata(chi: string[], da: string, a: string, minuti: number) {
  if (da !== a) annuncia('tempo.stagione.cambiata', { chi, da, a, minuti })
}

/** La Mano del master: mette l'orologio (del mondo o di alcuni PG) all'ora che vuole, anche indietro. */
export function imposta(db: DatabaseSync, d: { chi?: unknown; data?: unknown }): Orologio[] {
  const chi = Array.isArray(d.chi) ? [...new Set(d.chi.map((x) => pg(db, x)))] : []
  const m = minutiDi(calendario(db), (d.data && typeof d.data === 'object' ? d.data : {}) as Record<string, unknown>)
  if (m === null) throw new Errore('Questa data non c\'è nel calendario')
  const dd = data(calendario(db), m)
  const prima = data(calendario(db), minutiDiChi(db, chi[0] ?? null)).stagione
  scrivi(db, chi, m, `Ora messa a mano: ${dd.giorno} ${dd.nomeMese} anno ${dd.anno}, ${String(dd.ora).padStart(2, '0')}:${String(dd.minuto).padStart(2, '0')}`)
  stagioneCambiata(chi, prima, dd.stagione, m)
  return orologi(db).orologi
}

/** Un PG in differita torna a seguire l'orologio del mondo. */
export function riallinea(db: DatabaseSync, codice: unknown): Orologio[] {
  const c = pg(db, codice)
  if (!righe(db).has(c)) throw new Errore('Questo PG segue già il mondo')
  cambia(db, ID, c, 'Torna all\'ora del mondo', [{ tabella: 'gioco_orologi', chiave: [c], dopo: null }])
  return orologi(db).orologi
}

function scrivi(db: DatabaseSync, chi: string[], a: number, descrizione: string) {
  const r = righe(db)
  const nuovoMondo = chi.length ? r.get('mondo') ?? 0 : a
  const cambi: { tabella: string; chiave: string[]; dopo: Riga | null }[] = []
  if (!chi.length) cambi.push({ tabella: 'gioco_orologi', chiave: ['mondo'], dopo: { chi: 'mondo', minuti: a } })
  for (const c of chi) cambi.push({ tabella: 'gioco_orologi', chiave: [c], dopo: a === nuovoMondo ? null : { chi: c, minuti: a } })
  // chi arriva all'ora del mondo torna a seguirlo
  for (const [c, m] of r) if (c !== 'mondo' && !chi.includes(c) && m === nuovoMondo) cambi.push({ tabella: 'gioco_orologi', chiave: [c], dopo: null })
  cambia(db, ID, chi.length === 1 ? chi[0] : null, descrizione, cambi)
}

// ---------- quello che il tempo dà agli altri ----------
dichiaraEvento('tempo.passato.avanti', 'Il tempo è passato in avanti per il mondo (chi vuoto) o per alcuni PG in differita, dopo i ganci: { chi, da, a, genere, fasce }. Lo ascoltano i motori fuori dal core (capannone, Nico 17/12/2026); la Mano del master che mette l\'ora a mano non lo manda')
dichiaraEvento('tempo.stagione.cambiata', 'La stagione è cambiata per il mondo (chi vuoto) o per alcuni PG in differita: { chi, da, a, minuti }')
registraScadenza('giorno', (db) => String(Math.floor(mondo(db) / GIORNO)))
registraFonteTempo((db, per) => { const d = data(calendario(db), minutiDiChi(db, per)); return { stagione: d.stagione, ora: d.fascia } })
