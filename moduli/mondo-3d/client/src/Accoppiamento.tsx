// LA PAGINA «ACCOPPIAMENTO» (Officina › Mondo 3D › Creature › Accoppiamento): il manichino accoppiato a un modello 3D
// esterno. Nasce dalla schermata «0 · Punti» del Banco di Dissezione (Nico 19/12/2026: stile delle schermate di NG,
// scelte già prese sui tool, interfaccia ordinata per fasi). Solo interfaccia: ogni calcolo arriva dalle azioni.
// In alto il filo rosso; a sinistra si sceglie (sagoma), al centro il visore, a destra si corregge (precisione);
// Livelli, Verifica e Annulla stanno sempre allo stesso posto.

import { useCallback, useEffect, useRef, useState } from 'react'
import { azione } from './server.ts'
import { AccoppiamentoVista, type Raggio } from './AccoppiamentoVista.ts'
import type { Fetta, IdFase, ModelloAperto, Precisione, Sagoma, StatoAccoppiamento, Terna } from '../../forme/accoppiamento.ts'
import './pezzi.css'
import './accoppiamento.css'

const num = (v: number, d = 1) => v.toFixed(d).replace('.', ',')
const ASSI_CURSORI = ['Sinistra', 'Su', 'Avanti']
/** gli assi della radiografia per ogni fetta: [asse lungo u, asse lungo v] (u = di lato, v = lungo l'osso, f = avanti) */
const ASSI_FETTA: Record<Fetta['piano'], ['u' | 'v' | 'f', 'u' | 'v' | 'f']> = { tr: ['u', 'f'], sa: ['f', 'v'], fr: ['u', 'v'] }

