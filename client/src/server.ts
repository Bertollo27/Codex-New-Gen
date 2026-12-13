// L'UNICO punto da cui l'interfaccia parla col programma: chiede un'azione per nome e restituisce l'esito.
// Niente calcoli qui: se serve un conto, è un'azione del server.

import type { Risposta, VoceCatalogo } from '../../condiviso/tipi.ts'

export async function azione<T>(nome: string, dati?: unknown): Promise<T> {
  const r = await fetch('/api/azione', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ nome, dati }) })
  const x = await r.json() as Risposta
  if (!x.ok) throw new Error(x.errore)
  return x.esito as T
}

export async function leggiCatalogo(): Promise<VoceCatalogo[]> {
  return (await fetch('/api/catalogo')).json()
}
