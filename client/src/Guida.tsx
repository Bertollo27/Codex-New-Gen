// LA GUIDA DELLE PAGINE (Nico 15/12/2026): un bottone accende e spegne le note numerate. Ogni numero, toccato, apre
// la spiegazione della sua sezione; le frecce mostrano il flusso di lavoro. Note e frecce insieme fanno da tutorial.
// Ogni pagina mette i suoi <Nota> accanto alle sezioni e le sue <Freccia> fra i passi.

import { createContext, useContext, useState, type ReactNode } from 'react'

const Accesa = createContext(false)

export function Guida({ children, chiave }: { children: ReactNode; chiave: string }) {
  const [accesa, setAccesa] = useState(() => localStorage.getItem(`ng.guida.${chiave}`) !== 'spenta')
  const cambia = () => { localStorage.setItem(`ng.guida.${chiave}`, accesa ? 'spenta' : 'accesa'); setAccesa(!accesa) }
  return <Accesa.Provider value={accesa}>
    <button type="button" className="ng-guida-bottone" aria-pressed={accesa} onClick={cambia} title="Accendi o spegni le note che spiegano la pagina">? Guida</button>
    {children}
  </Accesa.Provider>
}

/** Il numero di una sezione: toccato, apre la sua spiegazione. */
export function Nota({ n, titolo, children }: { n: number; titolo: string; children: ReactNode }) {
  const accesa = useContext(Accesa), [aperta, setAperta] = useState(false)
  if (!accesa) return null
  return <span className="ng-nota">
    <button type="button" className="ng-nota-numero" aria-expanded={aperta} onClick={(e) => { e.stopPropagation(); setAperta(!aperta) }} title={titolo}>{n}</button>
    {aperta && <span className="ng-nota-testo" role="note"><b>{n}. {titolo}</b>{children}<button type="button" className="mini" onClick={() => setAperta(false)}>Chiudi</button></span>}
  </span>
}

/** Una freccia del flusso, visibile solo con la guida accesa. */
export function Freccia({ verso = 'destra', testo }: { verso?: 'destra' | 'giu'; testo?: string }) {
  if (!useContext(Accesa)) return null
  return <span className={`ng-freccia ${verso}`} aria-hidden="true">{verso === 'giu' ? '↓' : '→'}{testo && <small>{testo}</small>}</span>
}
