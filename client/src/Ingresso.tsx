// L'INGRESSO «Le mie campagne»: la prima cosa che si vede. Le campagne come master e come giocatore;
// toccandone una si entra nel programma (sigillo con Storia, Officina, Tavolo).

import { useEffect, useState } from 'react'
import { azione } from './server.ts'
import type { Campagna } from '../../condiviso/tipi.ts'

export function Ingresso({ apri }: { apri: (c: Campagna) => void }) {
  const [campagne, setCampagne] = useState<Campagna[] | null>(null)
  const [errore, setErrore] = useState<string | null>(null)
  useEffect(() => { azione<Campagna[]>('campagna.elenco').then(setCampagne, (e) => setErrore(e.message)) }, [])
  const gruppo = (ruolo: Campagna['ruolo']) => (campagne ?? []).filter((c) => c.ruolo === ruolo)
  return (
    <div className="ng ng-ingresso">
      <header><h1>Le mie campagne</h1></header>
      {errore && <p className="ng-avviso" role="status">{errore}</p>}
      <section aria-labelledby="come-master">
        <h2 id="come-master">Come master</h2>
        <div className="ng-campagne">
          {gruppo('master').map((c) => <button key={c.id} type="button" className="ng-campagna" onClick={() => apri(c)}>
            <b>{c.nome}</b><small>{c.gioco}</small><span>{c.descrizione}</span>
          </button>)}
          <div className="ng-campagna da-progettare" title="Da progettare"><b>＋ Genera una nuova campagna</b><small>Da progettare</small></div>
        </div>
      </section>
      <section aria-labelledby="come-giocatore">
        <h2 id="come-giocatore">Come giocatore</h2>
        <div className="ng-campagne">
          {gruppo('giocatore').map((c) => <button key={c.id} type="button" className="ng-campagna" onClick={() => apri(c)}>
            <b>{c.nome}</b><small>{c.gioco}</small><span>{c.descrizione}</span>
          </button>)}
          {campagne && !gruppo('giocatore').length && <p className="ng-tenue">Nessuna campagna come giocatore. Da progettare insieme al profilo e ai telefoni.</p>}
        </div>
      </section>
    </div>
  )
}
