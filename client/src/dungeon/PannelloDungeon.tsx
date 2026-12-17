// Il pannello dell'editor dei dungeon: linguette Dungeon (tipo, profilo e voci a matrioska, ingresso, Rigenera),
// Stanza (funzione, nome, forma, misure, luce, acqua, passaggi e trappole, nota; ✋ tua o ↺ al Codex), Quest (le
// richieste sempre in vista) e Livelli. Mostra e manda azioni.

import { useEffect, useState } from 'react'
import { Nota } from '../Guida.tsx'
import type { DungeonBM, FormaStanzaD, PortaD } from '../../../condiviso/dungeon.ts'

export type SchedaD = 'dungeon' | 'stanza' | 'quest' | 'livelli'
const SCHEDE: [SchedaD, string][] = [['dungeon', 'Dungeon'], ['stanza', 'Stanza'], ['quest', 'Quest'], ['livelli', 'Livelli']]
const TRAPPOLE = ['fossa', 'dardi', 'lama', 'runa', 'gas']
interface Props {
  d: DungeonBM; sel: number | null; scegli: (id: number | null) => void; scheda: SchedaD; setScheda: (s: SchedaD) => void
  fai: (nome: string, dati?: unknown) => Promise<boolean>; avvisa: (t: string) => void
}

export function PannelloDungeon(x: Props) {
  const mancano = x.d.quest.attiva && x.d.quest.richieste.some((r) => r.obbligata && (!r.ok || !r.inFondo))
  return <aside className="zb-pannello" aria-label="Dungeon">
    <Nota n={3} titolo="Il pannello">Dungeon: tipo, profilo e voci a matrioska (blu = dal tipo, arancione = cambiata qui, ↺ torna). Stanza: tutto della stanza scelta. Quest: le richieste da rispettare. Livelli: scendi, aggiungi, cambia tipo.</Nota>
    <header className="zb-schede" role="tablist">{SCHEDE.map(([s, n]) => <button key={s} type="button" role="tab" aria-selected={x.scheda === s} aria-pressed={x.scheda === s} onClick={() => x.setScheda(s)}>{n}{s === 'quest' && mancano ? ' ●' : ''}</button>)}</header>
    <div className="zb-corpo">
      {x.scheda === 'dungeon' && <Generale {...x} />}
      {x.scheda === 'stanza' && <Stanza {...x} />}
      {x.scheda === 'quest' && <Quest {...x} />}
      {x.scheda === 'livelli' && <Livelli {...x} />}
    </div>
  </aside>
}

function Generale({ d, fai }: Props) {
  const [nome, setNome] = useState(d.nome), [vivo, setVivo] = useState<Record<string, number>>({})
  useEffect(() => { setNome(d.nome); setVivo({}) }, [d.nome, d.voci])
  return <section>
    <label>Nome<input value={nome} onChange={(e) => setNome(e.target.value)} onBlur={() => nome !== d.nome && void fai('mappe.dungeon.imposta', { nome })} /></label>
    <div className="zb-due">
      <label>Tipo<select value={d.tipo} onChange={(e) => void fai('mappe.dungeon.imposta', { tipo: e.target.value })}>{d.vocabolario.tipi.map((t) => <option key={t.id} value={t.id}>{t.nome}{t.daVerificare ? ' (da verificare)' : ''}</option>)}</select></label>
      <label>Profilo<select value={d.profilo} onChange={(e) => void fai('mappe.dungeon.imposta', { profilo: e.target.value })}>{d.vocabolario.profili.map((p) => <option key={p}>{p}</option>)}</select></label>
    </div>
    {d.voci.map((v) => <label key={v.k} className={`zb-cursore ${v.qui ? 'qui' : 'tipo'}`}>
      <span>{v.nome}: <b>{vivo[v.k] ?? v.valore}{v.suffisso}</b> <small className={`zb-fonte ${v.qui ? 'qui' : 'tipo'}`}>{v.qui ? 'cambiata qui' : 'dal tipo'}</small>
        {v.qui && <button type="button" title="Torna al valore del tipo" onClick={() => void fai('mappe.dungeon.imposta', { voce: v.k, valore: null })}>↺</button>}</span>
      <input type="range" min={v.min} max={v.max} step={v.passo} value={vivo[v.k] ?? v.valore} onChange={(e) => setVivo({ ...vivo, [v.k]: Number(e.target.value) })}
        onPointerUp={(e) => void fai('mappe.dungeon.imposta', { voce: v.k, valore: Number((e.target as HTMLInputElement).value) })} onKeyUp={(e) => void fai('mappe.dungeon.imposta', { voce: v.k, valore: Number((e.target as HTMLInputElement).value) })} />
    </label>)}
    <label>Ingresso<select value={d.ingresso} onChange={(e) => void fai('mappe.dungeon.imposta', { ingresso: e.target.value })}>{d.ingressi.map((i) => <option key={i.id} value={i.id}>{i.nome}</option>)}</select></label>
    <p className="ng-tenue">Da {d.ingressi.find((i) => i.id === d.ingresso)?.da}. Una casella = {d.metriCasella} m; livello di {d.larghezza} × {d.altezza} caselle.</p>
    <div className="zb-riga">
      <button type="button" title="Rifà il livello: le stanze ✋ tue restano" onClick={() => void fai('mappe.dungeon.rigenera')}>🎲 Rigenera</button>
      <button type="button" title="Un altro dungeon dello stesso tipo, tenendo il tuo" onClick={() => void fai('mappe.dungeon.rigenera', { altro: true })}>Un altro</button>
      <button type="button" className="ng-togli" title="Rifà tutto, anche le stanze tue" onClick={() => void fai('mappe.dungeon.rigenera', { altro: true, tutto: true })}>Da capo</button>
    </div>
  </section>
}

