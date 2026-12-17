// LA SEZIONE DUNGEON dell'editor delle BM unificate (Officina › Zona › Dungeon ↓; Nico 17/12: non una pagina a parte; distretto Mappe, cantiere Zona (sezione Dungeon), passi F19-F22; demo approvata da Nico il
// 17/12/2026). Il tipo e le voci a matrioska fanno nascere il dungeon da solo (regola D30: programma, grafo, forme,
// porte, acqua e luci, arredo); il master disegna stanze, collega, cambia porte e toglie, e Rigenera tiene il suo.
// Più livelli con la scala allineata, ingresso dall'editor di zone, richieste della quest sempre in vista.
// La pagina disegna e manda azioni: tutto il resto lo fa il programma.

import { useCallback, useEffect, useRef, useState } from 'react'
import { azione } from '../server.ts'
import { Guida, Nota } from '../Guida.tsx'
import { scorciatoie, scrivendo } from '../kit/indice.ts'
import { PannelloDungeon, type SchedaD } from './PannelloDungeon.tsx'
import type { DungeonBM, PassaggioD, PortaD, StanzaD } from '../../../condiviso/dungeon.ts'
import type { PuntoM } from '../../../condiviso/tipi.ts'

type Attrezzo = 'scegli' | 'stanza' | 'grotta' | 'collega' | 'porta' | 'gomma'
type Vista = 'master' | 'giocatori' | 'grafo'
const ATTREZZI: [Attrezzo, string, string][] = [
  ['scegli', 'Scegli', 'Scegli una stanza, trascinala per spostarla (diventa tua)'], ['stanza', 'Stanza', 'Trascina un rettangolo: una stanza tua, collegata alla più vicina'],
  ['grotta', 'Grotta', 'Trascina: una grotta tua, unita da una strozzatura'], ['collega', 'Collega', 'Clic su due stanze: un passaggio tuo'],
  ['porta', 'Porta', 'Clic su un passaggio: cambia la porta'], ['gomma', 'Gomma', 'Clic su una stanza o un passaggio per toglierlo'],
]
const COLORE_PORTA: Record<PortaD, string> = { varco: 'transparent', arco: '#8a7a5a', porta: '#8a5a2e', chiusa: '#5a2e12', cancello: '#555', segreta: '#7a3fa0', crollo: '#6b6258', strozzatura: 'transparent' } // scena
const ARREDO: Record<string, string> = { altare: '#b9a77a', sarcofagi: '#8f8a80', colonne: '#7a7570', tesoro: '#d9b43a', fuoco: '#d9662b', cerchio: '#a03a3a', ossa: '#e8e1cf', giacigli: '#9a7a52', pozza: '#6f9fbf', casse: '#8a5a2e', botti: '#7a4a22', torcia: '#f0a030', statue: '#a8a39a', macerie: '#7d756a', ragnatele: '#d8d8d8', funghi: '#8a6aa0', loculi: '#6b665e', celle: '#4a4540', tavolo: '#8a6a42', scale: '#5a554e', grate: '#4a4a4a', travi: '#6b4a2b', carrello: '#5a4a3a' } // scena
const P = (pts: PuntoM[]) => 'M' + pts.map((p) => `${p[0]} ${p[1]}`).join('L')
type Trascina = { t: 'pan'; cx: number; cy: number; x: number; y: number } | { t: 'sposta'; s: StanzaD; da: PuntoM; dx: number; dy: number; mosso: boolean } | { t: 'nuova'; da: PuntoM; a: PuntoM }

