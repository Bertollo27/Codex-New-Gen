// BRANI ED EFFETTI (Nico 17/12/2026, ordine delle pagine del suono: 2 «import di brani ed effetti»). Una pagina sola
// sotto Officina › Suono per far entrare l'audio nel programma, in tre passi che si leggono da sinistra a destra:
// 1 PORTA DENTRO (cerca online, cartelle del PC), 2 ASCOLTA E SMISTA (l'Ingresso audio di sempre), 3 IN LIBRERIA
// (brani ed effetti già entrati, con la revisione, i passi della filiera e le note d'ascolto).
// Tutte le azioni sono già vere (ingresso.*, effetto.archivia, asset.*): la pagina disegna e manda, niente simulazioni.

import { useCallback, useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { Icona } from '../Icona.tsx'
import { Guida, Nota, Freccia } from '../Guida.tsx'
import { Cerca } from './Cerca.tsx'
import { Filiera } from './Filiera.tsx'
import { AscoltaCommenta } from './AscoltaCommenta.tsx'
import { IngressoAudio } from './IngressoAudio.tsx'
import { suona, TagRevisione, type Ponte } from './EditorSuono.tsx'
import type { Asset, IngressoAudio as Ingresso, RigaPasso } from '../../../condiviso/tipi.ts'

type Passo = 'porta' | 'smista' | 'libreria'
type Quale = 'brani' | 'effetti-sonori'
const CATEGORIE = ['porte', 'passi', 'fuoco', 'pioggia', 'vento', 'folla', 'taverna', 'spade', 'magia', 'animali', 'acqua', 'campane']
const STATI = [['tutti', 'tutti'], ['in revisione', 'in revisione'], ['pareggio', 'pareggio'], ['approvato', 'approvati'], ['bocciato', 'bocciati']] as const

export function BraniEffetti({ avvisa }: { avvisa: (t: string) => void }) {
  const [passo, setPasso] = useState<Passo>(() => (localStorage.getItem('ng.suono.import') as Passo) || 'smista')
  const [conti, setConti] = useState<{ ascolto: number; brani: number; effetti: number } | null>(null)
  useEffect(() => { localStorage.setItem('ng.suono.import', passo) }, [passo])
  // i numeri sui tre passi: quanti aspettano l'ascolto, quanti brani ed effetti ci sono già
  const contaTutto = useCallback(() => Promise.all([
    azione<Ingresso>('ingresso.leggi'), azione<Asset[]>('asset.elenco', { libreria: 'brani' }), azione<Asset[]>('asset.elenco', { libreria: 'effetti-sonori' }),
  ]).then(([i, b, e]) => setConti({ ascolto: i.daAscoltare.length, brani: b.length, effetti: e.length }), () => setConti(null)), [])
  useEffect(() => { contaTutto() }, [passo, contaTutto])
  const PASSI: [Passo, string, string][] = [
    ['porta', 'Porta dentro', 'cerca online, cartelle del PC'],
    ['smista', 'Ascolta e smista', conti ? `${conti.ascolto} da ascoltare` : '…'],
    ['libreria', 'In libreria', conti ? `${conti.brani} brani · ${conti.effetti} effetti` : '…'],
  ]
  return (
    <div className="ng-suono">
      <div className="su-scorre"><div className="su-foglio"><Guida chiave="suono-import">
        <h2>Brani ed effetti</h2>
        <header className="su-passi" aria-label="I tre passi dell'import">
          <Nota n={1} titolo="Tre passi, da sinistra a destra">Ogni audio fa la stessa strada. Lo porti dentro (cercandolo online o da una cartella), lo ascolti e decidi se è un brano, un effetto o da scartare, e poi lo trovi in libreria, dove resta in revisione finché non lo approvi.</Nota>
          {PASSI.map(([id, nome, sotto], i) => <span key={id} className="su-passo-tappa">{i > 0 && <Freccia />}
            <button type="button" aria-pressed={passo === id} className={id === 'smista' && (conti?.ascolto ?? 0) > 0 ? 'pulsa' : ''} onClick={() => setPasso(id)}>
              <b>{i + 1}</b> {nome}<small>{sotto}</small></button></span>)}
        </header>
        {passo === 'porta' && <PortaDentro avvisa={avvisa} vai={setPasso} />}
        {passo === 'smista' && <IngressoAudio avvisa={avvisa} />}
        {passo === 'libreria' && <InLibreria avvisa={avvisa} />}
      </Guida></div></div>
    </div>
  )
}

function PortaDentro({ avvisa, vai }: { avvisa: (t: string) => void; vai: (p: Passo) => void }) {
  const [cerca, setCerca] = useState(false)
  const [entrato, setEntrato] = useState<string | null>(null)
  return <section className="su-vista">
    <h3>Porta dentro <Nota n={2} titolo="Da dove arriva l'audio">Gli effetti si cercano online dalle connessioni accese (solo licenze ammesse: CC0, pubblico dominio, CC BY con credito) ed entrano subito dalla filiera, in revisione. I brani e le cartelle del PC passano dall'ascolto: il programma li screma da solo (licenza, silenzio, distorsione, doppioni) e te li mette in fila al passo 2.</Nota></h3>
    <div className="su-fonti">
      <article>
        <b>Effetti online</b>
        <p className="ng-tenue">Cerca per parola o categoria, ascolta l'anteprima e premi Aggiungi.</p>
        <button type="button" onClick={() => setCerca(true)}>Cerca effetti</button>
        {entrato && <p aria-live="polite"><small>«{entrato}» è entrato in libreria, in revisione.</small></p>}
      </article>
      <article>
        <b>Cartelle del PC e Codex di prima</b>
        <p className="ng-tenue">Brani ed effetti già scaricati, anche quelli del Codex di prima, arrivano in fila nell'ascolto, già scremati.</p>
        <button type="button" onClick={() => vai('smista')}>Vai all'ascolto ›</button>
        <p><small className="ng-tenue">Il pulsante «Scegli una cartella» arriva quando il core avrà l'azione per leggerla (richiesta al core da fare).</small></p>
      </article>
      <article>
        <b>Brani online</b>
        <p className="ng-tenue">La ricerca dei brani c'è nei Momenti clou dell'editor del suono; qui arriverà quando la ricerca porterà anche i brani nella fila d'ascolto.</p>
      </article>
    </div>
    {cerca && <Cerca titolo="Cerca effetti sonori" parole="" categorie={CATEGORIE} avvisa={avvisa} chiudi={() => setCerca(false)}
      campo={{ etichetta: 'Categoria', vuoto: 'varie', opzioni: CATEGORIE.map((k) => ({ valore: k, nome: k })) }}
      aggiungi={async (r, cat) => {
        try { const x = await azione<{ asset: Asset; passi: RigaPasso[] }>('effetto.archivia', { id: r.id, connessione: r.connessione, categoria: cat }); setEntrato(x.asset.nome); return true }
        catch (e) { avvisa((e as Error).message); return false }
      }} />}
  </section>
}

function InLibreria({ avvisa }: { avvisa: (t: string) => void }) {
  const [quale, setQuale] = useState<Quale>('effetti-sonori')
  const [stato, setStato] = useState<(typeof STATI)[number][0]>('tutti')
  const [testo, setTesto] = useState('')
  const [voci, setVoci] = useState<Asset[] | null>(null)
  const [aperto, setAperto] = useState<string | null>(null)
  const carica = useCallback(() => Promise.all([azione<Asset[]>('asset.elenco', { libreria: quale }), azione<Asset[]>('asset.elenco', { libreria: quale, stato: 'bocciato' })])
    .then(([v, b]) => setVoci([...v, ...b]), (e: Error) => avvisa(e.message)), [quale, avvisa])
  useEffect(() => { setVoci(null); carica() }, [carica])
  const voto: Ponte['fai'] = (nome, dati) => azione(nome.replace('revisione.', 'asset.'), dati).then(() => { carica(); return true }, (e: Error) => { avvisa(e.message); return false })
  const cerca = testo.trim().toLowerCase()
  const lista = (voci ?? []).filter((a) => (stato === 'tutti' ? a.revisione.stato !== 'bocciato' : a.revisione.stato === stato)
    && (!cerca || `${a.nome} ${a.codice} ${a.tag.join(' ')} ${a.credito?.autore ?? ''}`.toLowerCase().includes(cerca)))
  const categoria = (a: Asset) => a.cartella.split('/')[1] ?? 'varie'
  return <section className="su-vista">
    <h3>In libreria <Nota n={3} titolo="La libreria">Qui c'è tutto quello che è entrato. Ogni audio resta «in revisione» finché non lo approvi tu (o dieci voti decidono); un pareggio pulsa e aspetta te. «Passi» mostra com'è andata la filiera, e lì puoi ascoltare e lasciare una nota a un punto preciso.</Nota></h3>
    <div className="ng-riga">
      <button type="button" aria-pressed={quale === 'effetti-sonori'} onClick={() => setQuale('effetti-sonori')}>Effetti</button>
      <button type="button" aria-pressed={quale === 'brani'} onClick={() => setQuale('brani')}>Brani</button>
      <select value={stato} onChange={(e) => setStato(e.target.value as typeof stato)} aria-label="Quali mostrare">{STATI.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select>
      <input type="search" value={testo} onChange={(e) => setTesto(e.target.value)} placeholder="nome, tag, autore, codice" aria-label="Cerca in libreria" />
    </div>
    {!voci ? <p className="ng-tenue">…</p> : <ul className="su-lista">{lista.map((a) => <li key={a.codice} className={a.revisione.stato === 'pareggio' ? 'pulsa' : ''}>
      <button type="button" className="mini" onClick={() => suona(`/api/asset?c=${a.codice}`)} title="Ascolta"><Icona codice="gi-2766" /></button>
      <span><b>{a.nome}</b> <small className="ng-tenue">{categoria(a)} · {a.tag.join(', ')} · {a.credito?.autore} · {a.credito?.licenza} · {a.codice}</small></span>
      <button type="button" className="mini" aria-expanded={aperto === a.codice} onClick={() => setAperto(aperto === a.codice ? null : a.codice)}>Passi</button>
      <TagRevisione codice={a.codice} r={a.revisione} fai={voto} />
      {aperto === a.codice && <div className="su-aperto"><Filiera codice={a.codice} /><AscoltaCommenta codice={a.codice} audio={`/api/asset?c=${a.codice}`} avvisa={avvisa} /></div>}
    </li>)}
      {!lista.length && <li className="ng-tenue">{voci.length ? 'Niente con questo filtro.' : quale === 'brani' ? 'Ancora nessun brano: tienine uno dall\'ascolto.' : 'Ancora nessun effetto: cercali al passo 1 o tienili dall\'ascolto.'}</li>}
    </ul>}
  </section>
}
