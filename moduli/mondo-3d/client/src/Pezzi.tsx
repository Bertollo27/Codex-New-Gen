// LA PAGINA «PEZZI» (Officina › Mondo 3D › Pezzi): due schermi, la libreria con la revisione a voto 1-10 e
// l'editor del pezzo. Demo approvata da Nico il 18/12/2026. Solo interfaccia: ogni decisione arriva dalle azioni.
import { useCallback, useState } from 'react'
import { azione } from './server.ts'
import { PezziRevisione } from './PezziRevisione.tsx'
import { PezziEditor } from './PezziEditor.tsx'
import './pezzi.css'

export type Chiedi = <T>(nome: string, dati?: unknown) => Promise<T | null>
export interface Avviso { testo: string; annulla?: () => void }

export function Pezzi({ chiudi }: { chiudi: () => void }) {
  const [schermo, setSchermo] = useState<'revisione' | 'editor'>('revisione')
  const [variante, setVariante] = useState<string | null>(null)
  const [avviso, setAvviso] = useState<Avviso | null>(null)

  const chiedi: Chiedi = useCallback(async <T,>(nome: string, dati?: unknown) => {
    try { return await azione<T>(nome, dati) } catch (e) { setAvviso({ testo: (e as Error).message }); return null }
  }, [])
  const apriEditor = (codice: string) => { setVariante(codice); setSchermo('editor') }

  return (
    <div className="pz">
      <header className="pz-testa">
        <span className="pz-briciole">Officina › Mondo 3D › <b>Pezzi</b></span>
        <nav className="pz-linguette" role="tablist">
          <button type="button" role="tab" aria-selected={schermo === 'revisione'} onClick={() => setSchermo('revisione')}>Libreria e revisione</button>
          <button type="button" role="tab" aria-selected={schermo === 'editor'} onClick={() => setSchermo('editor')} disabled={!variante}
            title={variante ? 'L\u2019editor della variante scelta' : 'Scegli prima una variante nella libreria'}>Editor del pezzo</button>
        </nav>
        <span className="pz-spazio" />
        <button type="button" onClick={chiudi} title="Torna al Mondo 3D">✕ Chiudi</button>
      </header>
      {schermo === 'revisione'
        ? <PezziRevisione chiedi={chiedi} avvisa={setAvviso} scelta={variante} scegli={setVariante} modifica={apriEditor} />
        : variante && <PezziEditor chiedi={chiedi} avvisa={setAvviso} codice={variante} scegli={setVariante} />}
      {avviso && (
        <div className="pz-avviso" role="status">
          <span>{avviso.testo}</span>
          {avviso.annulla && <button type="button" onClick={() => { avviso.annulla!(); setAvviso(null) }}>Annulla</button>}
          <button type="button" onClick={() => setAvviso(null)} aria-label="Chiudi l'avviso">✕</button>
        </div>
      )}
    </div>
  )
}
