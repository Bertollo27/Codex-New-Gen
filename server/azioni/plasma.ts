// Le azioni del MODO PLASMA: leggere e salvare la disposizione di una schermata, tornare a una versione di prima,
// lasciare e leggere note e chat sui tasselli. Le note finiscono anche in dati/note.jsonl, che Claude legge.

import { appendFileSync } from 'node:fs'
import { join } from 'node:path'
import { registraAzione, Errore } from './catalogo.ts'
import { schermataValida } from './navigazione.ts'
import { francobolloEsiste } from './francobolli.ts'
import type { Disposizione, Nota, Schermata, Tassello, TipoTassello } from '../../condiviso/tipi.ts'

const TIPI: TipoTassello[] = ['bottone', 'icona', 'testo', 'pannello', 'figura', 'francobollo']

const schermata = schermataValida // (db, x)
const numero = (x: unknown) => { const n = Number(x); if (!Number.isFinite(n)) throw new Errore('Numero non valido'); return Math.max(0, Math.min(100, Math.round(n * 100) / 100)) }
const testo = (x: unknown, max = 2000) => typeof x === 'string' ? x.slice(0, max) : undefined

/** Il controllo di un tassello che arriva dall'interfaccia: si tiene solo quello che è previsto. */
export function tasselloValido(x: unknown): Tassello {
  const t = (x ?? {}) as Record<string, unknown>
  if (typeof t.id !== 'string' || !t.id) throw new Errore('Tassello senza id')
  if (!TIPI.includes(t.tipo as TipoTassello)) throw new Errore(`Tipo di tassello sconosciuto: ${String(t.tipo)}`)
  if (t.tipo === 'francobollo' && !francobolloEsiste(String(t.francobollo ?? ''))) throw new Errore(`Francobollo sconosciuto: ${String(t.francobollo)}`)
  const w = Math.max(1, numero(t.w)), h = Math.max(1, numero(t.h))
  return {
    id: t.id.slice(0, 40), tipo: t.tipo as TipoTassello,
    x: Math.min(numero(t.x), 100 - w), y: Math.min(numero(t.y), 100 - h), w, h,
    ...(testo(t.testo, 200) ? { testo: testo(t.testo, 200) } : {}),
    ...(testo(t.icona, 8) ? { icona: testo(t.icona, 8) } : {}),
    ...(testo(t.azione, 80) ? { azione: testo(t.azione, 80) } : {}),
    ...(t.tipo === 'francobollo' ? { francobollo: String(t.francobollo) } : {}),
  }
}

registraAzione({
  nome: 'plasma.leggi', area: 'Plasma', descrizione: 'La disposizione di una schermata (l\'ultima versione)',
  esegui: ({ db }, d) => {
    const s = schermata(db, (d as { schermata?: unknown })?.schermata)
    const r = db.prepare('SELECT versione, tasselli FROM disposizioni WHERE schermata = ? ORDER BY versione DESC LIMIT 1').get(s) as { versione: number; tasselli: string } | undefined
    return { schermata: s, versione: r?.versione ?? 0, tasselli: r ? JSON.parse(r.tasselli) : [] } satisfies Disposizione
  },
})

registraAzione({
  nome: 'plasma.salva', area: 'Plasma', descrizione: 'Salva la disposizione di una schermata come versione nuova',
  esegui: ({ db }, d) => {
    const x = (d ?? {}) as { schermata?: unknown; tasselli?: unknown }
    const s = schermata(db, x.schermata)
    if (!Array.isArray(x.tasselli) || x.tasselli.length > 500) throw new Errore('Tasselli non validi')
    const tasselli = x.tasselli.map(tasselloValido)
    if (new Set(tasselli.map((t) => t.id)).size !== tasselli.length) throw new Errore('Due tasselli con lo stesso id')
    const v = Number((db.prepare('SELECT COALESCE(MAX(versione), 0) AS v FROM disposizioni WHERE schermata = ?').get(s) as { v: number }).v) + 1
    db.prepare('INSERT INTO disposizioni (schermata, versione, tasselli, quando) VALUES (?, ?, ?, ?)').run(s, v, JSON.stringify(tasselli), new Date().toISOString())
    return { schermata: s, versione: v, tasselli } satisfies Disposizione
  },
})

registraAzione({
  nome: 'plasma.annulla', area: 'Plasma', descrizione: 'Torna alla versione di prima della disposizione (la rimette come versione nuova)',
  esegui: ({ db }, d) => {
    const s = schermata(db, (d as { schermata?: unknown })?.schermata)
    const r = db.prepare('SELECT versione, tasselli FROM disposizioni WHERE schermata = ? ORDER BY versione DESC LIMIT 2').all(s) as { versione: number; tasselli: string }[]
    if (r.length < 2) throw new Errore('Non c\'è una versione di prima')
    const v = r[0].versione + 1
    db.prepare('INSERT INTO disposizioni (schermata, versione, tasselli, quando) VALUES (?, ?, ?, ?)').run(s, v, r[1].tasselli, new Date().toISOString())
    return { schermata: s, versione: v, tasselli: JSON.parse(r[1].tasselli) } satisfies Disposizione
  },
})

const riga = (r: Record<string, unknown>): Nota => ({ id: Number(r.id), schermata: r.schermata as Schermata, tassello: (r.tassello as string) ?? null, testo: String(r.testo), tipo: r.tipo as Nota['tipo'], da: r.da as Nota['da'], quando: String(r.quando), fatta: !!r.fatta })

registraAzione({
  nome: 'nota.lascia', area: 'Note e chat', descrizione: 'Lascia una nota, un messaggio o una richiesta su un tassello',
  esegui: ({ db, dati }, d) => {
    const x = (d ?? {}) as Record<string, unknown>
    const s = schermata(db, x.schermata), t = testo(x.testo)?.trim()
    if (!t) throw new Errore('La nota è vuota')
    const tipo = ['nota', 'chat', 'richiesta'].includes(x.tipo as string) ? x.tipo as Nota['tipo'] : 'nota'
    const da = x.da === 'claude' ? 'claude' : 'nico'
    const r = db.prepare('INSERT INTO note (schermata, tassello, testo, tipo, da, quando) VALUES (?, ?, ?, ?, ?, ?) RETURNING *').get(s, testo(x.tassello, 40) ?? null, t, tipo, da, new Date().toISOString()) as Record<string, unknown>
    const n = riga(r)
    if (dati !== ':memory:') appendFileSync(join(dati, 'note.jsonl'), JSON.stringify(n) + '\n')
    return n
  },
})

registraAzione({
  nome: 'nota.elenco', area: 'Note e chat', descrizione: 'Le note di una schermata (o di un suo tassello)',
  esegui: ({ db }, d) => {
    const x = (d ?? {}) as Record<string, unknown>
    const s = schermata(db, x.schermata), t = testo(x.tassello, 40)
    const r = (t ? db.prepare('SELECT * FROM note WHERE schermata = ? AND tassello = ? ORDER BY id').all(s, t) : db.prepare('SELECT * FROM note WHERE schermata = ? ORDER BY id').all(s)) as Record<string, unknown>[]
    return r.map(riga)
  },
})

registraAzione({
  nome: 'nota.fatta', area: 'Note e chat', descrizione: 'Segna una nota come fatta (o di nuovo aperta)',
  esegui: ({ db }, d) => {
    const x = (d ?? {}) as Record<string, unknown>
    db.prepare('UPDATE note SET fatta = ? WHERE id = ?').run(x.fatta === false ? 0 : 1, Number(x.id))
    return true
  },
})
