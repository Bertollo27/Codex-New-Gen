// L'EDITOR DEL PEZZO: filo rosso delle fasi, E strumenti (quello acceso dice per iscritto cosa fa, con i tocchi
// correttivi), F vista con camere, lavoro dell'IA e varianti sorelle, G pannello a cinque linguette. Solo interfaccia:
// la foto è provvisoria finché non entra il visore 3D comune.
import { useEffect, useState } from 'react'
import { DisegnoPezzo } from './DisegnoPezzo.tsx'
import type { Avviso, Chiedi } from './Pezzi.tsx'
import type { EditorPezzo, Famiglia, Punto, Strumento } from '../../forme/pezzi.ts'

type Linguetta = 'parti' | 'misure' | 'superficie' | 'note' | 'scheda'
const LINGUETTE: { id: Linguetta; nome: string }[] = [
  { id: 'parti', nome: 'Parti e varianti' }, { id: 'misure', nome: 'Misure' }, { id: 'superficie', nome: 'Superficie' },
  { id: 'note', nome: "Note per l'IA" }, { id: 'scheda', nome: 'Scheda NG' },
]
const CAMERE = ['Luogo 90°', 'Zona 80°', 'Libera']
const CURSORI: { k: string; nome: string; min: number; max: number }[] = [
  { k: 'tinta', nome: 'Tinta', min: -30, max: 30 }, { k: 'saturazione', nome: 'Saturazione', min: 0, max: 200 }, { k: 'luce', nome: 'Luce', min: 50, max: 150 },
  { k: 'contrasto', nome: 'Contrasto', min: 50, max: 150 }, { k: 'scala', nome: 'Scala della trama', min: 25, max: 400 },
  { k: 'smussi', nome: 'Maschera: smussi chiari', min: 0, max: 100 }, { k: 'polvere', nome: 'Maschera: polvere in alto', min: 0, max: 100 }, { k: 'sporco', nome: 'Maschera: sporco dal basso', min: 0, max: 100 },
]
const FAMIGLIE: Famiglia[] = ['legno', 'pietra', 'metallo']

interface Props { chiedi: Chiedi; avvisa: (a: Avviso) => void; codice: string; scegli: (c: string) => void }

