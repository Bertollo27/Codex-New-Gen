// La BACHECA nella pagina: la scheda pronta del fuoco, le fasce del registro, i fissati, le uscite e le mosse,
// e la scheda intera che si apre sopra. Tutto quello che si vede lo decide il server (bacheca.*); qui si disegna
// e si mandano i gesti. Clic = l'azione leggera, doppio clic = la sua versione decisa (regola I10).

import { useCallback, useEffect, useRef, useState } from 'react'
import { azione } from '../server.ts'
import { icona } from '../icone.ts'
import { Icona } from '../Icona.tsx'
import type { Bacheca as DatiBacheca, CartaBacheca, FamigliaBolla, Foglia, Fuoco, MondoBolle, Schermata, Scheda } from '../../../condiviso/tipi.ts'

/** Il solo disegno di un'icona della legenda (dentro un bottone che fa già da cornice); niente se il codice non c'è. */
const Ic = ({ k }: { k: string }) => { const i = icona(k); return i ? <svg className="ng-disegno" viewBox="0 0 512 512" fill="currentColor" aria-hidden="true" dangerouslySetInnerHTML={{ __html: i.svg }} /> : null }
const nomePulito = (n: string) => n.replace(/ · \d+$/, '')

export function Bacheca({ ambiente, tab, vai, avvisa }: { ambiente: string; tab?: Schermata; vai: (s: Schermata) => void; avvisa: (t: string) => void }) {
  const [b, setB] = useState<DatiBacheca | null>(null)
  const [scheda, setScheda] = useState<Scheda | null>(null)
  const [colori, setColori] = useState<Record<string, string>>({})
  const [mazzo, setMazzo] = useState<string | null>(null)
  const errore = useCallback((e: Error) => avvisa(e.message), [avvisa])
  const fai = useCallback((nome: string, dati?: unknown) => azione<DatiBacheca>(nome, dati).then(setB, errore), [errore])
  useEffect(() => { fai('bacheca.leggi'); azione<MondoBolle>('bolle.mondo').then((m) => setColori(Object.fromEntries(m.categorie.map((c) => [c.id, c.colore]))), errore) }, [fai, errore])
  // la scheda aperta (e la sua sezione) arriva dal server ogni volta che la Bacheca cambia
  useEffect(() => {
    if (!b?.aperta) { setScheda(null); return }
    azione<Scheda | null>('bacheca.scheda', { ambiente }).then(setScheda, errore)
  }, [b?.aperta, b?.sezione, b?.pila, b?.tenute, ambiente, errore])
  const col = (f: FamigliaBolla) => colori[f] ?? '#777'

  const metti = (id: string) => azione<Fuoco>('fuoco.metti', { id })
  const riprendi = async (voce: string) => {
    // un fissato si riapre al volo in Mappa e Glifo: fuoco sulla sua bolla e petali aperti fino a lui
    const [e, pk, v] = voce.split('.')
    await metti(e)
    await azione('fuoco.apri', { petalo: `${e}.${pk}`, giro: 0 })
    if (v) await azione('fuoco.apri', { petalo: voce, giro: 1 })
    avvisa('Riaperto in Mappa e Glifo'); fai('bacheca.leggi')
  }
  const tasto = useRef<(e: KeyboardEvent) => void>(null!)
  tasto.current = (e) => {
    const t = e.target as HTMLElement
    if (t.closest('[contenteditable], input, textarea, select')) { if (e.key === 'Escape') t.blur(); return }
    if (e.key === 'Escape' && b?.aperta) fai('bacheca.chiudi')
    if (e.key === 'Tab' && tab && !b?.aperta) { e.preventDefault(); vai(tab) }
  }
  useEffect(() => { const k = (e: KeyboardEvent) => tasto.current(e); window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k) }, [])

  const carta = (c: CartaBacheca, sonno = false) => (
    <div key={c.id} className={`ca${sonno ? ' sonno' : ''}`} role="button" tabIndex={0} style={{ '--c': col(c.f) } as React.CSSProperties}
      onClick={() => fai('bacheca.apri', { id: c.id, sezione: c.riapre })}
      onDoubleClick={async () => { await metti(c.id); fai('bacheca.apri', { id: c.id, sezione: c.riapre }) }}
      onKeyDown={(e) => { if (e.key === 'Enter') fai('bacheca.apri', { id: c.id, sezione: c.riapre }) }}>
      <b className="nome">{c.nome}</b>
      <button type="button" className="pin" aria-pressed={c.pin} title={c.pin ? 'Togli da Tenute' : 'Tieni: non dorme e non esce mai'}
        onClick={(e) => { e.stopPropagation(); fai('bacheca.tieni', { id: c.id }) }}>{c.pin ? 'Tenuta' : 'Tieni'}</button>
      <small>{c.tipo}{c.stato ? ` · ${c.stato}` : ''}</small>
      <div className="mo">{c.scritta && <span className="s">scritta</span>}{c.passaggio && <span>di passaggio</span>}{c.riapre && <span>riapre su una sezione</span>}<span>{c.fa}</span></div>
    </div>
  )
  const fasciaH = (t: string, n: string, dentro: React.ReactNode, vuota: string, pieno: boolean) =>
    <section className="fa"><h3>{t} <small>{n}</small></h3>{pieno ? dentro : <p className="n">{vuota}</p>}</section>

  if (!b) return <div className="ng-bacheca" />
  return (
    <div className="ng-bacheca" onPointerEnter={() => fai('bacheca.guardo', { si: true })} onPointerLeave={() => fai('bacheca.guardo', { si: false })}>
      <div className="fasce">
        <div className="testa"><b>Bacheca</b><span>Tavolo · {b.scena} · {b.ora}</span></div>
        <div className="sim" aria-label="Prova del tempo (lo darà il motore del tempo)">
          <span className="ng-tenue">Prova:</span>
          <button type="button" className="ch" onClick={() => fai('bacheca.tempo')}>+20 min</button>
          <button type="button" className="ch" onClick={() => fai('bacheca.scena')}>⇢ Cambia scena</button>
          <button type="button" className="ch" onClick={() => fai('bacheca.fine')}>Fine sessione</button>
          <span className="seg" title="Pulizia: stesse regole, soglie diverse">{b.profili.map((p) =>
            <button key={p.id} type="button" aria-pressed={b.profilo === p.id} onClick={() => fai('bacheca.pulizia', { profilo: p.id })}>{p.nome}</button>)}</span>
        </div>
        <div className="pr">{b.pronta ? <>
          <span>Pronta in silenzio:</span>
          <button type="button" className="nome" style={{ '--c': col(b.pronta.f) } as React.CSSProperties} onClick={() => fai('bacheca.apri', { id: b.pronta!.id })}>{b.pronta.nome}</button>
          <small>{b.pronta.giaDentro ? 'già in bacheca, la ritrovi dove l\'avevi lasciata' : 'non entra nel registro finché non tocchi il titolo'}</small>
        </> : <span>Niente in focus: tocca una bolla in Mappa o nel Glifo.</span>}</div>
        {b.attesa && <p className="attesa">Riordino in pausa mentre guardi ({b.attesa})</p>}
        {fasciaH('Fissati', 'voci e foglie fissate: un clic le riapre in Mappa e Glifo', b.fissati.map((x) =>
          <button key={x.id} type="button" className="fis" style={{ '--c': col(x.f) } as React.CSSProperties} onClick={() => riprendi(x.id)}
            onDoubleClick={() => fai('bacheca.apri', { id: x.id.split('.')[0], sezione: x.id })}>{x.nome}</button>), 'Nessuno: si fissano dalla scheda.', b.fissati.length > 0)}
        {fasciaH('Tenute', 'non dormono e non escono mai', b.tenute.map((c) => carta(c)), 'Nessuna.', b.tenute.length > 0)}
        {fasciaH('Adesso', 'vicine al focus e alla scena', b.adesso.map((c) => carta(c)), 'Niente di vicino.', b.adesso.length > 0)}
        {fasciaH('Di recente', 'aperte da poco, lontane dalla scena', b.recenti.map((c) => carta(c)), 'Nessuna.', b.recenti.length > 0)}
        {fasciaH('Dormienti', 'a mazzetti per filo (quest, luogo, tipo): tocca per aprire', b.dormienti.map((m) => <div key={m.filo}>
          <button type="button" className="mz" style={{ '--c': col(m.carte[0].f) } as React.CSSProperties} onClick={() => setMazzo(mazzo === m.filo ? null : m.filo)}>
            <b>{m.filo}</b> <small>{m.carte.length} {m.carte.length > 1 ? 'schede' : 'scheda'}: {m.carte.map((c) => c.nome).join(', ')}</small></button>
          {mazzo === m.filo && m.carte.map((c) => carta(c, true))}
        </div>), 'Nessuna.', b.dormienti.length > 0)}
        <details className="fa"><summary><b>Uscite</b> <small>{b.uscite.length}: niente si cancella, la scheda vera resta nel mondo</small></summary>
          {b.uscite.map((u) => <p key={u.id + u.ora} className="n">{u.nome} · alle {u.ora} <button type="button" className="ch" onClick={() => fai('bacheca.rimetti', { id: u.id })}>Riapri</button></p>)}
          {!b.uscite.length && <p className="n">Ancora nessuna.</p>}
        </details>
        <section className="fa log"><h3>La bacheca ha fatto</h3>
          {b.mosse.map((m, i) => <p key={i}>{m}</p>)}
          {!b.mosse.length && <p className="n">Ancora niente: ogni mossa automatica lascia una riga.</p>}
          <button type="button" className="ch" disabled={!b.annullabile} onClick={() => fai('bacheca.annulla')}><Icona codice="gi-2941" /> Annulla</button>
        </section>
      </div>
      {scheda && <div className="velo" onClick={(e) => { if (e.target === e.currentTarget) fai('bacheca.chiudi') }}>
        <CartaScheda s={scheda} col={col} fai={fai} errore={errore} />
      </div>}
    </div>
  )
}

