// L'UNICO punto da cui le pagine parlano col programma: chiedono un'azione per nome e mostrano l'esito.
// Se l'azione è vera (nel catalogo del back) va al server; se no la fa la sua SIMULAZIONE (client/src/simulazioni/),
// che salva i suoi dati nel banco del server. La pagina non sa quale delle due risponde: quando un processo passa
// al back, la pagina resta com'è.

import { catalogoSimulato, eseguiSimulata, simulata, type Banco } from './simulazioni/indice.ts'
import type { Risposta, VoceCatalogo } from '../../condiviso/tipi.ts'
import { inAttesa } from './attesa.ts'

const banco: Banco = {
  leggi: async (chiave) => (await fetch(`/api/banco/${chiave}`)).json(),
  scrivi: async (chiave, valore) => {
    const r = await fetch(`/api/banco/${chiave}`, { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify(valore) })
    if (!r.ok) throw new Error('Il banco non ha salvato')
  },
}

let vere: Promise<VoceCatalogo[]> | null = null
const catalogoVero = () => vere ??= fetch('/api/catalogo').then((r) => r.json() as Promise<VoceCatalogo[]>)

/** Ogni azione passa dalla coda delle attese; con «attesa» la pagina dà l'id del pezzo che aspetta (il suo sigillo). */
export async function azione<T>(nome: string, dati?: unknown, opzioni: { attesa?: string } = {}): Promise<T> {
  return inAttesa(async () => {
    if (!(await catalogoVero()).some((a) => a.nome === nome) && simulata(nome)) return await eseguiSimulata(banco, nome, dati) as T
    const r = await fetch('/api/azione', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ nome, dati }) })
    const x = await r.json() as Risposta
    if (!x.ok) throw new Error(x.errore)
    return x.esito as T
  }, opzioni.attesa)
}

/** Tutte le azioni che un bottone può portare: quelle vere e quelle ancora simulate (segnate «simulata»). */
export async function leggiCatalogo(): Promise<VoceCatalogo[]> {
  return [...await catalogoVero(), ...catalogoSimulato()]
}

/** Dopo un riavvio del server (Aggiorna NG): aspetta che si spenga e risponda di nuovo, poi la pagina si ricarica. */
export async function aspettaRiavvio(massimo = 120_000): Promise<boolean> {
  const fine = Date.now() + massimo
  await new Promise((r) => setTimeout(r, 2500))
  while (Date.now() < fine) {
    try { if ((await fetch('/api/catalogo', { cache: 'no-store' })).ok) return true } catch { /* ancora spento */ }
    await new Promise((r) => setTimeout(r, 1000))
  }
  return false
}
