// La cornice del programma: il sigillo di navigazione (Storia, Officina, Tavolo e i loro sottogruppi),
// l'interruttore del MODO PLASMA, le note.
// In Plasma i tasselli si spostano, si ridimensionano, si aggiungono e si legano a un'azione del catalogo;
// fuori da Plasma un tassello premuto chiede la sua azione al server (o, se non ce l'ha, manda la richiesta a Claude).

import { useCallback, useEffect, useRef, useState } from 'react'
import { azione, leggiCatalogo } from './server.ts'
import { Sigillo } from './Sigillo.tsx'
import { Ingresso } from './Ingresso.tsx'
import { ToolBolle } from './bolle/ToolBolle.tsx'
import { Bacheca } from './bolle/Bacheca.tsx'
import { Icona } from './Icona.tsx'
import { caricaLegenda } from './icone.ts'
import { Preparazione } from './bolle/Preparazione.tsx'
import { EditorSuono } from './suono/EditorSuono.tsx'
import { AggiornaNG, AvvisoAggiornato } from './AggiornaNG.tsx'
import { ImportaAsset } from './importa/ImportaAsset.tsx'
import type { Campagna, Pagina, Disposizione, Francobollo, GruppoFrancobolli, FormaRaggiere, Navigazione, Nota, Schermata, Tassello, TipoTassello, VoceCatalogo, VoceNavigazione } from '../../condiviso/tipi.ts'

const cercaVoce = (albero: VoceNavigazione[], id: Schermata): VoceNavigazione | undefined =>
  albero.reduce<VoceNavigazione | undefined>((t, v) => t ?? (v.id === id ? v : cercaVoce(v.figli, id)), undefined)
