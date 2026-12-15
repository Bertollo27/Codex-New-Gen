// L'ARCHIVIO DEGLI SPARTITI: i brani scaricati in un elenco compatto, sotto gli spartiti del direttore. La partitura è
// uno STRUMENTO (Nico 15/12/2026: non cambia la pagina): si apre da «Partitura» in una finestra leggibile, con le note
// di valutazione a battuta. La ricerca chiede al centralino (spina «spartiti»); «Scarica» salva il brano nella libreria,
// in revisione e col credito.

import { lazy, Suspense, useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { Icona } from '../Icona.tsx'
import { Nota } from '../Guida.tsx'
import { Cerca } from './Cerca.tsx'
import { AscoltaCommenta } from './AscoltaCommenta.tsx'
import type { Asset } from '../../../condiviso/tipi.ts'

// la libreria delle partiture è grande: si carica solo quando serve
const Partitura = lazy(() => import('./Partitura.tsx'))
const CATEGORIE = ['danza medievale', 'danza rinascimentale', 'canto popolare', 'sacro', 'estampie', 'pavana', 'gagliarda', 'branle', 'saltarello', 'marcia']

export function ArchivioSpartiti({ avvisa }: { avvisa: (t: string) => void }) {
  const [archivio, setArchivio] = useState<Asset[]>([])
  const [aperto, setAperto] = useState<Asset | null>(null)
  const [cerca, setCerca] = useState(false)
  const leggi = () => azione<Asset[]>('asset.elenco', { libreria: 'spartiti' }).then(setArchivio, (e: Error) => avvisa(e.message))
  useEffect(() => { leggi() }, [])
  return <div className="su-archivio">
    <h3>Archivio degli spartiti <Nota n={3} titolo="L'archivio degli spartiti">I brani scaricati (pubblico dominio, CC0, CC BY), ognuno col suo credito e in revisione. «Partitura» apre il brano in una finestra da leggere, con le note di valutazione a battuta; «Scarica» dà il file. «Cerca spartiti» li trova su Wikimedia Commons e nell'archivio scaricato.</Nota></h3>
    <ul className="su-lista">{archivio.map((x) => <li key={x.codice}>
      <span><b>{x.credito?.titolo || x.nome}</b> <small className="ng-tenue">{x.credito?.autore} · {x.credito?.licenza} · {x.estensione} · {x.codice}</small></span>
      {x.estensione !== 'mid' && x.estensione !== 'midi' && <button type="button" className="mini" onClick={() => setAperto(x)}>Partitura</button>}
      <a className="mini" href={`/api/asset?c=${encodeURIComponent(x.codice)}`} download>Scarica</a>
    </li>)}{!archivio.length && <li className="ng-tenue">Ancora nessun brano: cercali e scaricali uno alla volta.</li>}</ul>
    <button type="button" onClick={() => setCerca(true)}><Icona codice="gi-2289" /> Cerca spartiti</button>
    {/* la partitura è uno strumento: si apre sopra la pagina, leggibile, e si chiude */}
    {aperto && <div className="su-finestra" role="dialog" aria-label={`Partitura di ${aperto.credito?.titolo || aperto.nome}`}>
      <div className="su-finestra-testa">
        <b>{aperto.credito?.titolo || aperto.nome}</b> <small className="ng-tenue">{aperto.credito?.autore} · {aperto.credito?.licenza}</small>
        <a className="mini" href={`/api/asset?c=${encodeURIComponent(aperto.codice)}`} download>Scarica</a>
        <button type="button" className="mini" onClick={() => setAperto(null)}>Chiudi</button>
      </div>
      <div className="su-finestra-corpo">
        <Suspense fallback={<p className="ng-tenue">Preparo la partitura…</p>}><Partitura indirizzo={`/api/asset?c=${encodeURIComponent(aperto.codice)}`} /></Suspense>
        <h4>Note di valutazione</h4>
        <AscoltaCommenta codice={aperto.codice} battute avvisa={avvisa} />
      </div>
    </div>}
    {cerca && <Cerca spina="spartiti" titolo="Cerca spartiti liberi" parole="" categorie={CATEGORIE} etichetta="Scarica" avvisa={avvisa} chiudi={() => setCerca(false)}
      aggiungi={(r) => azione<Asset>('spartito.archivia', { id: r.id, connessione: r.connessione }).then(() => { leggi(); return true }, (e: Error) => { avvisa(e.message); return false })} />}
  </div>
}
