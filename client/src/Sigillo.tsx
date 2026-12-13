// Il PANNELLO DI NAVIGAZIONE a sigillo: un cerchio di ceralacca nell'angolo in alto a sinistra.
// Al centro il bottone delle impostazioni; dal sigillo, lungo il raggio verso il centro dello schermo, escono a
// raggiera le schermate del primo giro (Storia, Officina, Tavolo). Una voce accesa si porta dietro il suo
// sottogruppo nel giro dopo, e così via. L'albero arriva dal server: qui si disegna soltanto.

import { useEffect, useRef, useState } from 'react'
import type { Schermata, VoceNavigazione } from '../../condiviso/tipi.ts'

// misure del disegno, in pixel
const CENTRO = 46 // centro del sigillo, dal bordo in alto e da sinistra
const RAGGIO_PRIMO = 128 // distanza del primo giro dal centro del sigillo
const PASSO_GIRO = 94 // quanto si allarga ogni giro dopo
const DISTANZA_VOCI = 80 // spazio lungo l'arco fra due voci dello stesso giro
const MIN_ANGOLO = 6, MAX_ANGOLO = 84 // la raggiera resta nel quarto verso il centro dello schermo

interface Posata { voce: VoceNavigazione; giro: number; angolo: number; x: number; y: number; da: { x: number; y: number } }

/** Dove cade ogni voce: il primo giro attorno ai 45°, ogni sottogruppo attorno all'angolo di chi l'ha acceso. */
function posa(albero: VoceNavigazione[], percorso: Schermata[]): Posata[] {
  const fuori: Posata[] = []
  let voci = albero, centro = 45, da = { x: CENTRO, y: CENTRO }
  for (let giro = 0; voci.length; giro++) {
    const r = RAGGIO_PRIMO + giro * PASSO_GIRO
    const passo = voci.length > 1 ? Math.min(33, (DISTANZA_VOCI / r) * 180 / Math.PI) : 0
    let primo = centro - passo * (voci.length - 1) / 2
    primo = Math.max(MIN_ANGOLO, Math.min(primo, MAX_ANGOLO - passo * (voci.length - 1)))
    const giroPosato = voci.map((voce, i) => {
      const angolo = primo + i * passo, rad = angolo * Math.PI / 180
      return { voce, giro, angolo, x: CENTRO + r * Math.cos(rad), y: CENTRO + r * Math.sin(rad), da }
    })
    fuori.push(...giroPosato)
    const acceso = giroPosato.find((p) => p.voce.id === percorso[giro])
    if (!acceso) break
    voci = acceso.voce.figli; centro = acceso.angolo; da = { x: acceso.x, y: acceso.y }
  }
  return fuori
}

/** La strada nell'albero fino a una schermata (per riaprire la raggiera dove si è). */
function strada(albero: VoceNavigazione[], id: Schermata): Schermata[] {
  for (const v of albero) {
    if (v.id === id) return [v.id]
    const sotto = strada(v.figli, id)
    if (sotto.length) return [v.id, ...sotto]
  }
  return []
}

// il bordo irregolare della ceralacca colata
const BORDO = Array.from({ length: 36 }, (_, i) => {
  const a = i / 36 * Math.PI * 2, r = 46 + Math.sin(i * 2.7) * 1.6 + Math.cos(i * 5.3) * 1.1
  return `${(50 + r * Math.cos(a)).toFixed(1)},${(50 + r * Math.sin(a)).toFixed(1)}`
}).join(' ')

export function Sigillo({ albero, schermata, scegli, impostazioni, apriImpostazioni }: {
  albero: VoceNavigazione[]; schermata: Schermata; scegli: (s: Schermata) => void
  impostazioni: boolean; apriImpostazioni: () => void
}) {
  const [aperto, setAperto] = useState(false)
  const [percorso, setPercorso] = useState<Schermata[]>([])
  const chiusura = useRef<number | undefined>(undefined)

  const apri = () => { clearTimeout(chiusura.current); if (!aperto) { setPercorso(strada(albero, schermata)); setAperto(true) } }
  const chiudiPresto = () => { clearTimeout(chiusura.current); chiusura.current = window.setTimeout(() => setAperto(false), 450) }
  useEffect(() => {
    if (!aperto) return
    const tasto = (e: KeyboardEvent) => { if (e.key === 'Escape') setAperto(false) }
    window.addEventListener('keydown', tasto)
    return () => window.removeEventListener('keydown', tasto)
  }, [aperto])
  useEffect(() => () => clearTimeout(chiusura.current), [])

  const premi = (p: Posata) => {
    setPercorso((x) => [...x.slice(0, p.giro), p.voce.id])
    scegli(p.voce.id)
    if (!p.voce.figli.length) setAperto(false)
  }

  const posate = aperto ? posa(albero, percorso) : []
  return (
    <nav className={`ng-sigillo${aperto ? ' aperto' : ''}`} aria-label="Navigazione"
      onPointerEnter={(e) => { if (e.pointerType === 'mouse') apri() }}
      onPointerLeave={(e) => { if (e.pointerType === 'mouse') chiudiPresto() }}>
      {aperto && <svg className="ng-raggi" aria-hidden="true">
        {posate.map((p) => <line key={p.voce.id} x1={p.da.x} y1={p.da.y} x2={p.x} y2={p.y} />)}
      </svg>}
      <button type="button" className="ng-cera" aria-expanded={aperto} title="Schermate"
        onClick={() => aperto ? setAperto(false) : apri()}>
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
        onClick={apriImpostazioni}>⚙</button>
      {posate.map((p) => {
        const acceso = percorso[p.giro] === p.voce.id
        return (
          <button key={p.voce.id} type="button" className={`ng-voce${acceso ? ' accesa' : ''}${p.voce.id === schermata ? ' qui' : ''}`}
            style={{ left: p.x, top: p.y, animationDelay: `${p.giro * 40 + (p.angolo - MIN_ANGOLO) * 1.2}ms` }}
            aria-current={p.voce.id === schermata ? 'page' : undefined} onClick={() => premi(p)}
            title={p.voce.figli.length ? `${p.voce.nome}: apre il sottogruppo` : p.voce.nome}>
            {p.voce.icona && <span className="ng-voce-icona" aria-hidden="true">{p.voce.icona}</span>}
            <span className="ng-voce-nome">{p.voce.nome}</span>
            {p.voce.figli.length > 0 && <i className="ng-voce-sotto" aria-hidden="true" />}
          </button>
        )
      })}
    </nav>
  )
}
