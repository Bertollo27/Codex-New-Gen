// L'UNICO punto da cui la pagina del modulo parla col suo back: chiede un'azione per nome e riceve l'esito.
export async function azione<T>(nome: string, dati?: unknown): Promise<T> {
  const r = await fetch('/api/azione', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ nome, dati }) })
  const x = await r.json() as { ok: boolean; esito?: unknown; errore?: string }
  if (!x.ok) throw new Error(x.errore)
  return x.esito as T
}

/** L'indirizzo di un file dell'ultima cottura di un progetto (immagini e maschere); «fine» evita la copia vecchia. */
export const fileCottura = (progetto: string, nome: string, fine = '') => `/cotture/${progetto}/${nome}?v=${encodeURIComponent(fine)}`

/** L'indirizzo di un campione cotto di un materiale della libreria. */
export const fileCampione = (materiale: string, nome: string, fine = '') => `/campioni/${materiale}/${nome}?v=${encodeURIComponent(fine)}`
