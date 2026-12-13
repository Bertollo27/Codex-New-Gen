// Il PANNELLO DI NAVIGAZIONE a sigillo: un cerchio di ceralacca nell'angolo in alto a sinistra, con al centro il
// bottone delle impostazioni. Aperto, lo stesso cerchio si ingrandisce: ogni giro è una fascia attorno al sigillo,
// divisa in sezioni (primo giro: Storia, Officina, Tavolo). Le sezioni chiuse mostrano solo il simbolo; quella
// aperta si prende più spazio e scrive il nome. Il giro dopo compare solo se la sezione aperta ha un sottogruppo.
// L'albero arriva dal server: qui si disegna soltanto.

import { useEffect, useRef, useState, type KeyboardEvent as TastoReact } from 'react'
import type { Schermata, VoceNavigazione } from '../../condiviso/tipi.ts'

// misure del disegno, in pixel
const CENTRO = 46 // centro del sigillo, dal bordo in alto e da sinistra
const RAGGIO_SIGILLO = 44 // dove finisce la cera del sigillo
const SPESSORE = 74 // spessore di ogni fascia
const STACCO = 3 // spazio fra una fascia e l'altra
const PESO_APERTA = 2.6 // quanto spazio in più prende la sezione aperta rispetto a una chiusa
const DA = -4, A = 94 // le fasce coprono il quarto verso il centro dello schermo (gradi, 0 = verso destra)
const FESSURA = 0.8 // gradi di cera spaccata fra due sezioni

interface Sezione { voce: VoceNavigazione; giro: number; a0: number; a1: number; r0: number; r1: number; aperta: boolean }

/** Le fasce: il primo giro con le voci dell'albero, ogni giro dopo col sottogruppo della sezione aperta. */
function fasce(albero: VoceNavigazione[], percorso: Schermata[]): Sezione[] {
  const fuori: Sezione[] = []
  let voci = albero
  for (let giro = 0; voci.length; giro++) {
    const r0 = RAGGIO_SIGILLO + STACCO + giro * (SPESSORE + STACCO), r1 = r0 + SPESSORE
    const pesi = voci.map((v) => v.id === percorso[giro] ? PESO_APERTA : 1)
    const unità = (A - DA) / pesi.reduce((a, b) => a + b, 0)
    let a = DA
    for (const [i, voce] of voci.entries()) {
      const a1 = a + pesi[i] * unità
      fuori.push({ voce, giro, a0: a, a1, r0, r1, aperta: voce.id === percorso[giro] })
      a = a1
    }
    voci = voci.find((v) => v.id === percorso[giro])?.figli ?? []
  }
  return fuori
}

const punto = (r: number, gradi: number) => {
  const rad = gradi * Math.PI / 180
  return [CENTRO + r * Math.cos(rad), CENTRO + r * Math.sin(rad)].map((n) => n.toFixed(2)).join(' ')
}

/** Il disegno di una sezione di fascia (corona circolare fra due angoli). */
function tracciato(s: Sezione) {
  const a0 = s.a0 + FESSURA / 2, a1 = s.a1 - FESSURA / 2, grande = a1 - a0 > 180 ? 1 : 0
  return `M ${punto(s.r0, a0)} L ${punto(s.r1, a0)} A ${s.r1} ${s.r1} 0 ${grande} 1 ${punto(s.r1, a1)} L ${punto(s.r0, a1)} A ${s.r0} ${s.r0} 0 ${grande} 0 ${punto(s.r0, a0)} Z`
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

  const premi = (s: Sezione) => {
    setPercorso((x) => [...x.slice(0, s.giro), s.voce.id])
    scegli(s.voce.id)
    if (!s.voce.figli.length) setAperto(false)
  }
  const tasto = (e: TastoReact, s: Sezione) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); premi(s) } }

  const sezioni = aperto ? fasce(albero, percorso) : []
  const lato = CENTRO + Math.max(0, ...sezioni.map((s) => s.r1)) + 4
  return (
    <nav className={`ng-sigillo${aperto ? ' aperto' : ''}`} aria-label="Navigazione"
      onPointerEnter={(e) => { if (e.pointerType === 'mouse') apri() }}
      onPointerLeave={(e) => { if (e.pointerType === 'mouse') chiudiPresto() }}>
      {aperto && <svg className="ng-fasce" width={lato} height={lato} viewBox={`0 0 ${lato} ${lato}`}>
        <defs>
          <radialGradient id="ng-fascia-cera" gradientUnits="userSpaceOnUse" cx={CENTRO} cy={CENTRO} r={lato}>
            <stop offset="0" stopColor="#9c241e" /><stop offset=".6" stopColor="#7c1915" /><stop offset="1" stopColor="#5a100d" />
          </radialGradient>
        </defs>
        {sezioni.map((s) => {
          const media = (s.a0 + s.a1) / 2, rm = (s.r0 + s.r1) / 2, [x, y] = punto(rm, media).split(' ').map(Number)
          return (
            <g key={s.voce.id} className={`ng-sezione${s.aperta ? ' aperta' : ''}${s.voce.id === schermata ? ' qui' : ''}`}
              style={{ animationDelay: `${s.giro * 60}ms` }}
              role="button" tabIndex={0} aria-label={s.voce.nome} aria-current={s.voce.id === schermata ? 'page' : undefined}
              aria-expanded={s.voce.figli.length ? s.aperta : undefined}
              onClick={() => premi(s)} onKeyDown={(e) => tasto(e, s)}>
              <title>{s.voce.figli.length ? `${s.voce.nome}: apre il sottogruppo` : s.voce.nome}</title>
              <path d={tracciato(s)} />
              {s.aperta
                ? <text x={x} y={y}>
                    {s.voce.icona && <tspan className="ng-sezione-icona" x={x} dy="-.25em">{s.voce.icona}</tspan>}
                    <tspan className="ng-sezione-nome" x={x} dy={s.voce.icona ? '1.35em' : '.35em'}>{s.voce.nome}</tspan>
                  </text>
                : <text className="ng-sezione-icona" x={x} y={y} dy=".35em">{s.voce.icona ?? s.voce.nome.slice(0, 1)}</text>}
              {s.voce.figli.length > 0 && !s.aperta && <circle className="ng-sezione-sotto" cx={punto(s.r1 - 9, media).split(' ')[0]} cy={punto(s.r1 - 9, media).split(' ')[1]} r="2.6" />}
            </g>
          )
        })}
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
    </nav>
  )
}
