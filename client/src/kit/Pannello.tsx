// Il PANNELLO LIBERO in sovraimpressione (Nico 16/12/2026, alla Project Zomboid): lo stesso per tutti i pannelli che NG
// apre sopra le pagine (kit comune degli editor, docs/schede/kit-editor.md). Si sposta dalla barra del titolo, si
// allarga dall'angolo, vicino ai bordi si aggancia da solo e si ricorda posizione, dimensione e modo (su questo
// dispositivo): si riapre sempre lì. Modi: 📌 fisso (resta aperto), ▭ barra (uscendo col cursore si riduce alla barra,
// passandoci sopra torna), ⇤ bordo (si nasconde nel bordo più vicino lasciando una striscia; avvicinando il cursore
// torna fuori). ✕ lo chiude.

import { useEffect, useRef, useState, type ReactNode, type PointerEvent as PuntatoreReact } from 'react'

type Modo = 'fisso' | 'barra' | 'bordo'
interface Posto { x: number; y: number; w?: number; h?: number; modo: Modo }
const MODI: [Modo, string, string][] = [['fisso', '📌', 'Fisso: resta aperto'], ['barra', '▭', 'Si riduce alla barra quando esci'], ['bordo', '⇤', 'Si nasconde nel bordo e torna quando ci passi']]
const STRISCIA = 14 // px che restano fuori dal bordo, nascosto
const RITARDO = 700 // ms dopo l'uscita del cursore
const CALAMITA = 16 // px: più vicino di così al bordo, il pannello si aggancia
const MINIMO = { w: 220, h: 120 }

const posti = (): Record<string, Posto> => { try { return JSON.parse(localStorage.getItem('ng.pannelli') ?? '{}') } catch { return {} } }
const ricorda = (id: string, p: Posto) => { try { localStorage.setItem('ng.pannelli', JSON.stringify({ ...posti(), [id]: p })) } catch { /* senza memoria si riapre al posto di partenza */ } }
/** Il pannello si aggancia al bordo quando ci arriva vicino. */
const aggancia = (v: number, lato: number, max: number) => v < CALAMITA ? 0 : max - (v + lato) < CALAMITA ? max - lato : v

export function Pannello({ id, titolo, chiudi, children, larghezza = 320, altezza }: {
  id: string; titolo: string; chiudi: () => void; children: ReactNode
  /** dimensione di partenza, finché il master non lo allarga */
  larghezza?: number; altezza?: number
}) {
  const [posto, setPosto] = useState<Posto>(() => posti()[id] ?? { x: Math.max(240, innerWidth - larghezza - 60), y: 70, modo: 'fisso' })
  const [stato, setStato] = useState<'aperto' | 'ridotto' | 'nascosto'>('aperto')
  const [spinta, setSpinta] = useState('')
  const el = useRef<HTMLDivElement>(null), timer = useRef(0)
  useEffect(() => ricorda(id, posto), [id, posto])
  useEffect(() => () => clearTimeout(timer.current), [])

  const esci = () => {
    if (posto.modo === 'fisso') return
    clearTimeout(timer.current)
    timer.current = window.setTimeout(() => {
      if (posto.modo === 'barra') return setStato('ridotto')
      // il bordo più vicino: lì si nasconde, lasciando fuori la striscia
      const r = el.current!.getBoundingClientRect()
      const d = [r.left, innerWidth - r.right, r.top, innerHeight - r.bottom]
      const i = d.indexOf(Math.min(...d))
      setSpinta([`translateX(${-(r.right - STRISCIA)}px)`, `translateX(${innerWidth - r.left - STRISCIA}px)`, `translateY(${-(r.bottom - STRISCIA)}px)`, `translateY(${innerHeight - r.top - STRISCIA}px)`][i])
      setStato('nascosto')
    }, RITARDO)
  }
  const entra = () => { clearTimeout(timer.current); setStato('aperto'); setSpinta('') }

  /** Segue il puntatore finché non si lascia: per spostare e per allargare. */
  const segui = (e: PuntatoreReact, muovi: (dx: number, dy: number, r: DOMRect) => void) => {
    e.preventDefault()
    const x0 = e.clientX, y0 = e.clientY, r = el.current!.getBoundingClientRect()
    const m = (p: PointerEvent) => muovi(p.clientX - x0, p.clientY - y0, r)
    const lascia = () => { removeEventListener('pointermove', m); removeEventListener('pointerup', lascia) }
    addEventListener('pointermove', m); addEventListener('pointerup', lascia)
  }
  const trascina = (e: PuntatoreReact) => {
    if ((e.target as HTMLElement).closest('button')) return
    segui(e, (dx, dy, r) => setPosto((p) => ({ ...p,
      x: Math.max(0, Math.min(innerWidth - 60, aggancia(r.left + dx, r.width, innerWidth))),
      y: Math.max(0, Math.min(innerHeight - 30, aggancia(r.top + dy, r.height, innerHeight))) })))
  }
  const allarga = (e: PuntatoreReact) => segui(e, (dx, dy, r) => setPosto((p) => ({ ...p,
    w: Math.round(Math.max(MINIMO.w, Math.min(innerWidth - r.left, r.width + dx))),
    h: Math.round(Math.max(MINIMO.h, Math.min(innerHeight - r.top, r.height + dy))) })))

  return (
    <div ref={el} className={`ng-pannello ${stato}`} data-modo={posto.modo} role="dialog" aria-label={titolo}
      style={{ left: posto.x, top: posto.y, width: posto.w ?? larghezza, height: posto.h ?? altezza, transform: spinta || undefined }}
      onPointerEnter={entra} onPointerLeave={esci}>
      <header onPointerDown={trascina}>
        <b>{titolo}</b>
        <span className="ng-spazio" />
        {MODI.map(([m, segno, cosa]) => <button key={m} type="button" aria-pressed={posto.modo === m} title={cosa} aria-label={cosa}
          onClick={() => { setPosto({ ...posto, modo: m }); entra() }}>{segno}</button>)}
        <button type="button" title="Chiudi" aria-label="Chiudi" onClick={chiudi}>✕</button>
      </header>
      <div className="ng-pannello-corpo">{children}</div>
      <span className="ng-pannello-angolo" title="Allarga o stringi" aria-hidden="true" onPointerDown={allarga} />
    </div>
  )
}
