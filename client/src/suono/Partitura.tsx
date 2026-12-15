// La PARTITURA (Nico 15/12/2026: «la forma a spartito partiture è la base dell'interfaccia dell'ambiente musicale»):
// un rigo per strumento, con le note, le entrate, le dinamiche e le articolazioni del file MusicXML. La disegna
// opensheetmusicdisplay; qui non si calcola niente, si mostra il file dell'asset.

import { useEffect, useRef, useState } from 'react'
import { OpenSheetMusicDisplay } from 'opensheetmusicdisplay'

export default function Partitura({ indirizzo }: { indirizzo: string }) {
  const box = useRef<HTMLDivElement>(null)
  const [stato, setStato] = useState<'carico' | 'pronta' | 'errore'>('carico')
  useEffect(() => {
    if (!box.current) return
    box.current.innerHTML = ''
    setStato('carico')
    const osmd = new OpenSheetMusicDisplay(box.current, { autoResize: true, backend: 'svg', drawTitle: false, drawPartNames: true, drawingParameters: 'compacttight' })
    let vivo = true
    osmd.load(indirizzo).then(() => { if (vivo) { osmd.zoom = 0.6; osmd.render(); setStato('pronta') } }, () => { if (vivo) setStato('errore') })
    return () => { vivo = false; osmd.clear() }
  }, [indirizzo])
  return <div className="su-partitura">
    {stato === 'carico' && <p className="ng-tenue">Preparo la partitura…</p>}
    {stato === 'errore' && <p className="errore">Questa partitura non si legge.</p>}
    <div ref={box} />
  </div>
}