export function Accoppiamento({ chiudi }: { chiudi: () => void }) {
  const [st, setSt] = useState<StatoAccoppiamento | null>(null)
  const [sagoma, setSagoma] = useState<Sagoma | null>(null)
  const [scelto, setScelto] = useState<string | null>(null)
  const [prec, setPrec] = useState<Precisione | null>(null)
  const [zoom, setZoom] = useState(1)
  const [velato, setVelato] = useState(false)
  const [conScheletro, setConScheletro] = useState(true)
  const [verifica, setVerifica] = useState<null | 'fronte' | 'lato' | 'alto' | 'libera'>(null)
  const [notaModo, setNotaModo] = useState(false)
  const [notaPunto, setNotaPunto] = useState<Terna | null>(null)
  const [notaTesto, setNotaTesto] = useState('')
  const [avviso, setAvviso] = useState<string | null>(null)
  const [occupato, setOccupato] = useState<string | null>(null)
  const scatola = useRef<HTMLDivElement>(null)
  const vista = useRef<AccoppiamentoVista | null>(null)
  const fileModello = useRef<HTMLInputElement>(null)
  const fileScheletro = useRef<HTMLInputElement>(null)

  const chiedi = useCallback(async <T,>(nome: string, dati?: unknown): Promise<T | null> => {
    try { return await azione<T>(nome, dati) } catch (e) { setAvviso((e as Error).message); return null }
  }, [])
  const aggiorna = useCallback((s: StatoAccoppiamento | null) => { if (s) setSt(s) }, [])

  useEffect(() => {
    void chiedi<StatoAccoppiamento>('mondo3d.accoppia.stato').then(aggiorna)
    void chiedi<Sagoma>('mondo3d.accoppia.sagoma').then(setSagoma)
  }, [chiedi, aggiorna])

  // il visore: si accende una volta e si spegne all'uscita
  useEffect(() => {
    const v = new AccoppiamentoVista(scatola.current!)
    vista.current = v
    return () => { v.spegni(); vista.current = null }
  }, [])

  const fase = st?.faseAttiva ?? 'modello'
  const sk = st?.scheletro ?? null

  // il visore segue lo stato
  useEffect(() => { vista.current?.scheletroDa(sk, scelto, conScheletro) }, [sk, scelto, conScheletro])
  useEffect(() => { vista.current?.velo(velato) }, [velato])
  useEffect(() => { vista.current?.taglioDa(st?.taglio ?? null) }, [st?.taglio])
  useEffect(() => { vista.current?.noteDa(verifica ? (st?.note ?? []).map((n) => n.xyz) : []) }, [verifica, st?.note])
  useEffect(() => { vista.current?.scegliVista(verifica && verifica !== 'libera' ? verifica : 'libera') }, [verifica])

  // il pannello di precisione segue il punto scelto e i suoi spostamenti
  const xyzScelto = scelto ? sk?.punti[scelto]?.xyz.join() : ''
  useEffect(() => {
    if (!scelto || !xyzScelto) { setPrec(null); return }
    const t = setTimeout(() => { void chiedi<Precisione>('mondo3d.accoppia.precisione', { punto: scelto, zoom }).then(setPrec) }, 60)
    return () => clearTimeout(t)
  }, [scelto, xyzScelto, zoom, chiedi])

  // gesti del visore
  const clic = useCallback(async (r: Raggio) => {
    if (notaModo) { const p = await chiedi<Terna | null>('mondo3d.accoppia.colpo', r); if (p) setNotaPunto(p); return }
    if (!scelto || (fase !== 'scheletro' && fase !== 'mani')) return
    aggiorna(await chiedi<StatoAccoppiamento>('mondo3d.accoppia.punto.dalRaggio', { punto: scelto, ...r }))
  }, [notaModo, scelto, fase, chiedi, aggiorna])
  const maniglia = useCallback(async (xyz: Terna, fine: boolean) => {
    if (!scelto) return
    const s = await chiedi<StatoAccoppiamento>('mondo3d.accoppia.punto.sposta', { punto: scelto, xyz, gesto: gestoInCorso.current ? 'continua' : 'nuovo' })
    gestoInCorso.current = !fine
    aggiorna(s)
  }, [scelto, chiedi, aggiorna])
  const gestoInCorso = useRef(false)
  useEffect(() => { if (vista.current) { vista.current.onClic = (r) => void clic(r); vista.current.onManiglia = (x, f) => void maniglia(x, f) } }, [clic, maniglia])

  // tastiera: Ctrl+Z / Ctrl+Y, C = al centro, Esc = togli la scelta
  useEffect(() => {
    const tasto = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea')) return
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); void chiedi<StatoAccoppiamento>(e.shiftKey ? 'mondo3d.accoppia.ripeti' : 'mondo3d.accoppia.annulla').then(aggiorna) }
      else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'y') { e.preventDefault(); void chiedi<StatoAccoppiamento>('mondo3d.accoppia.ripeti').then(aggiorna) }
      else if (e.key.toLowerCase() === 'c' && scelto && !e.ctrlKey) void chiedi<StatoAccoppiamento>('mondo3d.accoppia.punto.centro', { punto: scelto }).then(aggiorna)
      else if (e.key === 'Escape') { setScelto(null); setNotaModo(false); setNotaPunto(null) }
    }
    addEventListener('keydown', tasto)
    return () => removeEventListener('keydown', tasto)
  }, [scelto, chiedi, aggiorna])

  const apriModello = async (f: File) => {
    setOccupato(`Apro ${f.name}…`)
    const m = await chiedi<ModelloAperto>('mondo3d.accoppia.modello.apri', { nome: f.name, dati: await f.arrayBuffer() })
    setOccupato(null)
    if (!m) return
    vista.current?.modelloDa(m.geometria)
    setScelto(null)
    aggiorna(await chiedi<StatoAccoppiamento>('mondo3d.accoppia.stato'))
  }
  const apriScheletro = async (f: File) => aggiorna(await chiedi<StatoAccoppiamento>('mondo3d.accoppia.scheletro.leggi', { testo: await f.text() }))
  const esporta = async () => {
    const x = await chiedi<{ nome: string; testo: string }>('mondo3d.accoppia.scheletro.esporta')
    if (!x) return
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([x.testo], { type: 'application/json' })); a.download = x.nome; a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  }
  const fai = async (nome: string, dati?: unknown) => aggiorna(await chiedi<StatoAccoppiamento>(nome, dati))

  return (
    <div className="pz ac">
      <header className="pz-testa">
        <span className="pz-briciole">Officina › Mondo 3D › Creature › <b>Accoppiamento</b></span>
        <span className="pz-spazio" />
        <button type="button" onClick={() => void fai('mondo3d.accoppia.annulla')} disabled={!st?.storia.annulla} title={st?.storia.annulla ? `Annulla: ${st.storia.annulla} (Ctrl+Z)` : 'Niente da annullare'}>↶ Annulla</button>
        <button type="button" onClick={() => void fai('mondo3d.accoppia.ripeti')} disabled={!st?.storia.ripeti} title={st?.storia.ripeti ? `Ripeti: ${st.storia.ripeti} (Ctrl+Y)` : 'Niente da ripetere'}>↷ Ripeti</button>
        <button type="button" aria-pressed={!!verifica} onClick={() => { setVerifica(verifica ? null : 'fronte'); setNotaModo(false); setNotaPunto(null) }} disabled={!st?.modello} title="Verifica a schermo intero: Fronte, Lato sx, Alto, con le note a punto">⛶ Verifica</button>
        <button type="button" onClick={chiudi} title="Torna al Mondo 3D">✕ Chiudi</button>
      </header>

      {/* FILO ROSSO: le fasi in fila, la fase in corso, cosa fare, i passaggi minimi */}
      <nav className="ac-filo" aria-label="Fasi dell'accoppiamento">
        {st?.fasi.map((f) => (
          <button key={f.id} type="button" className={`ac-fase ac-${f.stato.replace(' ', '-')}`} aria-current={f.id === fase}
            disabled={f.stato === 'chiusa'} title={f.perche ?? f.cosa} onClick={() => void fai('mondo3d.accoppia.fase', { fase: f.id })}>
            <span className="ac-numero">{f.stato === 'fatta' ? '✓' : f.numero}</span>{f.nome}
          </button>
        ))}
        {st && (() => {
          const f = st.fasi.find((x) => x.id === fase)!
          return (
            <span className="ac-cosa"><b>{f.cosa}</b>
              {f.passi.map((p) => <span key={p.testo} className={p.fatto ? 'ac-passo ac-ok' : 'ac-passo'}>{p.fatto ? '✓' : '○'} {p.testo}</span>)}
            </span>
          )
        })()}
      </nav>

      <div className={verifica ? 'ac-corpo ac-verifica' : 'ac-corpo'}>
        {/* SINISTRA: si sceglie */}
        {!verifica && (
          <aside className="pz-riq ac-sinistra">
            <Sinistra fase={fase} st={st} sagoma={sagoma} scelto={scelto} scegli={(k) => { setScelto(k); setAvviso(k && sk && !sk.punti[k] ? 'Punto ancora da mettere: clicca sul modello dove va' : null) }}
              apriModello={() => fileModello.current?.click()} apriScheletro={() => fileScheletro.current?.click()}
              fai={fai} esporta={esporta} />
          </aside>
        )}

        {/* CENTRO: il visore */}
        <section className="ac-centro">
          <div ref={scatola} className="ac-visore" />
          {!st?.modello && <div className="ac-vuoto">Apri un modello (.glb) per cominciare: si vede ad argilla, solo forma.</div>}
          {verifica && (
            <div className="ac-viste">
              {(['fronte', 'lato', 'alto', 'libera'] as const).map((v) => (
                <button key={v} type="button" aria-pressed={verifica === v} onClick={() => setVerifica(v)}>{{ fronte: 'Fronte', lato: 'Lato sx', alto: 'Alto', libera: 'Libera' }[v]}</button>
              ))}
              <button type="button" aria-pressed={notaModo} onClick={() => { setNotaModo(!notaModo); setNotaPunto(null) }} title="Clic sul modello: la nota si attacca lì">📌 Nota</button>
            </div>
          )}
          {notaPunto && (
            <form className="ac-nota pz-riq" onSubmit={(e) => { e.preventDefault(); void fai('mondo3d.accoppia.nota.salva', { testo: notaTesto, xyz: notaPunto, vista: verifica === 'libera' ? 'fronte' : verifica }).then(() => { setNotaPunto(null); setNotaTesto('') }) }}>
              <textarea autoFocus rows={3} value={notaTesto} onChange={(e) => setNotaTesto(e.target.value)} placeholder="Cosa non va qui?" />
              <div className="pz-gruppo-pulsanti"><button type="submit" className="pz-primario">Salva nota</button><button type="button" onClick={() => setNotaPunto(null)}>Annulla</button></div>
            </form>
          )}
          {/* LIVELLI: sempre in basso a sinistra del visore */}
          <div className="ac-livelli pz-riq">
            <b>Livelli</b>
            <label><button type="button" onClick={() => setVelato(!velato)} title="Pieno o velato">{velato ? '◐' : '●'}</button> Modello <span className="pz-quieto">argilla</span></label>
            <label><button type="button" onClick={() => setConScheletro(!conScheletro)} disabled={!sk}>{conScheletro ? '●' : '○'}</button> Scheletro</label>
            <label className="pz-quieto"><button type="button" disabled>○</button> Bambola <span>fase 4</span></label>
          </div>
          {occupato && <div className="ac-occupato">{occupato}</div>}
        </section>

        {/* DESTRA: si corregge */}
        <aside className="pz-riq ac-destra">
          {verifica
            ? <Note st={st} togli={(c) => void fai('mondo3d.accoppia.nota.togli', { codice: c })} />
            : <PannelloPrecisione prec={prec} st={st} scelto={scelto} zoom={zoom} setZoom={setZoom} fai={fai}
                guarda={() => prec && sk?.punti[prec.punto] && vista.current?.guarda(sk.punti[prec.punto].xyz, prec.asse)}
                centra={() => scelto && sk?.punti[scelto] && vista.current?.centraSu(sk.punti[scelto].xyz)}
                chiudiScelta={() => setScelto(null)} />}
        </aside>
      </div>

      <input ref={fileModello} type="file" accept=".glb,.gltf" hidden onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) void apriModello(f) }} />
      <input ref={fileScheletro} type="file" accept=".json" hidden onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) void apriScheletro(f) }} />
      {avviso && (
        <div className="pz-avviso" role="status" onClick={() => setAvviso(null)}>
          <span>{avviso}</span><button type="button" aria-label="Chiudi l'avviso">✕</button>
        </div>
      )}
    </div>
  )
}

