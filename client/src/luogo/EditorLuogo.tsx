// L'EDITOR DEL LUOGO (Officina › Luogo; distretto Mappe, cantiere Luogo, passi F10-F13; demo approvata da Nico il
// 17/12/2026). La battle map dettagliata in quattro blocchi: Pianta, Arredo, Resa, Aggancio, con le richieste delle
// quest sempre di lato. La pagina tiene solo la vista (attrezzo, scelta, zoom, piano, disegno in corso) e manda azioni:
// aggancio al muro, arrivo delle scale, arredo, controlli e richieste li fa il programma.

import { useCallback, useEffect, useRef, useState } from 'react'
import { azione } from '../server.ts'
import { Guida, Nota } from '../Guida.tsx'
import { Icona } from '../Icona.tsx'
import { PannelloLuogo, type Blocco } from './PannelloLuogo.tsx'
import { RichiesteQuest } from './RichiesteQuest.tsx'
import type { PuntoM } from '../../../condiviso/tipi.ts'
import type { CosaLuogo, ElementoLuogo, LuogoBM } from '../../../moduli/mappe/forme/luogo.ts'

export type Attrezzo = 'scegli' | 'stanza' | 'stanzaMano' | 'muro' | 'porta' | 'finestra' | 'scala' | 'botola' | 'terreno' | 'oggetto' | 'luce' | 'nota'
export type Scelta = (cosa: 'punto' | 'stanza') => Promise<{ x: number; y: number; piano: string; stanza?: string; nome?: string } | null>
export interface Vista { piano: string; chi: 'master' | 'giocatori'; modo: 'schizzo' | 'resa'; notte: boolean; nascosti: Set<CosaLuogo>; bloccati: Set<CosaLuogo> }
export interface Opzioni { tipoNuovo: string; materiale: string; tipoOggetto: string; tipoLuce: string; richiesta: string | null }

const STRATI: [CosaLuogo, string][] = [['terreno', 'Terreno e acqua'], ['stanza', 'Stanze'], ['muro', 'Muri'], ['porta', 'Porte e finestre'], ['passaggio', 'Scale e botole'], ['oggetto', 'Oggetti'], ['luce', 'Luci'], ['nota', 'Note del master']]
const PAVIMENTO: Record<string, string> = { legno: '#e2cfa6', pietra: '#d2cdc3', terra: '#cdb894', erba: '#b9c48f' }
const RETT: Attrezzo[] = ['stanza', 'terreno'], SPEZZATE: Attrezzo[] = ['stanzaMano', 'muro']
const P = (pts: PuntoM[]) => 'M' + pts.map((p) => `${p[0]} ${p[1]}`).join('L')
type Trascina = { t: 'pan'; cx: number; cy: number; x: number; y: number }
  | { t: 'sposta'; ids: string[]; da: PuntoM; dx: number; dy: number; mosso: boolean }
  | { t: 'vertice'; id: string; i: number; punti: PuntoM[] }
  | { t: 'rett'; da: PuntoM; a: PuntoM }
  | { t: 'riquadro'; da: PuntoM; a: PuntoM; aggiungi: boolean }

