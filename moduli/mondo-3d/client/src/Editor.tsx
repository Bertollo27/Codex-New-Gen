// L'EDITOR DEL PROGETTO GREZZO (modulo Mondo 3D, grado 1). Mostra il progetto nel visore e le proprietà delle forme
// scelte; ogni gesto diventa un'azione «mondo3d.*» e la pagina mostra quello che il back risponde.

import { useCallback, useEffect, useRef, useState } from 'react'
import { Libreria } from './Libreria.tsx'
import { Pezzi } from './Pezzi.tsx'
import { Accoppiamento } from './Accoppiamento.tsx'
import { azione, fileCottura } from './server.ts'
import { Visore, type Modo } from './Visore.ts'
import type { Camera, Cottura, Livello, Primitiva, ProgettoVista, Proprieta, Terna, Valore, VoceElenco, Vocabolario } from '../../condiviso.ts'

const FORME: { p: Primitiva; nome: string; segno: string }[] = [
  { p: 'blocco', nome: 'Blocco', segno: '■' }, { p: 'cilindro', nome: 'Cilindro', segno: '▮' }, { p: 'piano', nome: 'Piano', segno: '▱' },
  { p: 'sfera', nome: 'Sfera', segno: '●' }, { p: 'cono', nome: 'Cono', segno: '▲' }, { p: 'curvo', nome: 'Muro curvo', segno: '◜' },
]
const MODI: { m: Modo; nome: string; tasto: string }[] = [{ m: 'translate', nome: 'Sposta', tasto: 'w' }, { m: 'rotate', nome: 'Gira', tasto: 'e' }, { m: 'scale', nome: 'Misura', tasto: 'r' }]
const LIVELLI: { l: Livello; nome: string }[] = [{ l: 'luogo', nome: 'Luogo' }, { l: 'zona', nome: 'Zona' }, { l: 'atlante', nome: 'Atlante' }]
const NOMI = Object.fromEntries(LIVELLI.map((x) => [x.l, x.nome])) as Record<Livello, string>