type Fai = (nome: string, dati?: unknown) => Promise<void>

function Sinistra({ fase, st, sagoma, scelto, scegli, apriModello, apriScheletro, fai, esporta }: {
  fase: IdFase; st: StatoAccoppiamento | null; sagoma: Sagoma | null; scelto: string | null; scegli: (k: string | null) => void
  apriModello: () => void; apriScheletro: () => void; fai: Fai; esporta: () => void
}) {
  const [filtro, setFiltro] = useState<'punti' | 'pezzi'>('punti')
  const m = st?.modello, sk = st?.scheletro
  if (fase === 'mani' && sk) return (
    <>
      <h2>3 · Mani</h2>
      <p className="pz-quieto">✋ apre la mano: i punti che mancano si stimano dall'avambraccio e la vista si ritaglia sulla mano. Metti nocche e punte: il 2° e il 3° giunto si piegano da soli dentro i limiti delle dita; un giunto spostato a mano comanda.</p>
      {sagoma?.mani.map((mn) => (
        <div key={mn.lato} className="ac-mano">
          <button type="button" aria-pressed={st?.taglio?.lato === mn.lato} onClick={() => void fai('mondo3d.accoppia.mano.apri', { lato: mn.lato })}
            title="Stima i punti che mancano e ritaglia la vista sulla mano">✋ {mn.nome}</button>
          <svg className="ac-sagoma ac-sagoma-mano" viewBox={`0 0 ${mn.w} ${mn.h}`} role="group" aria-label={`${mn.nome}: scegli un punto`}>
            {mn.linee.map(([a, b]) => mn.punti[a] && mn.punti[b] && (
              <line key={a + b} x1={mn.punti[a][0]} y1={mn.punti[a][1]} x2={mn.punti[b][0]} y2={mn.punti[b][1]} className="ac-osso" />
            ))}
            {Object.entries(mn.punti).filter(([k]) => !k.startsWith('polso')).map(([k, [x, y]]) => {
              const p = sk.punti[k], stato = !p ? 'manca' : k === scelto ? 'scelto' : p.ritoccato ? 'ritoccato' : p.stimato ? 'stimato' : 'ok', r = k.startsWith('palmo') ? 9 : 6
              return (
                <g key={k} className={`ac-p ac-${stato}`} onClick={() => scegli(k === scelto ? null : k)} role="button" aria-label={sk.nomi[k] ?? k}>
                  <title>{(sk.nomi[k] ?? k) + (!p ? ' · da mettere (✋)' : p.ritoccato ? ' · messo da te' : p.stimato ? ' · stimato' : '')}</title>
                  <rect x={x - r} y={y - r} width={2 * r} height={2 * r} transform={`rotate(45 ${x} ${y})`} />
                </g>
              )
            })}
          </svg>
        </div>
      ))}
      <p className="pz-quieto">Viste dal palmo, dita in su. Chiaro = stimato, giallo = messo da te, tratteggiato = da stimare con ✋.</p>
      {st?.taglio && <button type="button" onClick={() => void fai('mondo3d.accoppia.mano.togliTaglio')} title="Si rivede tutto il modello">✂ Togli il ritaglio</button>}
      <div className="pz-gruppo-pulsanti">
        <button type="button" className="pz-primario" disabled={sk.mancano.length > 0} onClick={() => void fai('mondo3d.accoppia.scheletro.salva')} title="Salva lo scheletro ufficiale con le mani">💾 Salva con le mani</button>
        <button type="button" onClick={esporta} title="Lo scheletro come file .json">Esporta</button>
      </div>
    </>
  )
  if (fase === 'modello' || !m) return (
    <>
      <h2>1 · Modello</h2>
      <button type="button" className="pz-primario" onClick={apriModello}>Apri modello…</button>
      <p className="pz-quieto">.glb (o .gltf con i dati dentro). Solo la forma: le texture non servono a questa fase.</p>
      {m && (
        <dl className="ac-misure">
          <dt>File</dt><dd>{m.nome}</dd>
          <dt>Statura</dt><dd>{num(m.statura, 2)} m</dd>
          <dt>Ingombro</dt><dd>{m.dimensioni.map((v) => num(v, 2)).join(' × ')} m</dd>
          <dt>Triangoli</dt><dd>{m.triangoli.toLocaleString('it-IT')}</dd>
          {m.daCentimetri && <><dt>Unità</dt><dd>era in cm, portato in metri</dd></>}
        </dl>
      )}
    </>
  )
  return (
    <>
      <h2>2 · Scheletro</h2>
      <div className="pz-gruppo-pulsanti">
        <button type="button" onClick={() => void fai('mondo3d.accoppia.scheletro.dalleFoto')} title="Foto da 7 angoli, MediaPipe Pose, incrocio delle viste">🎥 Dalle foto</button>
        <button type="button" onClick={apriScheletro} title="Uno scheletro già fatto (dalle foto o salvato dal Banco)">Apri scheletro…</button>
        {!sk && <button type="button" onClick={() => void fai('mondo3d.accoppia.scheletro.nuovo')}>Comincia a mano</button>}
      </div>
      {sk && <p className="pz-quieto">{sk.stato === 'ufficiale' ? '✓ ufficiale' : sk.stato === 'bozza' ? 'bozza salvata da sola' : 'nuovo'}{sk.salvato ? ` · ${new Date(sk.salvato).toLocaleString('it-IT', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })}` : ''} · {sk.metodo}</p>}
      {sagoma && (
        <>
          <div className="pz-linguette pz-piccole">
            <button type="button" aria-pressed={filtro === 'punti'} onClick={() => setFiltro('punti')}>◆ Punti</button>
            <button type="button" aria-pressed={filtro === 'pezzi'} disabled title="I pezzi della bambola arrivano con la fase 4">● Pezzi</button>
          </div>
          <svg className="ac-sagoma" viewBox={`0 0 ${sagoma.w} ${sagoma.h}`} role="group" aria-label="Sagoma della bambola: scegli un punto">
            {sagoma.linee.map(([a, b]) => sagoma.punti[a] && sagoma.punti[b] && (
              <line key={a + b} x1={sagoma.punti[a][0]} y1={sagoma.punti[a][1]} x2={sagoma.punti[b][0]} y2={sagoma.punti[b][1]} className="ac-osso" />
            ))}
            {Object.entries(sagoma.punti).map(([k, [x, y]]) => {
              const p = sk?.punti[k], stato = !p ? 'manca' : k === scelto ? 'scelto' : p.ritoccato ? 'ritoccato' : 'ok'
              return (
                <g key={k} className={`ac-p ac-${stato}`} onClick={() => scegli(k === scelto ? null : k)} role="button" aria-label={sk?.nomi[k] ?? k}>
                  <title>{(sk?.nomi[k] ?? k) + (!p ? ' · da mettere' : p.scarto_cm > 6 ? ` · scarto ${num(p.scarto_cm)} cm` : '')}</title>
                  <rect x={x - 11} y={y - 11} width={22} height={22} transform={`rotate(45 ${x} ${y})`} />
                </g>
              )
            })}
          </svg>
          <p className="pz-quieto">Sinistra e destra del personaggio. Pieno = trovato, giallo = ritoccato, tratteggiato = da mettere.</p>
        </>
      )}
      <div className="pz-gruppo-pulsanti">
        <button type="button" className="pz-primario" disabled={!sk || sk.mancano.length > 0} onClick={() => void fai('mondo3d.accoppia.scheletro.salva')}
          title={sk?.mancano.length ? `Mancano: ${sk.mancano.map((k) => sk.nomi[k]).join(', ')}` : 'Salva lo scheletro ufficiale del modello'}>💾 Salva scheletro ufficiale</button>
        <button type="button" disabled={!sk} onClick={esporta} title="Lo scheletro come file .json">Esporta</button>
      </div>
    </>
  )
}