export function EditorDungeon({ avvisa, esci }: { avvisa: (t: string) => void; esci: () => void }) {
  const [d, setD] = useState<DungeonBM | null>(null)
  const [sel, setSel] = useState<number | null>(null)
  const [scheda, setScheda] = useState<SchedaD>('dungeon')
  const [attrezzo, setAttrezzo] = useState<Attrezzo>('scegli')
  const [vista, setVista] = useState<Vista>('master')
  const [da, setDa] = useState<number | null>(null)
  const [V, setV] = useState({ x: -2, y: -2, s: 0 })
  const [trascina, setTrascina] = useState<Trascina | null>(null)
  const svg = useRef<SVGSVGElement>(null)

  const fai = useCallback(async (nome: string, dati?: unknown) => {
    try { setD(await azione<DungeonBM>(nome, dati, { attesa: 'dungeon' })); return true } catch (e) { avvisa((e as Error).message); return false }
  }, [avvisa])
  useEffect(() => { void fai('mappe.dungeon.leggi') }, [fai])
  // all'inizio il livello intero sta nello schermo, lasciando il posto al pannello
  const rientra = useCallback(() => {
    const r = svg.current?.getBoundingClientRect(); if (!d || !r) return
    const largo = r.width > 720 ? r.width - 380 : r.width, alto = r.width > 720 ? r.height - 70 : r.height * .5
    const s = Math.min(largo / (d.larghezza + 4), alto / (d.altezza + 4))
    setV({ s, x: -2 - (largo / s - d.larghezza - 4) / 2, y: -2 - 54 / s })
  }, [d])
  useEffect(() => { if (d && !V.s) rientra() }, [d, V.s, rientra])
  useEffect(() => scorciatoie({
    '$mod+KeyZ': (e) => { if (scrivendo(e)) return; e.preventDefault(); void fai('mappe.dungeon.annulla') },
    Escape: () => { setDa(null); if (attrezzo !== 'scegli') setAttrezzo('scegli'); else setSel(null) },
    Delete: (e) => { if (!scrivendo(e) && sel != null) { setSel(null); void fai('mappe.dungeon.stanza.togli', { id: sel }) } },
  }), [fai, attrezzo, sel])

  const mondo = (ev: { clientX: number; clientY: number }): PuntoM => { const r = svg.current!.getBoundingClientRect(); return [V.x + (ev.clientX - r.left) / V.s, V.y + (ev.clientY - r.top) / V.s] }
  const usa = (a: Attrezzo) => { setAttrezzo(a); setDa(null); if (vista === 'grafo') setVista('master') }
  const scegli = (id: number | null) => { setSel(id); if (id != null) setScheda('stanza') }

  const giu = (ev: React.PointerEvent<SVGSVGElement>) => {
    if (ev.button !== 0 || !d) return
    const q = mondo(ev), el = (ev.target as Element).closest('[data-k]') as HTMLElement | null, k = el?.dataset.k
    const s = k === 'stanza' ? d.stanze.find((x) => x.id === Number(el!.dataset.id)) : undefined
    const g = k === 'passaggio' ? d.passaggi.find((x) => x.a === Number(el!.dataset.a) && x.b === Number(el!.dataset.b)) : undefined
    if (vista === 'grafo') { if (s) scegli(s.id); return }
    if (attrezzo === 'collega') {
      if (!s) return
      if (da == null) { setDa(s.id); return avvisa('Ora la seconda stanza') }
      const a = da; setDa(null); if (a !== s.id) void fai('mappe.dungeon.passaggio.crea', { a, b: s.id }).then((ok) => { if (ok) avvisa('Passaggio aggiunto: «Porta» per cambiarlo') })
      return
    }
    if (attrezzo === 'porta') { if (!g) return avvisa('Clic proprio su un passaggio'); return void fai('mappe.dungeon.passaggio.modifica', { a: g.a, b: g.b, porta: 'prossima' }) }
    if (attrezzo === 'gomma') {
      if (s) { if (sel === s.id) setSel(null); return void fai('mappe.dungeon.stanza.togli', { id: s.id }) }
      if (g) void fai('mappe.dungeon.passaggio.togli', { a: g.a, b: g.b })
      return
    }
    svg.current!.setPointerCapture(ev.pointerId)
    if (attrezzo === 'stanza' || attrezzo === 'grotta') return setTrascina({ t: 'nuova', da: q, a: q })
    if (s) { scegli(s.id); return setTrascina({ t: 'sposta', s, da: q, dx: 0, dy: 0, mosso: false }) }
    setTrascina({ t: 'pan', cx: ev.clientX, cy: ev.clientY, x: V.x, y: V.y })
  }
  const muovi = (ev: React.PointerEvent<SVGSVGElement>) => {
    if (!trascina) return
    if (trascina.t === 'pan') return setV({ ...V, x: trascina.x - (ev.clientX - trascina.cx) / V.s, y: trascina.y - (ev.clientY - trascina.cy) / V.s })
    const q = mondo(ev)
    if (trascina.t === 'nuova') return setTrascina({ ...trascina, a: q })
    setTrascina({ ...trascina, dx: Math.round(q[0] - trascina.da[0]), dy: Math.round(q[1] - trascina.da[1]), mosso: true })
  }
  const su = () => {
    const t = trascina; setTrascina(null); if (!t) return
    if (t.t === 'sposta' && t.mosso && (t.dx || t.dy)) void fai('mappe.dungeon.stanza.sposta', { id: t.s.id, x: t.s.x + t.dx, y: t.s.y + t.dy })
    if (t.t === 'nuova') {
      const x = Math.round(Math.min(t.da[0], t.a[0])), y = Math.round(Math.min(t.da[1], t.a[1])), w = Math.round(Math.abs(t.a[0] - t.da[0])), h = Math.round(Math.abs(t.a[1] - t.da[1]))
      void fai('mappe.dungeon.stanza.crea', { x, y, w, h, grotta: attrezzo === 'grotta' }).then((ok) => { if (ok) { setAttrezzo('scegli'); setScheda('stanza'); avvisa('Stanza tua, collegata alla più vicina') } })
    }
  }
  const rotella = (ev: React.WheelEvent<SVGSVGElement>) => {
    const q = mondo(ev), s = Math.max(4, Math.min(80, V.s * Math.exp(-ev.deltaY * .0015))), r = svg.current!.getBoundingClientRect()
    setV({ s, x: q[0] - (ev.clientX - r.left) / s, y: q[1] - (ev.clientY - r.top) / s })
  }

  if (!d) return <div className="dg" />
  const k = 1 / (V.s || 1), giocatori = vista === 'giocatori'
  const spost = (s: StanzaD) => trascina?.t === 'sposta' && trascina.s.id === s.id ? [trascina.dx, trascina.dy] : [0, 0]
  const nuova = trascina?.t === 'nuova' ? trascina : null
  const visibile = (s: StanzaD) => !giocatori || !s.segreta
  const passa = (g: PassaggioD) => !giocatori || g.porta !== 'segreta'
  const forma = (s: StanzaD, extra: Record<string, unknown>) => s.contorno ? <path d={P(s.contorno) + 'Z'} {...extra} /> : <rect x={s.x} y={s.y} width={s.w} height={s.h} {...extra} />

  return <div className="dg">
    <Guida chiave="dungeon">
      <div className="dg-barre">
      <div className="dg-attrezzi" role="toolbar" aria-label="Attrezzi">
        <button type="button" title="Torna alla zona di sopra" onClick={esci}>← Zona</button>
        <span className="zb-sep" />
        <Nota n={1} titolo="Attrezzi">Stanza e Grotta: trascina un rettangolo. Collega: due stanze. Porta: clic su un passaggio per cambiarla. Gomma toglie. Ctrl+Z annulla, Esc lascia, Canc toglie la stanza scelta.</Nota>
        {ATTREZZI.map(([a, nome, aiuto]) => <button key={a} type="button" aria-pressed={attrezzo === a} title={aiuto} onClick={() => usa(a)}>{nome}</button>)}
        <span className="zb-sep" />
        {(['master', 'giocatori', 'grafo'] as Vista[]).map((v) => <button key={v} type="button" aria-pressed={vista === v} onClick={() => setVista(v)}>{v === 'master' ? 'Master' : v === 'giocatori' ? 'Giocatori' : 'Grafo'}</button>)}
        <span className="zb-sep" />
        <button type="button" disabled={!d.annullabili} onClick={() => void fai('mappe.dungeon.annulla')} title="Annulla (Ctrl+Z)">↶</button>
        <button type="button" onClick={rientra} title="Tutto il livello nello schermo">⤢</button>
      </div>
      <nav className="dg-livelli" aria-label="Livelli">
        {d.livelli.map((l, i) => <button key={i} type="button" aria-pressed={i === d.livello} onClick={() => { setSel(null); void fai('mappe.dungeon.leggi', { livello: i }) }}>{i + 1} · {l.nome}</button>)}
        <button type="button" title="Aggiungi un livello sotto" onClick={() => { setSel(null); void fai('mappe.dungeon.livello.aggiungi').then((ok) => { if (ok) avvisa('Livello nuovo: la scala arriva sotto quella di sopra') }) }}>＋ Livello</button>
      </nav>
      </div>
      <span className="zb-nota-mappa"><Nota n={2} titolo="La mappa">Le stanze ✋ tue restano ferme quando rigeneri. Blu = giro (percorso alternativo), viola = porta segreta, ★ = richiesta della quest. Nella vista Giocatori spariscono le cose segrete.</Nota></span>
      {attrezzo === 'collega' && da != null && <p className="zb-suggerimento">Ora la seconda stanza · Esc per lasciare</p>}
      <svg ref={svg} className={`dg-mappa ${attrezzo}`} onPointerDown={giu} onPointerMove={muovi} onPointerUp={su} onWheel={rotella}>
        <defs><pattern id="dg-griglia" width={1} height={1} patternUnits="userSpaceOnUse"><path d="M1 0H0V1" fill="none" stroke="#000" strokeOpacity={.07} strokeWidth={.04} /></pattern></defs>{/* scena */}
        <g transform={`scale(${V.s || 1}) translate(${-V.x} ${-V.y})`}>
          <rect x={0} y={0} width={d.larghezza} height={d.altezza} fill="#3a352f" />{/* scena */}
          {vista === 'grafo' ? <>
            {d.passaggi.map((g) => { const a = d.stanze.find((s) => s.id === g.a)!, b = d.stanze.find((s) => s.id === g.b)!; return <line key={`${g.a}-${g.b}`} x1={a.x + a.w / 2} y1={a.y + a.h / 2} x2={b.x + b.w / 2} y2={b.y + b.h / 2} stroke={g.porta === 'segreta' ? '#b07ad0' : g.giro ? '#6aa0e0' : '#cfc6b4'} strokeWidth={.3} strokeDasharray={g.porta === 'segreta' ? '.6 .4' : undefined} /> })}{/* scena */}
            {d.stanze.map((s) => <g key={s.id} data-k="stanza" data-id={s.id}><circle cx={s.x + s.w / 2} cy={s.y + s.h / 2} r={s.importante ? 1.6 : 1.1} fill={s.richiesta ? '#e0b030' : s.radice ? '#6ac07a' : s.importante ? '#d08a4a' : '#e8e1cf'} stroke={sel === s.id ? '#e08a2c' : '#222'} strokeWidth={.2} />{/* scena */}
              <text className="dg-num" x={s.x + s.w / 2} y={s.y + s.h / 2 + .4} fontSize={1.1} textAnchor="middle">{s.num}</text></g>)}
            <text className="dg-grafo" x={d.larghezza / 2} y={d.altezza + 1.6} fontSize={1.1} textAnchor="middle">{d.stanze.length} stanze · {d.grafo.ciechi} in fondo a un ramo · {d.grafo.giri} giri · stanza più lontana a {d.grafo.massima} passaggi</text>
          </> : <>
            {d.passaggi.filter(passa).map((g) => <g key={`${g.a}-${g.b}`}>
              <path d={P(g.percorso)} fill="none" stroke={g.canale ? '#5f8fb0' : '#d9d0bd'} strokeWidth={g.largo + (g.canale ? .6 : 0)} strokeLinejoin="round" />{/* scena */}
              {g.giro && !giocatori && <path d={P(g.percorso)} fill="none" stroke="#6aa0e0" strokeWidth={.15} strokeOpacity={.8} />}{/* scena */}
              <path data-k="passaggio" data-a={g.a} data-b={g.b} d={P(g.percorso)} fill="none" stroke="transparent" strokeWidth={Math.max(1.2, 10 * k)} />
              {COLORE_PORTA[g.porta] !== 'transparent' && <rect x={-.55} y={-.18} width={1.1} height={.36} transform={`translate(${g.uscita.x} ${g.uscita.y}) rotate(${g.uscita.angolo + 90})`} fill={COLORE_PORTA[g.porta]} pointerEvents="none"><title>{d.vocabolario.porte.find((p) => p.id === g.porta)?.nome}</title></rect>}
              {g.trappolaIn && !giocatori && <text x={g.trappolaIn[0]} y={g.trappolaIn[1] + .35} fontSize={.9} textAnchor="middle" pointerEvents="none"><title>Trappola: {g.trappola}</title>⚠</text>}
            </g>)}
            {d.stanze.filter(visibile).map((s) => { const [dx, dy] = spost(s); return <g key={s.id} transform={`translate(${dx} ${dy})`}>
              {forma(s, { 'data-k': 'stanza', 'data-id': s.id, fill: s.acqua ? '#c9d6d8' : '#e9e1cf', stroke: sel === s.id ? '#e08a2c' : s.tua ? '#d9822b' : s.segreta ? '#7a3fa0' : '#1d1a16', strokeWidth: sel === s.id || s.tua ? .3 : .2, strokeDasharray: s.segreta ? '.6 .3' : undefined })}{/* scena */}
              {forma(s, { fill: 'url(#dg-griglia)', pointerEvents: 'none' })}
              {!giocatori && s.arredo.map((o, i) => o.r ? <circle key={i} cx={o.x} cy={o.y} r={o.r} fill={ARREDO[o.k] ?? '#888'} fillOpacity={.6} pointerEvents="none" /> /* scena */
                : <rect key={i} x={o.x - .35} y={o.y - .35} width={.7} height={.7} rx={o.k === 'torcia' || o.k === 'colonne' ? .35 : .08} fill={ARREDO[o.k] ?? '#888'} pointerEvents="none"><title>{o.k}</title></rect>)} /* scena */
              {s.luce && <circle cx={s.x + s.w / 2} cy={s.y + s.h / 2} r={Math.min(s.w, s.h) * .45} fill="#f0c060" fillOpacity={.12} pointerEvents="none" />}{/* scena */}
              {s.w >= 4 && <text className="dg-etichetta" x={s.x + s.w / 2} y={s.y + s.h - .6} fontSize={.8} textAnchor="middle">{s.num} · {s.nome || s.nomeFun}{s.richiesta ? ' ★' : ''}{s.scala === 'giu' ? ' ↓' : s.scala === 'su' ? ' ↑' : ''}</text>}
            </g> })}
          </>}
          {nuova && <rect x={Math.min(nuova.da[0], nuova.a[0])} y={Math.min(nuova.da[1], nuova.a[1])} width={Math.abs(nuova.a[0] - nuova.da[0])} height={Math.abs(nuova.a[1] - nuova.da[1])} fill="rgba(224,138,44,.15)" stroke="#e08a2c" strokeWidth={.2} strokeDasharray=".6 .4" pointerEvents="none" />}{/* scena */}
        </g>
      </svg>
      <PannelloDungeon d={d} sel={sel} scegli={scegli} scheda={scheda} setScheda={setScheda} fai={fai} avvisa={avvisa} />
    </Guida>
  </div>
}