export function Editor() {
  const [elenco, setElenco] = useState<VoceElenco[]>([])
  const [voc, setVoc] = useState<Vocabolario | null>(null)
  const [prog, setProg] = useState<ProgettoVista | null>(null)
  const [scelte, setScelte] = useState<string[]>([])
  const [modo, setModo] = useState<Modo>('translate')
  const [avviso, setAvviso] = useState<string | null>(null)
  const [cam, setCam] = useState<Camera | null>(null)
  const [conCamera, setConCamera] = useState(false)
  /** il pannello di destra: le forme scelte, la camera o la cottura */
  const [pannello, setPannello] = useState<'forme' | 'camera' | 'cottura'>('forme')
  const [cottura, setCottura] = useState<Cottura | null>(null)
  const [libreria, setLibreria] = useState(false)
  const [pezzi, setPezzi] = useState(false)
  const [accoppia, setAccoppia] = useState(false)
  const scatola = useRef<HTMLDivElement>(null)
  const visore = useRef<Visore | null>(null)

  const avvisa = useCallback((t: string) => { setAvviso(t); setTimeout(() => setAvviso((x) => x === t ? null : x), 3500) }, [])
  const prova = useCallback(async <T,>(nome: string, dati?: unknown) => {
    try { return await azione<T>(nome, dati) } catch (e) { avvisa((e as Error).message); return null }
  }, [avvisa])

  useEffect(() => {
    prova<Vocabolario>('mondo3d.vocabolario.leggi').then((v) => v && setVoc(v))
    prova<Camera>('mondo3d.camera.leggi').then((c) => c && setCam(c))
    prova<VoceElenco[]>('mondo3d.progetti.elenco').then((l) => {
      if (!l) return
      setElenco(l)
      const ricordato = localStorage.getItem('ng.mondo3d.progetto')
      const c = l.find((x) => x.codice === ricordato)?.codice ?? l[0]?.codice
      if (c) prova<ProgettoVista>('mondo3d.progetto.leggi', { progetto: c }).then((p) => p && apri(p, true))
    })
  }, [prova])

  // il visore nasce una volta sola
  useEffect(() => {
    const v = new Visore(scatola.current!)
    visore.current = v
    return () => { v.distruggi(); visore.current = null }
  }, [])

  const apri = (p: ProgettoVista, inquadra = false) => {
    setProg(p)
    localStorage.setItem('ng.mondo3d.progetto', p.codice)
    setElenco((l) => l.some((x) => x.codice === p.codice) ? l.map((x) => x.codice === p.codice ? { codice: p.codice, nome: p.nome, livello: p.livello, forme: p.forme.length } : x) : [...l, { codice: p.codice, nome: p.nome, livello: p.livello, forme: p.forme.length }])
    setScelte((s) => s.filter((c) => p.forme.some((f) => f.codice === c)))
    if (inquadra) setTimeout(() => visore.current?.inquadra(), 0)
  }

  // il visore segue progetto e scelta
  useEffect(() => { visore.current?.mostra(prog?.forme ?? [], scelte) }, [prog, scelte])
  useEffect(() => { visore.current?.modo(modo) }, [modo])
  // la camera del livello del progetto aperto (quella della cottura), se il master la sta usando
  const gradi = cam && prog ? cam.livelli.find((l) => l.livello === prog.livello)!.inclinazione : null
  useEffect(() => { visore.current?.vista(conCamera ? gradi : null) }, [conCamera, gradi])
  useEffect(() => {
    const v = visore.current
    if (!v) return
    v.onScegli = (c, aggiungi) => setScelte((s) => !c ? [] : aggiungi ? (s.includes(c) ? s.filter((x) => x !== c) : [...s, c]) : [c])
    v.onCambia = (forma, x) => { if (prog) prova<ProgettoVista>('mondo3d.forma.cambia', { progetto: prog.codice, forma, ...x }).then((p) => p ? apri(p) : setProg({ ...prog })) }
  })

  const fai = async (nome: string, dati: object) => { if (!prog) return; const p = await prova<ProgettoVista>(nome, { progetto: prog.codice, ...dati }); if (p) apri(p) }
  const aggiungi = async (p: Primitiva) => {
    if (!prog) return
    const r = await prova<{ progetto: ProgettoVista; forma: string }>('mondo3d.forma.aggiungi', { progetto: prog.codice, primitiva: p })
    if (r) { apri(r.progetto); setScelte([r.forma]) }
  }
  const duplica = async () => {
    const f = scelte.at(-1)
    if (!prog || !f) return
    const r = await prova<{ progetto: ProgettoVista; forma: string }>('mondo3d.forma.duplica', { progetto: prog.codice, forma: f })
    if (r) { apri(r.progetto); setScelte([r.forma]) }
  }
  const nuovo = async () => {
    const nome = prompt('Nome del progetto grezzo')
    if (!nome) return
    const p = await prova<ProgettoVista>('mondo3d.progetto.crea', { nome, livello: 'luogo' })
    if (p) { apri(p, true); setScelte([]) }
  }
  const cambiaProgetto = async (c: string) => { const p = await prova<ProgettoVista>('mondo3d.progetto.leggi', { progetto: c }); if (p) { apri(p, true); setScelte([]) } }
  const rinomina = () => { const n = prog && prompt('Nuovo nome del progetto', prog.nome); if (n) fai('mondo3d.progetto.rinomina', { nome: n }) }
  const cancella = async () => {
    if (!prog || !confirm(`Cancellare «${prog.nome}» con tutte le sue forme?`)) return
    const l = await prova<VoceElenco[]>('mondo3d.progetto.togli', { progetto: prog.codice })
    if (!l) return
    setElenco(l); setProg(null); setScelte([])
    if (l[0]) cambiaProgetto(l[0].codice)
  }
  const provaCamera = async (l: Livello) => {
    const p = await prova<ProgettoVista>('mondo3d.camera.prova', { livello: l })
    if (!p) return
    apri(p, true); setScelte([]); setConCamera(true)
    prova<Camera>('mondo3d.camera.leggi').then((c) => c && setCam(c))
  }
  const fissaCamera = async () => {
    if (!cam || !confirm(`Fissare la camera per tutta la campagna?\n\n${cam.livelli.map((l) => `${NOMI[l.livello]} ${l.inclinazione}°`).join(' · ')}\n\nFigure, manichini e luoghi si cuociono a questi angoli: cambiarli dopo vuol dire ricuocere tutto.`)) return
    const c = await prova<Camera>('mondo3d.camera.fissa'); if (c) setCam(c)
  }
  const sbloccaCamera = async () => {
    if (!confirm('Sbloccare la camera della campagna?\n\nSe poi cambi un angolo, tutto quello che è già cotto a quel livello (figure, manichini, luoghi) va ricotto.')) return
    const c = await prova<Camera>('mondo3d.camera.sblocca'); if (c) setCam(c)
  }
  // la cottura del progetto aperto: si rilegge quando cambia progetto e, mentre cuoce, ogni due secondi
  const leggiCottura = useCallback(() => { if (prog) prova<Cottura>('mondo3d.cottura.stato', { progetto: prog.codice }).then((c) => c && setCottura(c)) }, [prog, prova])
  useEffect(() => { if (pannello === 'cottura') leggiCottura() }, [pannello, leggiCottura, cam])
  useEffect(() => {
    if (cottura?.stato !== 'in corso') return
    const t = setTimeout(leggiCottura, 2000)
    return () => clearTimeout(t)
  }, [cottura, leggiCottura])
  const scarica = async () => {
    if (!prog) return
    const g = await prova<object>('mondo3d.progetto.gltf', { progetto: prog.codice })
    if (!g) return
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([JSON.stringify(g)], { type: 'model/gltf+json' }))
    a.download = `${prog.codice} ${prog.nome}.gltf`
    a.click()
    URL.revokeObjectURL(a.href)
  }

  // tasti: W E R per il gizmo, Canc per togliere, Ctrl+Z per annullare, F per inquadrare
  useEffect(() => {
    const tasto = (e: KeyboardEvent) => {
      if (libreria || (e.target as HTMLElement).closest('input, select, textarea')) return
      const m = MODI.find((x) => x.tasto === e.key.toLowerCase())
      if (m && !e.ctrlKey) setModo(m.m)
      else if (e.key === 'Delete' && scelte.length) { fai('mondo3d.forma.togli', { forme: scelte }); setScelte([]) }
      else if (e.key.toLowerCase() === 'z' && e.ctrlKey && prog?.annullabile) fai('mondo3d.progetto.annulla', {})
      else if (e.key.toLowerCase() === 'f') visore.current?.inquadra()
      else if (e.key.toLowerCase() === 'c' && !e.ctrlKey && prog) setConCamera((x) => !x)
      else if (e.key.toLowerCase() === 'd' && e.shiftKey) duplica()
    }
    window.addEventListener('keydown', tasto)
    return () => window.removeEventListener('keydown', tasto)
  })

  const scelteForme = prog?.forme.filter((f) => scelte.includes(f.codice)) ?? []
  const una = scelteForme.length === 1 ? scelteForme[0] : null

  return (
    <div className="m3">
      <header className="m3-testa">
        <strong>Mondo 3D</strong><span className="m3-quieto">progetto grezzo</span>
        <select value={prog?.codice ?? ''} onChange={(e) => cambiaProgetto(e.target.value)} aria-label="Progetto">
          {!prog && <option value="">Nessun progetto</option>}
          {elenco.map((p) => <option key={p.codice} value={p.codice}>{p.nome} · {p.forme} forme</option>)}
        </select>
        <button type="button" onClick={nuovo}>+ Nuovo</button>
        <button type="button" aria-pressed={pannello === 'camera'} onClick={() => setPannello((x) => x === 'camera' ? 'forme' : 'camera')} title="Gli angoli della camera di Atlante, Zona e Luogo">Camera{cam?.fissata ? ' 🔒' : ''}</button>
        <button type="button" aria-pressed={pannello === 'cottura'} onClick={() => setPannello((x) => x === 'cottura' ? 'forme' : 'cottura')} disabled={!prog} title="Cuoce il progetto con Blender e la camera del suo livello">Cottura{cottura?.stato === 'in corso' ? ' …' : ''}</button>
        <button type="button" onClick={() => setLibreria(true)} title="I materiali della libreria: valori, campioni, prova, esclusioni e copertura per uso">Materiali</button>
        <button type="button" onClick={() => setPezzi(true)} title="La libreria dei pezzi 3D: revisione col voto da 1 a 10 ed editor del pezzo">Pezzi</button>
        <button type="button" onClick={() => setAccoppia(true)} title="Creature: il manichino accoppiato a un modello 3D esterno (scheletro, mani, bambola, pelle, strati)">Accoppiamento</button>
        {prog && <>
          <button type="button" onClick={rinomina}>Rinomina</button>
          <select value={prog.livello} disabled title="Il livello del progetto (Atlante · Zona · Luogo)">{LIVELLI.map((l) => <option key={l.l} value={l.l}>{l.nome}</option>)}</select>
          <span className="m3-spazio" />
          <button type="button" onClick={() => fai('mondo3d.progetto.annulla', {})} disabled={!prog.annullabile} title="Ctrl+Z">↶ Annulla</button>
          <button type="button" onClick={scarica} disabled={!prog.forme.length} title="Il file per la cottura in Blender, con le proprietà di ogni forma">⇩ glTF</button>
          <button type="button" className="m3-pericolo" onClick={cancella}>Cancella</button>
        </>}
      </header>
      <aside className="m3-attrezzi">
        <span className="m3-quieto">Aggiungi</span>
        {FORME.map((f) => <button key={f.p} type="button" onClick={() => aggiungi(f.p)} disabled={!prog} title={`Aggiungi ${f.nome.toLowerCase()}`}><span>{f.segno}</span>{f.nome}</button>)}
        <span className="m3-quieto">Gesto</span>
        {MODI.map((m) => <button key={m.m} type="button" aria-pressed={modo === m.m} onClick={() => setModo(m.m)} title={`Tasto ${m.tasto.toUpperCase()}`}>{m.nome}</button>)}
        <button type="button" onClick={() => visore.current?.inquadra()} title="Tasto F">Inquadra</button>
        <span className="m3-quieto">Vista</span>
        <button type="button" aria-pressed={!conCamera} onClick={() => setConCamera(false)} title="Tasto C">Libera</button>
        <button type="button" aria-pressed={conCamera} onClick={() => setConCamera(true)} disabled={!prog} title="Come nella cottura: ortografica, verso nord. Tasto C">Camera {gradi ?? ''}°</button>
      </aside>
      <main ref={scatola} className="m3-visore">
        {!prog && <div className="m3-vuoto">Crea un progetto grezzo con «+ Nuovo»: forme base in metri, a cui scrivi sopra le proprietà.</div>}
      </main>
      <aside className="m3-pannello">
        {pannello === 'cottura' && prog && cottura ? <PannelloCottura c={cottura} chiudi={() => setPannello('forme')}
          cuoci={async () => { const c = await prova<Cottura>('mondo3d.cottura.cuoci', { progetto: prog.codice }); if (c) setCottura(c) }}
          blender={async (percorso) => { if (await prova('mondo3d.cottura.blender', { percorso })) leggiCottura() }} />
        : pannello === 'camera' && cam ? <PannelloCamera cam={cam} aperto={conCamera ? prog?.livello : undefined} chiudi={() => setPannello('forme')}
          imposta={async (livello, inclinazione) => { const c = await prova<Camera>('mondo3d.camera.imposta', { livello, inclinazione }); if (c) setCam(c) }}
          prova={provaCamera} fissa={fissaCamera} sblocca={sbloccaCamera} /> : <>
        {!scelteForme.length && <p className="m3-quieto">Tocca una forma per vederne le proprietà. Maiusc+tocco ne sceglie più di una.</p>}
        {una && <SchedaForma key={una.codice} f={una} cambia={(x) => fai('mondo3d.forma.cambia', { forma: una.codice, ...x })} />}
        {scelteForme.length > 1 && <h3>{scelteForme.length} forme scelte</h3>}
        {voc && scelteForme.length > 0 && <>
          <h4>Proprietà</h4>
          {voc.proprieta.map((p) => <RigaProprieta key={p.chiave} p={p} valori={voc.valori.filter((v) => v.proprieta === p.chiave)}
            attuale={(() => { const s = new Set(scelteForme.map((f) => f.proprieta[p.chiave] ?? null)); return s.size === 1 ? [...s][0] : 'misti' })()}
            scrivi={(v) => fai('mondo3d.forma.proprieta', { forme: scelte, proprieta: { [p.chiave]: v } })}
            nuovo={async (nome, colore) => {
              const v = await prova<Valore>('mondo3d.valore.aggiungi', { proprieta: p.chiave, nome, colore })
              if (!v) return
              setVoc({ ...voc, valori: [...voc.valori, v] })
              fai('mondo3d.forma.proprieta', { forme: scelte, proprieta: { [p.chiave]: v.codice } })
            }} />)}
          <div className="m3-azioni">
            <button type="button" onClick={duplica} disabled={!una} title="Maiusc+D">Duplica</button>
            <button type="button" className="m3-pericolo" onClick={() => { fai('mondo3d.forma.togli', { forme: scelte }); setScelte([]) }} title="Canc">Togli</button>
          </div>
        </>}
        </>}
      </aside>
      {libreria && <Libreria chiedi={prova} chiudi={() => setLibreria(false)} />}
      {pezzi && <Pezzi chiudi={() => setPezzi(false)} />}
      {accoppia && <Accoppiamento chiudi={() => setAccoppia(false)} />}
      {avviso && <div className="m3-avviso" role="status">{avviso}</div>}
    </div>
  )
}