function PannelloPrecisione({ prec, st, scelto, zoom, setZoom, fai, guarda, centra, chiudiScelta }: {
  prec: Precisione | null; st: StatoAccoppiamento | null; scelto: string | null; zoom: number; setZoom: (z: number) => void; fai: Fai
  guarda: () => void; centra: () => void; chiudiScelta: () => void
}) {
  const gesto = useRef<{ timer?: ReturnType<typeof setTimeout> } | null>(null)
  const continua = () => { const nuovo = !gesto.current; if (gesto.current?.timer) clearTimeout(gesto.current.timer); gesto.current = { timer: setTimeout(() => { gesto.current = null }, 600) }; return nuovo ? 'nuovo' : 'continua' }
  if (!scelto) return (
    <>
      <h2>Precisione</h2>
      <p className="pz-vuoto">{st?.scheletro ? 'Scegli un punto sulla sagoma: qui compaiono i cursori e la radiografia per metterlo al posto giusto.' : 'Prima lo scheletro.'}</p>
    </>
  )
  const x = st?.scheletro?.punti[scelto]
  if (!x) return (<><h2>{st?.scheletro?.nomi[scelto] ?? scelto}</h2><p className="pz-vuoto">Da mettere: clicca sul modello dove va. Il punto va a metà spessore (in superficie per naso, sommità e punte).</p></>)
  const cursori = (i: number, v: number) => {
    const c = [...(prec?.scostamento ?? [0, 0, 0])] as Terna
    c[i] = v
    void fai('mondo3d.accoppia.punto.cursori', { punto: scelto, cm: c, gesto: continua() })
  }
  return (
    <>
      <h2>{prec?.nome ?? scelto} <span className="pz-spazio" /><button type="button" className="pz-x" onClick={chiudiScelta} aria-label="Chiudi">✕</button></h2>
      <p className="pz-quieto">{x.stimato ? 'stimato da altri punti' : x.viste.length ? `trovato da ${x.viste.length} foto, scarto ${num(x.scarto_cm)} cm` : 'messo a mano'}{x.ritoccato ? ' · ritoccato' : ''}</p>
      {ASSI_CURSORI.map((n, i) => (
        <label key={n} className="ac-cursore">{n}
          <input type="range" min={-20} max={20} step={0.1} value={prec?.scostamento[i] ?? 0}
            onChange={(e) => cursori(i, Number(e.target.value))}
            onWheel={(e) => cursori(i, (prec?.scostamento[i] ?? 0) + ((e.deltaY < 0 ? 1 : -1) * (e.shiftKey ? 1 : 0.1)))} />
          <output>{num(prec?.scostamento[i] ?? 0)} cm</output>
        </label>
      ))}
      <p className="pz-quieto">Dal punto delle foto. Rotella ±1 mm, con Maiusc ±1 cm. Oppure trascina la maniglia nel visore.</p>
      <div className="pz-gruppo-pulsanti">
        <button type="button" className="pz-primario" onClick={() => void fai('mondo3d.accoppia.punto.centro', { punto: scelto })} disabled={prec?.dalCentro == null}
          title="Tasto C">⊙ {prec?.gestoCentro ?? 'Al centro'}{prec?.dalCentro != null ? ` · ${num(prec.dalCentro)} cm` : ''}</button>
        <button type="button" onClick={guarda} title="La camera guarda lungo l'osso: la sezione si vede piatta">👁 Lungo l'osso</button>
        <button type="button" onClick={centra}>⟲ Inquadra</button>
        <button type="button" onClick={() => void fai('mondo3d.accoppia.punto.azzera', { punto: scelto })} disabled={!x.ritoccato}>Torna al punto delle foto</button>
      </div>
      <h3>Radiografia <span className="pz-quieto">quadro di {prec ? Math.round(prec.mezzo * 200) : '…'} cm · rotella sulle fette</span></h3>
      <div className="ac-fette" onWheel={(e) => setZoom(Math.max(0, Math.min(2, zoom + (e.deltaY < 0 ? -1 : 1))))}>
        {prec?.fette.map((f) => <FettaRx key={f.piano} f={f} mezzo={prec.mezzo} sposta={(du, dv) => {
          const [au, av] = ASSI_FETTA[f.piano], g = continua()
          if (du) void fai('mondo3d.accoppia.punto.assi', { punto: scelto, asse: au, cm: du * 100, gesto: g })
          if (dv) void fai('mondo3d.accoppia.punto.assi', { punto: scelto, asse: av, cm: dv * 100, gesto: du ? 'continua' : g })
        }} />)}
      </div>
      <p className="pz-quieto">Trascina nella fetta per spostare il punto, lento (¼ del gesto; con Maiusc 1:1). Bianco = modello, rosso = punto e osso, giallo = altri punti, cerchio bianco = centro del volume.</p>
    </>
  )
}

