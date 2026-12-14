// Il TOOL A BOLLE nella pagina: la scena (Mappa o Glifo) con i filtri comuni. Chiede al server il mondo, il fuoco
// e i petali, e gli manda i gesti come azioni. Tab passa all'altra vista del tool tenendo il fuoco; Esc fa un passo indietro.

import { useCallback, useEffect, useRef, useState } from 'react'
import { azione } from '../server.ts'
import { creaScena, type Gesti, type Vista } from './scena.ts'
import type { Fuoco, MondoBolle, Petalo, Schermata } from '../../../condiviso/tipi.ts'

type Filtri = { spente: string[]; legamiSpenti: string[]; soglia: 1 | 2 | 3; sempre: string[] }
const FILTRI_BASE: Filtri = { spente: [], legamiSpenti: [], soglia: 2, sempre: [] }
const leggiFiltri = (): Filtri => { try { return { ...FILTRI_BASE, ...JSON.parse(localStorage.getItem('ng.filtri-bolle') ?? '{}') } } catch { return FILTRI_BASE } }
const SOGLIE: [1 | 2 | 3, string][] = [[1, 'tutti'], [2, 'utili'], [3, 'importanti']]

/** Clic accende o spegne; doppio clic = solo questa (di nuovo: tornano tutte). */
const accendi = (spente: string[], k: string) => spente.includes(k) ? spente.filter((x) => x !== k) : [...spente, k]
const solo = (spente: string[], k: string, tutte: string[]) => { const altre = tutte.filter((x) => x !== k); return altre.every((x) => spente.includes(x)) && !spente.includes(k) ? [] : altre }