function Stanza({ d, sel, scegli, fai }: Props) {
  const s = d.stanze.find((x) => x.id === sel)
  const [nome, setNome] = useState(''), [nota, setNota] = useState('')
  useEffect(() => { setNome(s?.nome ?? ''); setNota(s?.nota ?? '') }, [s?.id, s?.nome, s?.nota])
  if (!s) return <section>
    <p className="ng-tenue">Clic su una stanza della mappa (o qui sotto) per personalizzarla.</p>
    <ul className="zb-albero">{d.stanze.map((x) => <li key={x.id}><button type="button" className="zb-voce" onClick={() => scegli(x.id)}>{x.num} · {x.nome || x.nomeFun}{x.richiesta ? ' ★' : ''}{x.tua ? ' ✋' : ''}<small>{x.w} × {x.h} caselle</small></button></li>)}</ul>
  </section>
  const cambia = (dati: Record<string, unknown>) => void fai('mappe.dungeon.stanza.modifica', { id: s.id, ...dati })
  const suoi = d.passaggi.filter((g) => g.a === s.id || g.b === s.id)
  return <section>
    <h4>{s.num} · {s.nome || s.nomeFun} <span className={`zb-chip ${s.tua ? 'tuo' : ''}`}>{s.tua ? '✋ tua' : '🎲 proposta'}</span></h4>
    {s.richiesta && <p className="ng-tenue">★ Risponde a una richiesta della quest «{d.quest.nome}».</p>}
    {s.radice && <p className="ng-tenue">{d.livello ? 'Arrivo della scala dal livello di sopra.' : 'Ingresso del dungeon.'}</p>}
    <div className="zb-due">
      <label>Funzione<select value={s.fun} onChange={(e) => cambia({ fun: e.target.value })}>{d.vocabolario.funzioni.map((f) => <option key={f.id} value={f.id}>{f.nome}</option>)}</select></label>
      <label>Forma<select value={s.forma} onChange={(e) => cambia({ forma: e.target.value as FormaStanzaD })}>{d.vocabolario.forme.map((f) => <option key={f.id} value={f.id}>{f.nome}</option>)}</select></label>
    </div>
    <label>Nome<input value={nome} placeholder={s.nomeFun} onChange={(e) => setNome(e.target.value)} onBlur={() => nome !== s.nome && cambia({ nome })} /></label>
    <div className="zb-due">
      <label>Larghezza (caselle)<input type="number" min={3} value={s.w} onChange={(e) => cambia({ w: Number(e.target.value) })} /></label>
      <label>Altezza (caselle)<input type="number" min={3} value={s.h} onChange={(e) => cambia({ h: Number(e.target.value) })} /></label>
    </div>
    <p className="ng-tenue">{(s.w * d.metriCasella).toFixed(1)} × {(s.h * d.metriCasella).toFixed(1)} m · a {s.profondita} passaggi dall'ingresso</p>
    <div className="zb-riga">{(['luce', 'acqua', 'crollo', 'segreta'] as const).map((k) => <label key={k} className="zb-spunta"><input type="checkbox" checked={s[k]} onChange={(e) => cambia({ [k]: e.target.checked })} />{k === 'crollo' ? 'crollata' : k}</label>)}</div>
    <h4>Passaggi</h4>
    {suoi.map((g) => { const altra = d.stanze.find((x) => x.id === (g.a === s.id ? g.b : g.a)); return <div key={`${g.a}-${g.b}`} className="zb-due">
      <label>verso {altra?.num} · {altra?.nome || altra?.nomeFun}<select value={g.porta} onChange={(e) => void fai('mappe.dungeon.passaggio.modifica', { a: g.a, b: g.b, porta: e.target.value as PortaD })}>{d.vocabolario.porte.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}</select></label>
      <label>Trappola<select value={g.trappola ?? ''} onChange={(e) => void fai('mappe.dungeon.passaggio.modifica', { a: g.a, b: g.b, trappola: e.target.value || null })}><option value="">nessuna</option>{TRAPPOLE.map((t) => <option key={t}>{t}</option>)}</select></label>
    </div> })}
    <label>Nota del master<textarea rows={3} value={nota} onChange={(e) => setNota(e.target.value)} onBlur={() => nota !== s.nota && cambia({ nota })} /></label>
    <div className="zb-riga">
      <button type="button" onClick={() => void fai('mappe.dungeon.stanza.arreda', { id: s.id })}>🎲 Altro arredo</button>
      {s.tua && <button type="button" title="Torna nelle mani del Codex" onClick={() => { scegli(null); void fai('mappe.dungeon.stanza.torna', { id: s.id }) }}>↺ Al Codex</button>}
      {!s.radice && <button type="button" className="ng-togli" onClick={() => { scegli(null); void fai('mappe.dungeon.stanza.togli', { id: s.id }) }}>Togli</button>}
      <button type="button" onClick={() => scegli(null)}>Chiudi</button>
    </div>
  </section>
}

