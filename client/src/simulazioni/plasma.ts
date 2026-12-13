// Il MODO PLASMA: leggere e salvare la disposizione di una schermata, tornare a una versione di prima,
// lasciare e leggere note e chat sui tasselli. Le note stanno nel banco (dati/banco/note.json), che Claude legge.
// SIMULAZIONE: è l'attrezzo del metodo; resta finché serve plasmare le pagine.

import { simula, Errore, type Banco } from './catalogo.ts'
import { schermataValida } from './navigazione.ts'
import { francobolloEsiste } from './francobolli.ts'
import type { Disposizione, Nota, Tassello, TipoTassello } from '../../../condiviso/tipi.ts'

const TIPI: TipoTassello[] = ['bottone', 'icona', 'testo', 'pannello', 'figura', 'francobollo']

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

const versioni = async (banco: Banco, s: string) => ((await banco.leggi(`plasma-${s}`)) as Tassello[][] | null) ?? []

simula({
  nome: 'plasma.leggi', area: 'Plasma', descrizione: 'La disposizione di una schermata (l\'ultima versione)',
  esegui: async (banco, d) => {
    const s = await schermataValida(banco, (d as { schermata?: unknown })?.schermata)
    const v = await versioni(banco, s)
    return { schermata: s, versione: v.length, tasselli: v.at(-1) ?? [] } satisfies Disposizione
  },
})

simula({
  nome: 'plasma.salva', area: 'Plasma', descrizione: 'Salva la disposizione di una schermata come versione nuova',
  esegui: async (banco, d) => {
    const x = (d ?? {}) as { schermata?: unknown; tasselli?: unknown }
    const s = await schermataValida(banco, x.schermata)
    if (!Array.isArray(x.tasselli) || x.tasselli.length > 500) throw new Errore('Tasselli non validi')
    const tasselli = x.tasselli.map(tasselloValido)
    if (new Set(tasselli.map((t) => t.id)).size !== tasselli.length) throw new Errore('Due tasselli con lo stesso id')
    const v = [...await versioni(banco, s), tasselli]
    await banco.scrivi(`plasma-${s}`, v)
    return { schermata: s, versione: v.length, tasselli } satisfies Disposizione
  },
})

simula({
  nome: 'plasma.annulla', area: 'Plasma', descrizione: 'Torna alla versione di prima della disposizione (la rimette come versione nuova)',
  esegui: async (banco, d) => {
    const s = await schermataValida(banco, (d as { schermata?: unknown })?.schermata)
    const v = await versioni(banco, s)
    if (v.length < 2) throw new Errore('Non c\'è una versione di prima')
    v.push(v[v.length - 2])
    await banco.scrivi(`plasma-${s}`, v)
    return { schermata: s, versione: v.length, tasselli: v.at(-1)! } satisfies Disposizione
  },
})

const note = async (banco: Banco) => ((await banco.leggi('note')) as Nota[] | null) ?? []

simula({
  nome: 'nota.lascia', area: 'Note e chat', descrizione: 'Lascia una nota, un messaggio o una richiesta su un tassello',
  esegui: async (banco, d) => {
    const x = (d ?? {}) as Record<string, unknown>
    const s = await schermataValida(banco, x.schermata), t = testo(x.testo)?.trim()
    if (!t) throw new Errore('La nota è vuota')
    const tutte = await note(banco)
    const n: Nota = {
      id: (tutte.at(-1)?.id ?? 0) + 1, schermata: s, tassello: testo(x.tassello, 40) ?? null, testo: t,
      tipo: ['nota', 'chat', 'richiesta'].includes(x.tipo as string) ? x.tipo as Nota['tipo'] : 'nota',
      da: x.da === 'claude' ? 'claude' : 'nico', quando: new Date().toISOString(), fatta: false,
    }
    await banco.scrivi('note', [...tutte, n])
    return n
  },
})

simula({
  nome: 'nota.elenco', area: 'Note e chat', descrizione: 'Le note di una schermata (o di un suo tassello)',
  esegui: async (banco, d) => {
    const x = (d ?? {}) as Record<string, unknown>
    const s = await schermataValida(banco, x.schermata), t = testo(x.tassello, 40)
    return (await note(banco)).filter((n) => n.schermata === s && (!t || n.tassello === t))
  },
})

simula({
  nome: 'nota.fatta', area: 'Note e chat', descrizione: 'Segna una nota come fatta (o di nuovo aperta)',
  esegui: async (banco, d) => {
    const x = (d ?? {}) as Record<string, unknown>
    await banco.scrivi('note', (await note(banco)).map((n) => n.id === Number(x.id) ? { ...n, fatta: x.fatta !== false } : n))
    return true
  },
})