function SchedaForma({ f, cambia }: { f: ProgettoVista['forme'][number]; cambia: (x: object) => void }) {
  const [nome, setNome] = useState(f.nome)
  useEffect(() => setNome(f.nome), [f.nome])
  return <>
    <input className="m3-nome" value={nome} onChange={(e) => setNome(e.target.value)} onBlur={() => nome !== f.nome && cambia({ nome })} onKeyDown={(e) => e.key === 'Enter' && (e.target as HTMLInputElement).blur()} aria-label="Nome della forma" />
    <p className="m3-quieto">{f.codice} · {f.primitiva}</p>
    <Terne nome="Posizione" unita="m" v={f.pos} cambia={(pos) => cambia({ pos })} />
    <Terne nome="Rotazione" unita="°" v={f.rot} cambia={(rot) => cambia({ rot })} />
    <Terne nome="Misure" unita="m" v={f.dim} cambia={(dim) => cambia({ dim })} />
    {f.curva && <Curva c={f.curva} cambia={(curva) => cambia({ curva })} />}
  </>
}

/** Angolo e spessore del muro curvo (il diametro esterno sta nelle misure x e y). */
function Curva({ c, cambia }: { c: { angolo: number; spessore: number }; cambia: (c: { angolo: number; spessore: number }) => void }) {
  const [t, setT] = useState([String(c.angolo), String(c.spessore)])
  useEffect(() => setT([String(c.angolo), String(c.spessore)]), [c.angolo, c.spessore])
  const manda = () => { const [angolo, spessore] = t.map(Number); if (angolo !== c.angolo || spessore !== c.spessore) cambia({ angolo, spessore }) }
  return <div className="m3-terna"><span>Curva</span>
    {([['angolo', '°'], ['spessore', 'm']] as const).map(([a, u], i) => <label key={a}>{a} <em>{u}</em><input inputMode="decimal" value={t[i]} onChange={(e) => setT(t.map((y, k) => k === i ? e.target.value : y))}
      onBlur={manda} onKeyDown={(e) => e.key === 'Enter' && (e.target as HTMLInputElement).blur()} /></label>)}
  </div>
}