export function PezziEditor({ chiedi, avvisa, codice, scegli }: Props) {
  const [ed, setEd] = useState<EditorPezzo | null>(null)
  const [strumenti, setStrumenti] = useState<Strumento[]>([])
  const [acceso, setAcceso] = useState('parte')
  const [parte, setParte] = useState<string | null>(null)
  const [linguetta, setLinguetta] = useState<Linguetta>('parti')
  const [camera, setCamera] = useState(CAMERE[1])
  const [grado, setGrado] = useState(0.5)
  const [zona, setZona] = useState('')
  const [punto, setPunto] = useState<{ punto: Punto; parte: string | null } | null>(null)

  useEffect(() => { chiedi<Strumento[]>('mondo3d.pezzi.strumenti').then((l) => l && setStrumenti(l)) }, [chiedi])
  useEffect(() => { setParte(null); chiedi<EditorPezzo>('mondo3d.editor.leggi', { variante: codice }).then((e) => e && setEd(e)) }, [chiedi, codice])
  if (!ed) return <main className="pz-ed"><p className="pz-vuoto">Carico…</p></main>

  const fai = async (nome: string, dati: object, detto?: string) => {
    const e = await chiedi<EditorPezzo & { avviso?: string }>(nome, { variante: codice, ...dati })
    if (!e) return
    setEd(e)
    if (e.avviso || detto) avvisa({ testo: e.avviso ?? detto!, annulla: () => chiedi<EditorPezzo>('mondo3d.editor.annulla', { variante: codice }).then((x) => x && setEd(x)) })
  }
  const s = strumenti.find((x) => x.id === acceso)
  const zonaTocco = zona || parte || ed.pezzo.parti[0]
  const tocca = (p: string | null, pt: Punto) => {
    if (acceso === 'punto') { setPunto({ punto: pt, parte: p }); setLinguetta('note') } else { setParte(p); if (p) setZona(p) }
  }
  const gruppi = [...new Set(strumenti.map((x) => x.gruppo))]
  const v = ed.variante

  return (
    <main className="pz-ed">
      {/* filo rosso */}
      <div className="pz-filo">
        <b>{ed.pezzo.nome} · {v.nome}</b> <code>{v.codice}</code>
        <ol>{ed.fasi.map((f) => <li key={f.nome} className={`pz-fase-${f.stato}`}>{f.stato === 'fatta' ? '✓ ' : ''}{f.nome}</li>)}</ol>
        <span className="pz-quieto">{ed.minimo}</span>
      </div>
      <div className="pz-ed-azioni">
        <button type="button" onClick={() => fai('mondo3d.editor.annulla', {})} title="Torna al passo di prima">↶ Annulla</button>
        <button type="button" onClick={() => fai('mondo3d.editor.salva', {}, 'Salvata come versione nuova: la foto si rifà da sola')}>💾 Salva versione</button>
        <select aria-label="Versioni" defaultValue="">{ed.versioni.map((x) => <option key={x}>{x}</option>)}</select>
        <span className="pz-spazio" />
        <button type="button" className="pz-primario" onClick={async () => { if (await chiedi('mondo3d.editor.revisione', { variante: codice })) avvisa({ testo: `${v.nome} mandata in revisione` }) }}>Manda in revisione</button>
      </div>

      {/* E · strumenti */}
      <aside className="pz-riq pz-strumenti" aria-label="Strumenti">
        <h2><span className="pz-lettera">E</span> Strumenti</h2>
        {gruppi.map((g) => (
          <div key={g} className="pz-gruppo-strumenti">
            <h3>{g}</h3>
            {strumenti.filter((x) => x.gruppo === g).map((x) => (
              <button key={x.id} type="button" className="pz-strumento" aria-pressed={acceso === x.id} onClick={() => setAcceso(x.id)} title={x.nome}>
                <span className="pz-segno">{x.segno}</span> {x.nome}
              </button>
            ))}
          </div>
        ))}
        {s && (
          <div className="pz-acceso-box" aria-live="polite">
            <h3>Acceso: {s.segno} {s.nome}</h3>
            <p>{s.cosa}</p>
            <ul>{s.consigli.map((c) => <li key={c}>{c}</li>)}</ul>
            {s.opzioni === 'tocco' && (
              <div className="pz-opzioni">
                <label>Grado <input type="range" min={0} max={1} step={0.05} value={grado} onChange={(e) => setGrado(Number(e.target.value))} /> {grado.toFixed(2)}</label>
                <label>Zona <select value={zonaTocco} onChange={(e) => setZona(e.target.value)}>{ed.pezzo.parti.map((p) => <option key={p}>{p}</option>)}</select></label>
                <button type="button" onClick={() => fai('mondo3d.editor.tocco', { strumento: s.id, grado, zona: zonaTocco }, `${s.nome} ${grado.toFixed(2)} su ${zonaTocco}: salvato col pezzo`)}>Applica</button>
              </div>
            )}
            {s.opzioni === 'pennello' && <div className="pz-gruppo-pulsanti">{['Colore', 'Incidi', 'Alza', 'Gomma'].map((m) => <button key={m} type="button">{m}</button>)}</div>}
            {s.opzioni === 'piastra' && <div className="pz-gruppo-pulsanti">{['Ferro', 'Ottone', 'Cuoio'].map((m) => <button key={m} type="button">{m}</button>)}</div>}
          </div>
        )}
        <h3>Tocchi salvati col pezzo</h3>
        {ed.tocchi.length ? <ul className="pz-tocchi">{ed.tocchi.map((t) => {
          const st = strumenti.find((x) => x.id === t.strumento)
          return <li key={t.strumento}>{st?.segno} {st?.nome ?? t.strumento} · {t.grado.toFixed(2)} · {t.zona}
            <button type="button" className="pz-x" onClick={() => fai('mondo3d.editor.tocco.togli', { strumento: t.strumento })} aria-label="Togli il tocco">×</button></li>
        })}</ul> : <p className="pz-quieto">Nessuno: si riapplicano da soli a ogni ridipintura.</p>}
      </aside>

      {/* F · vista */}
      <section className="pz-riq pz-vista" aria-label="Vista del pezzo">
        <div className="pz-filtri">
          <h2><span className="pz-lettera">F</span> Vista</h2>
          <div className="pz-gruppo-pulsanti" role="group" aria-label="Camera">{CAMERE.map((c) => <button key={c} type="button" aria-pressed={camera === c} onClick={() => setCamera(c)}>{c}</button>)}</div>
        </div>
        <div className="pz-foto-grande pz-mira">
          <DisegnoPezzo v={v} tipo={ed.pezzo.tipo} acceso={parte} tocca={tocca} filtro={`brightness(${(ed.superficie.luce ?? 100) / 100}) saturate(${(ed.superficie.saturazione ?? 100) / 100}) contrast(${(ed.superficie.contrasto ?? 100) / 100}) hue-rotate(${ed.superficie.tinta ?? 0}deg)`} />
          {v.note.filter((n) => n.punto).map((n) => <span key={n.numero} className={`pz-puntina pz-segno-${n.segno === '+' ? 'piu' : 'meno'}`} style={{ left: `${n.punto!.x}%`, top: `${n.punto!.y}%` }} title={n.testo}>{n.numero}</span>)}
          {punto && <span className="pz-puntina pz-nuova" style={{ left: `${punto.punto.x}%`, top: `${punto.punto.y}%` }}>＋</span>}
        </div>
        <p className="pz-quieto">{parte ? `Parte scelta: ${parte}` : 'Tutto il pezzo'} · camera {camera} · foto provvisoria, il modello girevole arriva col visore 3D comune</p>
        <div className="pz-ia">
          <b>IA:</b> {ed.ia.lavoro}
          <ol>{ed.ia.fasi.map((f, i) => <li key={f} className={i < ed.ia.fase ? 'pz-fase-fatta' : i === ed.ia.fase ? 'pz-fase-ora' : 'pz-fase-dopo'}>{f}</li>)}</ol>
        </div>
        <h3>Varianti dello stesso pezzo</h3>
        <div className="pz-striscia-fila">{ed.pezzo.varianti.map((x) => (
          <button key={x.codice} type="button" className={`pz-carta pz-f-${x.fascia}`} aria-pressed={x.codice === codice} onClick={() => scegli(x.codice)}>
            <DisegnoPezzo v={x} tipo={ed.pezzo.tipo} /><span className="pz-carta-nome">{x.nome}</span><span className="pz-voto-tondo">{x.voto ?? '–'}</span>
          </button>
        ))}</div>
      </section>

      {/* G · pannello */}
      <section className="pz-riq pz-pannello" aria-label="Pannello del pezzo">
        <nav className="pz-linguette pz-piccole" role="tablist">{LINGUETTE.map((l) => <button key={l.id} type="button" role="tab" aria-selected={linguetta === l.id} onClick={() => setLinguetta(l.id)}>{l.nome}</button>)}</nav>
        {linguetta === 'parti' && <>
          {ed.parti.map((p) => (
            <fieldset key={p.parte} className={`pz-parte${parte === p.parte ? ' pz-parte-scelta' : ''}`} onFocus={() => setParte(p.parte)}>
              <legend>{p.parte}</legend>
              <label>Famiglia <select value={p.famiglia} onChange={(e) => fai('mondo3d.editor.parte', { parte: p.parte, famiglia: e.target.value })}>{FAMIGLIE.map((f) => <option key={f}>{f}</option>)}</select></label>
              <label>Finitura <select value={p.finitura} onChange={(e) => fai('mondo3d.editor.parte', { parte: p.parte, finitura: e.target.value })}>{p.finiture.map((f) => <option key={f}>{f}</option>)}</select></label>
              <label>Trama <select value={p.trama} onChange={(e) => fai('mondo3d.editor.parte', { parte: p.parte, trama: e.target.value })}>{p.trame.map((f) => <option key={f}>{f}</option>)}</select></label>
              <label>Forma <select value={p.forma} disabled={p.forme.length < 2} onChange={(e) => fai('mondo3d.editor.parte', { parte: p.parte, forma: e.target.value })}>{p.forme.map((f) => <option key={f}>{f}</option>)}</select></label>
            </fieldset>
          ))}
          <p className="pz-quieto">Combinazioni: {ed.combinazioni.tutte} possibili, {ed.combinazioni.escluse} escluse dalle regole, {ed.combinazioni.fatte} fatte, {ed.combinazioni.mancanti} mancano.</p>
          <button type="button" onClick={async () => { const r = await chiedi<{ create: number }>('mondo3d.editor.combinazioni', { pezzo: ed.pezzo.id }); if (r) avvisa({ testo: `L'IA crea ${r.create} combinazioni e le mette in revisione` }) }}>Crea le combinazioni che mancano</button>
        </>}
        {linguetta === 'misure' && <table className="pz-misure"><thead><tr><th>Misura</th><th>Catalogo</th><th>Pezzo (m)</th></tr></thead><tbody>
          {ed.pezzo.misure.map((m) => (
            <tr key={m.nome} className={m.fuori ? 'pz-fuori' : ''}><td>{m.nome}</td><td>{m.catalogo}</td>
              <td><input type="number" step={0.01} min={0.01} defaultValue={m.valore} key={`${m.nome}-${m.valore}`} onBlur={(e) => Number(e.target.value) !== m.valore && fai('mondo3d.editor.misura', { nome: m.nome, valore: Number(e.target.value) })} aria-label={m.nome} />
                {m.fuori && <span title="Oltre il 15% dalla misura del catalogo"> ⚠</span>}</td></tr>
          ))}</tbody></table>}
        {linguetta === 'superficie' && CURSORI.map((c) => (
          <label key={c.k} className="pz-cursore">{c.nome}
            <input type="range" min={c.min} max={c.max} defaultValue={ed.superficie[c.k]} key={`${c.k}-${ed.superficie[c.k]}`} onPointerUp={(e) => fai('mondo3d.editor.superficie', { chiave: c.k, valore: Number(e.currentTarget.value) })} onKeyUp={(e) => fai('mondo3d.editor.superficie', { chiave: c.k, valore: Number(e.currentTarget.value) })} />
            <span>{ed.superficie[c.k]}</span>
          </label>
        ))}
        {linguetta === 'note' && <NoteIA ed={ed} punto={punto} togliPunto={() => setPunto(null)} manda={(testo, tipo) => fai('mondo3d.editor.nota', { testo, tipo, punto: punto?.punto ?? null, parte: punto?.parte ?? parte }, tipo === 'nota' ? 'Nota salvata' : "Richiesta mandata all'IA").then(() => setPunto(null))} />}
        {linguetta === 'scheda' && (
          <dl className="pz-scheda-ng">
            <dt>Scheda</dt><dd><code>{ed.pezzo.sg}</code> · voce del catalogo <code>{ed.pezzo.og}</code></dd>
            <dt>Variante</dt><dd><code>{v.codice}</code> {v.nome}</dd>
            <dt>Parti</dt><dd>{ed.pezzo.parti.join(', ')}</dd>
            <dt>Dove</dt><dd>ceto {v.ceto} · {v.condizione}</dd>
            <dt>Misure</dt><dd>{ed.pezzo.misure.some((m) => m.fuori) ? '⚠ qualche misura oltre il 15% dal catalogo' : 'nel catalogo'}</dd>
            <dt>Tag</dt><dd>{v.tag.map((t) => t.tag).join(', ')}</dd>
            <dt>Voto</dt><dd>{v.voto ?? 'da votare'}</dd>
          </dl>
        )}
      </section>
    </main>
  )
}

