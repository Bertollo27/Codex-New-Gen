// INGRESSO AUDIO (Nico 15/12/2026): il canale unico da cui entrano brani ed effetti. La scrematura grossa l'ha già fatta
// il programma (licenza, silenzio, distorsione, doppioni); qui si ascolta uno alla volta e si decide: Tieni come brano,
// Tieni come effetto, Scarta. Chi resta passa dalla filiera e dalla catalogazione automatica (i passi si vedono subito).
// I tag: la filiera automatica gira sempre (Nico 15/12); qui si vede il suo esito per FASCIA DI SICUREZZA e Nico fa la
// revisione (spegne, accende, aggiunge dalla lista chiusa a faccette). La revisione resta scritta nel passo dei tag.
// Tasti: spazio = suona/ferma, B = brano, E = effetto, S = scarta, frecce = audio prima/dopo.

import { useEffect, useMemo, useRef, useState } from 'react'
import { azione } from '../server.ts'
import { Nota } from '../Guida.tsx'
import { Filiera } from './Filiera.tsx'
import type { IngressoAudio as Ingresso, VoceIngressoPagina } from '../../../condiviso/tipi.ts'

const MOTIVI = ['non mi piace', 'qualità bassa', 'fuori stile', 'non serve', 'troppo moderno', 'rumore o click']
// fasce di sicurezza dell'associazione: sotto 70 la filiera la segna come dubbio
const FASCE: [string, number, number][] = [['sicuri', 85, 101], ['probabili', 70, 85], ['dubbi', 0, 70]]
const mmss = (s: number | null) => s === null ? '?' : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`

export function IngressoAudio({ avvisa }: { avvisa: (t: string) => void }) {
  const [x, setX] = useState<Ingresso | null>(null)
  const [i, setI] = useState(0)
  const [filtro, setFiltro] = useState<'tutti' | 'brano' | 'effetto'>('tutti')
  const [tipo, setTipo] = useState<'brano' | 'effetto'>('effetto')
  const [tag, setTag] = useState<string[]>([])
  const [scarta, setScarta] = useState(false)
  const [ultimo, setUltimo] = useState<{ titolo: string; codice: string | null } | null>(null)
  const [vediScremate, setVediScremate] = useState(false)
  const lettore = useRef<HTMLAudioElement>(null)
  useEffect(() => { azione<Ingresso>('ingresso.leggi').then(setX, (e: Error) => avvisa(e.message)) }, [])
  const lista = useMemo(() => (x?.daAscoltare ?? []).filter((v) => filtro === 'tutti' || v.proposta === filtro), [x, filtro])
  const v: VoceIngressoPagina | undefined = lista[Math.min(i, lista.length - 1)]
  useEffect(() => { if (v) { setTipo(v.proposta); setTag(v.tagProposti[v.proposta].map((y) => y.tag)) } setScarta(false) }, [v?.id])
  const cambiaTipo = (t: 'brano' | 'effetto') => { if (v) { setTipo(t); setTag(v.tagProposti[t].map((y) => y.tag)) } }
  const accendi = (k: string) => setTag((g) => g.includes(k) ? g.filter((y) => y !== k) : [...g, k])
  const decidi = async (come: 'brano' | 'effetto' | 'scarta' | 'rimetti', id = v?.id, motivo?: string) => {
    if (!id) return
    try {
      // i tag scelti valgono per il tipo che si sta guardando; tenuto come l'altro tipo, decide la filiera
      const conTag = (come === 'brano' || come === 'effetto') && come === tipo ? { tag } : {}
      const nuovo = await azione<Ingresso>('ingresso.decidi', { id, come, ...conTag, ...(motivo ? { motivo } : {}) })
      const d = nuovo.decise.find((y) => y.id === id)
      if (d) setUltimo({ titolo: d.titolo, codice: d.decisione?.codice ?? null })
      setX(nuovo); setScarta(false)
    } catch (e) { avvisa((e as Error).message) }
  }
  useEffect(() => {
    const tasto = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea, select') || !v) return
      const k = e.key.toLowerCase()
      if (k === ' ') { e.preventDefault(); const a = lettore.current; if (a) { if (a.paused) a.play().catch(() => avvisa('Questo audio non si apre')); else a.pause() } }
      else if (k === 'b') decidi('brano')
      else if (k === 'e') decidi('effetto')
      else if (k === 's') setScarta(true)
      else if (k === 'arrowright') setI((n) => Math.min(n + 1, lista.length - 1))
      else if (k === 'arrowleft') setI((n) => Math.max(n - 1, 0))
    }
    window.addEventListener('keydown', tasto)
    return () => window.removeEventListener('keydown', tasto)
  }, [v, lista, tipo, tag])
  if (!x) return <section className="su-vista"><p className="ng-tenue">…</p></section>
  return <section className="su-vista">
    <h2>Ingresso audio</h2>
    <p className="ng-tenue">Tutti gli audio da importare, brani ed effetti, entrano da qui. Il programma ha già scartato da solo quelli senza licenza ammessa, muti, distorti o doppi; gli altri li ascolti tu.</p>
    <Nota n={2} titolo="Come si smista">Ascolta (spazio), guarda i tag che la filiera ha trovato da sola, ordinati per sicurezza, e correggili se serve (è la tua revisione, resta scritta nei passi), poi decidi: <b>B</b> tieni come brano, <b>E</b> tieni come effetto, <b>S</b> scarta col motivo. Le frecce passano all'audio prima o dopo. Chi tieni passa subito dalla filiera (licenza, analisi, tag, nome NG e codice, revisione) ed entra nella sua libreria; chi scarti va nel censimento col motivo, per sapere cosa manca.</Nota>
    <div className="ng-riga">
      <b>{x.daAscoltare.length}</b> da ascoltare · {x.decise.filter((y) => y.decisione?.come !== 'scarta').length} tenuti · {x.decise.filter((y) => y.decisione?.come === 'scarta').length} scartati da te · {x.scremate.length} scartati in automatico
      <select value={filtro} onChange={(e) => { setFiltro(e.target.value as typeof filtro); setI(0) }} aria-label="Quali ascoltare">
        <option value="tutti">tutti</option><option value="brano">proposti come brani</option><option value="effetto">proposti come effetti</option>
      </select>
    </div>
    {ultimo && <p className="ng-tenue" aria-live="polite">«{ultimo.titolo}» {ultimo.codice ? `è entrato come ${ultimo.codice}` : 'è nel censimento'}.</p>}
    {v ? <div className="su-ingresso">
      <p><small className="ng-tenue">{i + 1} di {lista.length} · proposto come <b>{v.proposta}</b></small><br />
        <b>{v.titolo}</b><br />
        <small>{v.autore || 'autore ?'} · {v.licenza} · {v.servizio}{v.fonte && <> · <a href={v.fonte} target="_blank" rel="noopener">fonte</a></>} · {mmss(v.durata)}{v.lufs !== null ? ` · ${v.lufs} LUFS` : ''}</small><br />
        {v.tag.length > 0 && <small className="ng-tenue">{v.tag.join(' · ')}</small>}</p>
      <audio key={v.id} ref={lettore} src={`/api/ingresso?id=${encodeURIComponent(v.id)}`} controls autoPlay preload="auto" />
      {v.analisi.some((r) => r.esito !== 'ok') && <ul className="su-note">{v.analisi.filter((r) => r.esito !== 'ok').map((r, k) => <li key={k}><small>{r.esito === 'no' ? '✗' : '?'} {r.testo}</small></li>)}</ul>}
      <div className="su-tag-ingresso">
        <div className="ng-riga"><b>Tag della filiera</b>
          <button type="button" className="mini" aria-pressed={tipo === 'effetto'} onClick={() => cambiaTipo('effetto')}>da effetto</button>
          <button type="button" className="mini" aria-pressed={tipo === 'brano'} onClick={() => cambiaTipo('brano')}>da brano</button>
          <small className="ng-tenue">clic per spegnere o riaccendere: è la tua revisione</small></div>
        {FASCE.map(([nome, min, max]) => {
          const qui = v.tagProposti[tipo].filter((y) => y.sicurezza >= min && y.sicurezza < max)
          return qui.length > 0 && <div key={nome} className="su-chip"><small className="ng-tenue">{nome}</small>
            {qui.map((y) => <button key={y.tag} type="button" className="mini" aria-pressed={tag.includes(y.tag)} onClick={() => accendi(y.tag)}>{y.tag} <small>{y.sicurezza}%</small></button>)}</div>
        })}
        {v.tagProposti[tipo].length === 0 && <p className="ng-tenue"><small>La filiera non ha trovato tag nel nome e nella fonte: aggiungili tu.</small></p>}
        <details><summary>Aggiungi altri tag ({tag.filter((k) => !v.tagProposti[tipo].some((y) => y.tag === k)).join(', ') || 'nessuno'})</summary>
          {Object.entries(x.faccette[tipo]).map(([faccetta, parole]) => <div key={faccetta} className="su-chip"><small className="ng-tenue">{faccetta}</small>
            {parole.filter((k) => !v.tagProposti[tipo].some((y) => y.tag === k)).map((k) => <button key={k} type="button" className="mini" aria-pressed={tag.includes(k)} onClick={() => accendi(k)}>{k}</button>)}</div>)}
        </details>
      </div>
      <div className="ng-riga su-azioni">
        <button type="button" onClick={() => decidi('brano')}>Tieni come brano <kbd>B</kbd></button>
        <button type="button" onClick={() => decidi('effetto')}>Tieni come effetto <kbd>E</kbd></button>
        <button type="button" aria-expanded={scarta} onClick={() => setScarta(!scarta)}>Scarta <kbd>S</kbd></button>
        <button type="button" className="mini" onClick={() => setI(Math.max(i - 1, 0))}>←</button><button type="button" className="mini" onClick={() => setI(Math.min(i + 1, lista.length - 1))}>→</button>
      </div>
      {scarta && <p className="su-perche">Perché? {MOTIVI.map((m) => <button key={m} type="button" className="mini" onClick={() => decidi('scarta', v.id, m)}>{m}</button>)}</p>}
    </div> : <p className="n">Niente da ascoltare{filtro !== 'tutti' ? ' con questo filtro' : ''}.</p>}
    {x.decise.length > 0 && <details><summary>Decisi ({x.decise.length})</summary><ul className="su-lista">{x.decise.slice().reverse().map((d) => <li key={d.id}>
      <span><b>{d.titolo}</b> <small className="ng-tenue">{d.decisione?.come === 'scarta' ? `scartato: ${d.decisione.motivo}` : `${d.decisione?.come} · ${d.decisione?.codice}`}</small></span>
      {d.decisione?.come === 'scarta' && <button type="button" className="mini" onClick={() => decidi('rimetti', d.id)}>rimetti in ascolto</button>}
      {d.decisione?.codice && <details><summary>Passi</summary><Filiera codice={d.decisione.codice} /></details>}
    </li>)}</ul></details>}
    <details open={vediScremate} onToggle={(e) => setVediScremate((e.target as HTMLDetailsElement).open)}><summary>Scartati in automatico ({x.scremate.length}): {Object.entries(x.perMotivo).map(([k, n]) => `${k} ${n}`).join(' · ')}</summary>
      {vediScremate && <ul className="su-lista">{x.scremate.map((d) => <li key={d.id}><span>{d.titolo} <small className="ng-tenue">{d.scrematura}</small></span>
        {!/licenza/.test(d.scrematura ?? '') && <button type="button" className="mini" onClick={() => decidi('rimetti', d.id)}>rimetti in ascolto</button>}</li>)}</ul>}
    </details>
  </section>
}