const TAVOLOZZA: { tipo: TipoTassello; nome: string; w: number; h: number; testo?: string; icona?: string }[] = [
  { tipo: 'bottone', nome: 'Bottone', w: 12, h: 6, testo: 'Bottone' },
  { tipo: 'icona', nome: 'Icona', w: 5, h: 7, icona: '◆' },
  { tipo: 'testo', nome: 'Testo', w: 18, h: 5, testo: 'Testo' },
  { tipo: 'pannello', nome: 'Pannello', w: 25, h: 35, testo: 'Pannello' },
  { tipo: 'figura', nome: 'Figura', w: 14, h: 18, testo: 'Figura' },
]
const nuovoId = () => 't' + Math.random().toString(36).slice(2, 9)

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
  const [plasma, setPlasma] = useState(false)
  const [disp, setDisp] = useState<Disposizione | null>(null)
  const [pagina, setPagina] = useState<Pagina | null>(null)
  const [catalogo, setCatalogo] = useState<VoceCatalogo[]>([])
  const [scelto, setScelto] = useState<string | null>(null)
  const [note, setNote] = useState<Nota[]>([])
  const [avviso, setAvviso] = useState<string | null>(null)
  const [bolli, setBolli] = useState<GruppoFrancobolli[]>([])
  const [album, setAlbum] = useState(false)
  const tela = useRef<HTMLDivElement>(null)

  const avvisa = useCallback((t: string) => { setAvviso(t); setTimeout(() => setAvviso((x) => x === t ? null : x), 3500) }, [])
  const ricaricaNote = useCallback(() => azione<Nota[]>('nota.elenco', { schermata }).then(setNote, (e) => avvisa(e.message)), [schermata, avvisa])
  // si legge la schermata solo quando l'albero dice che esiste (una ricordata da prima può non esserci più)
  const esiste = !!nav && !!cercaVoce(nav.albero, schermata)
  useEffect(() => { if (!esiste) return; localStorage.setItem('ng.schermata', schermata); setScelto(null); azione<Disposizione>('plasma.leggi', { schermata }).then(setDisp, (e) => avvisa(e.message)); azione<Pagina>('pagina.leggi', { schermata }).then(setPagina, (e) => avvisa(e.message)); ricaricaNote() }, [esiste, schermata, avvisa, ricaricaNote, nav])
  useEffect(() => { leggiCatalogo().then(setCatalogo, () => {}) }, [])
  useEffect(() => { azione<GruppoFrancobolli[]>('francobollo.elenco').then(setBolli, () => {}) }, [])
  const bollo = (id?: string) => bolli.flatMap((g) => g.francobolli).find((f) => f.id === id)
  useEffect(() => { azione<Navigazione>('navigazione.leggi').then(setNav, (e) => avvisa(e.message)) }, [avvisa])
  const salvaNav = (parte: { albero?: VoceNavigazione[]; forma?: FormaRaggiere }) => azione<Navigazione>('navigazione.salva', parte).then(setNav, (e) => avvisa(e.message))
  const annullaNav = () => azione<Navigazione>('navigazione.annulla').then(setNav, (e) => avvisa(e.message))
  // una schermata ricordata che non c'è più nell'albero: si torna alla prima
  useEffect(() => { if (albero.length && !cercaVoce(albero, schermata)) setSchermata(albero[0].id) }, [albero, schermata])

  // ogni modifica in Plasma si salva subito come versione nuova (il server controlla e corregge)
  const salva = (tasselli: Tassello[]) => {
    setDisp((d) => d && { ...d, tasselli })
    azione<Disposizione>('plasma.salva', { schermata, tasselli }).then(setDisp, (e) => avvisa(e.message))
  }
  const annulla = () => azione<Disposizione>('plasma.annulla', { schermata }).then(setDisp, (e) => avvisa(e.message))
  const aggiungi = (v: typeof TAVOLOZZA[number]) => {
    const t: Tassello = { id: nuovoId(), tipo: v.tipo, x: 40, y: 40, w: v.w, h: v.h, ...(v.testo ? { testo: v.testo } : {}), ...(v.icona ? { icona: v.icona } : {}) }
    salva([...(disp?.tasselli ?? []), t]); setScelto(t.id)
  }
  const incolla = (f: Francobollo) => {
    const n = disp?.tasselli.length ?? 0 // ogni francobollo nuovo un po' più in là, così non si coprono
    const t: Tassello = { id: nuovoId(), tipo: 'francobollo', francobollo: f.id, x: 30 + (n % 6) * 5, y: 25 + (n % 6) * 4, w: 16, h: 20 }
    salva([...(disp?.tasselli ?? []), t]); setScelto(t.id); setAlbum(false)
  }
  const cambia = (id: string, x: Partial<Tassello>) => salva((disp?.tasselli ?? []).map((t) => t.id === id ? { ...t, ...x } : t))
  const togli = (id: string) => { salva((disp?.tasselli ?? []).filter((t) => t.id !== id)); setScelto(null) }

  // trascinare e ridimensionare (solo in Plasma): misure in percentuale della tela
  const presa = useRef<{ id: string; modo: 'sposta' | 'misura'; x: number; y: number; t: Tassello } | null>(null)
  const [anteprima, setAnteprima] = useState<Tassello | null>(null)
  useEffect(() => {
    const muovi = (e: PointerEvent) => {
      const p = presa.current, b = tela.current?.getBoundingClientRect()
      if (!p || !b) return
      const dx = (e.clientX - p.x) / b.width * 100, dy = (e.clientY - p.y) / b.height * 100
      setAnteprima(p.modo === 'sposta' ? { ...p.t, x: p.t.x + dx, y: p.t.y + dy } : { ...p.t, w: Math.max(2, p.t.w + dx), h: Math.max(2, p.t.h + dy) })
    }
    const lascia = () => {
      const p = presa.current
      presa.current = null
      setAnteprima((a) => { if (p && a) cambia(p.id, { x: a.x, y: a.y, w: a.w, h: a.h }); return null })
    }
    window.addEventListener('pointermove', muovi); window.addEventListener('pointerup', lascia)
    return () => { window.removeEventListener('pointermove', muovi); window.removeEventListener('pointerup', lascia) }
  })

  const premi = async (t: Tassello) => {
    if (plasma) { setScelto(t.id); return }
    if (t.tipo === 'francobollo') { const f = bollo(t.francobollo); if (f) window.open(f.link, '_blank', 'noopener'); return }
    if (!t.azione) {
      await azione('nota.lascia', { schermata, tassello: t.id, tipo: 'richiesta', testo: `Premuto «${t.testo ?? t.icona ?? t.tipo}», che non ha ancora un'azione` }).catch(() => {})
      avvisa('Da collegare: ho lasciato la richiesta a Claude'); ricaricaNote(); return
    }
    try { const r = await azione(t.azione); avvisa(typeof r === 'string' ? r : 'Fatto') } catch (e) { avvisa((e as Error).message) }
  }

  const tasselli = (disp?.tasselli ?? []).map((t) => anteprima?.id === t.id ? anteprima : t)
  const sel = tasselli.find((t) => t.id === scelto) ?? null
  const aperte = note.filter((n) => !n.fatta).length

  return (
    <div className={`ng ${pagina?.ambiente ?? ''}${plasma ? ' plasma' : ''}`}>
      <header className="ng-testa">
        <span className="ng-spazio" />
        {plasma && <>
          <span className="ng-tavolozza" aria-label="Aggiungi un tassello">{TAVOLOZZA.map((v) => <button key={v.tipo} type="button" onClick={() => aggiungi(v)}>+ {v.nome}</button>)}
            <button type="button" aria-pressed={album} onClick={() => setAlbum(!album)} title="Gli editor e le pagine già fatti, da piazzare">✉ Francobolli</button></span>
          <button type="button" onClick={annulla} disabled={!disp || disp.versione < 2} title="Torna alla disposizione di prima"><Icona codice="gi-2941" /> Annulla</button>
        </>}
        <button type="button" className="ng-plasma" aria-pressed={plasma} onClick={() => { setPlasma(!plasma); setScelto(null) }} title="Disponi i tasselli della schermata">✎ Plasma</button>
      </header>
      <main ref={tela} className="ng-tela" onPointerDown={(e) => { if (e.target === e.currentTarget) setScelto(null) }}>
        {(pagina?.tool === 'bolle-mappa' || pagina?.tool === 'bolle-glifo') && <ToolBolle key={pagina.schermata} vista={pagina.tool === 'bolle-mappa' ? 'mappa' : 'glifo'}
          ambiente={pagina.ambiente} tab={pagina.tab} bacheca={pagina.bacheca} vai={setSchermata} avvisa={avvisa} />}
        {pagina?.tool === 'bacheca' && <Bacheca key={pagina.schermata} ambiente={pagina.ambiente} tab={pagina.tab} vai={setSchermata} avvisa={avvisa} />}
        {pagina?.tool === 'preparazione' && pagina.bacheca && <Preparazione tavolo={pagina.bacheca} vai={setSchermata} avvisa={avvisa} />}
        {pagina?.tool === 'suono' && <EditorSuono avvisa={avvisa} />}
        {pagina?.tool === 'superfici' && <ImportaAsset libreria="superfici" avvisa={avvisa} />}
        {tasselli.map((t) => (
          <div key={t.id} className={`ng-t ${t.tipo}${t.azione || t.tipo === 'francobollo' ? '' : ' slegato'}${t.id === scelto ? ' scelto' : ''}`}
            style={{ left: `${t.x}%`, top: `${t.y}%`, width: `${t.w}%`, height: `${t.h}%` }}
            role={t.tipo === 'bottone' || t.tipo === 'icona' ? 'button' : undefined} tabIndex={0}
            title={t.tipo === 'francobollo' ? `${bollo(t.francobollo)?.nome ?? ''}${plasma ? '' : ' · apri la demo'}` : plasma ? `${t.tipo}${t.azione ? ` · ${t.azione}` : ' · da collegare'}` : t.azione ? undefined : 'Da collegare'}
            onClick={() => premi(t)}
            onPointerDown={(e) => { if (!plasma) return; e.stopPropagation(); setScelto(t.id); presa.current = { id: t.id, modo: 'sposta', x: e.clientX, y: e.clientY, t } }}>
            {t.tipo === 'francobollo' && <FacciaFrancobollo f={bollo(t.francobollo)} />}
            {t.icona && <span className="ng-icona">{t.icona}</span>}
            {t.testo && <span className="ng-testo">{t.testo}</span>}
            {note.some((n) => n.tassello === t.id && !n.fatta) && <i className="ng-segno-nota" title="Ci sono note aperte" />}
            {plasma && <span className="ng-maniglia" aria-label="Ridimensiona" onPointerDown={(e) => { e.stopPropagation(); presa.current = { id: t.id, modo: 'misura', x: e.clientX, y: e.clientY, t } }} />}
          </div>
        ))}
        {pagina && !pagina.tool && !tasselli.length && <div className="ng-da-progettare">
          <small>{pagina.percorso.join(' › ')}</small>
          <h2>{pagina.nome}</h2>
          <b className="ng-stato">Da progettare</b>
          <p>{pagina.cosa}</p>
          {pagina.nodo && <small title="Il nodo di questa pagina nella mappa di progetto">📎 {pagina.nodo}</small>}
          <p className="ng-tenue">{plasma ? 'Aggiungi i primi tasselli dalla barra in alto.' : 'Accendi ✎ Plasma per disporre i tasselli e lasciare note.'}</p>
        </div>}
        {pagina && !pagina.tool && tasselli.length > 0 && <span className="ng-segno-pagina" title={pagina.cosa}>Da progettare{pagina.nodo ? ` · 📎 ${pagina.nodo}` : ''}</span>}
      </main>
      {plasma && album && <aside className="ng-album" aria-label="Francobolli">
        <header><b>Francobolli</b><button type="button" onClick={() => setAlbum(false)} aria-label="Chiudi">×</button></header>
        <p className="ng-tenue">Editor e pagine già fatti. Tocca un francobollo per metterlo sulla schermata, poi scrivici sopra cosa vuoi farne.</p>
        {bolli.map((g) => <section key={g.area}><h4>{g.area}</h4><div className="ng-album-griglia">
          {g.francobolli.map((f) => <button key={f.id} type="button" className="ng-album-voce" title={f.cosa} onClick={() => incolla(f)}><FacciaFrancobollo f={f} /></button>)}
        </div></section>)}
      </aside>}
      {plasma && sel && <Ispettore t={sel} bollo={bollo(sel.francobollo)} catalogo={catalogo} note={note.filter((n) => n.tassello === sel.id)} cambia={(x) => cambia(sel.id, x)} togli={() => togli(sel.id)}
        manda={(testo, tipo) => azione('nota.lascia', { schermata, tassello: sel.id, testo, tipo }).then(ricaricaNote, (e) => avvisa(e.message))}
        fatta={(id, f) => azione('nota.fatta', { id, fatta: f }).then(ricaricaNote)} chiudi={() => setScelto(null)} />}
      <Sigillo nav={nav} schermata={schermata} scegli={setSchermata} impostazioni={impostazioni} apriImpostazioni={() => setImpostazioni(!impostazioni)}
        plasma={plasma} nascondiPannello={!!sel} salva={salvaNav} annulla={annullaNav} />
      {impostazioni && <div className="ng-velo" onPointerDown={(e) => { if (e.target === e.currentTarget) setImpostazioni(false) }}
        onKeyDown={(e) => { if (e.key === 'Escape') setImpostazioni(false) }}>
        <aside className="ng-impostazioni" role="dialog" aria-modal="true" aria-label="Impostazioni">
          <header><b>Impostazioni</b><button type="button" autoFocus onClick={() => setImpostazioni(false)} aria-label="Chiudi">×</button></header>
          <p>Campagna: <b>{campagna.nome}</b> <span className="ng-tenue">· {campagna.gioco}</span></p>
          <button type="button" onClick={esci}>⟵ Le mie campagne</button>
          <p className="ng-tenue">Le impostazioni della campagna, a blocchi annidati con i profili, sono da progettare.</p>
          <AggiornaNG />
          <p className="ng-tenue ng-crediti">Icone di game-icons.net (Lorc, Delapouite e altri), licenza CC BY 3.0.</p>
        </aside>
      </div>}
      {aperte > 0 && <span className="ng-conto-note" title="Note e richieste aperte su questa schermata">{aperte} note aperte</span>}
      {avviso && <div className="ng-avviso" role="status">{avviso}</div>}
      <AvvisoAggiornato />
    </div>
  )
}

