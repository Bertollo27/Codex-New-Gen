// L'EDITOR DI ZONE DELLE BM UNIFICATE (Officina › Zona; distretto Mappe, cantiere Zona, passi F6-F7; demo approvata
// da Nico il 16/12/2026). La macrozona presa dall'Atlante si divide in zone a maniglie, una dentro l'altra, che si
// riempiono da sole di strade, edifici e natura; qui si dipingono anche acque e mura con torri e porte, e si posano le
// isole delle quest. La pagina disegna e manda azioni: tutto il resto lo fa il programma.

import { useCallback, useEffect, useRef, useState } from 'react'
import { azione } from '../server.ts'
import { Guida, Nota } from '../Guida.tsx'
import { Pannello, type Scelta, type Scheda } from './PannelloZone.tsx'
import { EditorDungeon } from '../dungeon/EditorDungeon.tsx'
import type { ProgettoBM, PuntoM } from '../../../condiviso/tipi.ts'

export type Attrezzo = 'scegli' | 'zona' | 'strada' | 'acqua' | 'muro' | 'porta' | 'gomma' | 'posa'
const ATTREZZI: [Attrezzo, string, string][] = [
  ['scegli', 'Scegli', 'Scegli, trascina le maniglie, sposta gli edifici'], ['zona', 'Zona', 'Disegna una zona: clic sui punti, chiudi sul primo (dentro un\'altra diventa sotto-zona)'],
  ['strada', 'Strada', 'Disegna una strada tua: clic sui punti, doppio clic o Invio per finire'], ['acqua', 'Acqua', 'Dipingi un fiume, un ruscello, un canale, un lago o uno stagno'],
  ['muro', 'Mura', 'Disegna un muro: Invio lo lascia aperto, clic sul primo punto lo chiude'], ['porta', 'Porta', 'Clic su un muro per aprirci una porta'], ['gomma', 'Gomma', 'Clic su una cosa per toglierla'],
]
const NATURA: Record<string, string> = { albero: '#3f7a3a', cespuglio: '#6c9a4f', canna: '#7a9a6a', pozza: '#6f9fbf', tomba: '#9aa0a6', frutto: '#6a9a3a', pozzo: '#5d6670' } // scena
const P = (pts: PuntoM[]) => 'M' + pts.map((p) => `${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join('L')
type Trascina = { t: 'pan'; cx: number; cy: number; x: number; y: number; mosso: boolean }
  | { t: 'punto'; cosa: 'zona' | 'strada' | 'acqua' | 'muro'; id: string; punti: PuntoM[]; i: number; mosso: boolean }
  | { t: 'edificio' | 'isola'; id: string; da: PuntoM; dx: number; dy: number; mosso: boolean }

export function EditorZone({ avvisa }: { avvisa: (t: string) => void }) {
  const [p, setP] = useState<ProgettoBM | null>(null)
  const [sezione, setSezione] = useState<'zona' | 'dungeon'>('zona')
  const [sel, setSel] = useState<Scelta>(null)
  const [scheda, setScheda] = useState<Scheda>('zone')
  const [attrezzo, setAttrezzo] = useState<Attrezzo>('scegli')
  const [tipoAcqua, setTipoAcqua] = useState('ruscello')
  const [materiale, setMateriale] = useState('pietra')
  const [tipoPorta, setTipoPorta] = useState('porta')
  const [disegno, setDisegno] = useState<PuntoM[]>([])
  const [mouse, setMouse] = useState<PuntoM | null>(null)
  const [fantasma, setFantasma] = useState<{ preset: string; angolo: number } | null>(null)
  const [sceltaTipo, setSceltaTipo] = useState<{ punti: PuntoM[]; nomePadre: string | null; senzaSotto: string | null; tipi: string[] } | null>(null)
  const [V, setV] = useState({ x: -10, y: -10, s: 2 })
  const [trascina, setTrascina] = useState<Trascina | null>(null)
  const svg = useRef<SVGSVGElement>(null), ultimo = useRef({ t: 0, x: 0, y: 0 })

  const fai = useCallback(async (nome: string, dati?: unknown) => {
    try { setP(await azione<ProgettoBM>(nome, dati, { attesa: 'zone-bm' })); return true } catch (e) { avvisa((e as Error).message); return false }
  }, [avvisa])
  useEffect(() => { azione<ProgettoBM>('mappe.progetto.leggi', null, { attesa: 'zone-bm' }).then(setP, (e) => avvisa(e.message)) }, [avvisa])
  // all'inizio la macrozona intera sta nello schermo, lasciando il posto al pannello
  useEffect(() => {
    const r = svg.current?.getBoundingClientRect(); if (!p || !r || V.s !== 2) return
    const largo = r.width > 720 ? r.width - 370 : r.width, alto = r.width > 720 ? r.height - 60 : r.height * .55
    const s = Math.min(largo / (p.macro.larghezza + 20), alto / (p.macro.altezza + 20))
    setV({ s, x: -10 - (largo / s - p.macro.larghezza - 20) / 2, y: -50 / s })
  }, [p, V.s])

  const mondo = (ev: { clientX: number; clientY: number }): PuntoM => { const r = svg.current!.getBoundingClientRect(); return [V.x + (ev.clientX - r.left) / V.s, V.y + (ev.clientY - r.top) / V.s] }
  const usa = (a: Attrezzo) => { setAttrezzo(a); setDisegno([]); if (a !== 'posa') setFantasma(null) }
  const scegli = (s: Scelta, sch?: Scheda) => { setSel(s); if (sch) setScheda(sch) }

  const chiudiDisegno = async (chiuso: boolean) => {
    const pts = disegno; setDisegno([])
    if (attrezzo === 'zona') {
      if (pts.length < 3) return avvisa('Servono almeno 3 punti')
      try { const t = await azione<{ nomePadre: string | null; senzaSotto: string | null; tipi: string[] }>('mappe.zona.tipi', { punti: pts }); setSceltaTipo({ punti: pts, ...t }) } catch (e) { avvisa((e as Error).message) }
    } else if (attrezzo === 'strada') { if (await fai('mappe.strada.disegna', { punti: pts })) { usa('scegli'); avvisa('Strada tua: le case si rimettono lungo di lei') } }
    else if (attrezzo === 'acqua') { if (await fai('mappe.acqua.disegna', { punti: pts, tipo: tipoAcqua })) { usa('scegli'); scegli(null, 'acque') } }
    else if (attrezzo === 'muro') { if (await fai('mappe.muro.disegna', { punti: pts, chiuso, materiale })) { usa('scegli'); scegli(null, 'mura'); avvisa('Muro posato: le porte si aprono dove passano le strade') } }
  }
  const areaChiusa = attrezzo === 'zona' || attrezzo === 'muro' || (attrezzo === 'acqua' && (tipoAcqua === 'lago' || tipoAcqua === 'stagno'))

  const giu = (ev: React.PointerEvent<SVGSVGElement>) => {
    if (ev.button !== 0 || !p) return
    const q = mondo(ev), el = (ev.target as Element).closest('[data-k]') as HTMLElement | null, k = el?.dataset.k, id = el?.dataset.id ?? ''
    const ora = performance.now(), doppio = ora - ultimo.current.t < 350 && Math.hypot(ev.clientX - ultimo.current.x, ev.clientY - ultimo.current.y) < 8
    ultimo.current = { t: ora, x: ev.clientX, y: ev.clientY }
    if (['zona', 'strada', 'acqua', 'muro'].includes(attrezzo)) {
      if (doppio) return void chiudiDisegno(false)
      if (areaChiusa && disegno.length > 2 && Math.hypot(disegno[0][0] - q[0], disegno[0][1] - q[1]) * V.s < 12) return void chiudiDisegno(true)
      return setDisegno([...disegno, q])
    }
    if (attrezzo === 'posa' && fantasma) { void fai('mappe.isola.posa', { preset: fantasma.preset, x: q[0], y: q[1], angolo: fantasma.angolo }).then((ok) => { if (ok) avvisa('Isola posata: i raccordi la collegano alle strade') }); return usa('scegli') }
    if (attrezzo === 'porta') { if (k !== 'muro') return avvisa('Clic proprio sul muro'); return void fai('mappe.muro.porta', { muro: id, punto: q, tipo: tipoPorta }) }
    if (attrezzo === 'gomma') {
      const togli: Record<string, string> = { ed: 'mappe.edificio.togli', isola: 'mappe.isola.togli', strada: 'mappe.strada.togli', acqua: 'mappe.acqua.togli', muro: 'mappe.muro.togli', zona: 'mappe.zona.togli' }
      if (k && togli[k]) { setSel(null); void fai(togli[k], { id }) }
      return
    }
    svg.current!.setPointerCapture(ev.pointerId)
    if ((k === 'vertice' || k === 'mezzo') && sel && sel.t !== 'ed' && sel.t !== 'isola') {
      const obj = sel.t === 'zona' ? p.zone.find((z) => z.id === sel.id)?.punti : sel.t === 'strada' ? p.strade.find((s) => s.id === sel.id)?.maniglie : sel.t === 'acqua' ? p.acque.find((a) => a.id === sel.id)?.maniglie : p.muri.find((m) => m.id === sel.id)?.maniglie
      if (!obj) return
      const punti = obj.map((x) => [...x] as PuntoM); let i = Number(el!.dataset.i)
      if (k === 'mezzo') { const a = punti[i], b = punti[(i + 1) % punti.length]; punti.splice(i + 1, 0, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]); i++ }
      else if (doppio && punti.length > (sel.t === 'zona' ? 3 : 2)) { punti.splice(i, 1); return void manda(sel.t, sel.id, punti) }
      return setTrascina({ t: 'punto', cosa: sel.t, id: sel.id, punti, i, mosso: k === 'mezzo' })
    }
    if (k === 'ed') { const e = p.edifici.find((x) => x.id === id)!; scegli({ t: 'ed', id }, 'edificio'); return setTrascina(e.isola ? { t: 'isola', id: e.isola, da: q, dx: 0, dy: 0, mosso: false } : { t: 'edificio', id, da: q, dx: 0, dy: 0, mosso: false }) }
    if (k === 'isola') { scegli({ t: 'isola', id }, 'quest'); return setTrascina({ t: 'isola', id, da: q, dx: 0, dy: 0, mosso: false }) }
    if (k === 'strada' || k === 'acqua' || k === 'muro') scegli({ t: k, id }, k === 'strada' ? 'zone' : k === 'acqua' ? 'acque' : 'mura')
    else if (k === 'zona') scegli({ t: 'zona', id }, 'zone')
    else setSel(null)
    setTrascina({ t: 'pan', cx: ev.clientX, cy: ev.clientY, x: V.x, y: V.y, mosso: false })
  }
  const muovi = (ev: React.PointerEvent<SVGSVGElement>) => {
    const q = mondo(ev); setMouse(q)
    if (!trascina) return
    if (trascina.t === 'pan') return setV({ ...V, x: trascina.x - (ev.clientX - trascina.cx) / V.s, y: trascina.y - (ev.clientY - trascina.cy) / V.s })
    if (trascina.t === 'punto') { const punti = trascina.punti.slice(); punti[trascina.i] = q; return setTrascina({ ...trascina, punti, mosso: true }) }
    setTrascina({ ...trascina, dx: q[0] - trascina.da[0], dy: q[1] - trascina.da[1], mosso: true })
  }
  const manda = (cosa: 'zona' | 'strada' | 'acqua' | 'muro', id: string, punti: PuntoM[]) =>
    void fai(`mappe.${cosa}.modifica`, cosa === 'zona' ? { id, punti } : { id, maniglie: punti })
  const su = () => {
    const d = trascina; setTrascina(null); if (!d || !d.mosso || !p) return
    if (d.t === 'punto') return manda(d.cosa, d.id, d.punti)
    if (d.t === 'edificio') { const e = p.edifici.find((x) => x.id === d.id)!; void fai('mappe.edificio.modifica', { id: d.id, x: e.x + d.dx, y: e.y + d.dy }).then((ok) => { if (ok) avvisa('Ora è tuo: 🎲 Rigenera non lo sposta') }) }
    if (d.t === 'isola') { const i = p.isole.find((x) => x.id === d.id)!; void fai('mappe.isola.sposta', { id: d.id, x: i.x + d.dx, y: i.y + d.dy }) }
  }
  const rotella = (ev: React.WheelEvent<SVGSVGElement>) => {
    const q = mondo(ev), s = Math.max(.6, Math.min(14, V.s * Math.exp(-ev.deltaY * .0015))), r = svg.current!.getBoundingClientRect()
    setV({ s, x: q[0] - (ev.clientX - r.left) / s, y: q[1] - (ev.clientY - r.top) / s })
  }
  const zoom = (f: number) => { const r = svg.current!.getBoundingClientRect(), c = mondo({ clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }), s = Math.max(.6, Math.min(14, V.s * f)); setV({ s, x: c[0] - r.width / 2 / s, y: c[1] - r.height / 2 / s }) }

  useEffect(() => {
    const tasto = (ev: KeyboardEvent) => {
      if ((ev.target as Element).matches('input,select,textarea')) return
      if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'z') { ev.preventDefault(); void fai('mappe.progetto.annulla'); return }
      if (ev.key === 'Escape') { setDisegno([]); setSceltaTipo(null); if (attrezzo !== 'scegli') usa('scegli'); else setSel(null) }
      if (ev.key === 'Enter' && disegno.length) void chiudiDisegno(false)
      if (ev.key.toLowerCase() === 'r' && p) {
        if (fantasma) return setFantasma({ ...fantasma, angolo: fantasma.angolo + Math.PI / 12 })
        const e = sel?.t === 'ed' ? p.edifici.find((x) => x.id === sel.id) : null
        if (e && !e.isola) return void fai('mappe.edificio.modifica', { id: e.id, angolo: e.angolo + Math.PI / 12 })
        const is = sel?.t === 'isola' ? p.isole.find((x) => x.id === sel.id) : e?.isola ? p.isole.find((x) => x.id === e.isola) : null
        if (is) void fai('mappe.isola.sposta', { id: is.id, angolo: is.angolo + Math.PI / 12 })
      }
      if ((ev.key === 'Delete' || ev.key === 'Backspace') && sel) {
        const togli: Record<string, string> = { ed: 'mappe.edificio.togli', isola: 'mappe.isola.togli', strada: 'mappe.strada.togli', acqua: 'mappe.acqua.togli', muro: 'mappe.muro.togli', zona: 'mappe.zona.togli' }
        setSel(null); void fai(togli[sel.t], { id: sel.id })
      }
    }
    addEventListener('keydown', tasto); return () => removeEventListener('keydown', tasto)
  })

  // la sezione Dungeon: stessa pagina, strumenti propri per i sotterranei (Nico 17/12)
  if (sezione === 'dungeon') return <EditorDungeon avvisa={avvisa} esci={() => setSezione('zona')} />
  if (!p) return <div className="zb" />
  const tipo = (id: string) => p.tipi.find((t) => t.id === id)!
  const tetto = (id: string) => p.tetti.find((t) => t.id === id)?.colore ?? '#999' // scena
  const colMat = (id: string) => p.materiali.find((m) => m.id === id)?.colore ?? '#888' // scena
  const k = 1 / V.s
  // anteprima locale di quello che si trascina (il programma rifà tutto al rilascio)
  const puntiDi = (cosa: string, id: string, base: PuntoM[]) => trascina?.t === 'punto' && trascina.cosa === cosa && trascina.id === id ? trascina.punti : base
  const spost = (t: 'edificio' | 'isola', id: string) => trascina?.t === t && trascina.id === id ? [trascina.dx, trascina.dy] : [0, 0]
  const selZona = sel?.t === 'zona' ? p.zone.find((z) => z.id === sel.id) : null
  const maniglie: PuntoM[] | null = sel?.t === 'zona' ? puntiDi('zona', sel.id, selZona?.punti ?? []) : sel?.t === 'strada' ? puntiDi('strada', sel.id, p.strade.find((s) => s.id === sel.id)?.maniglie ?? [])
    : sel?.t === 'acqua' ? puntiDi('acqua', sel.id, p.acque.find((a) => a.id === sel.id)?.maniglie ?? []) : sel?.t === 'muro' ? puntiDi('muro', sel.id, p.muri.find((m) => m.id === sel.id)?.maniglie ?? []) : null
  const anello = sel?.t === 'zona' || (sel?.t === 'acqua' && p.acque.find((a) => a.id === sel.id)?.area) || (sel?.t === 'muro' && p.muri.find((m) => m.id === sel.id)?.chiuso)
  const isolaFantasma = fantasma && p.isole.find((i) => i.preset === fantasma.preset)

  return <div className="zb">
    <Guida chiave="zone-bm">
      <div className="zb-attrezzi" role="toolbar" aria-label="Attrezzi">
        <Nota n={1} titolo="Attrezzi">Disegna zone (dentro un'altra diventano sotto-zone), strade tue, acque e mura. Porta apre una porta nel muro; Gomma toglie. Ctrl+Z annulla, Esc lascia, R gira.</Nota>
        {ATTREZZI.map(([a, nome, aiuto]) => <button key={a} type="button" aria-pressed={attrezzo === a} title={aiuto} onClick={() => usa(a)}>{nome}</button>)}
        {attrezzo === 'acqua' && <select aria-label="Che acqua" value={tipoAcqua} onChange={(e) => setTipoAcqua(e.target.value)}>{['fiume', 'ruscello', 'canale', 'lago', 'stagno'].map((t) => <option key={t}>{t}</option>)}</select>}
        {attrezzo === 'muro' && <select aria-label="Materiale" value={materiale} onChange={(e) => setMateriale(e.target.value)}>{p.materiali.map((m) => <option key={m.id} value={m.id}>{m.nome}</option>)}</select>}
        {attrezzo === 'porta' && <select aria-label="Tipo di porta" value={tipoPorta} onChange={(e) => setTipoPorta(e.target.value)}>{p.porte.map((t) => <option key={t}>{t}</option>)}</select>}
        <span className="zb-sep" />
        <button type="button" title="Apri la sezione dei dungeon: i sotterranei con i loro strumenti" onClick={() => setSezione('dungeon')}>Dungeon ↓</button>
        <span className="zb-sep" />
        <button type="button" disabled={!p.annullabili} onClick={() => void fai('mappe.progetto.annulla')} title="Annulla (Ctrl+Z)">↶</button>
        <button type="button" onClick={() => zoom(1.3)} aria-label="Avvicina">＋</button><button type="button" onClick={() => zoom(1 / 1.3)} aria-label="Allontana">－</button>
      </div>
      <span className="zb-nota-mappa"><Nota n={2} titolo="La mappa">Le zone si scelgono col clic; trascina i pallini per cambiarne il contorno (doppio clic ne toglie uno, quelli piccoli ne aggiungono). Trascina un edificio per farlo tuo: 🎲 Rigenera non lo sposta più.</Nota></span>
      {disegno.length > 0 && <p className="zb-suggerimento">{areaChiusa ? 'Clic sul primo punto per chiudere' : 'Doppio clic o Invio per finire'} · Esc per lasciare</p>}
      <svg ref={svg} className={`zb-mappa ${attrezzo}`} onPointerDown={giu} onPointerMove={muovi} onPointerUp={su} onPointerLeave={() => setMouse(null)} onWheel={rotella}>
        <g transform={`scale(${V.s}) translate(${-V.x} ${-V.y})`}>
          <rect x={0} y={0} width={p.macro.larghezza} height={p.macro.altezza} fill="#cfd9a8" />{/* scena */}
          {p.zone.map((z) => <path key={z.id} data-k="zona" data-id={z.id} d={P(puntiDi('zona', z.id, z.punti)) + 'Z'} fill={tipo(z.tipo).colore} fillOpacity={.28} stroke={tipo(z.tipo).colore} strokeWidth={sel?.id === z.id ? 2.4 * k : 1.2 * k} />)}
          <defs>{p.zone.filter((z) => z.trama !== null).map((z) => <pattern key={z.id} id={`solchi-${z.id}`} width={4} height={4} patternUnits="userSpaceOnUse" patternTransform={`rotate(${z.trama})`}><line x1={0} y1={0} x2={0} y2={4} stroke="#9c8a3a" strokeWidth={.6} strokeOpacity={.5} /></pattern>)}</defs>{/* scena */}
          {p.zone.filter((z) => z.trama !== null).map((z) => <path key={'s' + z.id} d={P(puntiDi('zona', z.id, z.punti)) + 'Z'} fill={`url(#solchi-${z.id})`} pointerEvents="none" />)}
          {p.acque.map((a) => a.area
            ? <path key={a.id} data-k="acqua" data-id={a.id} d={P(a.punti) + 'Z'} fill="#8cb8d4" stroke="#6f9fbf" strokeWidth={1.5} /> /* scena */
            : <g key={a.id} data-k="acqua" data-id={a.id}><path d={P(a.punti)} fill="none" stroke="#6f9fbf" strokeWidth={a.larghezza} strokeLinecap="round" strokeLinejoin="round" /><path d={P(a.punti)} fill="none" stroke="#8cb8d4" strokeWidth={Math.max(1, a.larghezza - 4)} strokeLinecap="round" strokeLinejoin="round" /></g>)} /* scena */
          {p.muri.filter((m) => m.fossato).map((m) => <path key={m.id} d={P(m.fossato!)} fill="none" stroke="#7fa9c4" strokeWidth={4} strokeLinejoin="round" />)}{/* scena */}
          {p.strade.map((s) => <path key={s.id} d={P(s.punti)} fill="none" stroke={s.tipo === 'sentiero' ? '#9c8a62' : '#8f7b5a'} strokeWidth={s.larghezza + 1.2} strokeLinecap="round" strokeLinejoin="round" />)}{/* scena */}
          {p.strade.map((s) => <path key={s.id} d={P(s.punti)} fill="none" stroke={s.tipo === 'sentiero' ? '#c8b98f' : s.tipo === 'maestra' ? '#d9c9a3' : '#d3c19a'} strokeWidth={s.larghezza} strokeLinecap="round" strokeLinejoin="round" />)}{/* scena */}
          {p.strade.flatMap((s) => s.ponti.map((t, i) => <g key={s.id + i}><path d={P(t)} fill="none" stroke="#7a5a3a" strokeWidth={s.larghezza + 2.4} /><path d={P(t)} fill="none" stroke="#b08a5c" strokeWidth={s.larghezza} strokeDasharray="1 .5" /></g>))}{/* scena */}
          {p.strade.map((s) => <path key={s.id} data-k="strada" data-id={s.id} d={P(s.punti)} fill="none" stroke={sel?.id === s.id ? '#e08a2c' : 'transparent'} strokeOpacity={.6} strokeWidth={Math.max(s.larghezza, 10 * k)} />)}{/* scena */}
          {p.natura.map((n, i) => <circle key={i} cx={n.x} cy={n.y} r={n.r} fill={NATURA[n.tipo] ?? '#5a8a4a'} fillOpacity={n.tipo === 'albero' ? .9 : .75} />)}{/* scena */}
          {p.muri.map((m) => { const pts = puntiDi('muro', m.id, m.punti); return <g key={m.id}>
            <path data-k="muro" data-id={m.id} d={P(pts)} fill="none" stroke={colMat(m.materiale)} strokeWidth={Math.max(m.spessore, 1.2 * k)} strokeLinejoin="round" strokeDasharray={m.materiale === 'palizzata' ? '1 .4' : undefined} />
            {sel?.id === m.id && <path d={P(pts)} fill="none" stroke="#e08a2c" strokeWidth={m.spessore + 3} strokeOpacity={.35} />}{/* scena */}
            {m.porte.map((q, i) => <rect key={i} x={-q.larghezza / 2} y={-(m.spessore + 1) / 2} width={q.larghezza} height={m.spessore + 1} transform={`translate(${q.x} ${q.y}) rotate(${q.angolo * 180 / Math.PI})`} fill={q.tipo === 'postierla' ? '#6b4a2b' : '#8a5a2e'} stroke="#3d2b1a" strokeWidth={.4}><title>{q.tipo}</title></rect>)}{/* scena */}
            {m.torri.map((t, i) => t.tipo === 'quadre' || t.tipo === 'bastioni'
              ? <rect key={i} x={t.x - t.r} y={t.y - t.r} width={t.r * 2} height={t.r * 2} transform={t.tipo === 'bastioni' ? `rotate(45 ${t.x} ${t.y})` : undefined} fill={colMat(m.materiale)} stroke="#3a352e" strokeWidth={.5} /> /* scena */
              : <circle key={i} cx={t.x} cy={t.y} r={t.r} fill={colMat(m.materiale)} stroke="#3a352e" strokeWidth={.5} />)} /* scena */
          </g> })}
          {p.isole.filter((i) => i.posata).map((i) => { const [dx, dy] = spost('isola', i.id); return <g key={i.id} transform={`translate(${i.x + dx} ${i.y + dy}) rotate(${i.angolo * 180 / Math.PI})`}>
            <rect data-k="isola" data-id={i.id} x={-i.larghezza / 2} y={-i.profondita / 2} width={i.larghezza} height={i.profondita} fill="#1d3f73" fillOpacity={.08} stroke="#1d3f73" strokeWidth={sel?.id === i.id ? 1 : .6} strokeDasharray="2 1" />{/* scena */}
            {i.innesti.map(([x, y], n) => <circle key={n} cx={x} cy={y} r={1.3} fill="#1d3f73" />)}{/* scena */}
          </g> })}
          {p.edifici.map((e) => { const [dx, dy] = e.isola ? spost('isola', e.isola) : spost('edificio', e.id); return <rect key={e.id} data-k="ed" data-id={e.id} x={-e.fronte / 2} y={-e.profondita / 2} width={e.fronte} height={e.profondita}
            transform={`translate(${e.x + dx} ${e.y + dy}) rotate(${e.angolo * 180 / Math.PI})`} fill={tetto(e.tetto)} stroke={sel?.id === e.id ? '#e08a2c' : e.origine === 'tuo' ? '#d9822b' : e.origine === 'isola' ? '#1d3f73' : '#4a3a2a'} strokeWidth={sel?.id === e.id ? 1.2 : e.origine === 'auto' ? .35 : .8} /> })}{/* scena */}
          {p.zone.map((z) => { const xs = z.punti.map((q) => q[0]), y = Math.min(...z.punti.map((q) => q[1])); return <text key={z.id} className="zb-etichetta" x={(Math.min(...xs) + Math.max(...xs)) / 2} y={y + (z.padre ? 9 : 6) * k} fontSize={11 * k} textAnchor="middle">{z.nome}</text> })}
          {maniglie && <g>
            {maniglie.map((q, i) => i < maniglie.length - (anello ? 0 : 1) && <circle key={'m' + i} data-k="mezzo" data-i={i} cx={(q[0] + maniglie[(i + 1) % maniglie.length][0]) / 2} cy={(q[1] + maniglie[(i + 1) % maniglie.length][1]) / 2} r={3.5 * k} fill="#fff" stroke="#e08a2c" strokeWidth={1 * k} />)}{/* scena */}
            {maniglie.map((q, i) => <circle key={'v' + i} data-k="vertice" data-i={i} cx={q[0]} cy={q[1]} r={6 * k} fill="#e08a2c" stroke="#fff" strokeWidth={1.5 * k} />)}{/* scena */}
          </g>}
          {disegno.length > 0 && <path d={P(mouse ? [...disegno, mouse] : disegno)} fill={areaChiusa ? 'rgba(224,138,44,.15)' : 'none'} stroke="#e08a2c" strokeWidth={2 * k} strokeDasharray={`${4 * k} ${3 * k}`} />}{/* scena */}
          {disegno.map((q, i) => <circle key={i} cx={q[0]} cy={q[1]} r={(i === 0 && areaChiusa ? 6 : 3.5) * k} fill={i === 0 && areaChiusa ? '#fff' : '#e08a2c'} stroke="#e08a2c" strokeWidth={1.5 * k} />)}{/* scena */}
          {fantasma && mouse && isolaFantasma && <rect x={-isolaFantasma.larghezza / 2} y={-isolaFantasma.profondita / 2} width={isolaFantasma.larghezza} height={isolaFantasma.profondita} transform={`translate(${mouse[0]} ${mouse[1]}) rotate(${fantasma.angolo * 180 / Math.PI})`} fill="#1d3f73" fillOpacity={.2} stroke="#1d3f73" strokeDasharray="2 1" pointerEvents="none" />}{/* scena */}
        </g>
      </svg>
      <Pannello p={p} sel={sel} scegli={scegli} scheda={scheda} setScheda={setScheda} fai={fai} avvisa={avvisa}
        posa={(preset) => { setFantasma({ preset, angolo: 0 }); setAttrezzo('posa'); avvisa('Muovi sulla mappa e clicca per posare (R gira)') }}
        inquadra={(pts) => { const r = svg.current!.getBoundingClientRect(), xs = pts.map((q) => q[0]), ys = pts.map((q) => q[1]), largo = r.width > 720 ? r.width - 370 : r.width, alto = r.width > 720 ? r.height - 60 : r.height * .5
          const s = Math.max(.6, Math.min(14, Math.min(largo / (Math.max(...xs) - Math.min(...xs) + 30), alto / (Math.max(...ys) - Math.min(...ys) + 30))))
          setV({ s, x: (Math.min(...xs) + Math.max(...xs)) / 2 - largo / 2 / s, y: (Math.min(...ys) + Math.max(...ys)) / 2 - (alto / 2 + 50) / s }) }} />
      {sceltaTipo && <div className="zb-scelta" role="dialog" aria-label="Che zona è?">
        <h3>{sceltaTipo.nomePadre ? `Sotto-zona di ${sceltaTipo.nomePadre}` : 'Che zona è?'}</h3>
        {sceltaTipo.senzaSotto && <p className="ng-tenue">{sceltaTipo.senzaSotto} non ha sotto-zone: la disegno come zona a sé.</p>}
        <div className="zb-tipi">{sceltaTipo.tipi.map((t) => <button key={t} type="button" onClick={() => { const pts = sceltaTipo.punti; setSceltaTipo(null); void fai('mappe.zona.crea', { punti: pts, tipo: t }).then((ok) => { if (ok) { usa('scegli'); setScheda('zone'); avvisa(sceltaTipo.nomePadre ? 'Sotto-zona creata: la madre si è rifatta attorno' : 'Zona creata e riempita') } }) }}>
          <i className="zb-campione" style={{ background: tipo(t).colore }} />{tipo(t).nome}</button>)}</div>
        <button type="button" onClick={() => setSceltaTipo(null)}>Lascia perdere</button>
      </div>}
    </Guida>
  </div>
}
