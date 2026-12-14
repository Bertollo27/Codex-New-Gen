// Il PANNELLO DI NAVIGAZIONE a sigillo: un cerchio di ceralacca nell'angolo in alto a sinistra, con al centro il
// bottone delle impostazioni. Aperto, lo stesso cerchio si ingrandisce: ogni giro è una fascia attorno al sigillo,
// divisa in sezioni (primo giro: Storia, Officina, Tavolo). Le sezioni chiuse mostrano solo il simbolo; quella
// aperta si prende più spazio e scrive il nome. Il giro dopo compare solo se la sezione aperta ha un sottogruppo.
// In MODO PLASMA il cerchio resta aperto, mostra tutti i 5 giri previsti e si plasma: voci (nome, simbolo, ordine,
// sottovoci) e forma delle fasce. Albero e forma sono dati del server: qui si disegnano e si mandano, niente altro.
// Col mouse il cerchio segue il percorso del cursore: entrando nell'«area di apertura» (più grande della cera) il
// sigillo si apre, la sezione sotto il cursore si allarga e apre il suo giro; uscendo dal bordo esterno di una
// sezione si entra direttamente fra i suoi figli. Uscendo dall'area e dal ventaglio il sigillo si richiude.
// Il clic sceglie la schermata. Sul telefono (niente passaggio) si apre e si sceglie a tocchi.

import { useEffect, useRef, useState, type KeyboardEvent as TastoReact, type PointerEvent as PuntatoreReact } from 'react'
import { ICONE } from './icone.ts'
import type { FormaRaggiere, Navigazione, Schermata, VoceNavigazione } from '../../condiviso/tipi.ts'

// misure fisse del disegno; il resto (sigillo compreso) viene dalla forma salvata
const FESSURA = 0.8 // gradi di cera spaccata fra due sezioni

interface Sezione { voce: VoceNavigazione | null; giro: number; a0: number; a1: number; r0: number; r1: number; aperta: boolean; nuova?: boolean }

const raggi = (forma: FormaRaggiere, giro: number) => {
  let r0 = forma.sigillo.raggio + 2 + forma.stacco
  for (let i = 0; i < giro; i++) r0 += forma.spessori[i] + forma.stacco
  return [r0, r0 + forma.spessori[giro]]
}

/** L'arco utile di un giro: quello della forma, stretto alla parte che cade dentro la finestra quando il centro
 *  del sigillo sta fuori schermo (così le fasce riempiono l'angolo invece di finire oltre il bordo). */
function arco(forma: FormaRaggiere, r0: number, r1: number): [number, number] {
  const rm = (r0 + r1) / 2, margine = (r1 - r0) * 0.35
  const { x, y } = forma.sigillo
  const da = y < margine ? Math.asin(Math.min(1, (margine - y) / rm)) * 180 / Math.PI : -90
  const a = x < margine ? Math.acos(Math.min(1, (margine - x) / rm)) * 180 / Math.PI : 180
  const da2 = Math.max(forma.da, da), a2 = Math.min(forma.a, a)
  return a2 - da2 >= 10 ? [da2, a2] : [forma.da, forma.a]
}

/** Le fasce: il primo giro con le voci dell'albero, ogni giro dopo col sottogruppo della sezione aperta.
 *  In Plasma anche i giri vuoti: il primo vuoto per aggiungere una sottovoce, gli altri come traccia. */
