// IL SIGILLO D'ATTESA (Nico 16/12/2026): un cerchio. L'anello d'oro gira, il riempimento rosso è l'avanzamento,
// il numerino il posto in coda. Compare solo dopo TEMPI.indicatoreDopoMs, solo se il pezzo è a schermo, si aggiorna
// al massimo TEMPI.aggiornamentiAlSecondo volte al secondo. Gira solo con lo stile (niente ridisegno della pagina).
import { useEffect, useRef, useState } from 'react'
import { ascolta, leggi, lunghe, TEMPI } from './attesa.ts'
import type { Attesa as StatoAttesa } from '../../condiviso/tipi.ts'

function useAggiornato<T>(calcola: () => T): T {
  const [v, setV] = useState(calcola)
  useEffect(() => {
    let prossimo = 0, timer: number | undefined
    const passo = 1000 / TEMPI.aggiornamentiAlSecondo
    const tocca = () => { const ora = Date.now(); if (ora >= prossimo) { prossimo = ora + passo; setV(calcola()) } else if (!timer) timer = window.setTimeout(() => { timer = undefined; tocca() }, prossimo - ora) }
    const via = ascolta(tocca), giro = window.setInterval(tocca, passo) // il giro fa comparire il sigillo passata la soglia
    return () => { via(); clearInterval(giro); if (timer) clearTimeout(timer) }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps
  return v
}

function Cerchio({ a, numero }: { a: Pick<StatoAttesa, 'avanzamento'>; numero: string }) {
  return <span className="ng-attesa" role="status" aria-label="In caricamento" style={{ ['--p' as string]: a.avanzamento ?? 0 }}><span>{numero}</span></span>
}

/** Il sigillo di un pezzo: si mette dentro il pezzo (posizione relativa) col suo id d'attesa. */
export function Attesa({ id }: { id: string }) {
  const segno = useRef<HTMLSpanElement>(null), [visibile, setVisibile] = useState(false)
  useEffect(() => {
    const el = segno.current?.parentElement; if (!el) return
    const io = new IntersectionObserver(([e]) => setVisibile(e.isIntersecting)); io.observe(el)
    return () => io.disconnect()
  }, [])
  const a = useAggiornato(() => leggi(id))
  const lunga = a && Date.now() - a.da >= TEMPI.indicatoreDopoMs
  return <span ref={segno} className="ng-attesa-posto">{visibile && lunga && <Cerchio a={a} numero={a.posto ? String(a.posto) : '↓'} />}</span>
}

/** Il sigillo generale della testata: quante richieste aspettano da più della soglia. */
export function AttesaGenerale() {
  const tutte = useAggiornato(() => lunghe())
  if (!tutte.length) return null
  const noti = tutte.filter((a) => a.avanzamento !== null)
  return <Cerchio a={{ avanzamento: noti.length ? noti.reduce((s, a) => s + (a.avanzamento ?? 0), 0) / noti.length : null }} numero={String(tutte.length)} />
}
