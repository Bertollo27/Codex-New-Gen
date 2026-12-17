// La cornice del programma: il telecomando di navigazione (Storia, Officina, Tavolo e le loro pagine), la pagina
// scelta e le note e la chat con Claude sulla pagina che Nico sta provando (passo 6 della strada).

import { Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { azione, impostaDove } from './server.ts'
import { Telecomando } from './telecomando/Telecomando.tsx'
import { AttesaGenerale } from './Attesa.tsx'
import { Ingresso } from './Ingresso.tsx'
import { ToolBolle } from './bolle/ToolBolle.tsx'
import { Bacheca } from './bolle/Bacheca.tsx'
import { Icona } from './Icona.tsx'
import { caricaLegenda } from './icone.ts'
import { Preparazione } from './bolle/Preparazione.tsx'
import { EditorSuono } from './suono/EditorSuono.tsx'
import { BraniEffetti } from './suono/BraniEffetti.tsx'
import { AggiornaNG, AvvisoAggiornato } from './AggiornaNG.tsx'
import { ImportaAsset } from './importa/ImportaAsset.tsx'
import { EditorLuogo } from './luogo/EditorLuogo.tsx'
import { Bordo, Comandi, Pannello, scorciatoie, scrivendo, TEMI, accendiTema, temaSalvato, leggeroSalvato, useElencoAnimato, type Tema, type VoceComando } from './kit/indice.ts'
import type { Campagna, EsitoAnnulla, Pagina, Navigazione, Nota, Schermata, VoceNavigazione } from '../../condiviso/tipi.ts'

/** Ogni pagina dell'albero, con la sua strada scritta per esteso: le voci «Vai a…» della tavolozza dei comandi. */
const tuttePagine = (albero: VoceNavigazione[], sopra: string[] = []): { id: Schermata; strada: string }[] =>
  albero.flatMap((v) => [{ id: v.id, strada: [...sopra, v.nome].join(' › ') }, ...tuttePagine(v.figli, [...sopra, v.nome])])

const cercaVoce = (albero: VoceNavigazione[], id: Schermata): VoceNavigazione | undefined =>
  albero.reduce<VoceNavigazione | undefined>((t, v) => t ?? (v.id === id ? v : cercaVoce(v.figli, id)), undefined)

export function App() {
  const [campagna, setCampagna] = useState<Campagna | null>(null)
  const [cercata, setCercata] = useState(false)
  // la campagna aperta l'ultima volta si riapre da sola (se c'è ancora)
  useEffect(() => {
    // prima la legenda delle icone (un dato del server, letto una volta), poi la campagna
    const id = localStorage.getItem('ng.campagna')
    caricaLegenda().catch(() => {}).then(() => id ? azione<Campagna>('campagna.leggi', { id }).then(setCampagna, () => localStorage.removeItem('ng.campagna')) : undefined)
      .finally(() => setCercata(true))
  }, [])
  const apri = (c: Campagna | null) => { if (c) localStorage.setItem('ng.campagna', c.id); else localStorage.removeItem('ng.campagna'); setCampagna(c) }
  if (!cercata) return null
  if (!campagna) return <Ingresso apri={apri} />
  return <Programma campagna={campagna} esci={() => apri(null)} />
}

function Programma({ campagna, esci }: { campagna: Campagna; esci: () => void }) {
  const [schermata, setSchermata] = useState<Schermata>(() => localStorage.getItem('ng.schermata') || 'officina')
  const [nav, setNav] = useState<Navigazione | null>(null)
  const albero = nav?.albero ?? []
  const [impostazioni, setImpostazioni] = useState(false)
  const [pagina, setPagina] = useState<Pagina | null>(null)
  const [note, setNote] = useState<Nota[]>([])
  const [pannelloNote, setPannelloNote] = useState(false)
  const [avviso, setAvviso] = useState<string | null>(null)
  const [comandi, setComandi] = useState(false)
  // Ctrl+K apre la tavolozza dei comandi (kit comune), ovunque nel programma
  useEffect(() => scorciatoie({ '$mod+KeyK': (e: KeyboardEvent) => { e.preventDefault(); setComandi((c) => !c) } }), [])
  // dopo «mostra sulla mappa» il tool a bolle si ricarica e apre la bolla del nuovo fuoco
  const [giro, setGiro] = useState(0)

  const avvisa = useCallback((t: string) => { setAvviso(t); setTimeout(() => setAvviso((x) => x === t ? null : x), 3500) }, [])

  // INDIETRO E ANNULLA COMUNI (Nico 17/12/2026, docs/schede/indietro-annulla.md): ⌫ torna alla schermata di prima
  // senza annullare niente; Maiusc+⌫ annulla l'ultima azione (registro del server) e riporta dove era stata fatta.
  // Mai mentre si scrive in un campo.
  const ora = useRef(schermata)
  const prima = useRef<Schermata[]>([])
  useEffect(() => { ora.current = schermata; impostaDove(schermata) }, [schermata])
  const vai = useCallback((s: Schermata) => {
    if (s === ora.current) return
    prima.current.push(ora.current); if (prima.current.length > 50) prima.current.shift()
    setSchermata(s)
  }, [])
  const indietro = useCallback(() => {
    const p = prima.current.pop()
    if (!p) { avvisa('Niente prima di qui'); return }
    setSchermata(p); avvisa('← Schermata di prima (nessuna azione annullata)')
  }, [avvisa])
  const annullaUltima = useCallback(() => azione<EsitoAnnulla>('motore.annulla.ultima', { campagna: campagna.id }).then((x) => {
    if (x.dove) vai(x.dove)
    setGiro((g) => g + 1); avvisa(`↶ Annullato: ${x.descrizione}`)
  }, (e) => avvisa(e.message)), [campagna.id, vai, avvisa])
  useEffect(() => scorciatoie({
    Backspace: (e: KeyboardEvent) => { if (scrivendo(e)) return; e.preventDefault(); indietro() },
    'Shift+Backspace': (e: KeyboardEvent) => { if (scrivendo(e)) return; e.preventDefault(); annullaUltima() },
  }), [indietro, annullaUltima])
  const ricaricaNote = useCallback(() => azione<Nota[]>('nota.elenco', { schermata }).then(setNote, (e) => avvisa(e.message)), [schermata, avvisa])
  // si legge la schermata solo quando l'albero dice che esiste (una ricordata da prima può non esserci più)
  const esiste = !!nav && !!cercaVoce(nav.albero, schermata)
  useEffect(() => { if (!esiste) return; localStorage.setItem('ng.schermata', schermata); azione<Pagina>('pagina.leggi', { schermata }).then(setPagina, (e) => avvisa(e.message)); ricaricaNote() }, [esiste, schermata, avvisa, ricaricaNote, nav])
  useEffect(() => { azione<Navigazione>('navigazione.leggi').then(setNav, (e) => avvisa(e.message)) }, [avvisa])
  // una schermata ricordata che non c'è più nell'albero: si torna alla prima
  useEffect(() => { if (albero.length && !cercaVoce(albero, schermata)) setSchermata(albero[0].id) }, [albero, schermata])

  const aperte = note.filter((n) => !n.fatta).length
  // il PG (o l'entità) in fuoco: la Bacheca prepara la scheda e la sua bolla si apre sulla Mappa del Tavolo
  const mostra = useCallback((id: string) => azione('fuoco.metti', { id }).then(() => { vai('tavolo-mappa'); setGiro((g) => g + 1) }, (e) => avvisa(e.message)), [avvisa, vai])

  const voci: VoceComando[] = [
    ...tuttePagine(albero).map((p) => ({ gruppo: 'Vai a', nome: p.strada, fai: () => vai(p.id) })),
    { gruppo: 'Apri', nome: 'Note e chat con Claude', fai: () => setPannelloNote(true) },
    { gruppo: 'Apri', nome: 'Impostazioni', fai: () => setImpostazioni(true) },
    { gruppo: 'Apri', nome: 'Le mie campagne', fai: esci },
  ]

  return (
    <div className={`ng ${pagina?.ambiente ?? ''}`} data-amb={pagina?.ambiente}>
      <Bordo ambiente={pagina?.ambiente} />
      <header className="ng-testa">
        <span className="ng-spazio" />
        <AttesaGenerale />
        <button type="button" onClick={indietro} title="Torna alla schermata di prima, senza annullare niente (⌫)">← Indietro</button>
        <button type="button" onClick={annullaUltima} title="Annulla l'ultima azione e torna dove l'hai fatta (Maiusc+⌫)">↶ Annulla</button>
        <button type="button" onClick={() => setComandi(true)} title="Cerca una pagina o un comando (Ctrl+K)">⌕ Comandi</button>
        <button type="button" aria-pressed={pannelloNote} onClick={() => setPannelloNote(!pannelloNote)} title="Note e chat con Claude su questa pagina">Note{aperte ? ` · ${aperte}` : ''}</button>
      </header>
      <main className="ng-tela">
        {(pagina?.tool === 'bolle-mappa' || pagina?.tool === 'bolle-glifo') && <ToolBolle key={`${pagina.schermata}-${giro}`} vista={pagina.tool === 'bolle-mappa' ? 'mappa' : 'glifo'}
          ambiente={pagina.ambiente} tab={pagina.tab} bacheca={pagina.bacheca} vai={vai} avvisa={avvisa} />}
        {pagina?.tool === 'bacheca' && <Bacheca key={pagina.schermata} ambiente={pagina.ambiente} tab={pagina.tab} vai={vai} avvisa={avvisa} />}
        {pagina?.tool === 'preparazione' && pagina.bacheca && <Preparazione tavolo={pagina.bacheca} vai={vai} avvisa={avvisa} />}
        {pagina?.tool === 'suono' && (pagina.schermata === 'officina-suono-brani' ? <BraniEffetti avvisa={avvisa} /> : <EditorSuono avvisa={avvisa} vai={vai} />)}
        {pagina?.tool === 'superfici' && <ImportaAsset libreria="superfici" avvisa={avvisa} />}
        {pagina?.tool === 'luogo' && <EditorLuogo avvisa={avvisa} />}
        {pagina && !pagina.tool && <div className="ng-da-progettare">
          <small>{pagina.percorso.join(' › ')}</small>
          <h2>{pagina.nome}</h2>
          <b className="ng-stato">Da progettare</b>
          <p>{pagina.cosa}</p>
          {pagina.nodo && <small title="Il nodo di questa pagina nella mappa di progetto">📎 {pagina.nodo}</small>}
        </div>}
      </main>
      {pannelloNote && <PannelloNote note={note} chiudi={() => setPannelloNote(false)}
        manda={(testo, tipo) => azione('nota.lascia', { schermata, testo, tipo }).then(ricaricaNote, (e) => avvisa(e.message))}
        fatta={(id, f) => azione('nota.fatta', { id, fatta: f }).then(ricaricaNote)} />}
      {nav && <Telecomando albero={albero} schermata={schermata} pagina={pagina} campagna={campagna.id} scegli={vai} mostra={mostra}
        impostazioni={impostazioni} apriImpostazioni={() => setImpostazioni(!impostazioni)} avvisa={avvisa} />}
      {impostazioni && <div className="ng-velo" onPointerDown={(e) => { if (e.target === e.currentTarget) setImpostazioni(false) }}
        onKeyDown={(e) => { if (e.key === 'Escape') setImpostazioni(false) }}>
        <aside className="ng-impostazioni" role="dialog" aria-modal="true" aria-label="Impostazioni">
          <header><b>Impostazioni</b><button type="button" autoFocus onClick={() => setImpostazioni(false)} aria-label="Chiudi">×</button></header>
          <p>Campagna: <b>{campagna.nome}</b> <span className="ng-tenue">· {campagna.gioco}</span></p>
          <button type="button" onClick={esci}>⟵ Le mie campagne</button>
          <p className="ng-tenue">Le impostazioni della campagna, a blocchi annidati con i profili, sono da progettare.</p>
          <SceltaTema />
          <AggiornaNG />
          <p className="ng-tenue ng-crediti">Icone di game-icons.net (Lorc, Delapouite e altri), licenza CC BY 3.0.</p>
        </aside>
      </div>}
      {avviso && <div className="ng-avviso" role="status">{avviso}</div>}
      <AvvisoAggiornato />
      {comandi && <Suspense fallback={null}><Comandi voci={voci} chiudi={() => setComandi(false)} /></Suspense>}
    </div>
  )
}

/** Il tema dell'interfaccia (kit/temi.css): cambia solo la pelle, su questo dispositivo. */
function SceltaTema() {
  const [tema, setTema] = useState<Tema>(temaSalvato)
  const [leggero, setLeggero] = useState(leggeroSalvato)
  const cambia = (t: Tema, l: boolean) => { setTema(t); setLeggero(l); accendiTema(t, l) }
  return (
    <p className="ng-riga">
      <label>Tema <select value={tema} onChange={(e) => cambia(e.target.value as Tema, leggero)}>
        {TEMI.map((t) => <option key={t.id} value={t.id}>{t.nome} ({t.ruolo})</option>)}
      </select></label>
      <label title="Niente sfocature, ombre semplici e animazioni corte: per PC deboli e telefoni"><input type="checkbox" checked={leggero} onChange={(e) => cambia(tema, e.target.checked)} /> Leggero</label>
    </p>
  )
}

function PannelloNote({ note, manda, fatta, chiudi }: {
  note: Nota[]; manda: (testo: string, tipo: 'nota' | 'chat') => void; fatta: (id: number, f: boolean) => void; chiudi: () => void
}) {
  const [scritto, setScritto] = useState('')
  const elenco = useElencoAnimato<HTMLUListElement>()
  return (
    <Pannello id="note" titolo="Note e chat con Claude" chiudi={chiudi} larghezza={340} altezza={480}>
      <ul className="ng-note" ref={elenco}>
        {note.map((n) => <li key={n.id} className={`${n.da} ${n.tipo}${n.fatta ? ' fatta' : ''}`}>
          <small>{n.da === 'claude' ? 'Claude' : 'Tu'} · {n.tipo} · {new Date(n.quando).toLocaleString('it-IT', { dateStyle: 'short', timeStyle: 'short' })}</small>
          <p>{n.testo}</p>
          <button type="button" onClick={() => fatta(n.id, !n.fatta)}>{n.fatta ? 'Riapri' : 'Fatta'}</button>
        </li>)}
        {!note.length && <li className="ng-tenue">Ancora niente su questa pagina.</li>}
      </ul>
      <textarea value={scritto} onChange={(e) => setScritto(e.target.value)} placeholder="Scrivi una nota o un messaggio per Claude su questa pagina" rows={3} />
      <div className="ng-riga">
        <button type="button" disabled={!scritto.trim()} onClick={() => { manda(scritto, 'nota'); setScritto('') }}>Lascia nota</button>
        <button type="button" disabled={!scritto.trim()} onClick={() => { manda(scritto, 'chat'); setScritto('') }}>Chiedi a Claude</button>
      </div>
    </Pannello>
  )
}
