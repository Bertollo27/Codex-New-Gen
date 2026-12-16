// NOTE E CHAT con Claude sulla pagina che Nico sta provando (passo 6 della strada: pagina con simulazioni).
// Le note stanno nel banco (dati/banco/note.json), che Claude legge dal PC. Plasma, che le teneva sui tasselli, è
// stato tolto il 16/12/2026 (Nico); le note di prima restano e si vedono sulla loro pagina.
// SIMULAZIONE: attrezzo del metodo.

import { simula, Errore, type Banco } from './catalogo.ts'
import { schermataValida } from './navigazione.ts'
import type { Nota } from '../../../condiviso/tipi.ts'

const testo = (x: unknown, max = 2000) => typeof x === 'string' ? x.slice(0, max) : undefined

const note = async (banco: Banco) => ((await banco.leggi('note')) as Nota[] | null) ?? []

simula({
  nome: 'nota.lascia', area: 'Note e chat', descrizione: 'Lascia una nota o un messaggio per Claude su una pagina',
  esegui: async (banco, d) => {
    const x = (d ?? {}) as Record<string, unknown>
    const s = await schermataValida(banco, x.schermata), t = testo(x.testo)?.trim()
    if (!t) throw new Errore('La nota è vuota')
    const tutte = await note(banco)
    const n: Nota = {
      id: (tutte.at(-1)?.id ?? 0) + 1, schermata: s, tassello: null, testo: t,
      tipo: ['nota', 'chat'].includes(x.tipo as string) ? x.tipo as Nota['tipo'] : 'nota',
      da: x.da === 'claude' ? 'claude' : 'nico', quando: new Date().toISOString(), fatta: false,
    }
    await banco.scrivi('note', [...tutte, n])
    return n
  },
})

simula({
  nome: 'nota.elenco', area: 'Note e chat', descrizione: 'Le note di una pagina',
  esegui: async (banco, d) => {
    const s = await schermataValida(banco, (d as { schermata?: unknown })?.schermata)
    return (await note(banco)).filter((n) => n.schermata === s)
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