function NoteIA({ ed, punto, togliPunto, manda }: { ed: EditorPezzo; punto: { parte: string | null } | null; togliPunto: () => void; manda: (testo: string, tipo: 'richiesta' | 'nota') => void }) {
  const [testo, setTesto] = useState('')
  return <>
    {ed.noteIA.length ? <ol className="pz-note">{ed.noteIA.map((n) => <li key={n.numero}><b>{n.testo}</b> <span className={`pz-stato pz-stato-${n.stato.replace(' ', '-')}`}>{n.stato}</span><div className="pz-quieto">IA: {n.risposta}</div></li>)}</ol>
      : <p className="pz-quieto">Nessuna nota. Con lo strumento «Nota in un punto» la nota resta attaccata alla parte.</p>}
    {punto && <p className="pz-quieto">📍 Puntina su {punto.parte ?? 'il pezzo'} <button type="button" className="pz-link" onClick={togliPunto}>togli</button></p>}
    <textarea rows={3} value={testo} onChange={(e) => setTesto(e.target.value)} placeholder="Cosa deve cambiare l'IA (es. smusso più largo sul bordo del piano)" aria-label="Nota per l'IA" />
    <div className="pz-gruppo-pulsanti">
      <button type="button" className="pz-primario" disabled={!testo.trim()} onClick={() => { manda(testo, 'richiesta'); setTesto('') }}>Chiedi all'IA</button>
      <button type="button" disabled={!testo.trim()} onClick={() => { manda(testo, 'nota'); setTesto('') }}>Solo promemoria</button>
    </div>
  </>
}