function Terne({ nome, unita, v, cambia }: { nome: string; unita: string; v: Terna; cambia: (t: Terna) => void }) {
  const [t, setT] = useState(v.map(String))
  useEffect(() => setT(v.map(String)), [v])
  const manda = () => { const n = t.map(Number); if (n.some((x, i) => x !== v[i])) cambia(n as Terna) }
  return <div className="m3-terna"><span>{nome} <em>{unita}</em></span>
    {(['x', 'y', 'z'] as const).map((a, i) => <label key={a}>{a}<input inputMode="decimal" value={t[i]} onChange={(e) => setT(t.map((y, k) => k === i ? e.target.value : y))}
      onBlur={manda} onKeyDown={(e) => e.key === 'Enter' && (e.target as HTMLInputElement).blur()} /></label>)}
  </div>
}

function RigaProprieta({ p, valori, attuale, scrivi, nuovo }: { p: Proprieta; valori: Valore[]; attuale: string | number | null; scrivi: (v: string | number | null) => void; nuovo: (nome: string, colore?: string) => void }) {
  const [aggiunta, setAggiunta] = useState(false)
  const [nome, setNome] = useState('')
  const [colore, setColore] = useState('#888888')
  const colorato = valori.find((v) => v.codice === attuale)?.colore
  return <div className="m3-prop" title={p.spiegazione}>
    <span>{colorato && <i className="m3-campione" style={{ background: colorato }} />}{p.nome}</span>
    {p.tipo === 'numero'
      ? <select value={attuale === 'misti' ? 'misti' : attuale ?? ''} onChange={(e) => scrivi(e.target.value === '' ? null : Number(e.target.value))}>
          {attuale === 'misti' && <option value="misti" disabled>misti</option>}
          <option value="">—</option>
          {Array.from({ length: (p.max ?? 0) - (p.min ?? 0) + 1 }, (_, i) => (p.min ?? 0) + i).map((n) => <option key={n} value={n}>{n}</option>)}
        </select>
      : <select value={attuale === 'misti' ? 'misti' : attuale ?? ''} onChange={(e) => e.target.value === '+' ? setAggiunta(true) : scrivi(e.target.value || null)}>
          {attuale === 'misti' && <option value="misti" disabled>misti</option>}
          <option value="">—</option>
          {valori.map((v) => <option key={v.codice} value={v.codice}>{v.nome}</option>)}
          <option value="+">+ nuovo valore…</option>
        </select>}
    {aggiunta && <div className="m3-nuovo">
      <input autoFocus placeholder={`Nuovo ${p.nome.toLowerCase()}`} value={nome} onChange={(e) => setNome(e.target.value)} />
      {p.colore && <input type="color" value={colore} onChange={(e) => setColore(e.target.value)} aria-label="Colore" />}
      <button type="button" onClick={() => { nuovo(nome, p.colore ? colore : undefined); setAggiunta(false); setNome('') }} disabled={!nome.trim()}>Aggiungi</button>
      <button type="button" onClick={() => setAggiunta(false)}>✕</button>
    </div>}
  </div>
}

