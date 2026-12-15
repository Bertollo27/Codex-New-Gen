// L'ARCHIVIO DEGLI SPARTITI (Nico 15/12/2026): i brani liberi, presi uno alla volta. La
// ricerca chiede al centralino (spina «spartiti»: Wikimedia Commons online e l'archivio scaricato); «Scarica» salva il brano nella libreria e lo registra in revisione,
// col credito. Qui si vedono quelli già archiviati e si scaricano.

import { useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { Icona } from '../Icona.tsx'
import { Nota } from '../Guida.tsx'
import { Cerca } from './Cerca.tsx'
import type { Asset } from '../../../condiviso/tipi.ts'

const CATEGORIE = ['danza medievale', 'danza rinascimentale', 'canto popolare', 'sacro', 'estampie', 'pavana', 'gagliarda', 'branle', 'saltarello', 'marcia']

export function ArchivioSpartiti({ avvisa }: { avvisa: (t: string) => void }) {
  const [archivio, setArchivio] = useState<Asset[]>([])
  const [cerca, setCerca] = useState(false)
  const leggi = () => azione<Asset[]>('asset.elenco', { libreria: 'spartiti' }).then(setArchivio, (e: Error) => avvisa(e.message))
  useEffect(() => { leggi() }, [])
  return <div className="su-archivio">
    <h3>Archivio dei brani liberi <Nota n={3} titolo="L'archivio dei brani liberi">Brani di pubblico dominio, CC0 o CC BY, in MIDI o MusicXML. «Cerca spartiti» li trova online (Wikimedia Commons, con l'ascolto) e nell'archivio scaricato, per parole o per genere; «Scarica» li mette nella libreria, in revisione e col credito. Le fonti si accendono da «Connessioni» nella ricerca. Da qui il direttore ne prenderà le melodie.</Nota></h3>
    <button type="button" onClick={() => setCerca(true)}><Icona codice="gi-2289" /> Cerca spartiti</button>
    <ul className="su-risultati">
      {archivio.map((x) => <li key={x.codice}>
        <span className="su-ris-testo"><b>{x.credito?.titolo || x.nome}</b><small>{x.credito?.autore} · {x.credito?.licenza} · {x.tag.join(', ')} · {x.revisione.stato}</small></span>
        <a className="mini" href={`/api/asset?c=${encodeURIComponent(x.codice)}`} download>Scarica {x.estensione}</a>
      </li>)}
      {!archivio.length && <li className="ng-tenue">Ancora nessun brano archiviato.</li>}
    </ul>
    {cerca && <Cerca spina="spartiti" titolo="Cerca spartiti liberi" parole="" categorie={CATEGORIE} etichetta="Scarica" avvisa={avvisa} chiudi={() => setCerca(false)}
      aggiungi={(r) => azione<Asset>('spartito.archivia', { id: r.id, connessione: r.connessione }).then(() => { leggi(); return true }, (e: Error) => { avvisa(e.message); return false })} />}
  </div>
}
