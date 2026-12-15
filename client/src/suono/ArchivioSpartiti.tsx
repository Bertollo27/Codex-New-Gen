// LE PARTITURE (Nico 15/12/2026: la partitura è la base dell'ambiente musicale): i brani della libreria, presi uno
// alla volta, e la partitura di quello scelto, un rigo per strumento. La
// ricerca chiede al centralino (spina «spartiti»: Wikimedia Commons online e l'archivio scaricato); «Scarica» salva il brano nella libreria e lo registra in revisione,
// col credito.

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
  const [scelto, setScelto] = useState('')
  const [cerca, setCerca] = useState(false)
  const leggi = () => azione<Asset[]>('asset.elenco', { libreria: 'spartiti' }).then((x) => { setArchivio(x); setScelto((c) => c || x[0]?.codice || '') }, (e: Error) => avvisa(e.message))
  useEffect(() => { leggi() }, [])
  const b = archivio.find((x) => x.codice === scelto)
  const file = b && `/api/asset?c=${encodeURIComponent(b.codice)}`
  return <div className="su-archivio">
    <h3>Partiture <Nota n={2} titolo="Le partiture">La partitura è la forma di tutto l'ambiente musicale: un rigo per strumento, con le note, le entrate, le dinamiche e le articolazioni. A sinistra i brani della libreria; toccane uno per vederne la partitura. «Cerca spartiti» trova brani liberi (pubblico dominio, CC0, CC BY) online su Wikimedia Commons e nell'archivio scaricato; «Scarica» li mette nella libreria, in revisione e col credito. Le fonti si accendono da «Connessioni» nella ricerca.</Nota></h3>
    <div className="su-due">
      <div>
        <button type="button" onClick={() => setCerca(true)}><Icona codice="gi-2289" /> Cerca spartiti</button>
        <ul className="su-elenco">{archivio.map((x) => <li key={x.codice}><button type="button" aria-pressed={x.codice === scelto} onClick={() => setScelto(x.codice)}>
          <b>{x.credito?.titolo || x.nome}</b><small>{x.credito?.autore} · {x.estensione}</small></button></li>)}
          {!archivio.length && <li className="ng-tenue">Ancora nessun brano: cercali e scaricali uno alla volta.</li>}
        </ul>
      </div>
      {b && file && <div className="su-brano">
        <p><b>{b.credito?.titolo || b.nome}</b> <small className="ng-tenue">{b.codice}</small><br />
          <small>{b.credito?.autore} · {b.credito?.licenza} · {b.credito?.servizio} · {b.revisione.stato}</small><br />
          <small className="ng-tenue">{b.tag.join(' · ')}</small></p>
        <a className="mini" href={file} download>Scarica il file {b.estensione}</a>
        {b.estensione === 'mid' || b.estensione === 'midi'
          ? <p className="ng-tenue">Questo brano è un MIDI: la partitura si vedrà quando sarà convertito in MusicXML.</p>
          : <Suspense fallback={<p className="ng-tenue">Preparo la partitura…</p>}><Partitura indirizzo={file} /></Suspense>}
        <h4>Note di valutazione</h4>
        <AscoltaCommenta codice={b.codice} battute avvisa={avvisa} />
      </div>}
    </div>
    {cerca && <Cerca spina="spartiti" titolo="Cerca spartiti liberi" parole="" categorie={CATEGORIE} etichetta="Scarica" avvisa={avvisa} chiudi={() => setCerca(false)}
      aggiungi={(r) => azione<Asset>('spartito.archivia', { id: r.id, connessione: r.connessione }).then((x) => { leggi(); setScelto(x.codice); return true }, (e: Error) => { avvisa(e.message); return false })} />}
  </div>
}
