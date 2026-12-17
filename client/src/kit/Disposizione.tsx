// La DISPOSIZIONE A PANNELLI AGGANCIATI di un editor (kit comune, dockview): pannelli a schede che si affiancano, si
// impilano, si staccano in finestre mobili o in un'altra finestra del sistema. La disposizione si salva da sola su
// questo dispositivo (chiave ng.disposizioni) e si riapre com'era. Per i pannelli che galleggiano sopra la pagina,
// senza griglia, si usa Pannello.tsx (stesso stile Project Zomboid).

import { DockviewReact, type DockviewReadyEvent, type IDockviewPanelProps } from 'dockview-react'
import 'dockview-react/dist/styles/dockview.css'
import type { FunctionComponent } from 'react'

export interface PannelloDisposizione { id: string; titolo: string; vista: string }

const salvate = (): Record<string, object> => { try { return JSON.parse(localStorage.getItem('ng.disposizioni') ?? '{}') } catch { return {} } }

export default function Disposizione({ id, viste, iniziali }: {
  /** nome della disposizione: una per editor */
  id: string
  /** le viste che i pannelli possono mostrare, per nome */
  viste: Record<string, FunctionComponent<IDockviewPanelProps>>
  /** i pannelli della prima volta (o dopo «Rimetti come all'inizio») */
  iniziali: PannelloDisposizione[]
}) {
  const pronto = ({ api }: DockviewReadyEvent) => {
    const s = salvate()[id]
    try { if (s) api.fromJSON(s as Parameters<typeof api.fromJSON>[0]) } catch { /* disposizione vecchia o rotta: si riparte */ }
    if (!api.panels.length) iniziali.forEach((p) => api.addPanel({ id: p.id, title: p.titolo, component: p.vista }))
    api.onDidLayoutChange(() => { try { localStorage.setItem('ng.disposizioni', JSON.stringify({ ...salvate(), [id]: api.toJSON() })) } catch { /* niente memoria */ } })
  }
  return <DockviewReact className="dockview-theme-light ng-disposizione" components={viste} onReady={pronto} />
}