function fasce(albero: VoceNavigazione[], percorso: Schermata[], forma: FormaRaggiere, plasma: boolean): Sezione[] {
  const fuori: Sezione[] = []
  let voci: VoceNavigazione[] | null = albero
  for (let giro = 0; giro < forma.spessori.length; giro++) {
    const [r0, r1] = raggi(forma, giro), [da, a] = arco(forma, r0, r1)
    if (!voci?.length) {
      if (!plasma) break
      fuori.push({ voce: null, giro, a0: da, a1: a, r0, r1, aperta: false, nuova: voci !== null })
      voci = null
      continue
    }
    const pesi = voci.map((v) => v.id === percorso[giro] ? forma.pesoAperta : 1)
    const unità = (a - da) / pesi.reduce((x, y) => x + y, 0)
    let a0 = da
    for (const [i, voce] of voci.entries()) {
      const a1 = a0 + pesi[i] * unità
      fuori.push({ voce, giro, a0, a1, r0, r1, aperta: voce.id === percorso[giro] })
      a0 = a1
    }
    voci = voci.find((v) => v.id === percorso[giro])?.figli ?? null
  }
  return fuori
}

// il centro del sigillo, in pixel dall'angolo della finestra (può stare fuori schermo)
let CX = 46, CY = 46
const punto = (r: number, gradi: number): [number, number] => {
  const rad = gradi * Math.PI / 180
  return [CX + r * Math.cos(rad), CY + r * Math.sin(rad)]
}
const p = (r: number, g: number) => punto(r, g).map((n) => n.toFixed(2)).join(' ')

/** Il centro della parte di cera che resta dentro la finestra (lì va il bottone delle impostazioni). */
function centroVisibile(cx: number, cy: number, r: number): [number, number] {
  let sx = 0, sy = 0, n = 0
  const passo = r / 24
  for (let x = Math.max(0, cx - r); x <= cx + r; x += passo)
    for (let y = Math.max(0, cy - r); y <= cy + r; y += passo)
      if ((x - cx) ** 2 + (y - cy) ** 2 <= r * r) { sx += x; sy += y; n++ }
  return n ? [sx / n, sy / n] : [Math.max(cx, 20), Math.max(cy, 20)]
}

/** Il disegno di una sezione di fascia (corona circolare fra due angoli). */
function tracciato(s: Sezione) {
  const a0 = s.a0 + FESSURA / 2, a1 = s.a1 - FESSURA / 2, grande = a1 - a0 > 180 ? 1 : 0
  return `M ${p(s.r0, a0)} L ${p(s.r1, a0)} A ${s.r1} ${s.r1} 0 ${grande} 1 ${p(s.r1, a1)} L ${p(s.r0, a1)} A ${s.r0} ${s.r0} 0 ${grande} 0 ${p(s.r0, a0)} Z`
}

/** La strada nell'albero fino a una schermata (per riaprire il cerchio dove si è). */
function strada(albero: VoceNavigazione[], id: Schermata): Schermata[] {
  for (const v of albero) {
    if (v.id === id) return [v.id]
    const sotto = strada(v.figli, id)
    if (sotto.length) return [v.id, ...sotto]
  }
  return []
}

/** Una copia dell'albero con il gruppo di fratelli che contiene `id` cambiato da `fn` (per le modifiche in Plasma). */
function cambiaFratelli(albero: VoceNavigazione[], id: Schermata, fn: (fratelli: VoceNavigazione[], i: number) => VoceNavigazione[]): VoceNavigazione[] {
  const i = albero.findIndex((v) => v.id === id)
  if (i >= 0) return fn(albero, i)
  return albero.map((v) => ({ ...v, figli: cambiaFratelli(v.figli, id, fn) }))
}
const nuovoId = () => 'v-' + Math.random().toString(36).slice(2, 8)

// il bordo irregolare della ceralacca colata
const BORDO = Array.from({ length: 36 }, (_, i) => {
  const a = i / 36 * Math.PI * 2, r = 46 + Math.sin(i * 2.7) * 1.6 + Math.cos(i * 5.3) * 1.1
  return `${(50 + r * Math.cos(a)).toFixed(1)},${(50 + r * Math.sin(a)).toFixed(1)}`
}).join(' ')