/** una fetta in radiografia (scelta di Nico 19/12 17:16): fondo nero, modello a velo bianco col contorno, griglia 1 cm */
function FettaRx({ f, mezzo, sposta }: { f: Fetta; mezzo: number; sposta: (du: number, dv: number) => void }) {
  const tela = useRef<HTMLCanvasElement>(null)
  const trascino = useRef<{ x: number; y: number } | null>(null)
  useEffect(() => {
    const cv = tela.current!, g = cv.getContext('2d')!, W = cv.width, sc = W / (2 * mezzo)
    const X = (u: number) => W / 2 + u * sc, Y = (v: number) => W / 2 - v * sc
    g.fillStyle = '#0b0d10'; g.fillRect(0, 0, W, W)
    const passo = 0.01 * sc
    for (let i = -40; i <= 40; i++) {
      const forte = i % 5 === 0
      g.strokeStyle = forte ? 'rgba(255,255,255,.16)' : 'rgba(255,255,255,.055)'; g.lineWidth = forte ? 1.4 : 1
      const a = W / 2 + i * passo
      g.beginPath(); g.moveTo(a, 0); g.lineTo(a, W); g.moveTo(0, a); g.lineTo(W, a); g.stroke()
    }
    // dentro il modello: i contorni chiusi pieni a velo bianco (pari e dispari: i buchi restano vuoti)
    const pieno = new Path2D()
    for (const c of f.contorni) if (c.chiuso) { for (let i = 0; i < c.pts.length; i += 2) (i ? pieno.lineTo : pieno.moveTo).call(pieno, X(c.pts[i]), Y(c.pts[i + 1])); pieno.closePath() }
    g.fillStyle = 'rgba(255,255,255,.13)'; g.fill(pieno, 'evenodd')
    g.strokeStyle = '#f4f7fb'; g.lineWidth = 2.2
    for (const c of f.contorni) { g.beginPath(); for (let i = 0; i < c.pts.length; i += 2) (i ? g.lineTo : g.moveTo).call(g, X(c.pts[i]), Y(c.pts[i + 1])); if (c.chiuso) g.closePath(); g.stroke() }
    g.setLineDash([7, 6]); g.strokeStyle = '#ff4d6d'; g.lineWidth = 1.6; g.beginPath()
    if (f.piano === 'tr') { g.moveTo(W / 2 - 16, W / 2); g.lineTo(W / 2 + 16, W / 2); g.moveTo(W / 2, W / 2 - 16); g.lineTo(W / 2, W / 2 + 16) } else { g.moveTo(W / 2, 0); g.lineTo(W / 2, W) }
    g.stroke(); g.setLineDash([])
    g.font = '16px system-ui'
    for (const p of f.vicini) { g.fillStyle = '#ffd166'; g.beginPath(); g.arc(X(p.u), Y(p.v), 5, 0, 7); g.fill(); g.fillText(p.nome, X(p.u) + 8, Y(p.v) - 6) }
    if (f.centro) { g.strokeStyle = '#fff'; g.lineWidth = 2.5; g.beginPath(); g.arc(X(f.centro[0]), Y(f.centro[1]), 8, 0, 7); g.stroke() }
    g.fillStyle = '#ff4d6d'; g.strokeStyle = '#fff'; g.lineWidth = 2.5; g.beginPath(); g.arc(W / 2, W / 2, 8, 0, 7); g.fill(); g.stroke()
    g.fillStyle = 'rgba(255,255,255,.55)'; g.textAlign = 'right'; g.fillText(f.su, W - 8, W - 10); g.textAlign = 'left'
  }, [f, mezzo])
  const muovi = (e: React.PointerEvent) => {
    const t = trascino.current
    if (!t) return
    const r = tela.current!.getBoundingClientRect(), sc = r.width / (2 * mezzo), k = e.shiftKey ? 1 : 0.25
    const du = (e.clientX - t.x) / sc * k, dv = -(e.clientY - t.y) / sc * k
    if (Math.hypot(du, dv) < 0.0005) return
    trascino.current = { x: e.clientX, y: e.clientY }
    sposta(du, dv)
  }
  return (
    <figure className="ac-fetta">
      <figcaption>{f.nome}</figcaption>
      <canvas ref={tela} width={360} height={360}
        onPointerDown={(e) => { trascino.current = { x: e.clientX, y: e.clientY }; e.currentTarget.setPointerCapture(e.pointerId) }}
        onPointerMove={muovi} onPointerUp={() => { trascino.current = null }} />
    </figure>
  )
}

function Note({ st, togli }: { st: StatoAccoppiamento | null; togli: (codice: string) => void }) {
  const note = st?.note ?? []
  return (
    <>
      <h2>📌 Note a punto</h2>
      <p className="pz-quieto">Premi «📌 Nota» e clicca sul modello: la nota si attacca lì, col punto dello scheletro più vicino.</p>
      {!note.length && <p className="pz-vuoto">Nessuna nota.</p>}
      <ol className="ac-note">
        {note.map((n) => (
          <li key={n.codice}>{n.testo} <span className="pz-quieto">· {n.vista}{n.puntoVicino ? ` · vicino a ${st?.scheletro?.nomi[n.puntoVicino] ?? n.puntoVicino}` : ''}</span>
            <button type="button" className="pz-x" onClick={() => togli(n.codice)} aria-label="Togli la nota">✕</button></li>
        ))}
      </ol>
    </>
  )
}
