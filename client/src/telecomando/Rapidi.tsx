// I TOOL RAPIDI DEL SUONO in Officina (Nico 17/12/2026 11:35): al Tavolo il telecomando fa variazioni sul programma
// (Musica.tsx), in Officina porta tool rapidi che lo preparano in due tocchi sull'entità in fuoco. Abbina un effetto,
// mood e colore, prova d'ascolto, «Non va», e gli ultimi gesti con ↶. Solo disegno e azioni (suono.rapido.*).

import { useEffect, useState } from 'react'
import { azione } from '../server.ts'
import type { ColoreSuono, DoveRapido, ParolaMood, QuandoRapido, SuonoRapido } from '../../../moduli/suono/forme/adesso.ts'

const MOOD: ParolaMood[] = ['mo_allegro', 'mo_sereno', 'mo_nostalgico', 'mo_teso', 'mo_minaccioso', 'mo_solenne', 'mo_misterioso', 'mo_festoso', 'mo_triste', 'mo_eroico']
const COLORI: ColoreSuono[] = ['rustico', 'naturale', 'sacro', 'arcano', 'marziale', 'nobile', 'cupo']
const QUANDO: [QuandoRapido, string][] = [['sempre', 'Sempre'], ['evento', 'A un evento'], ['intervalli', 'A intervalli']]
type Tool = 'abbina' | 'mood' | 'prova' | 'nonva'
const TOOL: [Tool, string][] = [['abbina', 'Abbina effetto'], ['mood', 'Mood'], ['prova', 'Prova d\'ascolto'], ['nonva', 'Non va']]

