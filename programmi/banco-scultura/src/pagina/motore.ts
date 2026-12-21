// IL MOTORE VISTO DALLA PAGINA: manda le richieste al lavoratore in sottofondo, una alla volta. Le anteprime dei gesti
// si accodano solo per l'ultima: se il mouse corre più del motore, i passaggi intermedi si saltano.
import type { Richiesta, Risposta } from '../motore/lavoratore.ts'

const lav = new Worker(new URL('./motore.js', import.meta.url), { type: 'module' })
let n = 0, occupato = false
const coda: { q: Richiesta; ok: (r: Risposta) => void; ko: (e: Error) => void }[] = []
const attese = new Map<number, (r: Risposta) => void>()

lav.onmessage = (e: MessageEvent<Risposta>) => { const f = attese.get(e.data.id); attese.delete(e.data.id); occupato = false; f?.(e.data); prossima() }
lav.onerror = (e) => { occupato = false; for (const f of attese.values()) f({ id: -1, ms: 0, errore: e.message }); attese.clear(); prossima() }

function prossima () {
  if (occupato || !coda.length) return
  const { q, ok, ko } = coda.shift()!, id = ++n
  occupato = true
  attese.set(id, (r) => { if (r.errore) ko(new Error(r.errore)); else ok(r) })
  lav.postMessage({ ...q, id })
}

/** Una richiesta al motore. Un'anteprima nuova prende il posto di quella ancora in coda (che si risolve con null). */
export function chiedi (q: Richiesta): Promise<Risposta | null> {
  return new Promise((ok, ko) => {
    if (q.op === 'anteprima') {
      const i = coda.findIndex((x) => x.q.op === 'anteprima')
      if (i >= 0) { coda[i].ok({ id: -1, ms: 0 }); coda.splice(i, 1) }
    }
    coda.push({ q, ok: (r) => ok(r.id === -1 ? null : r), ko })
    prossima()
  })
}
