// L'UNICO punto da cui le pagine parlano col programma: chiedono un'azione per nome e mostrano l'esito.
// Se l'azione è vera (nel catalogo del back) va al server; se no la fa la sua SIMULAZIONE (client/src/simulazioni/),
// che salva i suoi dati nel banco del server. La pagina non sa quale delle due risponde: quando un processo passa
// al back, la pagina resta com'è.

import { catalogoSimulato, eseguiSimulata, simulata, type Banco } from './simulazioni/indice.ts'
import type { Risposta, VoceCatalogo } from '../../condiviso/tipi.ts'

const banco: Banco = {
  leggi: async (chiave) => (await fetch(`/api/banco/${chiave}`)).json(),
  scrivi: async (chiave, valore) => {
    const r = await fetch(`/api/banco/${chiave}`, { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify(valore) })
    if (!r.ok) throw new Error('Il banco non ha salvato')
  },
}

let vere: Promise<VoceCatalogo[]> | null = null
const catalogoVero = () => vere ??= fetch('/api/catalogo').then((r) => r.json() as Promise<VoceCatalogo[]>)

export async function azione<T>(nome: string, dati?: unknown): Promise<T> {
  if (!(await catalogoVero()).some((a) => a.nome === nome) && simulata(nome)) return await eseguiSimulata(banco, nome, dati) as T
  const r = await fetch('/api/azione', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ nome, dati }) })
  const x = await r.json() as Risposta
  if (!x.ok) throw new Error(x.errore)
  return x.esito as T
}

/** Tutte le azioni che un bottone può portare: quelle vere e quelle ancora simulate (segnate «simulata»). */
export async function leggiCatalogo(): Promise<VoceCatalogo[]> {
  return [...await catalogoVero(), ...catalogoSimulato()]
}