export function CartaScheda({ s, col, fai, errore }: { s: Scheda; col: (f: FamigliaBolla) => string; fai: (n: string, d?: unknown) => void; errore: (e: Error) => void }) {
  const parti = s.sezione?.split('.') ?? [], sez = parti[1]
  const foglia = s.foglie.find((f) => f.id === `${s.id}.${sez}`)
  const sezione = (z: string) => fai('bacheca.sezione', { sezione: z })
  const pin = (k: string, lab: string) => <button type="button" className="pinv" aria-pressed={s.fissati.includes(k)} title="Fissa: la riprendi al volo da Mappa e Glifo" aria-label={`Fissa ${lab}`}
    onClick={() => fai('bacheca.fissa', { voce: k })}>{s.fissati.includes(k) ? 'Fissata' : 'Fissa'}</button>
  const anteprima = (f: Foglia) => f.voci ? (f.voci[0] ? `${f.voci[0].nome}: ${f.voci[0].testo}` : '') : f.testo
  const conto = (f: Foglia) => f.voci ? `${f.voci.length} voci · ${f.conta!.attiva} attive` : f.figli.length ? `${f.figli.length} voci` : ''
  const scritto = useRef<ReturnType<typeof setTimeout>>(undefined)
  const scrivi = (pid: string, testo: string) => {
    clearTimeout(scritto.current)
    scritto.current = setTimeout(() => { azione('bolle.scrivi', { petalo: pid, campo: 't', testo }).then(() => fai('bacheca.scritto', { id: s.id }), errore) }, 400)
  }
  const collegati = sez === 'coll'
  return (
    <article className="carta" style={{ '--c': col(s.f) } as React.CSSProperties} aria-label={`Scheda di ${s.nome}`}>
      <header>
        {s.indietro && <button type="button" className="x" onClick={() => fai('bacheca.indietro')} aria-label="Torna alla scheda di prima">←</button>}
        <h2>{s.nome}</h2><span>{s.tipo}{s.stato ? ` · ${s.stato}` : ''}</span>
        {s.tenuta !== null && <button type="button" className="ch" onClick={() => fai('bacheca.tieni', { id: s.id })}>{s.tenuta ? 'Tenuta' : 'Tieni'}</button>}
        <button type="button" className="x" onClick={() => fai('bacheca.chiudi')} aria-label="Chiudi la scheda">×</button>
      </header>
      {!sez ? <div className="foglieB">
        {s.foglie.map((f) => <button key={f.id} type="button" className={`fB${f.nasce ? '' : ' spenta'}`} style={{ '--k': f.colore } as React.CSSProperties} onClick={() => sezione(f.id)}>
          <b>{nomePulito(f.nome)}</b><span>{anteprima(f)}</span><small>{conto(f)}{f.nasce ? '' : ' · non è un petalo adesso'}</small></button>)}
        <button type="button" className="fB" style={{ '--k': col('luogo') } as React.CSSProperties} onClick={() => sezione(`${s.id}.coll`)}><b>Collegati</b><span>{s.collegati.map((c) => c.nome).join(', ')}</span></button>
      </div> : <>
        <nav className="giro">
          <button type="button" className="g0" onClick={() => sezione('')}>Generale</button>
          {s.foglie.map((f) => <button key={f.id} type="button" style={{ '--k': f.colore } as React.CSSProperties} className={`${sez === f.id.split('.')[1] ? 'qui' : ''}${f.nasce ? '' : ' spenta'}`} onClick={() => sezione(f.id)}>
            <Ic k={f.icona} /><span>{nomePulito(f.nome)}</span></button>)}
          <button type="button" style={{ '--k': col('luogo') } as React.CSSProperties} className={collegati ? 'qui' : ''} onClick={() => sezione(`${s.id}.coll`)}><span>Collegati</span></button>
        </nav>
        {collegati || !foglia ? <section className="intera" style={{ '--k': col('luogo') } as React.CSSProperties}><h4>Collegati</h4>
          <div className="coll">{s.collegati.map((c) => <button key={c.id} type="button" style={{ '--c': col(c.f) } as React.CSSProperties} onClick={() => fai('bacheca.apri', { id: c.id, collegato: true })}>{c.nome}</button>)}</div>
        </section> : foglia.voci ? <section className="intera" style={{ '--k': foglia.colore } as React.CSSProperties}>
          <h4>{nomePulito(foglia.nome)} <small>{foglia.conta!.attiva} attive · {foglia.conta!.vicina} vicine · {foglia.conta!.riserva} in riserva</small>{pin(foglia.id, foglia.nome)}</h4>
          <ul className="voci">{[...new Set(foglia.voci.map((v) => v.ambito))].map((am) => <li key={am} className="amb"><i>{am}</i><ul>
            {foglia.voci!.filter((v) => v.ambito === am).map((v) => <li key={v.id} className={`voce ${v.stato}${s.sezione === v.id ? ' qui' : ''}`}>
              <span className="st">{v.stato}</span><b>{v.nome}</b>{v.fondamentale && <em> fondamentale</em>}: {v.testo} {pin(v.id, v.nome)}</li>)}
          </ul></li>)}</ul>
        </section> : <section className="intera" style={{ '--k': foglia.colore } as React.CSSProperties}>
          <h4>{nomePulito(foglia.nome)}{!foglia.nasce && <small>non è un petalo adesso</small>}{pin(foglia.id, foglia.nome)}</h4>
          <div contentEditable spellCheck={false} data-vuota="Ancora vuota: scrivi qui" onInput={(e) => scrivi(foglia.id, e.currentTarget.textContent ?? '')}
            ref={(el) => { if (el && document.activeElement !== el && el.textContent !== foglia.testo) el.textContent = foglia.testo }} />
          {foglia.figli.length > 0 && <ul>{foglia.figli.map((f) => <li key={f.id} className={s.sezione === f.id ? 'qui' : ''}><b>{f.nome}</b>: {f.testo}</li>)}</ul>}
          <p className="perche">Quando nasce come petalo: {foglia.quando}</p>
        </section>}
      </>}
    </article>
  )
}
