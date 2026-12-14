// La BACHECA DELL'OFFICINA: la preparazione della prossima sessione. Il server propone la scaletta (Apertura, Probabili,
// In arrivo, Di riserva) e dice cosa manca a ogni scheda; qui si disegna e si mandano i gesti. La scheda intera si apre
// sopra, come al Tavolo, ma in Officina non entra nel registro. «Porta al tavolo» precarica la Bacheca del Tavolo.

import { useCallback, useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { CartaScheda } from './Bacheca.tsx'
import { Icona } from '../Icona.tsx'
import type { CartaPrep, FamigliaBolla, MondoBolle, Preparazione as DatiPrep, Schermata, Scheda } from '../../../condiviso/tipi.ts'

export function Preparazione({ tavolo, vai, avvisa }: { tavolo: Schermata; vai: (s: Schermata) => void; avvisa: (t: string) => void }) {
  const [p, setP] = useState<DatiPrep | null>(null)
  const [scheda, setScheda] = useState<Scheda | null>(null)
  const [colori, setColori] = useState<Record<string, string>>({})
  const errore = useCallback((e: Error) => avvisa(e.message), [avvisa])
  const leggi = useCallback(() => azione<DatiPrep>('preparazione.leggi').then(setP, errore), [errore])
  const fai = useCallback((nome: string, dati?: unknown) => azione<DatiPrep>(nome, dati).then(setP, errore), [errore])
  // i gesti della scheda sono quelli della Bacheca, nell'ambiente Officina; poi si rilegge la scaletta (cosa manca)
  const faiScheda = useCallback((nome: string, dati?: unknown) => { azione(nome, { ...(dati as object), ambiente: 'officina' }).then(leggi, errore) }, [leggi, errore])
  useEffect(() => { leggi(); azione<MondoBolle>('bolle.mondo').then((m) => setColori(Object.fromEntries(m.categorie.map((c) => [c.id, c.colore]))), errore) }, [leggi, errore])
  useEffect(() => {
    if (!p?.aperta) { setScheda(null); return }
    azione<Scheda | null>('bacheca.scheda', { ambiente: 'officina' }).then(setScheda, errore)
  }, [p?.aperta, p?.sezione, p?.pila, p?.pronte, errore])
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('[contenteditable], input, textarea, select')) { if (e.key === 'Escape') (e.target as HTMLElement).blur(); return }
      if (e.key === 'Escape' && p?.aperta) faiScheda('bacheca.chiudi')
    }
    window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k)
  }, [p?.aperta, faiScheda])
  const col = (f: FamigliaBolla) => colori[f] ?? '#777'
  const apri = (id: string, sezione?: string) => faiScheda('bacheca.apri', { id, ...(sezione ? { sezione } : {}) })
  const porta = async () => {
    try { await azione('preparazione.porta'); avvisa('Al tavolo: la Bacheca è già pronta'); vai(tavolo) } catch (e) { errore(e as Error) }
  }

  const carta = (c: CartaPrep) => (
    <div key={c.id} className="ca" role="button" tabIndex={0} style={{ '--c': col(c.f) } as React.CSSProperties}
      onClick={() => apri(c.id)} onKeyDown={(e) => { if (e.key === 'Enter') apri(c.id) }}>
      <b className="nome">{c.nome}</b>
      <button type="button" className="pin" title="Togli dalla scaletta" aria-label={`Togli ${c.nome} dalla scaletta`}
        onClick={(e) => { e.stopPropagation(); fai('preparazione.togli', { id: c.id }) }}>×</button>
      <small>{c.tipo}{c.stato ? ` · ${c.stato}` : ''}</small>
      <div className="mo">{c.manca.length ? c.manca.map((m) =>
        <button key={m.sezione} type="button" className="manca" title="Si apre alla sezione vuota: scrivi lì"
          onClick={(e) => { e.stopPropagation(); apri(c.id, m.sezione) }}><Icona codice="gi-1817" livello="scheda" titolo="Obbligato che manca" /> {m.nome}</button>) : <span className="ok">pronta</span>}</div>
    </div>
  )

  if (!p) return <div className="ng-bacheca prep" />
  return (
    <div className="ng-bacheca prep">
      <div className="fasce">
        <div className="testa"><b>Bacheca</b><span>Officina · preparazione della prossima sessione</span></div>
        <div className="pr prep">
          <span><b>Prossima sessione</b>: {p.pronte} di {p.totale} schede pronte.</span>
          <button type="button" className="porta" onClick={porta}>▶ Porta al tavolo</button>
          <small>La scaletta nasce da dove sono i PG, dalle quest accese e dal calendario; tu togli, aggiungi e completi. In preparazione la pulizia è ferma: niente dorme e niente esce.</small>
        </div>
        {p.gruppi.map((g) => <section key={g.id} className="fa"><h3>{g.nome} <small>{g.spiega}</small></h3>
          {g.carte.length ? g.carte.map(carta) : <p className="n">{g.id === 'arrivo' ? 'Nessun evento in calendario: li darà il motore del tempo.' : 'Nessuna.'}</p>}
        </section>)}
        <section className="fa"><h3>Aggiungi <small>tocca per metterla Di riserva</small></h3>
          <div className="agg">{p.fuori.map((x) => <button key={x.id} type="button" className="ch" style={{ borderLeft: `4px solid ${col(x.f)}` }}
            onClick={() => fai('preparazione.aggiungi', { id: x.id })}>＋ {x.nome}</button>)}</div>
          {!p.fuori.length && <p className="n">Ci sono già tutte.</p>}
        </section>
      </div>
      {scheda && <div className="velo" onClick={(e) => { if (e.target === e.currentTarget) faiScheda('bacheca.chiudi') }}>
        <CartaScheda s={scheda} col={col} fai={faiScheda} errore={errore} />
      </div>}
    </div>
  )
}