/** Gli angoli della camera di ogni livello: si provano sugli ambienti d'esempio, poi si fissano per la campagna. */
function PannelloCamera({ cam, aperto, chiudi, imposta, prova, fissa, sblocca }: {
  cam: Camera; aperto?: Livello; chiudi: () => void; imposta: (l: Livello, i: number) => void
  prova: (l: Livello) => void; fissa: () => void; sblocca: () => void
}) {
  return <div className="m3-camera">
    <h3>Camera <button type="button" className="m3-chiudi" onClick={chiudi} aria-label="Chiudi">×</button></h3>
    <p className="m3-quieto">Ortografica, rivolta a nord. L'inclinazione è l'angolo sul terreno: 90° guarda dall'alto. È l'angolo a cui si cuociono luoghi, figure e manichini di quel livello.</p>
    {cam.livelli.map((l) => <div key={l.livello} className={`m3-livello${aperto === l.livello ? ' m3-attivo' : ''}`}>
      <div className="m3-riga"><strong>{NOMI[l.livello]}</strong><span className="m3-gradi">{l.inclinazione}°</span>
        {l.inclinazione !== l.base && <span className="m3-quieto">base {l.base}°</span>}
        <span className="m3-spazio" />
        <button type="button" onClick={() => prova(l.livello)} title={cam.prove[l.livello] ? "Riapre l'ambiente d'esempio con questa camera" : "Crea l'ambiente d'esempio e lo guarda con questa camera"}>Prova</button>
      </div>
      <input type="range" min={cam.min} max={cam.max} step={cam.passo} value={l.inclinazione} disabled={!!cam.fissata}
        aria-label={`Inclinazione ${NOMI[l.livello]}`} onChange={(e) => imposta(l.livello, Number(e.target.value))} />
    </div>)}
    {cam.fissata
      ? <><p className="m3-fissata">🔒 Fissata per la campagna il {new Date(cam.fissata).toLocaleDateString('it-IT')}.</p>
        <button type="button" className="m3-pericolo" onClick={sblocca}>Sblocca…</button></>
      : <><p className="m3-quieto">Quando gli angoli ti convincono, fissali: da lì in poi la cottura usa questi.</p>
        <button type="button" onClick={fissa}>Fissa per la campagna…</button></>}
  </div>
}