export function Sigillo({ nav, schermata, scegli, impostazioni, apriImpostazioni, plasma, nascondiPannello, salva, annulla }: {
  nav: Navigazione | null; schermata: Schermata; scegli: (s: Schermata) => void
  impostazioni: boolean; apriImpostazioni: () => void
  plasma: boolean; nascondiPannello: boolean
  salva: (parte: { albero?: VoceNavigazione[]; forma?: FormaRaggiere }) => void; annulla: () => void
}) {
  const [aperto, setAperto] = useState(false)
  const [percorso, setPercorso] = useState<Schermata[]>([])
  const chiusura = useRef<number | undefined>(undefined)
  // in Plasma le modifiche si vedono subito e partono verso il server poco dopo l'ultimo ritocco
  const [bozza, setBozza] = useState<{ albero?: VoceNavigazione[]; forma?: FormaRaggiere }>({})
  const invio = useRef<number | undefined>(undefined)
  const albero = bozza.albero ?? nav?.albero ?? [], forma = bozza.forma ?? nav?.forma
  const ritocca = (parte: { albero?: VoceNavigazione[]; forma?: FormaRaggiere }) => {
    const nuova = { ...bozza, ...parte }
    setBozza(nuova)
    clearTimeout(invio.current)
    invio.current = window.setTimeout(() => { salva(nuova); setBozza({}) }, 450)
  }

  // in Plasma il sigillo si trascina per spostarlo (anche fuori schermo)
  const presa = useRef<{ x: number; y: number; cx: number; cy: number; mosso: boolean } | null>(null)
  const navRef = useRef<HTMLElement>(null)

  // il percorso del cursore: un ascoltatore sulla finestra, che legge lo stato più recente da qui
  const ultimo = useRef<{ sg?: FormaRaggiere['sigillo']; sezioni: Sezione[]; aperto: boolean; plasma: boolean; percorso: Schermata[]; apri: () => void }>({ sezioni: [], aperto: false, plasma: false, percorso: [], apri: () => {} })
  const cambiato = useRef(0)
  useEffect(() => {
    const muove = (e: PointerEvent) => {
      if (e.pointerType !== 'mouse') return
      const u = ultimo.current, sg = u.sg
      if (!sg || u.plasma) return
      const dx = e.clientX - sg.x, dy = e.clientY - sg.y, d = Math.hypot(dx, dy)
      if (!u.aperto) { if (d <= sg.attivazione) u.apri(); return }
      const limite = Math.max(sg.attivazione, ...u.sezioni.map((s) => s.r1 + 6))
      if (d > limite) { chiudiPresto(); return }
      clearTimeout(chiusura.current)
      // la sezione sotto il cursore si apre (con una breve pausa fra un cambio e l'altro, per non tremolare)
      const ang = Math.atan2(dy, dx) * 180 / Math.PI
      const sotto = u.sezioni.find((s) => s.voce && d >= s.r0 && d <= s.r1 && ang >= s.a0 && ang <= s.a1)
      if (!sotto?.voce || u.percorso[sotto.giro] === sotto.voce.id) return
      if (performance.now() - cambiato.current < 90) return
      cambiato.current = performance.now()
      const id = sotto.voce.id
      setPercorso((x) => [...x.slice(0, sotto.giro), id])
    }
    window.addEventListener('pointermove', muove)
    return () => window.removeEventListener('pointermove', muove)
  }, [])

  const apri = () => { clearTimeout(chiusura.current); if (!aperto) { setPercorso(strada(albero, schermata)); setAperto(true) } }
  const chiudiPresto = () => { if (ultimo.current.plasma) return; clearTimeout(chiusura.current); chiusura.current = window.setTimeout(() => setAperto(false), 350) }
  useEffect(() => { if (plasma) { setPercorso(strada(albero, schermata)); setAperto(true) } else setAperto(false) }, [plasma])
  useEffect(() => {
    if (!aperto || plasma) return
    const tasto = (e: KeyboardEvent) => { if (e.key === 'Escape') setAperto(false) }
    window.addEventListener('keydown', tasto)
    return () => window.removeEventListener('keydown', tasto)
  }, [aperto, plasma])
  useEffect(() => () => { clearTimeout(chiusura.current); clearTimeout(invio.current) }, [])

  const scelta = percorso.length ? findVoce(albero, percorso[percorso.length - 1]) : undefined
  const apriVoce = (giro: number, id: Schermata, figli: number) => {
    setPercorso((x) => [...x.slice(0, giro), id])
    scegli(id)
    if (!figli && !plasma) setAperto(false)
  }
  const premi = (s: Sezione) => {
    if (s.voce) return apriVoce(s.giro, s.voce.id, s.voce.figli.length)
    if (s.nuova) aggiungiSotto(percorso[s.giro - 1] ?? null, s.giro)
  }
  const tasto = (e: TastoReact, s: Sezione) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); premi(s) } }

  // le modifiche di Plasma all'albero
  const aggiungiSotto = (padre: Schermata | null, giro: number) => {
    const v: VoceNavigazione = { id: nuovoId(), nome: 'Nuova', icona: '◇', figli: [] }
    ritocca({ albero: padre ? cambiaFratelli(albero, padre, (f, i) => f.map((x, j) => j === i ? { ...x, figli: [...x.figli, v] } : x)) : [...albero, v] })
    setPercorso((x) => [...x.slice(0, giro), v.id])
  }
  const aggiungiAccanto = (id: Schermata) => {
    const v: VoceNavigazione = { id: nuovoId(), nome: 'Nuova', icona: '◇', figli: [] }
    ritocca({ albero: cambiaFratelli(albero, id, (f, i) => [...f.slice(0, i + 1), v, ...f.slice(i + 1)]) })
    setPercorso((x) => [...x.slice(0, -1), v.id])
  }
  const sposta = (id: Schermata, verso: -1 | 1) => ritocca({ albero: cambiaFratelli(albero, id, (f, i) => {
    const j = i + verso
    if (j < 0 || j >= f.length) return f
    const c = [...f]; [c[i], c[j]] = [c[j], c[i]]; return c
  }) })
  const cambiaVoce = (id: Schermata, x: Partial<VoceNavigazione>) => ritocca({ albero: cambiaFratelli(albero, id, (f, i) => f.map((v, j) => j === i ? { ...v, ...x } : v)) })
  const togli = (id: Schermata) => {
    ritocca({ albero: cambiaFratelli(albero, id, (f, i) => f.filter((_, j) => j !== i)) })
    const resto = percorso.slice(0, -1)
    setPercorso(resto)
    if (resto.length) scegli(resto[resto.length - 1])
  }

  // la testata lascia posto alla cera che sporge dentro la finestra
  const sg = forma?.sigillo
  useEffect(() => {
    const cornice = navRef.current?.parentElement
    if (!cornice || !sg) return
    const dy = Math.min(Math.abs(24 - sg.y), sg.raggio)
    cornice.style.setProperty('--ng-sigillo-largo', `${Math.max(12, Math.round(sg.x + Math.sqrt(sg.raggio ** 2 - dy ** 2) + 12))}px`)
  }, [sg?.x, sg?.y, sg?.raggio])

  if (!forma || !sg) return null
  CX = sg.x; CY = sg.y
  const [bx, by] = centroVisibile(sg.x, sg.y, sg.raggio)
  const lBottone = Math.round(Math.max(30, Math.min(64, sg.raggio * 0.55)))
  const tieni = (e: PuntatoreReact) => {
    if (!plasma) return
    e.preventDefault()
    presa.current = { x: e.clientX, y: e.clientY, cx: sg.x, cy: sg.y, mosso: false }
    ;(e.currentTarget as Element).setPointerCapture(e.pointerId)
  }
  const muovi = (e: PuntatoreReact) => {
    const t = presa.current
    if (!t) return
    const dx = e.clientX - t.x, dy = e.clientY - t.y
    if (!t.mosso && Math.hypot(dx, dy) < 3) return
    t.mosso = true
    ritocca({ forma: { ...forma, sigillo: { ...sg, x: Math.round(t.cx + dx), y: Math.round(t.cy + dy) } } })
  }
  const lascia = () => { presa.current = null }
  const sezioni = aperto ? fasce(albero, percorso, forma, plasma) : []
  ultimo.current = { sg, sezioni, aperto, plasma, percorso, apri }
  const lato = Math.max(1, Math.max(sg.x, sg.y) + Math.max(sg.raggio, ...sezioni.map((s) => s.r1)) + 4)
  const giroScelta = percorso.length - 1
  return (
    <>
    <nav ref={navRef} className={`ng-sigillo${aperto ? ' aperto' : ''}`} aria-label="Navigazione"
>
      {aperto && <svg className="ng-fasce" width={lato} height={lato} viewBox={`0 0 ${lato} ${lato}`}>
        <defs>
          <radialGradient id="ng-fascia-cera" gradientUnits="userSpaceOnUse" cx={sg.x} cy={sg.y} r={lato}>
            <stop offset="0" stopColor="#9c241e" /><stop offset=".6" stopColor="#7c1915" /><stop offset="1" stopColor="#5a100d" />
          </radialGradient>
        </defs>
        {sezioni.map((s) => {
          const media = (s.a0 + s.a1) / 2, [x, y] = punto((s.r0 + s.r1) / 2, media)
          if (!s.voce) return (
            <g key={`vuoto-${s.giro}`} className={`ng-sezione vuota${s.nuova ? ' nuova' : ''}`} style={{ animationDelay: `${s.giro * 60}ms`, transformOrigin: `${sg.x}px ${sg.y}px` }}
              {...(s.nuova ? { role: 'button', tabIndex: 0, 'aria-label': `Aggiungi una voce al giro ${s.giro + 1}`, onClick: () => premi(s), onKeyDown: (e: TastoReact) => tasto(e, s) } : { 'aria-hidden': true })}>
              <title>{s.nuova ? `Giro ${s.giro + 1}: aggiungi una voce` : `Giro ${s.giro + 1}`}</title>
              <path d={tracciato(s)} />
              <text x={x} y={y} dy=".35em">{s.nuova ? '+' : s.giro + 1}</text>
            </g>
          )
          const v = s.voce
          return (
            <g key={v.id} className={`ng-sezione${s.aperta ? ' aperta' : ''}${v.id === schermata ? ' qui' : ''}`}
              style={{ animationDelay: `${s.giro * 60}ms`, transformOrigin: `${sg.x}px ${sg.y}px` }}
              role="button" tabIndex={0} aria-label={v.nome} aria-current={v.id === schermata ? 'page' : undefined}
              aria-expanded={v.figli.length ? s.aperta : undefined}
              onClick={() => premi(s)} onKeyDown={(e) => tasto(e, s)}>
              <title>{v.figli.length ? `${v.nome}: apre il sottogruppo` : v.nome}</title>
              <path d={tracciato(s)} />
              {s.aperta
                ? <>{ICONE[v.icona ?? ''] ? <Simbolo codice={v.icona!} x={x} y={y - 9} lato={18} />
                    : <text x={x} y={y}>{v.icona && <tspan className="ng-sezione-icona" x={x} dy="-.25em">{v.icona}</tspan>}</text>}
                    <text x={x} y={y}><tspan className="ng-sezione-nome" x={x} dy={v.icona ? '1.1em' : '.35em'}>{v.nome}</tspan></text></>
                : ICONE[v.icona ?? ''] ? <Simbolo codice={v.icona!} x={x} y={y} lato={22} />
                : <text className="ng-sezione-icona" x={x} y={y} dy=".35em">{v.icona || v.nome.slice(0, 1)}</text>}
              {v.figli.length > 0 && !s.aperta && (() => { const [cx, cy] = punto(s.r1 - 8, media); return <circle className="ng-sezione-sotto" cx={cx} cy={cy} r="2.6" /> })()}
            </g>
          )
        })}
      </svg>}
      {plasma && <i className="ng-area-apertura" aria-hidden="true" style={{ left: sg.x - sg.attivazione, top: sg.y - sg.attivazione, width: sg.attivazione * 2, height: sg.attivazione * 2 }} />}
      <button type="button" className={`ng-cera${plasma ? ' plasmabile' : ''}`} aria-expanded={aperto} title={plasma ? 'Trascina per spostare il sigillo' : 'Schermate'}
        style={{ left: sg.x - sg.raggio * 100 / 92, top: sg.y - sg.raggio * 100 / 92, width: sg.raggio * 200 / 92, height: sg.raggio * 200 / 92 }}
        onPointerDown={tieni} onPointerMove={muovi} onPointerUp={lascia} onPointerCancel={lascia}
        onClick={() => { if (plasma) return; if (aperto) setAperto(false); else apri() }}>
        <svg viewBox="0 0 100 100" aria-hidden="true">
          <defs>
            <radialGradient id="ng-cera-luce" cx="38%" cy="32%" r="75%">
              <stop offset="0" stopColor="#c8433a" /><stop offset=".55" stopColor="#8f1f1a" /><stop offset="1" stopColor="#5a100d" />
            </radialGradient>
          </defs>
          <polygon points={BORDO} fill="url(#ng-cera-luce)" stroke="#4a0c0a" strokeWidth="1.2" strokeLinejoin="round" />
          <circle cx="50" cy="50" r="33" fill="none" stroke="#5e1310" strokeWidth="2.4" />
          <circle cx="50" cy="50" r="33" fill="none" stroke="#d9665b" strokeWidth=".8" strokeOpacity=".55" transform="translate(-.8 -.8)" />
        </svg>
      </button>
      <button type="button" className="ng-sigillo-centro" aria-pressed={impostazioni} title="Impostazioni" aria-label="Impostazioni"
        style={{ left: bx - lBottone / 2, top: by - lBottone / 2, width: lBottone, height: lBottone, lineHeight: `${lBottone}px`, fontSize: Math.round(lBottone * 0.52) }}
        onClick={apriImpostazioni}>⚙</button>
    </nav>
    {plasma && !nascondiPannello && <aside className="ng-ispettore ng-raggiere" aria-label="Plasma delle raggiere">
      <header><b>Raggiere</b><button type="button" onClick={annulla} disabled={!nav || nav.versione < 1} title="Torna alla versione di prima">↶ Annulla</button></header>
      {scelta && <>
        <h4>Voce scelta · giro {giroScelta + 1}</h4>
        <label>Nome <input value={scelta.nome} maxLength={30} onChange={(e) => cambiaVoce(scelta.id, { nome: e.target.value })} /></label>
        <label>Simbolo <input value={scelta.icona ?? ''} maxLength={8} onChange={(e) => cambiaVoce(scelta.id, { icona: e.target.value })} /></label>
        <div className="ng-riga">
          <button type="button" onClick={() => sposta(scelta.id, -1)} title="Sposta verso l'alto del giro">◀</button>
          <button type="button" onClick={() => sposta(scelta.id, 1)} title="Sposta verso il basso del giro">▶</button>
          <button type="button" onClick={() => aggiungiAccanto(scelta.id)}>+ Accanto</button>
          <button type="button" disabled={giroScelta >= forma.spessori.length - 1} onClick={() => aggiungiSotto(scelta.id, giroScelta + 1)}>+ Sottovoce</button>
        </div>
        <button type="button" className="ng-togli" disabled={giroScelta === 0 && ['storia', 'officina', 'tavolo'].includes(scelta.id)}
          onClick={() => { if (confirm(`Togliere «${scelta.nome}»${scelta.figli.length ? ' e il suo sottogruppo' : ''} dal sigillo? (Si torna indietro con Annulla)`)) togli(scelta.id) }}>Togli la voce</button>
      </>}
      {!scelta && <p className="ng-tenue">Scegli una sezione del cerchio per cambiarla o darle un sottogruppo.</p>}
      <h4>Sigillo</h4>
      <label>Grandezza: raggio {sg.raggio} px
        <input type="range" min={30} max={260} value={sg.raggio} onChange={(e) => { const raggio = Number(e.target.value); ritocca({ forma: { ...forma, sigillo: { raggio, x: Math.max(sg.x, 30 - raggio), y: Math.max(sg.y, 30 - raggio), attivazione: Math.max(sg.attivazione, raggio) } } }) }} /></label>
      <label>Area di apertura al passaggio: raggio {sg.attivazione} px
        <input type="range" min={sg.raggio} max={sg.raggio + 400} value={sg.attivazione} onChange={(e) => ritocca({ forma: { ...forma, sigillo: { ...sg, attivazione: Number(e.target.value) } } })} /></label>
      <label>Centro da sinistra: {sg.x} px
        <input type="range" min={30 - sg.raggio} max={200} value={sg.x} onChange={(e) => ritocca({ forma: { ...forma, sigillo: { ...sg, x: Number(e.target.value) } } })} /></label>
      <label>Centro dall'alto: {sg.y} px
        <input type="range" min={30 - sg.raggio} max={200} value={sg.y} onChange={(e) => ritocca({ forma: { ...forma, sigillo: { ...sg, y: Number(e.target.value) } } })} /></label>
      <p className="ng-tenue">Puoi anche trascinare il sigillo; sotto zero il centro esce dallo schermo. Il cerchio tratteggiato è l'area che apre il sigillo al passaggio del mouse.</p>
      <h4>Raggiere</h4>
      {forma.spessori.map((sp, i) => <label key={i}>Giro {i + 1}: spessore {sp} px
        <input type="range" min={28} max={120} value={sp} onChange={(e) => ritocca({ forma: { ...forma, spessori: forma.spessori.map((x, j) => j === i ? Number(e.target.value) : x) } })} />
      </label>)}
      <label>Sezione aperta: {forma.pesoAperta.toFixed(1)} volte una chiusa
        <input type="range" min={1} max={5} step={0.1} value={forma.pesoAperta} onChange={(e) => ritocca({ forma: { ...forma, pesoAperta: Number(e.target.value) } })} /></label>
      <label>Arco: da {forma.da}° a {forma.a}°
        <span className="ng-riga"><input type="range" min={-30} max={60} value={forma.da} onChange={(e) => { const da = Number(e.target.value); ritocca({ forma: { ...forma, da, a: Math.max(forma.a, da + 30) } }) }} />
        <input type="range" min={0} max={120} value={forma.a} onChange={(e) => ritocca({ forma: { ...forma, a: Math.max(Number(e.target.value), forma.da + 30) } })} /></span></label>
      <label>Stacco fra i giri: {forma.stacco} px
        <input type="range" min={0} max={12} value={forma.stacco} onChange={(e) => ritocca({ forma: { ...forma, stacco: Number(e.target.value) } })} /></label>
    </aside>}
    </>
  )
}

function findVoce(albero: VoceNavigazione[], id: Schermata): VoceNavigazione | undefined {
  for (const v of albero) { if (v.id === id) return v; const f = findVoce(v.figli, id); if (f) return f }
  return undefined
}

/** Un'icona della legenda dentro una fascia del sigillo, centrata nel punto (x, y). */
function Simbolo({ codice, x, y, lato }: { codice: string; x: number; y: number; lato: number }) {
  return <svg className="ng-sezione-simbolo" x={x - lato / 2} y={y - lato / 2} width={lato} height={lato} viewBox="0 0 512 512" fill="currentColor"
    aria-hidden="true" dangerouslySetInnerHTML={{ __html: ICONE[codice] }} />
}