function Quest({ d, scegli, fai }: Props) {
  const q = d.quest, ultimo = d.livelli.length - 1
  return <section>
    <label className="zb-spunta"><input type="checkbox" checked={q.attiva} onChange={(e) => void fai('mappe.dungeon.imposta', { quest: e.target.checked })} />Segue la quest «{q.nome}»</label>
    {q.attiva ? <>
      <p className="ng-tenue">Le richieste stanno nel livello più profondo ({q.livello}). ● obbligata, ○ facoltativa.</p>
      {q.richieste.map((r) => { const s = d.livello === ultimo ? d.stanze.find((x) => x.id === r.stanza) : undefined; return <div key={r.id} className={`dg-richiesta ${r.ok && r.inFondo ? 'ok' : 'no'}`}>
        <b>{r.obbligata ? '●' : '○'} {r.nome}</b><small>{r.testo} · {r.dove}</small>
        <div className="zb-riga">{r.ok ? <><span className="zb-chip">✓ {s ? `stanza ${s.num}` : 'presente'}{r.inFondo ? '' : ' · non è in fondo'}</span>
          <button type="button" onClick={() => { void fai('mappe.dungeon.leggi', { livello: ultimo }).then(() => r.stanza != null && scegli(r.stanza)) }}>Mostra</button></>
          : <><span className="zb-chip tuo">manca</span><button type="button" onClick={() => void fai('mappe.dungeon.leggi', { livello: ultimo }).then(() => fai('mappe.dungeon.rigenera'))}>Sistema</button></>}</div>
      </div> })}
    </> : <p className="ng-tenue">Nessuna quest: il dungeon segue solo il tipo.</p>}
  </section>
}

function Livelli({ d, fai, scegli }: Props) {
  const l = d.livelli[d.livello], [nome, setNome] = useState(l.nome)
  useEffect(() => setNome(l.nome), [l.nome])
  return <section>
    <ul className="zb-albero">{d.livelli.map((x, i) => <li key={i}><button type="button" className={`zb-voce ${i === d.livello ? 'scelta' : ''}`} onClick={() => { scegli(null); void fai('mappe.dungeon.leggi', { livello: i }) }}>{i + 1} · {x.nome}<small>{x.tipo ? d.vocabolario.tipi.find((t) => t.id === x.tipo)?.nome : 'come il dungeon'} · {x.stanze} stanze</small></button></li>)}</ul>
    <label>Nome del livello<input value={nome} onChange={(e) => setNome(e.target.value)} onBlur={() => nome !== l.nome && void fai('mappe.dungeon.livello.imposta', { nome })} /></label>
    <label>Tipo del livello<select value={l.tipo} onChange={(e) => void fai('mappe.dungeon.livello.imposta', { tipo: e.target.value || null })}><option value="">come il dungeon</option>{d.vocabolario.tipi.map((t) => <option key={t.id} value={t.id}>{t.nome}</option>)}</select></label>
    <div className="zb-riga">
      <button type="button" onClick={() => void fai('mappe.dungeon.livello.aggiungi')}>＋ Livello sotto</button>
      {d.livelli.length > 1 && <button type="button" className="ng-togli" onClick={() => void fai('mappe.dungeon.livello.togli')}>Togli l'ultimo</button>}
    </div>
    <p className="ng-tenue">La scala che scende sta sempre sopra l'arrivo del livello di sotto.</p>
  </section>
}