export function EditorLuogo({ avvisa }: { avvisa: (t: string) => void }) {
  const [L, setL] = useState<LuogoBM | null>(null)
  const [pezzi, setPezzi] = useState<Record<string, string>>({})
  const [blocco, setBlocco] = useState<Blocco>('pianta')
  const [chiuso, setChiuso] = useState(false)
  const [attrezzo, setAttrezzo] = useState<Attrezzo>('scegli')
  const [sel, setSel] = useState<string[]>([])
  const [dentroGruppo, setDentroGruppo] = useState<string | null>(null)
  const [vista, setVista] = useState<Vista>({ piano: 'terra', chi: 'master', modo: 'schizzo', notte: false, nascosti: new Set(), bloccati: new Set() })
  const [opz, setOpz] = useState<Opzioni>({ tipoNuovo: 'camera', materiale: 'terra', tipoOggetto: 'cassa', tipoLuce: 'lanterna', richiesta: null })
  const [disegno, setDisegno] = useState<PuntoM[]>([])
  const [mouse, setMouse] = useState<PuntoM | null>(null)
  const [trascina, setTrascina] = useState<Trascina | null>(null)
  const [stratiAperti, setStratiAperti] = useState(false)
  const [scegliendo, setScegliendo] = useState<{ cosa: 'punto' | 'stanza'; fatto: (r: Awaited<ReturnType<Scelta>>) => void } | null>(null)
  const [V, setV] = useState({ x: -2, y: -2, s: 30 })
  const svg = useRef<SVGSVGElement>(null), ultimo = useRef(0), spazio = useRef(false)

  const fai = useCallback(async (nome: string, dati?: unknown) => {
    try {
      const n = await azione<LuogoBM>(nome, dati, { attesa: 'luogo' }); setL(n)
      if (n.nuovi?.length) setSel(n.nuovi.filter((id) => n.elementi.some((e) => e.id === id && e.piano === vista.piano)))
      return n
    } catch (e) { avvisa((e as Error).message); return null }
  }, [avvisa, vista.piano])
  useEffect(() => {
    azione<LuogoBM>('mappe.luogo.leggi', null, { attesa: 'luogo' }).then((n) => { setL(n); if (!n.piani.some((p) => p.id === 'terra')) setVista((v) => ({ ...v, piano: n.piani[0].id })) }, (e) => avvisa(e.message))
    azione<Record<string, string>>('mappe.luogo.pezzi').then(setPezzi, () => {})
  }, [avvisa])

  const largo = () => { const r = svg.current?.getBoundingClientRect(); return r ? { r, sx: r.width > 900 ? 400 : 0, dx: r.width > 720 && !chiuso ? 380 : 0 } : null }
  const inquadraBox = useCallback((b: [number, number, number, number], margine = 2) => {
    const m = largo(); if (!m) return
    const w = m.r.width - m.sx - m.dx, h = m.r.height - 70
    const s = Math.max(8, Math.min(80, Math.min(w / (b[2] - b[0] + margine * 2), h / (b[3] - b[1] + margine * 2))))
    setV({ s, x: (b[0] + b[2]) / 2 - (m.sx + w / 2) / s, y: (b[1] + b[3]) / 2 - (30 + h / 2) / s })
  }, [chiuso]) // eslint-disable-line react-hooks/exhaustive-deps
  const inquadra = useCallback(() => { if (L) inquadraBox([0, 0, L.larghezza, L.altezza], 1) }, [L, inquadraBox])
  const primaVolta = useRef(true)
  useEffect(() => { if (L && primaVolta.current) { primaVolta.current = false; inquadra() } }, [L, inquadra])

  const mondo = (ev: { clientX: number; clientY: number }): PuntoM => { const r = svg.current!.getBoundingClientRect(); return [V.x + (ev.clientX - r.left) / V.s, V.y + (ev.clientY - r.top) / V.s] }
  const usa = (a: Attrezzo) => { setAttrezzo(a); setDisegno([]); if (a !== 'oggetto') setOpz((o) => ({ ...o, richiesta: null })) }
  const elemento = (id: string) => L?.elementi.find((e) => e.id === id)
  /** La scelta di un clic: il gruppo intero, se non ci si è entrati col doppio clic. */
  const conGruppo = (e: ElementoLuogo) => e.gruppo && e.gruppo !== dentroGruppo ? L!.elementi.filter((x) => x.gruppo === e.gruppo).map((x) => x.id) : [e.id]
  const mostra = (id: string) => {
    const e = elemento(id); if (!e) return
    setVista((v) => ({ ...v, piano: e.piano })); setSel([id]); if (e.box) inquadraBox(e.box, 4)
  }
  const scegli: Scelta = (cosa) => new Promise((fatto) => { setScegliendo({ cosa, fatto }); avvisa(cosa === 'punto' ? 'Tocca un punto della pianta (Esc per lasciare)' : 'Tocca una stanza (Esc per lasciare)') })

  const chiudiSpezzata = async (pts: PuntoM[]) => {
    setDisegno([])
    if (attrezzo === 'muro') { if (pts.length < 2) return avvisa('Servono almeno due punti'); await fai('mappe.luogo.crea', { cosa: 'muro', piano: vista.piano, punti: pts }) }
    if (attrezzo === 'stanzaMano') { if (pts.length < 3) return avvisa('Servono almeno tre punti'); await fai('mappe.luogo.crea', { cosa: 'stanza', piano: vista.piano, punti: pts, tipo: opz.tipoNuovo }) }
  }

  const giu = (ev: React.PointerEvent<SVGSVGElement>) => {
    if (!L || (ev.button !== 0 && ev.button !== 1)) return
    const q = mondo(ev), el = (ev.target as Element).closest('[data-id]') as HTMLElement | null, id = el?.dataset.id, k = (el?.dataset.k ?? '') as CosaLuogo | 'vertice'
    svg.current!.setPointerCapture(ev.pointerId)
    if (ev.button === 1 || spazio.current) return setTrascina({ t: 'pan', cx: ev.clientX, cy: ev.clientY, x: V.x, y: V.y })
    if (scegliendo) {
      if (scegliendo.cosa === 'punto') { scegliendo.fatto({ x: Math.round(q[0] * 2) / 2, y: Math.round(q[1] * 2) / 2, piano: vista.piano }); setScegliendo(null); return }
      const s = (ev.target as Element).closest('[data-k="stanza"]') as HTMLElement | null, st = s ? elemento(s.dataset.id!) : null
      if (!st) return avvisa('Tocca dentro una stanza')
      scegliendo.fatto({ x: q[0], y: q[1], piano: st.piano, stanza: st.id, nome: st.nome || st.tipo }); setScegliendo(null); return
    }
    const ora = performance.now(), doppio = ora - ultimo.current < 350; ultimo.current = ora
    if (RETT.includes(attrezzo)) return setTrascina({ t: 'rett', da: q, a: q })
    if (SPEZZATE.includes(attrezzo)) {
      const ultimoPunto = disegno[disegno.length - 1]
      if (doppio || (ultimoPunto && Math.hypot(ultimoPunto[0] - q[0], ultimoPunto[1] - q[1]) < .3)) return void chiudiSpezzata(disegno)
      return setDisegno([...disegno, q])
    }
    const punto = { piano: vista.piano, x: q[0], y: q[1] }
    if (attrezzo === 'porta' || attrezzo === 'finestra') return void fai('mappe.luogo.crea', { cosa: 'porta', ...punto, tipo: attrezzo === 'finestra' ? 'finestra' : 'chiusa' })
    if (attrezzo === 'scala' || attrezzo === 'botola') return void fai('mappe.luogo.crea', { cosa: 'passaggio', ...punto, tipo: attrezzo }).then((n) => { if (n) avvisa('Arrivo creato anche sul piano accanto') })
    if (attrezzo === 'oggetto') return void fai('mappe.luogo.crea', { cosa: 'oggetto', ...punto, tipo: opz.tipoOggetto, richiesta: opz.richiesta ?? undefined }).then((n) => { if (n && opz.richiesta) { setOpz((o) => ({ ...o, richiesta: null })); usa('scegli') } })
    if (attrezzo === 'luce') return void fai('mappe.luogo.crea', { cosa: 'luce', ...punto, tipo: opz.tipoLuce })
    if (attrezzo === 'nota') return void fai('mappe.luogo.crea', { cosa: 'nota', ...punto })
    // Scegli
    if (k === 'vertice') { const e = elemento(sel[0])!; return setTrascina({ t: 'vertice', id: e.id, i: Number(el!.dataset.i), punti: e.punti! }) }
    const e = id ? elemento(id) : undefined
    if (e && !vista.bloccati.has(e.cosa)) {
      if (doppio && e.gruppo) { setDentroGruppo(e.gruppo); setSel([e.id]); return }
      const ids = conGruppo(e), scelta = ev.shiftKey ? (sel.includes(e.id) ? sel.filter((x) => !ids.includes(x)) : [...sel, ...ids]) : sel.includes(e.id) ? sel : ids
      setSel(scelta)
      return setTrascina({ t: 'sposta', ids: scelta, da: q, dx: 0, dy: 0, mosso: false })
    }
    if (ev.shiftKey) return setTrascina({ t: 'riquadro', da: q, a: q, aggiungi: true })
    setSel([]); setDentroGruppo(null)
    setTrascina({ t: 'pan', cx: ev.clientX, cy: ev.clientY, x: V.x, y: V.y })
  }
  const muovi = (ev: React.PointerEvent<SVGSVGElement>) => {
    const q = mondo(ev); setMouse(q)
    if (!trascina) return
    if (trascina.t === 'pan') return setV({ ...V, x: trascina.x - (ev.clientX - trascina.cx) / V.s, y: trascina.y - (ev.clientY - trascina.cy) / V.s })
    if (trascina.t === 'sposta') { const dx = Math.round((q[0] - trascina.da[0]) * 2) / 2, dy = Math.round((q[1] - trascina.da[1]) * 2) / 2; return setTrascina({ ...trascina, dx, dy, mosso: trascina.mosso || !!dx || !!dy }) }
    if (trascina.t === 'vertice') return setTrascina({ ...trascina, punti: trascina.punti.map((p, i) => i === trascina.i ? [Math.round(q[0] * 2) / 2, Math.round(q[1] * 2) / 2] : p) })
    if (trascina.t === 'rett' || trascina.t === 'riquadro') return setTrascina({ ...trascina, a: q })
  }
  const su = () => {
    const t = trascina; setTrascina(null)
    if (!t || !L) return
    if (t.t === 'sposta' && t.mosso) void fai('mappe.luogo.sposta', { ids: t.ids, dx: t.dx, dy: t.dy })
    if (t.t === 'vertice') void fai('mappe.luogo.modifica', { id: t.id, campi: { punti: t.punti } })
    if (t.t === 'rett') {
      const x = Math.min(t.da[0], t.a[0]), y = Math.min(t.da[1], t.a[1]), w = Math.abs(t.a[0] - t.da[0]), h = Math.abs(t.a[1] - t.da[1])
      if (w < .4 || h < .4) return avvisa('Trascina per disegnare il rettangolo')
      void fai('mappe.luogo.crea', attrezzo === 'stanza' ? { cosa: 'stanza', piano: vista.piano, x, y, w, h, tipo: opz.tipoNuovo } : { cosa: 'terreno', piano: vista.piano, x, y, w, h, materiale: opz.materiale })
    }
    if (t.t === 'riquadro') {
      const r = [Math.min(t.da[0], t.a[0]), Math.min(t.da[1], t.a[1]), Math.max(t.da[0], t.a[0]), Math.max(t.da[1], t.a[1])]
      const presi = L.elementi.filter((e) => e.piano === vista.piano && visibile(e) && !vista.bloccati.has(e.cosa) && e.box && e.box[0] >= r[0] && e.box[1] >= r[1] && e.box[2] <= r[2] && e.box[3] <= r[3]).flatMap(conGruppo)
      setSel([...new Set([...sel, ...presi])])
    }
  }
  const rotella = (ev: React.WheelEvent) => { const q = mondo(ev), f = ev.deltaY < 0 ? 1.15 : 1 / 1.15, s = Math.max(6, Math.min(120, V.s * f)); setV({ s, x: q[0] - (q[0] - V.x) * V.s / s, y: q[1] - (q[1] - V.y) * V.s / s }) }

  const comando = useCallback((c: 'ruota' | 'specchia' | 'duplica' | 'raggruppa' | 'separa' | 'togli') => {
    if (!sel.length) return
    if (c === 'separa') return void fai('mappe.luogo.raggruppa', { ids: sel, separa: true })
    if (c === 'togli') { const ids = sel; setSel([]); return void fai('mappe.luogo.togli', { ids }) }
    void fai(`mappe.luogo.${c}`, { ids: sel })
  }, [sel, fai])
  useEffect(() => {
    const tasto = (ev: KeyboardEvent) => {
      if ((ev.target as Element).matches('input,select,textarea')) return
      const ctrl = ev.ctrlKey || ev.metaKey, t = ev.key.toLowerCase()
      if (ev.key === ' ') { spazio.current = ev.type === 'keydown'; return }
      if (ev.type !== 'keydown') return
      if (ctrl && t === 'z') { ev.preventDefault(); void fai('mappe.luogo.annulla'); return }
      if (ctrl && t === 'd') { ev.preventDefault(); comando('duplica'); return }
      if (ctrl && t === 'g') { ev.preventDefault(); comando(ev.shiftKey ? 'separa' : 'raggruppa'); return }
      if (ev.key === 'Escape') { if (scegliendo) { scegliendo.fatto(null); setScegliendo(null) } setDisegno([]); if (dentroGruppo) setDentroGruppo(null); else if (attrezzo !== 'scegli') usa('scegli'); else setSel([]) }
      if (ev.key === 'Enter' && disegno.length) void chiudiSpezzata(disegno)
      if (ev.key === 'Delete') comando('togli') // ⌫ è «indietro» in tutto NG (docs/schede/indietro-annulla.md)
      if (t === 'r' && !ctrl) comando('ruota')
      if (t === 'm' && !ctrl) comando('specchia')
      const frecce: Record<string, [number, number]> = { ArrowLeft: [-.5, 0], ArrowRight: [.5, 0], ArrowUp: [0, -.5], ArrowDown: [0, .5] }
      if (frecce[ev.key] && sel.length) { ev.preventDefault(); void fai('mappe.luogo.sposta', { ids: sel, dx: frecce[ev.key][0], dy: frecce[ev.key][1] }) }
    }
    addEventListener('keydown', tasto); addEventListener('keyup', tasto)
    return () => { removeEventListener('keydown', tasto); removeEventListener('keyup', tasto) }
  })

  if (!L) return <div className="lg" />
  const visibile = (e: ElementoLuogo) => !vista.nascosti.has(e.cosa) && !(vista.chi === 'giocatori' && (e.nascosto || e.cosa === 'nota' || (e.cosa === 'porta' && e.tipo === 'segreta')))
  const qui = L.elementi.filter((e) => e.piano === vista.piano && visibile(e))
  const iPiano = L.piani.findIndex((p) => p.id === vista.piano), sotto = L.piani[iPiano + 1]
  const k = 1 / V.s, sposta = trascina?.t === 'sposta' ? trascina : null
  const tr = (e: ElementoLuogo) => sposta && sposta.ids.includes(e.id) ? `translate(${sposta.dx} ${sposta.dy})` : undefined
  const puntiDi = (e: ElementoLuogo) => trascina?.t === 'vertice' && trascina.id === e.id ? trascina.punti : e.punti!
  const scelto = (e: ElementoLuogo) => sel.includes(e.id)
  const fondoStanza = (e: ElementoLuogo) => vista.modo === 'resa' ? PAVIMENTO[e.pavimento ?? 'legno'] ?? '#e2cfa6' : e.colore ?? '#efe9dd'
  const unico = sel.length === 1 ? elemento(sel[0]) : undefined
  const luci = qui.filter((e) => e.cosa === 'luce')
  const disegnaOggetto = (e: ElementoLuogo) => {
    const img = pezzi[e.tipo ?? ''], w = e.w ?? .8, h = e.h ?? .8
    return <g key={e.id} data-id={e.id} data-k="oggetto" className={`lg-oggetto ${e.auto ? 'auto' : ''} ${e.grado ?? ''}`} transform={`${tr(e) ?? ''} translate(${e.x} ${e.y}) rotate(${e.rot ?? 0})`}>
      <title>{`${e.tipo}${e.auto ? ' · proposto' : e.mano ? ' · tuo' : ''}${e.grado ? ' · ' + e.grado : ''}${e.legame ? ' · della storia' : ''}`}</title>
      {img ? <image href={img} x={-w / 2} y={-h / 2} width={w} height={h} preserveAspectRatio="none" />
        : e.tondo ? <ellipse rx={w / 2} ry={h / 2} className="lg-forma" /> : <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={.08} className="lg-forma" />}
      <rect x={-w / 2 - .06} y={-h / 2 - .06} width={w + .12} height={h + .12} rx={.1} className="lg-bordo" strokeWidth={1.4 * k} strokeDasharray={e.auto ? `${3 * k} ${2 * k}` : undefined} />
      {!img && w >= 1 && h >= .6 && <text className="lg-pezzo-nome" fontSize={Math.min(.45, h * .5)} textAnchor="middle" dy=".35em" transform={`rotate(${-(e.rot ?? 0)})`}>{e.tipo}</text>}
    </g>
  }

  return <div className="lg">
    <Guida chiave="luogo">
      <div className="lg-barra" role="toolbar" aria-label="Vista del luogo">
        <Nota n={1} titolo="La vista">Indietro annulla (Ctrl+Z). I piani vanno dall'alto in basso; quello di sotto si vede sbiadito. Giocatori nasconde quello che è nascosto e le note. Strati: 👁 mostra o nasconde, 🔒 blocca.</Nota>
        <button type="button" disabled={!L.annullabili} onClick={() => void fai('mappe.luogo.annulla')} title="Annulla (Ctrl+Z)"><Icona codice="gi-2941" /> Indietro</button>
        <span className="lg-gruppo" role="group" aria-label="Piani">{L.piani.map((p) => <button key={p.id} type="button" aria-pressed={p.id === vista.piano} onClick={() => { setVista({ ...vista, piano: p.id }); setSel([]) }}>{p.nome}</button>)}</span>
        <span className="lg-gruppo" role="group" aria-label="Chi guarda">{(['master', 'giocatori'] as const).map((c) => <button key={c} type="button" aria-pressed={vista.chi === c} onClick={() => setVista({ ...vista, chi: c })}>{c === 'master' ? 'Master' : 'Giocatori'}</button>)}</span>
        <span className="lg-strati-ancora">
          <button type="button" aria-expanded={stratiAperti} onClick={() => setStratiAperti(!stratiAperti)}><Icona codice="gi-3443" /> Strati</button>
          {stratiAperti && <div className="lg-strati" role="dialog" aria-label="Strati">{STRATI.map(([c, n]) => <div key={c}><span>{n}</span>
            <button type="button" className="mini" aria-pressed={!vista.nascosti.has(c)} title="Mostra o nascondi" onClick={() => { const s = new Set(vista.nascosti); if (!s.delete(c)) s.add(c); setVista({ ...vista, nascosti: s }) }}>👁</button>
            <button type="button" className="mini" aria-pressed={vista.bloccati.has(c)} title="Blocca: non si sceglie col clic" onClick={() => { const s = new Set(vista.bloccati); if (!s.delete(c)) s.add(c); setVista({ ...vista, bloccati: s }) }}><Icona codice="gi-2604" /></button></div>)}</div>}
        </span>
        <button type="button" onClick={inquadra} title="Rientra tutto il piano">⤢</button>
      </div>
      {(disegno.length > 0 || scegliendo || opz.richiesta) && <p className="lg-suggerimento">{scegliendo ? (scegliendo.cosa === 'punto' ? 'Tocca un punto della pianta' : 'Tocca una stanza') : opz.richiesta ? 'Tocca dove posare l\'oggetto della quest' : 'Ritocca l\'ultimo punto, doppio clic o Invio per finire'} · Esc per lasciare</p>}
      <svg ref={svg} className={`lg-tela ${attrezzo} ${scegliendo ? 'scegliendo' : ''} ${trascina?.t === 'pan' ? 'pan' : ''}`} onPointerDown={giu} onPointerMove={muovi} onPointerUp={su} onPointerLeave={() => setMouse(null)} onWheel={rotella}>
        <defs>
          <pattern id="lg-griglia" width={1} height={1} patternUnits="userSpaceOnUse"><path d="M1 0H0V1" fill="none" stroke="#7a6f5c" strokeOpacity={V.s < 14 ? .12 : .3} strokeWidth={k} /></pattern>
          <radialGradient id="lg-alone"><stop offset="0" stopColor="#ffcf73" stopOpacity=".55" /><stop offset="1" stopColor="#ffcf73" stopOpacity="0" /></radialGradient>
          <mask id="lg-notte"><rect x={-50} y={-50} width={L.larghezza + 100} height={L.altezza + 100} fill="#fff" />{luci.map((l) => <circle key={l.id} cx={l.x} cy={l.y} r={l.raggio} fill="#000" />)}</mask>
        </defs>
        <g transform={`scale(${V.s}) translate(${-V.x} ${-V.y})`}>
          <rect x={0} y={0} width={L.larghezza} height={L.altezza} fill={vista.modo === 'resa' ? '#c9bea6' : '#f8f4ea'} />
          {sotto && <g className="lg-sotto" aria-hidden="true">{L.elementi.filter((e) => e.piano === sotto.id && e.cosa === 'stanza').map((e) => <path key={e.id} d={P(e.punti!) + 'Z'} />)}</g>}
          {qui.filter((e) => e.cosa === 'terreno' && e.materiale !== 'acqua').map((e) => <path key={e.id} data-id={e.id} data-k="terreno" d={P(puntiDi(e)) + 'Z'} transform={tr(e)} fill={e.colore} stroke={scelto(e) ? '#e08a2c' : 'none'} strokeWidth={2 * k} />)}
          {qui.filter((e) => e.cosa === 'stanza').map((e) => <path key={e.id} data-id={e.id} data-k="stanza" className="lg-stanza" d={P(puntiDi(e)) + 'Z'} transform={tr(e)} fill={fondoStanza(e)} />)}
          {vista.modo === 'schizzo' && <rect x={0} y={0} width={L.larghezza} height={L.altezza} fill="url(#lg-griglia)" pointerEvents="none" />}
          {qui.filter((e) => e.cosa === 'terreno' && e.materiale === 'acqua').map((e) => <path key={e.id} data-id={e.id} data-k="terreno" className="lg-acqua" d={P(puntiDi(e)) + 'Z'} transform={tr(e)} stroke={scelto(e) ? '#e08a2c' : '#6f9fbf'} strokeWidth={(scelto(e) ? 2 : 1) * k} />)}
          {qui.filter((e) => e.cosa === 'stanza').map((e) => <path key={'m' + e.id} className="lg-muro-stanza" d={P(puntiDi(e)) + 'Z'} transform={tr(e)} strokeWidth={.28} pointerEvents="none" />)}
          {qui.filter((e) => e.cosa === 'muro').map((e) => <path key={e.id} data-id={e.id} data-k="muro" className="lg-muro" d={P(puntiDi(e))} transform={tr(e)} strokeWidth={e.spessore ?? .3} />)}
          {qui.filter((e) => e.cosa === 'porta').map((e) => <g key={e.id} data-id={e.id} data-k="porta" transform={`${tr(e) ?? ''} translate(${e.x} ${e.y}) rotate(${e.ang ?? 0})`} className={`lg-porta ${e.tipo}`}>
            <title>{L.vocabolario.porte.find((p) => p.id === e.tipo)?.nome}</title>
            <rect x={-.5} y={-.2} width={1} height={.4} className="lg-varco" />
            {e.tipo === 'finestra' ? <line x1={-.5} x2={.5} y1={0} y2={0} className="lg-vetro" />
              : e.tipo === 'varco' ? null
              : e.tipo === 'aperta' ? <path d="M-.5 0 L-.5 -.95 M-.5 -.95 A1 1 0 0 1 .5 0" className="lg-anta" />
              : <rect x={-.5} y={-.09} width={1} height={.18} className={`lg-battente ${e.tipo}`} />}
          </g>)}
          {qui.filter((e) => e.cosa === 'passaggio').map((e) => <g key={e.id} data-id={e.id} data-k="passaggio" transform={`${tr(e) ?? ''} translate(${e.x} ${e.y})`} className={`lg-passaggio ${e.nascosto ? 'nascosto' : ''}`}>
            <title>{`${e.tipo === 'botola' ? 'Botola' : 'Scala'} ${e.verso === 'su' ? 'verso l\'alto' : 'verso il basso'}`}</title>
            {e.tipo === 'botola' ? <><rect x={-.45} y={-.45} width={.9} height={.9} /><path d="M-.45 -.45L.45 .45M.45 -.45L-.45 .45" /></>
              : <><rect x={-.5} y={-1} width={1} height={2} />{[-.6, -.2, .2, .6].map((y) => <line key={y} x1={-.5} x2={.5} y1={y} y2={y} />)}<path d={e.verso === 'su' ? 'M-.22 -1.25 L0 -1.5 L.22 -1.25Z' : 'M-.22 1.25 L0 1.5 L.22 1.25Z'} className="lg-verso" /></>}
          </g>)}
          {qui.filter((e) => e.cosa === 'oggetto').map(disegnaOggetto)}
          {!vista.notte && qui.filter((e) => e.cosa === 'luce').map((e) => <circle key={'a' + e.id} cx={e.x} cy={e.y} r={e.raggio} fill="url(#lg-alone)" transform={tr(e)} pointerEvents="none" />)}
          {vista.notte && <rect x={-50} y={-50} width={L.larghezza + 100} height={L.altezza + 100} fill="#0b1020" fillOpacity={.78} mask="url(#lg-notte)" pointerEvents="none" />}
          {qui.filter((e) => e.cosa === 'luce').map((e) => <g key={e.id} data-id={e.id} data-k="luce" transform={`${tr(e) ?? ''} translate(${e.x} ${e.y})`} className="lg-luce"><title>{`${e.tipo} · raggio ${(e.raggio! * L.metriCasella).toLocaleString('it')} m`}</title><circle r={.28} /></g>)}
          {qui.filter((e) => e.cosa === 'nota').map((e) => <g key={e.id} data-id={e.id} data-k="nota" transform={`${tr(e) ?? ''} translate(${e.x} ${e.y})`} className="lg-nota"><title>{e.testo || 'Nota del master'}</title><circle r={.38} /><text textAnchor="middle" dy=".35em" fontSize={.42}>{e.num}</text></g>)}
          {qui.filter((e) => e.cosa === 'stanza' && e.nome).map((e) => <text key={'n' + e.id} className="lg-nome" x={(e.box![0] + e.box![2]) / 2} y={(e.box![1] + e.box![3]) / 2} transform={tr(e)} fontSize={Math.max(.5, 13 * k)} textAnchor="middle" dy=".35em">{e.nome}</text>)}
          {qui.filter(scelto).map((e) => e.box && <rect key={'s' + e.id} className="lg-scelto" x={e.box[0] - .12} y={e.box[1] - .12} width={e.box[2] - e.box[0] + .24} height={e.box[3] - e.box[1] + .24} transform={tr(e)} strokeWidth={2 * k} strokeDasharray={`${5 * k} ${3 * k}`} />)}
          {unico?.punti && unico.piano === vista.piano && puntiDi(unico).map((q, i) => <circle key={i} data-id={unico.id} data-k="vertice" data-i={i} cx={q[0]} cy={q[1]} r={6 * k} className="lg-maniglia" strokeWidth={1.5 * k} />)}
          {trascina?.t === 'rett' && <rect className="lg-bozza" x={Math.min(trascina.da[0], trascina.a[0])} y={Math.min(trascina.da[1], trascina.a[1])} width={Math.abs(trascina.a[0] - trascina.da[0])} height={Math.abs(trascina.a[1] - trascina.da[1])} strokeWidth={2 * k} />}
          {trascina?.t === 'riquadro' && <rect className="lg-bozza" x={Math.min(trascina.da[0], trascina.a[0])} y={Math.min(trascina.da[1], trascina.a[1])} width={Math.abs(trascina.a[0] - trascina.da[0])} height={Math.abs(trascina.a[1] - trascina.da[1])} strokeWidth={k} />}
          {disegno.length > 0 && <path className="lg-bozza" d={P(mouse ? [...disegno, mouse] : disegno)} fill="none" strokeWidth={2 * k} strokeDasharray={`${4 * k} ${3 * k}`} />}
          {disegno.map((q, i) => <circle key={i} cx={q[0]} cy={q[1]} r={3.5 * k} className="lg-maniglia" />)}
        </g>
      </svg>
      <RichiesteQuest L={L} fai={fai} mostra={mostra} avvisa={avvisa} scegli={scegli}
        posa={(id) => { setBlocco('arredo'); setAttrezzo('oggetto'); setOpz({ ...opz, richiesta: id }) }} />
      <PannelloLuogo L={L} blocco={blocco} setBlocco={(b) => { if (b === blocco) setChiuso(!chiuso); else { setChiuso(false); setBlocco(b) } }} chiuso={chiuso}
        attrezzo={attrezzo} usa={usa} opz={opz} setOpz={setOpz} vista={vista} setVista={setVista} sel={sel} comando={comando}
        fai={fai} avvisa={avvisa} mostra={mostra} scegli={scegli} pianoNuovo={(id) => { setVista({ ...vista, piano: id }); setSel([]) }} />
      <div className="lg-cartellino"><span className="lg-scala" style={{ width: V.s }} /> <span>1 casella = <b>{L.metriCasella.toLocaleString('it')} m</b></span>
        <span>{L.larghezza}×{L.altezza} caselle · {(L.larghezza * L.metriCasella).toLocaleString('it')}×{(L.altezza * L.metriCasella).toLocaleString('it')} m</span>
        <span><b>{L.piani[iPiano]?.nome}</b> · piano {L.piani.length - iPiano} di {L.piani.length}</span></div>
    </Guida>
  </div>
}
