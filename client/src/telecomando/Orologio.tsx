// L'OROLOGIO DEL TELECOMANDO (Nico 15/12/2026): l'ora del mondo dal motore del tempo. Da ridotto digitale e grande
// (ore 0-23, minuti 0-59): la rotella sulle ore sposta di un'ora, sui minuti di uno scatto. Da aperto analogico a 24
// ore, con le lancette trascinabili (dentro metà raggio le ore, fuori i minuti). L'ora spostata è una PROPOSTA (oro):
// ✓ la conferma col pop-up del motore del tempo, ✕ la azzera. ▲ ▼ portano la proposta alla fascia dopo o prima.
// Si va solo avanti: tornare indietro è la Mano del master, da un'altra parte.

import { useCallback, useEffect, useRef, useState, type PointerEvent as PuntatoreReact } from 'react'
import { azione } from '../server.ts'
import type { AnteprimaTempo, DataGioco } from '../../../condiviso/tipi.ts'

interface Orologi { orologi: { chi: string; data: DataGioco }[]; calendario: { fasce: Record<string, number> }; scatto: number }
const GIORNO = 1440
const due = (n: number) => String(n).padStart(2, '0')

export function Orologio({ campagna, largo, avvisa, alData }: { campagna: string; largo: boolean; avvisa: (t: string) => void; alData: (d: DataGioco) => void }) {
  const [o, setO] = useState<Orologi | null>(null)
  const [proposta, setProposta] = useState(0)
  const [conferma, setConferma] = useState<AnteprimaTempo | null>(null)
  const quadrante = useRef<SVGSVGElement>(null), cifre = useRef<HTMLDivElement>(null)

  const leggi = useCallback(() => azione<Orologi>('tempo.orologi', { campagna }).then((x) => { setO(x); alData(x.orologi[0].data) }, (e) => avvisa(e.message)), [campagna, avvisa, alData])
  useEffect(() => { leggi() }, [leggi])

  // la rotella sulle cifre: listener non passivo, così la pagina sotto non scorre
  useEffect(() => {
    const el = cifre.current
    if (!el || !o) return
    const ruota = (e: WheelEvent) => {
      const quale = (e.target as HTMLElement).closest<HTMLElement>('[data-ruota]')?.dataset.ruota
      if (!quale) return
      e.preventDefault()
      const passo = quale === 'h' ? 60 : o.scatto
      setProposta((p) => Math.max(0, p + (e.deltaY < 0 ? passo : -passo)))
    }
    el.addEventListener('wheel', ruota, { passive: false })
    return () => el.removeEventListener('wheel', ruota)
  }, [o, largo])

  if (!o) return <div className="ng-orologio" />
  const ora = o.orologi[0].data.minuti, meta = ora + proposta
  const delGiorno = meta % GIORNO, h = Math.floor(delGiorno / 60), m = delGiorno % 60
  const giorni = Math.floor(meta / GIORNO) - Math.floor(ora / GIORNO)

  // ▲ ▼: la proposta va all'inizio della fascia dopo (o prima, ma mai prima di adesso)
  const inizi = Object.values(o.calendario.fasce).map((x) => x * 60).sort((a, b) => a - b)
  const fase = (verso: 1 | -1) => {
    const base = Math.floor(meta / GIORNO) * GIORNO
    const tappe = [-1, 0, 1].flatMap((g) => inizi.map((x) => base + g * GIORNO + x))
    const t = verso > 0 ? tappe.find((x) => x > meta) : tappe.reverse().find((x) => x < meta)
    setProposta(Math.max(0, (t ?? ora) - ora))
  }
  const chiedi = () => azione<AnteprimaTempo>('tempo.anteprima', { campagna, minuti: proposta }).then((a) => a.chiedi ? setConferma(a) : scorri(), (e) => avvisa(e.message))
  const scorri = () => azione<AnteprimaTempo>('tempo.scorri', { campagna, minuti: proposta }).then((a) => { avvisa(`Passato: ${a.testo}`); setProposta(0); setConferma(null); leggi() }, (e) => avvisa(e.message))

  // le lancette: trascinando dentro metà raggio si cambia l'ora, fuori i minuti; la meta è sempre da adesso in avanti
  const trascina = (e: PuntatoreReact) => {
    const r = quadrante.current!.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2
    const ore = Math.hypot(e.clientX - cx, e.clientY - cy) < r.width / 4
    const muovi = (p: { clientX: number; clientY: number }) => {
      const a = (Math.atan2(p.clientX - cx, cy - p.clientY) * 180 / Math.PI + 360) % 360
      const giorno = Math.floor(meta / GIORNO) * GIORNO
      let t = ore ? giorno + Math.floor(a / 15) * 60 + m : giorno + h * 60 + Math.round(a / 6) % 60
      if (t < ora) t += GIORNO
      setProposta(t - ora)
    }
    muovi(e)
    const lascia = () => { removeEventListener('pointermove', muovi); removeEventListener('pointerup', lascia) }
    addEventListener('pointermove', muovi); addEventListener('pointerup', lascia)
  }
  const lancetta = (gradi: number, r: number, w: number) => {
    const a = gradi * Math.PI / 180
    return <line x1="100" y1="100" x2={100 + r * Math.sin(a)} y2={100 - r * Math.cos(a)} strokeWidth={w} strokeLinecap="round" />
  }

  return (
    <div className={`ng-orologio${proposta ? ' proposta' : ''}`}>
      {largo && <svg ref={quadrante} viewBox="0 0 200 200" className="ng-quadrante" aria-label="Orologio del mondo" onPointerDown={trascina}>
        <circle cx="100" cy="100" r="96" className="cassa" />
        {Array.from({ length: 24 }, (_, i) => { const a = i * 15 * Math.PI / 180, r0 = i % 6 ? 86 : 78
          return <line key={i} x1={100 + r0 * Math.sin(a)} y1={100 - r0 * Math.cos(a)} x2={100 + 92 * Math.sin(a)} y2={100 - 92 * Math.cos(a)} className="tacca" /> })}
        {[0, 6, 12, 18].map((n) => { const a = n * 15 * Math.PI / 180
          return <text key={n} x={100 + 66 * Math.sin(a)} y={100 - 66 * Math.cos(a) + 5} textAnchor="middle">{n}</text> })}
        {proposta > 0 && <g className="prima">{lancetta((ora % GIORNO) / 4, 44, 4)}{lancetta((ora % 60) * 6, 74, 2.5)}</g>}
        <g className="lancette">{lancetta(delGiorno / 4, 44, 5)}{lancetta(m * 6, 74, 3)}</g>
        <circle cx="100" cy="100" r="5" className="perno" />
      </svg>}
      <div className="ng-digitale" ref={cifre}>
        <button type="button" onClick={() => fase(1)} title="Alla fascia dopo" aria-label="Alla fascia dopo">▲</button>
        <span className="cifre">
          <span data-ruota="h" title="Rotella: ore">{due(h)}</span>:<span data-ruota="m" title={`Rotella: minuti (scatto ${o.scatto})`}>{due(m)}</span>
          {giorni > 0 && <small>+{giorni} g</small>}
        </span>
        <button type="button" onClick={() => fase(-1)} title="Alla fascia prima" aria-label="Alla fascia prima">▼</button>
        {proposta > 0 && <span className="ng-proposta">
          <button type="button" onClick={chiedi} title="Conferma il salto" aria-label="Conferma il salto">✓</button>
          <button type="button" onClick={() => setProposta(0)} title="Azzera" aria-label="Azzera">✕</button>
        </span>}
      </div>
      {conferma && <div className="ng-conferma-tempo" role="dialog" aria-label="Far passare il tempo">
        <b>Far passare {conferma.testo}?</b>
        <p>{conferma.da.giorno} {conferma.da.nomeMese} {due(conferma.da.ora)}:{due(conferma.da.minuto)} → {conferma.a.giorno} {conferma.a.nomeMese} {due(conferma.a.ora)}:{due(conferma.a.minuto)} · {conferma.a.fascia}</p>
        {conferma.stagioni.length > 0 && <p>Stagione: {conferma.stagioni.join(' → ')}</p>}
        {conferma.ganci.map((g) => <p key={g.nome} className="ng-tenue">{g.testo}</p>)}
        <div className="ng-riga"><button type="button" onClick={scorri}>Conferma</button><button type="button" onClick={() => setConferma(null)}>Annulla</button></div>
      </div>}
    </div>
  )
}
