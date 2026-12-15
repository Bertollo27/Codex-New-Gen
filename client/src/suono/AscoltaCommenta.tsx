// ASCOLTA E COMMENTA (Nico 15/12/2026): la fase della valutazione pensata per ascoltare e lasciare note, all'asset intero
// o a un punto preciso (il secondo dell'audio, o la battuta della partitura). Le note stanno nell'anagrafe comune
// (asset.commenti / asset.commenta / asset.commento.togli) e valgono per ogni libreria.
// Tasti: barra spaziatrice = suona/ferma, N = nota qui (al punto che sta suonando).

import { useEffect, useRef, useState } from 'react'
import { azione } from '../server.ts'
import type { CommentoAsset } from '../../../condiviso/tipi.ts'

const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

export function AscoltaCommenta({ codice, audio, battute, avvisa }: { codice: string; audio?: string | null; battute?: boolean; avvisa: (t: string) => void }) {
  const [note, setNote] = useState<CommentoAsset[]>([])
  const [bozza, setBozza] = useState<{ secondi: number | null; battuta: number | null; testo: string } | null>(null)
  const lettore = useRef<HTMLAudioElement>(null)
  const [durata, setDurata] = useState(0)
  useEffect(() => { azione<CommentoAsset[]>('asset.commenti', { codice }).then(setNote, (e: Error) => avvisa(e.message)) }, [codice])
  const quiOra = () => { const a = lettore.current; if (a) a.pause(); setBozza({ secondi: a ? Math.round(a.currentTime * 10) / 10 : null, battuta: null, testo: '' }) }
  // tasti rapidi, solo quando non si sta scrivendo
  useEffect(() => {
    const tasto = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea, select') || !lettore.current) return
      if (e.key === 'n' || e.key === 'N') { e.preventDefault(); quiOra() }
      else if (e.key === ' ') { e.preventDefault(); const a = lettore.current; if (a.paused) a.play().catch(() => avvisa('Questo audio non si apre')); else a.pause() }
    }
    window.addEventListener('keydown', tasto)
    return () => window.removeEventListener('keydown', tasto)
  }, [audio])
  const salva = async () => {
    if (!bozza) return
    try { setNote(await azione<CommentoAsset[]>('asset.commenta', { codice, ...bozza })); setBozza(null) } catch (e) { avvisa((e as Error).message) }
  }
  const vai = (s: number) => { const a = lettore.current; if (a) { a.currentTime = s; a.play().catch(() => avvisa('Questo audio non si apre')) } }
  const punto = (n: CommentoAsset) => n.secondi !== null ? mmss(n.secondi) : n.battuta !== null ? `battuta ${n.battuta}` : 'tutto'
  return <div className="su-ascolta">
    {audio && <>
      <audio ref={lettore} src={audio} controls preload="metadata" onLoadedMetadata={(e) => setDurata(e.currentTarget.duration || 0)} />
      {/* i punti delle note sulla linea del tempo: toccarne uno riparte da lì */}
      {durata > 0 && <div className="su-segni" aria-label="Note sulla linea del tempo">{note.filter((n) => n.secondi !== null).map((n) =>
        <button key={n.numero} type="button" style={{ left: `${Math.min(100, (n.secondi! / durata) * 100)}%` }} title={`${punto(n)} · ${n.testo}`} onClick={() => vai(n.secondi!)} />)}</div>}
    </>}
    <div className="ng-riga">
      {audio && <button type="button" onClick={quiOra}>Nota qui <kbd>N</kbd></button>}
      {battute && <button type="button" onClick={() => setBozza({ secondi: null, battuta: 1, testo: '' })}>Nota a una battuta</button>}
      <button type="button" onClick={() => setBozza({ secondi: null, battuta: null, testo: '' })}>Nota a tutto il brano</button>
    </div>
    {bozza && <form className="su-modulo" onSubmit={(e) => { e.preventDefault(); salva() }}>
      <span className="ng-tenue">{bozza.secondi !== null ? `al punto ${mmss(bozza.secondi)}` : bozza.battuta !== null ? 'alla battuta' : 'a tutto il brano'}</span>
      {bozza.battuta !== null && <input type="number" min={1} value={bozza.battuta} onChange={(e) => setBozza({ ...bozza, battuta: Math.max(1, Number(e.target.value) || 1) })} aria-label="Battuta" />}
      <textarea autoFocus rows={2} value={bozza.testo} onChange={(e) => setBozza({ ...bozza, testo: e.target.value })} placeholder="Cosa senti? (es. qui il violino è troppo forte)"
        onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); salva() } if (e.key === 'Escape') setBozza(null) }} />
      <div className="ng-riga"><button type="submit">Salva la nota</button><button type="button" onClick={() => setBozza(null)}>Lascia</button></div>
    </form>}
    <ul className="su-note">{note.map((n) => <li key={n.numero}>
      {n.secondi !== null ? <button type="button" className="mini" onClick={() => vai(n.secondi!)}>{punto(n)}</button> : <small className="ng-tenue">{punto(n)}</small>}
      <span>{n.testo}</span>
      <button type="button" className="mini" title="Togli la nota" onClick={() => azione<CommentoAsset[]>('asset.commento.togli', { numero: n.numero }).then(setNote, (e: Error) => avvisa(e.message))}>✕</button>
    </li>)}{!note.length && <li className="ng-tenue">Nessuna nota: ascolta e premi N dove vuoi commentare.</li>}</ul>
  </div>
}
