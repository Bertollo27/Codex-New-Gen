// La RICERCA di asset sonori da dentro il programma (RV1): chiede al centralino (spina «suoni» o «spartiti»), che interroga le
// connessioni accese e tiene solo le licenze ammesse. Prima si ascolta l'anteprima, poi Aggiungi (entra in revisione),
// Scarta (solo per questa ricerca) o Scarta per sempre (non torna più in nessuna ricerca). Gli spartiti dell'archivio
// scaricato non hanno ancora un ascolto (arriverà quando li suona l'orchestra): si aggiungono senza.

import { useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { Icona } from '../Icona.tsx'
import { suona, ferma } from './EditorSuono.tsx'
import { Connessioni } from '../Connessioni.tsx'
import type { EsitoRicerca, RisultatoRicerca, Spina } from '../../../condiviso/tipi.ts'

export interface CampoScelta { etichetta: string; vuoto: string; opzioni: { valore: string; nome: string }[] }

export function Cerca({ titolo, parole: iniziali, categorie, aggiungi, chiudi, avvisa, campo, etichetta = 'Aggiungi', spina = 'suoni' }: {
  titolo: string; spina?: Spina; parole: string; categorie?: string[]; etichetta?: string; campo?: CampoScelta
  aggiungi: (r: RisultatoRicerca, valore: string) => Promise<boolean>; chiudi: () => void; avvisa: (t: string) => void
}) {
  const [parole, setParole] = useState(iniziali)
  const [esito, setEsito] = useState<EsitoRicerca | null>(null)
  const [cerco, setCerco] = useState(false)
  const [via, setVia] = useState<Set<string>>(new Set())
  const [sentiti, setSentiti] = useState<Set<string>>(new Set())
  const [valori, setValori] = useState<Record<string, string>>({})
  const [connessioni, setConnessioni] = useState(false)
  const chiave = (r: RisultatoRicerca) => `${r.servizio}:${r.id}`
  const cerca = async (testo = parole) => {
    if (!testo.trim()) return
    setCerco(true); setVia(new Set())
    try { setEsito(await azione<EsitoRicerca>('centralino.cerca', { spina, parole: testo })) } catch (e) { avvisa((e as Error).message) }
    setCerco(false)
  }
  const togli = (r: RisultatoRicerca) => setVia(new Set(via).add(chiave(r)))
  const perSempre = async (r: RisultatoRicerca) => {
    try { await azione('centralino.scarta', { servizio: r.servizio, id: r.id, titolo: r.titolo }); togli(r) } catch (e) { avvisa((e as Error).message) }
  }
  const chiudiTutto = () => { ferma(); chiudi() }
  // Esc chiude anche quando il fuoco è uscito dal riquadro (es. dopo una ricerca)
  useEffect(() => { const k = (e: KeyboardEvent) => { if (e.key === 'Escape') { ferma(); chiudi() } }; window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k) }, [chiudi])
  const visibili = (esito?.risultati ?? []).filter((r) => !via.has(chiave(r)))
  return <div className="ng-velo" onPointerDown={(e) => { if (e.target === e.currentTarget) chiudiTutto() }}>
    <aside className="su-cerca" role="dialog" aria-modal="true" aria-label={titolo}>
      <header><b>{titolo}</b><button type="button" onClick={chiudiTutto} aria-label="Chiudi">×</button></header>
      <form className="ng-riga" onSubmit={(e) => { e.preventDefault(); cerca() }}>
        <input value={parole} onChange={(e) => setParole(e.target.value)} placeholder="Parole chiave, in inglese rende di più" autoFocus />
        <button type="submit" disabled={cerco}><Icona codice="gi-2289" /> {cerco ? 'Cerco…' : 'Cerca'}</button>
      </form>
      {categorie && <div className="su-chip">{categorie.map((c) => <button key={c} type="button" className="mini" onClick={() => { setParole(c); cerca(c) }}>{c}</button>)}</div>}
      <p className="ng-tenue">Solo CC0, pubblico dominio e CC BY 2.5/3.0/4.0, col credito. Ascolta prima di aggiungere, quando c'è l'ascolto.</p>
      <p className="su-fonti">{esito?.fonti.map((f) => <span key={f.connessione} className={f.esito}>{f.nome}: {f.esito === 'ok' ? `${f.quanti}` : f.messaggio ?? 'errore'}</span>)}
        {esito && !esito.fonti.length && <span className="errore">Nessuna connessione accesa per {spina === 'suoni' ? 'i suoni' : 'gli spartiti'}.</span>}
        <button type="button" className="mini" aria-expanded={connessioni || (!!esito && !esito.fonti.length)} onClick={() => setConnessioni(!connessioni)}>Connessioni</button></p>
      {(connessioni || (esito && !esito.fonti.length)) && <Connessioni spina={spina} avvisa={avvisa} cambiate={() => cerca()} />}
      <ul className="su-risultati">
        {visibili.map((r) => {
          const k = chiave(r), sentito = sentiti.has(k) || (spina !== 'suoni' && !r.anteprima)
          return <li key={k}>
            {(spina === 'suoni' || r.anteprima) && <button type="button" className="mini" disabled={!r.anteprima} onClick={() => { suona(r.anteprima); setSentiti(new Set(sentiti).add(k)) }} title="Ascolta l'anteprima"><Icona codice="gi-2766" /> Ascolta</button>}
            <span className="su-ris-testo"><b>{r.titolo}</b><small>{r.autore} · {r.licenza} · {r.servizio}{spina === 'spartiti' && r.tag.length ? ` · ${r.tag.join(', ')}` : ''}</small></span>
            {spina === 'spartiti' && /^https?:/.test(r.fonte) && <a className="mini" href={r.fonte} target="_blank" rel="noreferrer" title="La pagina del brano alla fonte">Fonte</a>}
            {campo && <label className="su-campo">{campo.etichetta}<select value={valori[k] ?? ''} onChange={(e) => setValori({ ...valori, [k]: e.target.value })}>
              <option value="">{campo.vuoto}</option>{campo.opzioni.map((o) => <option key={o.valore} value={o.valore}>{o.nome}</option>)}</select></label>}
            <button type="button" disabled={!sentito} title={sentito ? undefined : 'Prima ascolta l\'anteprima'} onClick={async () => { if (await aggiungi(r, valori[k] ?? '')) togli(r) }}>{etichetta}</button>
            <button type="button" className="mini" onClick={() => togli(r)} title="Non lo mostro più in questa ricerca">Scarta</button>
            <button type="button" className="mini" onClick={() => perSempre(r)} title="Non torna più in nessuna ricerca"><Icona codice="gi-3807" /> Per sempre</button>
          </li>
        })}
        {esito && !visibili.length && <li className="ng-tenue">Nessun risultato: prova altre parole.</li>}
      </ul>
    </aside>
  </div>
}
