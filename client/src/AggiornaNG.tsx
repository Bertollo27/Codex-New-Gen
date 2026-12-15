// «Aggiorna NG» nelle Impostazioni del sigillo e l'avviso «cosa è cambiato» dopo l'aggiornamento.
// Il server scarica, prepara e decide se riavviarsi; qui si mostra l'esito e la pagina si ricarica da sola.
import { useEffect, useState } from 'react'
import { azione, aspettaRiavvio } from './server.ts'

interface Novita { ramo: string; versione: string; nuovi: { id: string; titolo: string }[]; errore: string | null }
interface Aggiornamento { quando: string; nuovi: string[]; riavvio: boolean }

export function AggiornaNG() {
  const [versione, setVersione] = useState('')
  const [stato, setStato] = useState<'fermo' | 'controllo' | 'aggiorno' | 'riavvio'>('fermo')
  const [nov, setNov] = useState<Novita | null>(null)
  const [errore, setErrore] = useState<string | null>(null)
  useEffect(() => { azione<{ versione: string }>('programma.stato').then((s) => setVersione(s.versione), () => {}) }, [])

  const controlla = () => {
    setStato('controllo'); setErrore(null)
    azione<Novita>('programma.novita').then((n) => { setNov(n); setErrore(n.errore) }, (e) => setErrore(e.message)).finally(() => setStato('fermo'))
  }
  const aggiorna = async () => {
    setStato('aggiorno'); setErrore(null)
    try {
      const r = await azione<Aggiornamento>('programma.aggiorna')
      if (r.riavvio) { setStato('riavvio'); await aspettaRiavvio() }
      location.reload()
    } catch (e) { setErrore((e as Error).message); setStato('fermo') }
  }
  const nuovi = nov?.nuovi ?? []
  return <section className="ng-aggiorna">
    <h4>Programma</h4>
    <p>Versione installata: <b>{versione || '…'}</b></p>
    {stato === 'aggiorno' && <p role="status">Scarico e preparo la versione nuova… (può volerci qualche minuto)</p>}
    {stato === 'riavvio' && <p role="status">Riavvio il programma… la pagina si ricarica da sola.</p>}
    {stato === 'fermo' && (!nov || nov.errore) && <button type="button" onClick={controlla}>{nov ? 'Riprova' : 'Cerca aggiornamenti'}</button>}
    {stato === 'controllo' && <p role="status">Controllo…</p>}
    {stato === 'fermo' && nov && !nov.errore && (nuovi.length
      ? <>
        <p>{nuovi.length === 1 ? 'C\'è una novità' : `Ci sono ${nuovi.length} novità`}:</p>
        <ul>{nuovi.map((c) => <li key={c.id}>{c.titolo}</li>)}</ul>
        <button type="button" className="ng-primario" onClick={aggiorna}>Aggiorna NG</button>
      </>
      : <p>NG è già aggiornato. <button type="button" onClick={controlla}>Controlla di nuovo</button></p>)}
    {errore && <p className="ng-errore" role="alert">{errore}</p>}
  </section>
}

/** Dopo un aggiornamento la pagina ricaricata dice una volta cosa è cambiato. */
export function AvvisoAggiornato() {
  const [c, setC] = useState<Aggiornamento | null>(null)
  useEffect(() => { azione<{ cambiato: Aggiornamento | null }>('programma.stato').then((s) => setC(s.cambiato), () => {}) }, [])
  if (!c) return null
  const chiudi = () => { setC(null); void azione('programma.letto').catch(() => {}) }
  return <div className="ng-aggiornato" role="status">
    <header><b>NG aggiornato</b><button type="button" onClick={chiudi} aria-label="Chiudi">×</button></header>
    {c.nuovi.length ? <ul>{c.nuovi.map((t, i) => <li key={i}>{t}</li>)}</ul> : <p>Nessuna novità.</p>}
  </div>
}
