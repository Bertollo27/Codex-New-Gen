// IL BORDO D'AMBIENTE (Nico 17/12/2026, kit/ambienti.css, docs/schede/temi.md): Storia, Officina e Tavolo si
// riconoscono già dal bordo della pagina. Strato solo nei margini, senza clic; gli angoli cambiano col tema.
// Ogni pagina lo eredita dalla cornice del programma: una pagina nuova non deve fare niente.

import { useEffect, useRef, useState } from 'react'
import './ambienti.css'

export type Ambiente = 'storia' | 'officina' | 'tavolo'
type TemaBordo = 'rpg' | 'pergamena' | 'fantascienza'

const ANGOLI: Record<TemaBordo, Record<Ambiente, string>> = {
  rpg: {
    officina: `<path d="M10 10h52v10H20v42H10z" fill="#8a6a32" stroke="#d9a94e" stroke-width="1.5"/><path d="M20 20h30v3H23v27h-3z" fill="#d9a94e" opacity=".55"/>${[18, 30, 42, 54].map((x) => `<circle cx="15" cy="${x}" r="1.8" fill="#f3d79a"/><circle cx="${x}" cy="15" r="1.8" fill="#f3d79a"/>`).join('')}`,
    tavolo: '<path d="M9 9h40c-14 4-25 13-31 26-2 4-4 9-9 14z" fill="#2a1a10" stroke="#6b4a24" stroke-width="1.5"/><circle cx="22" cy="22" r="4" fill="#d9a94e" opacity=".8"/>',
    storia: '<path d="M12 84V30C12 20 20 12 30 12h54" fill="none" stroke="#d9a94e" stroke-width="2"/><path d="M22 22c10 0 14 6 12 12-2 5-9 4-9-1 0-4 5-5 7-2M22 22c0 10 6 14 12 12" fill="none" stroke="#d9a94e" stroke-width="1.6"/><path d="M40 16c6 4 14 4 20 0M16 40c4 6 4 14 0 20" fill="none" stroke="#b8893a" stroke-width="1.4"/><circle cx="22" cy="22" r="3.5" fill="#d24a3a" stroke="#f3d79a"/>',
  },
  pergamena: {
    officina: '<g stroke="#3b2a17" stroke-width="1" fill="none" opacity=".7"><circle cx="24" cy="24" r="7"/><path d="M24 10v28M10 24h28"/><path d="M14 46v-32h32" stroke-dasharray="3 3"/></g>',
    tavolo: '<path d="M0 0h70c-8 6-14 4-22 10S36 18 30 26 18 34 12 44 4 58 0 66z" fill="#2a1406" opacity=".85"/><path d="M70 0c-8 6-14 4-22 10S36 18 30 26 18 34 12 44 4 58 0 66" fill="none" stroke="#e0701e" stroke-width="2" opacity=".8"/>',
    storia: '<g fill="none" stroke="#3b2a17" stroke-width="1.3"><path d="M18 78V40c0-12 10-22 22-22h38"/><path d="M28 28c8-6 18-2 16 6-2 6-10 4-9-1M28 28c-6 8-2 18 6 16 6-2 4-10-1-9"/></g><rect x="22" y="22" width="12" height="12" fill="#8b1e15" transform="rotate(45 28 28)"/>',
  },
  fantascienza: {
    officina: '<g stroke="#29d3e6" fill="none" stroke-width="1.5"><path d="M8 40V8h32"/><circle cx="26" cy="26" r="6"/><path d="M26 14v6M26 32v6M14 26h6M32 26h6"/></g>',
    tavolo: '<g stroke="#ffb43c" fill="none" stroke-width="2"><path d="M8 34V8h26"/><path d="M16 26v-10h10" opacity=".6"/></g>',
    storia: '<g stroke="#9b7fd1" fill="none" stroke-width="1.5"><path d="M14 60V14h46"/><path d="M14 24h6M14 34h6M14 44h6M24 14v6M34 14v6M44 14v6"/></g>',
  },
}

/** Il tema acceso (data-tema sulla radice): il bordo cambia pelle con lui. */
function useTema(): TemaBordo {
  const leggi = () => (document.documentElement.dataset.tema as TemaBordo) in ANGOLI ? document.documentElement.dataset.tema as TemaBordo : 'rpg'
  const [tema, setTema] = useState<TemaBordo>(leggi)
  useEffect(() => {
    const o = new MutationObserver(() => setTema(leggi()))
    o.observe(document.documentElement, { attributes: true, attributeFilter: ['data-tema'] })
    return () => o.disconnect()
  }, [])
  return tema
}

export function Bordo({ ambiente }: { ambiente?: string }) {
  const tema = useTema()
  const el = useRef<HTMLDivElement>(null)
  const amb = (['storia', 'officina', 'tavolo'] as const).find((a) => a === ambiente)
  // entrando in un ambiente il bordo fa un solo gesto (righelli, pagina, torcia), poi sta fermo
  useEffect(() => {
    const b = el.current
    if (!b || !amb) return
    b.classList.remove('entra'); void b.offsetWidth; b.classList.add('entra')
    const t = setTimeout(() => b.classList.remove('entra'), 1000)
    return () => clearTimeout(t)
  }, [amb])
  if (!amb) return null
  const angolo = { __html: `<svg viewBox="0 0 96 96" aria-hidden="true">${ANGOLI[tema][amb]}</svg>` }
  return (
    <div ref={el} className="ng-bordo" aria-hidden="true">
      <div className="luce" /><div className="fiamma" /><div className="filo" />
      <div className="righ r1" /><div className="righ r2" /><div className="pagine" />
      {['a1', 'a2', 'a3', 'a4'].map((a) => <div key={a} className={`ang ${a}`} dangerouslySetInnerHTML={angolo} />)}
    </div>
  )
}