function FacciaFrancobollo({ f }: { f?: Francobollo }) {
  if (!f) return <span className="ng-bollo-nome">Francobollo perso</span>
  return <span className="ng-bollo">
    {f.immagine ? <img src={f.immagine} alt="" draggable={false} /> : <span className="ng-bollo-vuoto">senza anteprima</span>}
    <span className="ng-bollo-nome">{f.nome}</span>
    <small className="ng-bollo-area">{f.area}</small>
  </span>
}

function Ispettore({ t, bollo, catalogo, note, cambia, togli, manda, fatta, chiudi }: {
  t: Tassello; bollo?: Francobollo; catalogo: VoceCatalogo[]; note: Nota[]
  cambia: (x: Partial<Tassello>) => void; togli: () => void
  manda: (testo: string, tipo: 'nota' | 'chat') => void; fatta: (id: number, f: boolean) => void; chiudi: () => void
}) {
  const [scritto, setScritto] = useState('')
  return (
    <aside className="ng-ispettore" aria-label="Tassello scelto">
      <header><b>{bollo ? bollo.nome : t.tipo}</b><button type="button" onClick={chiudi} aria-label="Chiudi">×</button></header>
      {bollo ? <>
        <p>{bollo.cosa}</p>
        <p className="ng-tenue">Francobollo · {bollo.area}</p>
        <a href={bollo.link} target="_blank" rel="noopener">Apri la demo ↗</a>
      </> : <>
      <label>Testo <input value={t.testo ?? ''} onChange={(e) => cambia({ testo: e.target.value })} /></label>
      <label>Icona <input value={t.icona ?? ''} maxLength={8} onChange={(e) => cambia({ icona: e.target.value })} /></label>
      <label>Azione <select value={t.azione ?? ''} onChange={(e) => cambia({ azione: e.target.value || undefined })}>
        <option value="">— da collegare —</option>
        {catalogo.map((a) => <option key={a.nome} value={a.nome}>{a.area} · {a.descrizione}{a.simulata ? " (simulata)" : ""}</option>)}
      </select></label>
      </>}
      <button type="button" className="ng-togli" onClick={() => { if (confirm('Togliere questo tassello?')) togli() }}>Togli il tassello</button>
      <h4>Note e chat con Claude</h4>
      <ul className="ng-note">
        {note.map((n) => <li key={n.id} className={`${n.da} ${n.tipo}${n.fatta ? ' fatta' : ''}`}>
          <small>{n.da === 'claude' ? 'Claude' : 'Tu'} · {n.tipo} · {new Date(n.quando).toLocaleString('it-IT', { dateStyle: 'short', timeStyle: 'short' })}</small>
          <p>{n.testo}</p>
          <button type="button" onClick={() => fatta(n.id, !n.fatta)}>{n.fatta ? 'Riapri' : 'Fatta'}</button>
        </li>)}
        {!note.length && <li className="ng-tenue">Ancora niente su questo tassello.</li>}
      </ul>
      <textarea value={scritto} onChange={(e) => setScritto(e.target.value)} placeholder={bollo ? 'Cosa pensavi di farci? Cosa vuoi ottenere?' : 'Scrivi una nota o un messaggio per Claude'} rows={3} />
      <div className="ng-riga">
        <button type="button" disabled={!scritto.trim()} onClick={() => { manda(scritto, 'nota'); setScritto('') }}>Lascia nota</button>
        <button type="button" disabled={!scritto.trim()} onClick={() => { manda(scritto, 'chat'); setScritto('') }}>Chiedi a Claude</button>
      </div>
    </aside>
  )
}