/** La cottura del progetto aperto: avvio, stato, registro di Blender e anteprima dell'ultima riuscita. */
function PannelloCottura({ c, chiudi, cuoci, blender }: { c: Cottura; chiudi: () => void; cuoci: () => void; blender: (percorso: string) => void }) {
  const [percorso, setPercorso] = useState('')
  const [tetti, setTetti] = useState(true)
  const u = c.ultima
  return <div className="m3-cottura">
    <h3>Cottura <button type="button" className="m3-chiudi" onClick={chiudi} aria-label="Chiudi">×</button></h3>
    {!c.blender ? <>
      <p>Il modulo non trova Blender. Scrivi dove sta <code>blender.exe</code>:</p>
      <form className="m3-nuovo" onSubmit={(e) => { e.preventDefault(); blender(percorso) }}>
        <input value={percorso} onChange={(e) => setPercorso(e.target.value)} placeholder="D:\…\blender.exe" aria-label="Percorso di Blender" />
        <button type="submit" disabled={!percorso.trim()}>Salva</button>
      </form>
    </> : <>
      <p className="m3-quieto">Blender cuoce il progetto con la camera del suo livello: l'immagine, lo strato dei tetti e le maschere (forme e profondità) per figure e luci.</p>
      <button type="button" onClick={cuoci} disabled={c.stato === 'in corso'}>{c.stato === 'in corso' ? 'Sta cuocendo…' : u ? 'Ricuoci' : 'Cuoci'}</button>
      {c.stato === 'in corso' && <p className="m3-quieto">{c.registro?.filter((r) => r.startsWith('[cottura]')).at(-1)?.slice(10) ?? 'Blender si avvia…'}</p>}
      {c.stato === 'errore' && <p className="m3-pericolo">{c.errore}</p>}
    </>}
    {u && <>
      {u.vecchia && <p className="m3-fissata">Il progetto o la camera sono cambiati dopo questa cottura: ricuoci per aggiornarla.</p>}
      <div className="m3-anteprima">
        <img src={fileCottura(c.progetto, 'colore.png', c.fine)} alt="L'ultima cottura" />
        {tetti && u.strati.includes('tetto') && <img src={fileCottura(c.progetto, 'tetto.png', c.fine)} alt="" />}
      </div>
      {u.strati.includes('tetto') && <label className="m3-spunta"><input type="checkbox" checked={tetti} onChange={(e) => setTetti(e.target.checked)} /> Mostra i tetti</label>}
      <p className="m3-quieto">{u.larghezza}×{u.altezza} px · camera {u.inclinazione}° · {u.secondi} s su {u.dispositivo}</p>
      <p className="m3-collegamenti">
        <a href={fileCottura(c.progetto, 'colore.png', c.fine)} target="_blank" rel="noreferrer">Immagine</a>
        {u.strati.includes('tetto') && <a href={fileCottura(c.progetto, 'tetto.png', c.fine)} target="_blank" rel="noreferrer">Tetti</a>}
        <a href={fileCottura(c.progetto, 'forme.png', c.fine)} target="_blank" rel="noreferrer">Maschera forme</a>
        <a href={fileCottura(c.progetto, 'profondita.png', c.fine)} target="_blank" rel="noreferrer">Profondità</a>
        <a href={fileCottura(c.progetto, 'dati.json', c.fine)} target="_blank" rel="noreferrer">Dati</a>
      </p>
    </>}
  </div>
}
