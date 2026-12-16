// Il PANNELLO LIBERO in sovraimpressione (Nico 16/12/2026, alla Project Zomboid): lo stesso per tutti i pannelli che NG
// apre sopra le pagine. Si sposta dalla barra del titolo e si ricorda posizione e modo (su questo dispositivo): si riapre
// sempre lì. Modi: 📌 fisso (resta aperto), ▭ barra (uscendo col cursore si riduce alla barra, passandoci sopra torna),
// ⇤ bordo (si nasconde nel bordo più vicino lasciando una striscia; avvicinando il cursore torna fuori). ✕ lo chiude.

import { useEffect, useRef, useState, type ReactNode, type PointerEvent as PuntatoreReact } from 'react'

type Modo = 'fisso' | 'barra' | 'bordo'
interface Posto { x: number; y: number; modo: Modo }
const MODI: [Modo, string, string][] = [['fisso', '📌', 'Fisso: resta aperto'], ['barra', '▭', 'Si riduce alla barra quando esci'], ['bordo', '⇤', 'Si nasconde nel bordo e torna quando ci passi']]
const STRISCIA = 14 // px che restano fuori dal bordo, nascosto
const RITARDO = 700 // ms dopo l'uscita del cursore

const posti = (): Record<string, Posto> => { try { return JSON.parse(localStorage.getItem('ng.pannelli') ?? '{}') } catch { return {} } }
const ricorda = (id: string, p: Posto) => localStorage.setItem('ng.pannelli', JSON.stringify({ ...posti(), [id]: p }))

export function Pannello({ id, titolo, chiudi, children }: { id: string; titolo: string; chiudi: () => void; children: ReactNode }) {
  const [posto, setPosto] = useState<Posto>(() => posti()[id] ?? { x: Math.max(240, innerWidth - 380), y: 70, modo: 'fisso' })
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

  const trascina = (e: PuntatoreReact) => {
    if ((e.target as HTMLElement).closest('button')) return
    const x0 = e.clientX - posto.x, y0 = e.clientY - posto.y
    const muovi = (m: PointerEvent) => setPosto((p) => ({ ...p, x: Math.max(0, Math.min(innerWidth - 60, m.clientX - x0)), y: Math.max(0, Math.min(innerHeight - 30, m.clientY - y0)) }))
    const lascia = () => { removeEventListener('pointermove', muovi); removeEventListener('pointerup', lascia) }
    addEventListener('pointermove', muovi); addEventListener('pointerup', lascia)
  }

  return (
    <div ref={el} className={`ng-pannello ${stato}`} data-modo={posto.modo} role="dialog" aria-label={titolo}
      style={{ left: posto.x, top: posto.y, transform: spinta || undefined }} onPointerEnter={entra} onPointerLeave={esci}>
      <header onPointerDown={trascina}>
        <b>{titolo}</b>
        <span className="ng-spazio" />
        {MODI.map(([m, segno, cosa]) => <button key={m} type="button" aria-pressed={posto.modo === m} title={cosa} aria-label={cosa}
          onClick={() => { setPosto({ ...posto, modo: m }); entra() }}>{segno}</button>)}
        <button type="button" title="Chiudi" aria-label="Chiudi" onClick={chiudi}>✕</button>
      </header>
      <div className="ng-pannello-corpo">{children}</div>
    </div>
  )
}
