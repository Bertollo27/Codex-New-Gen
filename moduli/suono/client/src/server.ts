// L'UNICO punto da cui la pagina del modulo Suono parla col suo back: chiede un'azione per nome e riceve l'esito.
export async function azione<T>(nome: string, dati?: unknown): Promise<T> {
  const r = await fetch('/api/azione', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ nome, dati }) })
  const x = await r.json() as { ok: boolean; esito?: unknown; errore?: string }
  if (!x.ok) throw new Error(x.errore)
  return x.esito as T
}
/** L'indirizzo della libreria degli strumenti servita dal modulo (l'esecutore ci carica SFZ, indici e campioni). */
export const LIBRERIA = '/libreria'