export function Rapidi({ apriSuono, avvisa }: { apriSuono: () => void; avvisa: (t: string) => void }) {
  const [r, setR] = useState<SuonoRapido | null>(null)
  const [tool, setTool] = useState<Tool>('abbina')
  const [effetto, setEffetto] = useState('')
  const [dove, setDove] = useState<DoveRapido>('scheda')
  const [quando, setQuando] = useState<QuandoRapido>('sempre')
  const [parole, setParole] = useState<ParolaMood[] | null>(null)
  const [colore, setColore] = useState<ColoreSuono | null | undefined>(undefined)
  const [motivo, setMotivo] = useState('')
  const fai = (nome: string, dati?: unknown, detto?: string) => azione<SuonoRapido>(nome, dati).then((s) => { setR(s); if (detto) avvisa(detto) }, (e: Error) => avvisa(e.message))
  useEffect(() => { fai('suono.rapido.leggi') }, []) // eslint-disable-line react-hooks/exhaustive-deps
  if (!r) return <p className="ng-tenue">Preparo i tool…</p>
  const pa = parole ?? r.mood.parole, co = colore === undefined ? r.mood.colore : colore
  const scelto = r.recenti.find((e) => e.codice === effetto)

  return <div className="ng-musica ng-rapidi">
    <div className="ng-lcd ng-suona" title="I tool lavorano sull'entità in fuoco"><span>{r.fuoco.nome}</span><small>{r.fuoco.tipo} · in fuoco</small></div>
    <div className="ng-riga" role="tablist" aria-label="Tool rapidi">
      {TOOL.map(([k, n]) => <button key={k} type="button" role="tab" aria-selected={tool === k} className={tool === k ? 'primo' : ''} onClick={() => setTool(k)}>{n}</button>)}
    </div>

    {tool === 'abbina' && <div className="ng-tool">
      <div className="ng-riga">{r.recenti.map((e) => <button key={e.codice} type="button" aria-pressed={effetto === e.codice} className={effetto === e.codice ? 'primo' : ''} onClick={() => setEffetto(e.codice)}>{e.nome}</button>)}
        <button type="button" onClick={apriSuono} title="Cerca nella libreria o fuori">Cerca…</button></div>
      <div className="ng-riga">
        <button type="button" className={dove === 'scheda' ? 'primo' : ''} onClick={() => setDove('scheda')}>Solo questa</button>
        <button type="button" className={dove === 'tipo' ? 'primo' : ''} onClick={() => setDove('tipo')}>Tutto il tipo</button>
      </div>
      <div className="ng-riga">{QUANDO.map(([k, n]) => <button key={k} type="button" className={quando === k ? 'primo' : ''} onClick={() => setQuando(k)}>{n}</button>)}</div>
      <button type="button" className="primo" disabled={!scelto} onClick={() => fai('suono.rapido.abbina', { effetto, dove, quando }, `Abbinato: ${scelto?.nome}`)}>Abbina</button>
    </div>}

    {tool === 'mood' && <div className="ng-tool">
      <span className="ng-tenue">Al massimo due parole ({pa.length}/2)</span>
      <div className="ng-riga">{MOOD.map((m) => { const su = pa.includes(m); return <button key={m} type="button" aria-pressed={su} className={su ? 'primo' : ''} disabled={!su && pa.length >= 2}
        onClick={() => setParole(su ? pa.filter((x) => x !== m) : [...pa, m])}>{m.replace('mo_', '')}</button> })}</div>
      <div className="ng-riga">{COLORI.map((c) => <button key={c} type="button" aria-pressed={co === c} className={co === c ? 'primo' : ''} onClick={() => setColore(co === c ? null : c)}>{c}</button>)}</div>
      <button type="button" className="primo" onClick={() => fai('suono.rapido.mood', { parole: pa, colore: co }, 'Mood salvato').then(() => { setParole(null); setColore(undefined) })}>Salva il mood</button>
    </div>}

    {tool === 'prova' && <div className="ng-tool">
      <div className="ng-riga">{(['alba', 'giorno', 'sera', 'notte'] as const).map((o) => <button key={o} type="button" className={r.prova.ora === o ? 'primo' : ''} onClick={() => fai('suono.rapido.prova', { ora: o })}>{o}</button>)}</div>
      <div className="ng-riga">{(['sereno', 'pioggia', 'temporale'] as const).map((m) => <button key={m} type="button" className={r.prova.meteo === m ? 'primo' : ''} onClick={() => fai('suono.rapido.prova', { meteo: m })}>{m}</button>)}</div>
      <div className="ng-strati"><label><span>Pericolo</span><input type="range" min={0} max={100} step={10} value={r.prova.pericolo} aria-label="Pericolo" onChange={(e) => fai('suono.rapido.prova', { pericolo: Number(e.target.value) })} /></label></div>
      <div className="ng-origine">Il direttore sentirebbe: umore {r.prova.umore > 0 ? '+' : ''}{r.prova.umore} · tensione {r.prova.tensione}</div>
    </div>}

    {tool === 'nonva' && <div className="ng-tool">
      <div className="ng-riga">{r.recenti.map((e) => <button key={e.codice} type="button" className={effetto === e.codice ? 'primo' : ''} onClick={() => setEffetto(e.codice)}>{e.nome}</button>)}</div>
      <label className="ng-campo-rapido"><span className="ng-tenue">Perché</span><input value={motivo} onChange={(e) => setMotivo(e.target.value)} placeholder="troppo forte, stona, si ripete…" /></label>
      <button type="button" className="primo" disabled={!scelto} onClick={() => fai('suono.rapido.nonva', { cosa: scelto?.nome, motivo }, 'Mandato in revisione').then(() => setMotivo(''))}>Non va</button>
    </div>}

    {r.fatti.length > 0 && <ul className="ng-fatti" aria-label="Ultimi gesti">
      {r.fatti.map((f) => <li key={f.id}><span>{f.testo}</span><button type="button" title="Annulla questo gesto" aria-label="Annulla" onClick={() => fai('suono.rapido.annulla', { id: f.id }, 'Annullato')}>↶</button></li>)}
    </ul>}
  </div>
}