export function ToolBolle({ vista, ambiente, tab, bacheca, vai, avvisa }: { vista: Vista; ambiente: string; tab?: Schermata; bacheca?: Schermata; vai: (s: Schermata) => void; avvisa: (t: string) => void }) {
  const tela = useRef<HTMLDivElement>(null), vuoto = useRef<HTMLSpanElement>(null)
  const scena = useRef<ReturnType<typeof creaScena> | null>(null)
  const [mondo, setMondo] = useState<MondoBolle | null>(null)
  const [fuoco, setFuoco] = useState<Fuoco | null>(null)
  const [petali, setPetali] = useState<Petalo[]>([])
  const [filtri, setFiltri] = useState<Filtri>(leggiFiltri)
  const cambiaFiltri = (f: Filtri) => { setFiltri(f); localStorage.setItem('ng.filtri-bolle', JSON.stringify(f)) }

  const errore = useCallback((e: Error) => avvisa(e.message), [avvisa])
  const caricaPetali = useCallback((id: string | null) => {
    if (!id) { setPetali([]); return }
    azione<Petalo[]>('bolle.petali', { id, contesto: { ambiente: ambiente === 'officina' ? 'officina' : 'tavolo', momento: 'esplorazione', schermata: vista } }).then(setPetali, errore)
  }, [ambiente, vista, errore])
  useEffect(() => { azione<MondoBolle>('bolle.mondo').then(setMondo, errore); azione<Fuoco>('fuoco.leggi').then(setFuoco, errore) }, [errore])
  useEffect(() => { caricaPetali(fuoco?.id ?? null) }, [fuoco?.id, caricaPetali])

  // i gesti della scena diventano azioni; la risposta è il fuoco nuovo
  const gesti = useRef<Gesti>(null!)
  gesti.current = {
    metti: (id) => azione<Fuoco>('fuoco.metti', { id }).then(setFuoco, errore),
    apri: (petalo, giro, chiudi) => azione<Fuoco>('fuoco.apri', { petalo, giro, chiudi }).then(setFuoco, errore),
    indietro: () => azione<Fuoco>('fuoco.indietro').then(setFuoco, errore),
    scrivi: (petalo, campo, testo) => azione('bolle.scrivi', { petalo, campo, testo }).then(() => caricaPetali(fuoco?.id ?? null), errore),
    scheda: (id, sezione) => { if (bacheca) azione('bacheca.apri', { id, sezione }).then(() => vai(bacheca), errore) },
    aggiungi: (petalo) => azione<string>('bolle.aggiungi', { petalo }).then(async (id) => { caricaPetali(fuoco?.id ?? null); const giro = petalo.split('.').length - 1; setFuoco(await azione<Fuoco>('fuoco.apri', { petalo: id, giro })) }, errore),
  }
  useEffect(() => {
    const s = creaScena(tela.current!, vista, {
      metti: (id) => gesti.current.metti(id), apri: (p, g, c) => gesti.current.apri(p, g, c), indietro: () => gesti.current.indietro(),
      scrivi: (p, c, t) => gesti.current.scrivi(p, c, t), aggiungi: (p) => gesti.current.aggiungi(p), scheda: (i, z) => gesti.current.scheda(i, z),
    }, vuoto.current!)
    scena.current = s
    return () => { s.chiudi(); scena.current = null }
  }, [vista])
  useEffect(() => {
    if (mondo && fuoco) scena.current?.aggiorna({ mondo, fuoco, petali, spente: new Set(filtri.spente), legamiSpenti: new Set(filtri.legamiSpenti), soglia: filtri.soglia, sempre: new Set(filtri.sempre) })
  }, [mondo, fuoco, petali, filtri])

  // Esc: un passo indietro. Tab: l'altra vista del tool, col fuoco che resta
  useEffect(() => {
    const tasto = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement
      if (t.closest('[contenteditable], input, textarea, select')) { if (e.key === 'Escape') t.blur(); return }
      if (e.key === 'Escape') gesti.current.indietro()
      if (e.key === 'Tab' && tab) { e.preventDefault(); vai(tab) }
    }
    window.addEventListener('keydown', tasto)
    return () => window.removeEventListener('keydown', tasto)
  }, [tab, vai])

  const ent = (mondo?.bolle ?? []).filter((b) => b.f !== 'luogo')
  const categorie = (mondo?.categorie ?? []).filter((c) => c.id !== 'luogo')
  const tipi = (mondo?.tipiLegame ?? []).filter((t) => mondo!.legami.some((l) => l.tipo === t.id))
  const spenti = filtri.spente.length + filtri.legamiSpenti.length
  return (
    <div className={`ng-bolle ${vista}`}>
      <div ref={tela} className="ng-bolle-tela" />
      <span ref={vuoto} className="vuoto" />
      <details className="ng-filtri" onPointerDown={(e) => e.stopPropagation()}>
        <summary>Filtri{vista === 'mappa' ? <> · legami <b>{SOGLIE.find((s) => s[0] === filtri.soglia)![1]}</b></> : spenti ? ` · ${spenti} spenti` : ''} ▾</summary>
        <div className="fin"><span>Mostra</span>
          {categorie.map((c) => <button key={c.id} type="button" className="ch" aria-pressed={!filtri.spente.includes(c.id)} title={`Clic: mostra o nascondi · doppio clic: solo ${c.nome}`}
            onClick={() => cambiaFiltri({ ...filtri, spente: accendi(filtri.spente, c.id) })} onDoubleClick={() => cambiaFiltri({ ...filtri, spente: solo(filtri.spente, c.id, categorie.map((x) => x.id)) })}>
            {c.nome} <small>{ent.filter((b) => b.f === c.id).length}</small></button>)}
        </div>
        <div className="fin"><span>Legami</span>
          {tipi.map((t) => <button key={t.id} type="button" className="ch" aria-pressed={!filtri.legamiSpenti.includes(t.id)} style={{ '--l': t.colore } as React.CSSProperties} title="Clic: mostra o nascondi · doppio clic: solo questi"
            onClick={() => cambiaFiltri({ ...filtri, legamiSpenti: accendi(filtri.legamiSpenti, t.id) })} onDoubleClick={() => cambiaFiltri({ ...filtri, legamiSpenti: solo(filtri.legamiSpenti, t.id, tipi.map((x) => x.id)) })}>
            <i className="tl" />{t.nome} <small>{mondo!.legami.filter((l) => l.tipo === t.id).length}</small></button>)}
        </div>
        {vista === 'mappa' && <div className="fin"><span>Grado</span>
          <span className="seg">{SOGLIE.map(([g, n]) => <button key={g} type="button" aria-pressed={filtri.soglia === g} onClick={() => cambiaFiltri({ ...filtri, soglia: g })}>{n}</button>)}</span>
          <span>e sempre</span>
          {(['quest', 'pg', 'ogg'] as const).map((f) => <button key={f} type="button" className="ch" aria-pressed={filtri.sempre.includes(f)}
            onClick={() => cambiaFiltri({ ...filtri, sempre: accendi(filtri.sempre, f) })}>{categorie.find((c) => c.id === f)?.nome}</button>)}
        </div>}
      </details>
      {fuoco?.carattere && <p className="ng-carattere" title="Il carattere del tipo">{fuoco.carattere}</p>}
    </div>
  )
}
