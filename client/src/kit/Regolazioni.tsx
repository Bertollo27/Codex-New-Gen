// Il pannello delle REGOLAZIONI FINI (kit comune, Tweakpane + plugin essentials: curve, intervalli, grafici). Si dà
// l'oggetto e le voci da regolare; ogni cambio torna con cambia(voce, valore), e la pagina lo manda come azione al
// server. Si carica solo quando un editor lo apre e si libera quando si chiude.

import { useEffect, useRef } from 'react'
import { Pane } from 'tweakpane'
import * as Essenziali from '@tweakpane/plugin-essentials'

export interface VoceRegolazione { chiave: string; nome?: string; min?: number; max?: number; passo?: number; scelte?: Record<string, string | number> }

export default function Regolazioni({ titolo, valori, voci, cambia }: {
  titolo?: string; valori: Record<string, unknown>; voci: VoceRegolazione[]; cambia: (chiave: string, valore: unknown) => void
}) {
  const el = useRef<HTMLDivElement>(null)
  const cambiaRef = useRef(cambia); cambiaRef.current = cambia
  const firma = JSON.stringify(valori) + JSON.stringify(voci)
  useEffect(() => {
    const pane = new Pane({ container: el.current!, title: titolo })
    pane.registerPlugin(Essenziali)
    const copia = structuredClone(valori)
    for (const v of voci) pane.addBinding(copia, v.chiave, { label: v.nome ?? v.chiave, min: v.min, max: v.max, step: v.passo, options: v.scelte })
      .on('change', (e) => { if (e.last) cambiaRef.current(v.chiave, e.value) })
    return () => pane.dispose()
    // si rimonta solo quando cambiano davvero i valori o le voci
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [titolo, firma])
  return <div ref={el} className="ng-regolazioni" />
}
