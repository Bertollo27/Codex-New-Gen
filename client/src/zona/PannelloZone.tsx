// Il pannello dell'editor di zone: linguette Zone (albero e impostazioni a matrioska della zona scelta), Edificio
// (funzione, misure, piani, cantina, sotterranei e piantina), Acque, Mura (materiali, torri, porte, fossato),
// Quest (isole delle BM di quest) e Preset. Mostra e manda azioni.

import { useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { Nota } from '../Guida.tsx'
import type { PiantaBM, ProgettoBM, PuntoM, ZonaBM } from '../../../condiviso/tipi.ts'

export type Scelta = { t: 'zona' | 'ed' | 'strada' | 'acqua' | 'muro' | 'isola'; id: string } | null
export type Scheda = 'zone' | 'edificio' | 'acque' | 'mura' | 'quest' | 'preset'
const SCHEDE: [Scheda, string][] = [['zone', 'Zone'], ['edificio', 'Edificio'], ['acque', 'Acque'], ['mura', 'Mura'], ['quest', 'Quest'], ['preset', 'Preset']]
interface Props {
  p: ProgettoBM; sel: Scelta; scegli: (s: Scelta, sch?: Scheda) => void; scheda: Scheda; setScheda: (s: Scheda) => void
  fai: (nome: string, dati?: unknown) => Promise<boolean>; avvisa: (t: string) => void; posa: (preset: string) => void; inquadra: (pts: PuntoM[]) => void
}
const Fonte = ({ f }: { f: string }) => <small className={`zb-fonte ${f === 'qui' ? 'qui' : f === 'tipo' ? 'tipo' : 'madre'}`}>{f === 'qui' ? 'cambiata qui' : f === 'tipo' ? 'del tipo' : `da ${f}`}</small>
const Origine = ({ o }: { o: string }) => <span className={`zb-chip ${o}`}>{o === 'tuo' ? '✋ tuo' : o === 'auto' ? '🎲 proposto' : o === 'isola' ? '🔗 isola di quest' : "dall'Atlante"}</span>

export function Pannello(x: Props) {
  return <aside className="zb-pannello" aria-label="Progetto della zona">
    <Nota n={3} titolo="Il pannello">Zone: l'albero e le impostazioni a matrioska (blu = ereditata, arancione = cambiata qui, ↺ torna). Edificio: funzione, piani, cantina, sotterranei e piantina. Acque e Mura: dipingi e regola. Quest: posa le isole delle BM di quest.</Nota>
    <header className="zb-schede" role="tablist">{SCHEDE.map(([s, n]) => <button key={s} type="button" role="tab" aria-selected={x.scheda === s} aria-pressed={x.scheda === s} onClick={() => x.setScheda(s)}>{n}</button>)}</header>
    <div className="zb-corpo">
      {x.scheda === 'zone' && <Zone {...x} />}
      {x.scheda === 'edificio' && <Edificio {...x} />}
      {x.scheda === 'acque' && <Acque {...x} />}
      {x.scheda === 'mura' && <Mura {...x} />}
      {x.scheda === 'quest' && <Quest {...x} />}
      {x.scheda === 'preset' && <Preset {...x} />}
    </div>
  </aside>
}

function Zone({ p, sel, scegli, fai, inquadra }: Props) {
  const z = sel?.t === 'zona' ? p.zone.find((q) => q.id === sel.id) : null, s = sel?.t === 'strada' ? p.strade.find((q) => q.id === sel.id) : null
  const tipo = (id: string) => p.tipi.find((t) => t.id === id)!
  const riga = (q: ZonaBM, d: number): React.ReactNode[] => [<li key={q.id}><button type="button" className={`zb-voce ${sel?.id === q.id ? 'scelta' : ''}`} style={{ paddingLeft: 8 + d * 16 }} onClick={() => { scegli({ t: 'zona', id: q.id }); inquadra(q.punti) }}>
    {d ? '↳ ' : ''}<i className="zb-campione" style={{ background: tipo(q.tipo).colore }} />{q.nome}<small>{tipo(q.tipo).nome}{q.edifici ? ` · ${q.edifici} ed.` : ''}</small></button></li>,
  ...p.zone.filter((f) => f.padre === q.id).flatMap((f) => riga(f, d + 1))]
  return <>
    {s && <section className="zb-scheda-strada"><h4>{s.nome ?? (s.tipo === 'raccordo' ? 'Raccordo' : `Strada (${s.tipo})`)} <Origine o={s.origine} /></h4>
      {s.origine === 'atlante' ? <p className="ng-tenue">Viene dall'Atlante: qui in sola lettura.</p> : s.isola ? <p className="ng-tenue">Raccordo: segue la sua isola.</p> : <>
        <p className="ng-tenue">Trascina i pallini arancioni: la strada diventa tua e le case si rimettono lungo di lei.</p>
        <label>Tipo<select value={s.tipo} onChange={(e) => void fai('mappe.strada.modifica', { id: s.id, tipo: e.target.value })}>{['via', 'vicolo', 'sentiero'].map((t) => <option key={t}>{t}</option>)}</select></label>
        <button type="button" className="ng-togli" onClick={() => { scegli(null); void fai('mappe.strada.togli', { id: s.id }) }}>Togli la strada</button></>}
    </section>}
    <h4>Zone del progetto <small>{p.macro.nome} · {p.macro.larghezza} × {p.macro.altezza} m</small></h4>
    <ul className="zb-albero">{p.zone.filter((q) => !q.padre).flatMap((q) => riga(q, 0))}</ul>
    <div className="zb-riga"><button type="button" onClick={() => void fai('mappe.progetto.rigenera')} title="Rifà il proposto di tutte le zone: le cose tue restano">🎲 Rigenera tutto</button>
      <button type="button" onClick={() => void fai('mappe.progetto.natura')}>Natura grezza</button></div>
    {z ? <ZonaScelta z={z} p={p} fai={fai} scegli={scegli} /> : <p className="ng-tenue">Scegli una zona dall'elenco o sulla mappa; con «Zona» ne disegni una nuova (dentro un'altra diventa sotto-zona).</p>}
  </>
}

function ZonaScelta({ z, p, fai, scegli }: { z: ZonaBM; p: ProgettoBM; fai: Props['fai']; scegli: Props['scegli'] }) {
  const [nome, setNome] = useState(z.nome), [vivo, setVivo] = useState<Record<string, number>>({}), [mat, setMat] = useState('pietra')
  useEffect(() => { setNome(z.nome); setVivo({}) }, [z.id, z.nome, z.voci])
  const T = p.tipi.find((t) => t.id === z.tipo)!, madre = p.zone.find((q) => q.id === z.padre), muro = p.muri.find((m) => m.zona === z.id)
  const ammessi = madre ? p.tipi.find((t) => t.id === madre.tipo)!.sotto : p.tipi.filter((t) => !p.zone.some((q) => q.tipo === t.id && q.padre) || true).map((t) => t.id)
  return <section className="zb-zona">
    <h4><i className="zb-campione" style={{ background: T.colore }} />{z.nome}<small>{madre ? `sotto-zona di ${madre.nome}` : 'zona'} · {Math.round(z.area / 100) / 100} ha</small></h4>
    <label>Nome<input value={nome} onChange={(e) => setNome(e.target.value)} onBlur={() => { if (nome.trim() && nome !== z.nome) void fai('mappe.zona.modifica', { id: z.id, nome }) }} /></label>
    <label>Tipo<select value={z.tipo} onChange={(e) => void fai('mappe.zona.modifica', { id: z.id, tipo: e.target.value })}>{ammessi.map((t) => <option key={t} value={t}>{p.tipi.find((q) => q.id === t)!.nome}</option>)}</select></label>
    <label>Profilo<select value={z.profilo} onChange={(e) => void fai('mappe.zona.modifica', { id: z.id, profilo: e.target.value })}>{[...p.profili, ...(p.profili.includes(z.profilo) ? [] : [z.profilo])].map((q) => <option key={q} disabled={q === 'su misura'}>{q}</option>)}</select></label>
    {z.voci.map((v) => <label key={v.voce} className={`zb-cursore ${v.fonte === 'qui' ? 'qui' : v.fonte === 'tipo' ? '' : 'madre'}`}>
      <span>{v.nome}: <b>{Math.round((vivo[v.voce] ?? v.valore) * 100)}%</b> <Fonte f={v.fonte} />{v.fonte === 'qui' && <button type="button" className="mini" title="Torna al valore ereditato" onClick={(e) => { e.preventDefault(); void fai('mappe.zona.modifica', { id: z.id, voce: v.voce, valore: null }) }}>↺</button>}</span>
      <input type="range" min={0} max={1} step={.05} value={vivo[v.voce] ?? v.valore} onChange={(e) => setVivo({ ...vivo, [v.voce]: Number(e.target.value) })}
        onPointerUp={(e) => void fai('mappe.zona.modifica', { id: z.id, voce: v.voce, valore: Number((e.target as HTMLInputElement).value) })} onKeyUp={(e) => void fai('mappe.zona.modifica', { id: z.id, voce: v.voce, valore: Number((e.target as HTMLInputElement).value) })} />
      <small className="zb-estremi"><span>{v.da}</span><span>{v.a}</span></small>
    </label>)}
    {z.ceto && <label>Ceto <Fonte f={z.fonteCeto} /><select value={z.ceto} onChange={(e) => void fai('mappe.zona.modifica', { id: z.id, ceto: e.target.value })}>{p.ceti.map((c) => <option key={c}>{c}</option>)}</select></label>}
    <p className="ng-tenue">{z.edifici} edifici ({z.tuoi} tuoi) · {z.strade} strade proposte{T.abitata ? '' : ` · natura: ${T.natura ?? '—'}`}</p>
    <div className="zb-riga">
      <button type="button" onClick={() => void fai('mappe.progetto.rigenera', { zona: z.id })} title="Rifà solo il proposto: le cose tue restano">🎲 Rigenera</button>
      {z.tuoi > 0 && <button type="button" onClick={() => void fai('mappe.zona.mani', { id: z.id })}>Ridai i {z.tuoi} tuoi al generatore</button>}
      <button type="button" onClick={() => void fai('mappe.preset.salva', { zona: z.id })}>Salva come preset</button>
    </div>
    {T.abitata && (muro ? <p className="ng-tenue">Cinta da «{muro.nome}»: si regola nella linguetta Mura.</p> : <div className="zb-riga">
      <select aria-label="Materiale delle mura" value={mat} onChange={(e) => setMat(e.target.value)}>{p.materiali.map((m) => <option key={m.id} value={m.id}>{m.nome}</option>)}</select>
      <button type="button" onClick={() => void fai('mappe.muro.cingi', { zona: z.id, materiale: mat })}>Cingi di mura</button></div>)}
    <button type="button" className="ng-togli" onClick={() => { scegli(null); void fai('mappe.zona.togli', { id: z.id }) }}>Togli la zona (le sotto-zone salgono)</button>
  </section>
}

function Edificio({ p, sel, fai, avvisa }: Props) {
  const e = sel?.t === 'ed' ? p.edifici.find((q) => q.id === sel.id) : null
  const [livello, setLivello] = useState<string | null>(null), [pianta, setPianta] = useState<PiantaBM | null>(null)
  useEffect(() => { setLivello(null) }, [e?.id])
  useEffect(() => { if (e) azione<PiantaBM>('mappe.edificio.pianta', { id: e.id, livello }, { attesa: 'pianta' }).then(setPianta, (x) => avvisa(x.message)); else setPianta(null) }, [e, livello, avvisa])
  if (!e) return <p className="ng-tenue">Scegli un edificio sulla mappa: qui cambi funzione, piani, cantina e sotterranei, e vedi la piantina che si aggiorna. Bordo arancione = tuo, blu = isola di quest.</p>
  const z = p.zone.find((q) => q.id === e.zona), dis = !!e.isola, fz = z ? p.tipi.find((t) => t.id === z.tipo)!.funzioni : []
  const mod = (d: Record<string, unknown>) => void fai('mappe.edificio.modifica', { id: e.id, ...d })
  const nomeF = (id: string) => p.funzioni.find((f) => f.id === id)?.nome ?? id
  return <section>
    <h4>{nomeF(e.funzione)} <small>{z?.nome ?? (e.isola ? 'isola di quest' : '')}</small></h4>
    <div className="zb-riga"><Origine o={e.origine} />{e.origine === 'tuo' && <button type="button" onClick={() => void fai('mappe.edificio.torna', { id: e.id })}>↺ Torna al proposto</button>}</div>
    {dis && <p className="ng-tenue">La pianta di un'isola si decide nel Luogo della quest: qui la posi, la giri e la colleghi.</p>}
    <label>Funzione<select disabled={dis} value={e.funzione} onChange={(x) => { setLivello(null); mod({ funzione: x.target.value }) }}>
      <optgroup label="Della zona">{fz.map((f) => <option key={f} value={f}>{nomeF(f)}</option>)}</optgroup>
      <optgroup label="Altre">{p.funzioni.filter((f) => !fz.includes(f.id)).map((f) => <option key={f.id} value={f.id}>{f.nome}</option>)}</optgroup></select></label>
    <div className="zb-due">
      <label>Ceto<select disabled={dis} value={e.ceto} onChange={(x) => mod({ ceto: x.target.value })}>{p.ceti.map((c) => <option key={c}>{c}</option>)}</select></label>
      <label>Tetto<select disabled={dis} value={e.tetto} onChange={(x) => mod({ tetto: x.target.value })}>{p.tetti.map((t) => <option key={t.id}>{t.id}</option>)}</select></label>
      <label>Condizione<select disabled={dis} value={e.condizione} onChange={(x) => mod({ condizione: x.target.value })}>{(pianta?.condizioni ?? [e.condizione]).map((c) => <option key={c}>{c}</option>)}</select></label>
      <label>Fronte (m)<input type="number" disabled={dis} min={3} max={24} step={.5} defaultValue={e.fronte} key={'f' + e.id + e.fronte} onBlur={(x) => Number(x.target.value) !== e.fronte && mod({ fronte: Number(x.target.value) })} /></label>
      <label>Profondità (m)<input type="number" disabled={dis} min={2} max={24} step={.5} defaultValue={e.profondita} key={'p' + e.id + e.profondita} onBlur={(x) => Number(x.target.value) !== e.profondita && mod({ profondita: Number(x.target.value) })} /></label>
    </div>
    <div className="zb-conta"><span>Piani fuori terra</span><button type="button" disabled={dis || e.piani <= 1} onClick={() => mod({ piani: e.piani - 1 })} aria-label="Togli un piano">−</button><b>{e.piani}</b><button type="button" disabled={dis || e.piani >= 6} onClick={() => mod({ piani: e.piani + 1 })} aria-label="Aggiungi un piano">＋</button></div>
    <label className="zb-spunta"><input type="checkbox" disabled={dis} checked={e.cantina} onChange={(x) => { if (x.target.checked) setLivello('Cantina'); mod({ cantina: x.target.checked }) }} /> Cantina sotto il piano terra</label>
    <div className="zb-conta"><span>Sotterranei</span><button type="button" disabled={dis || !e.sotterranei} onClick={() => mod({ sotterranei: e.sotterranei - 1 })} aria-label="Togli un sotterraneo">−</button><b>{e.sotterranei}</b><button type="button" disabled={dis || e.sotterranei >= 3} onClick={() => { setLivello(`Sotterraneo ${e.sotterranei + 1}`); mod({ sotterranei: e.sotterranei + 1 }) }} aria-label="Aggiungi un sotterraneo">＋</button></div>
    {pianta && <Piantina pianta={pianta} scegli={setLivello} edificio={e.id} fai={fai} avvisa={avvisa} aggiorna={setPianta} bloccata={dis} />}
    <div className="zb-riga"><button type="button" onClick={() => avvisa("Qui si aprirà l'editor del Luogo con questa pianta")}>Apri nel Luogo</button>
      <button type="button" disabled={dis} onClick={() => void fai('mappe.preset.salva', { edificio: e.id })}>Salva come preset</button></div>
  </section>
}

function Piantina({ pianta: q, scegli, edificio, fai, avvisa, aggiorna, bloccata }: { pianta: PiantaBM; scegli: (l: string) => void; edificio: string; fai: Props['fai']; avvisa: Props['avvisa']; aggiorna: (p: PiantaBM) => void; bloccata: boolean }) {
  const [scelta, setScelta] = useState<number | null>(null)
  useEffect(() => setScelta(null), [edificio, q.livello])
  const M = Math.max(q.larghezza, q.profondita) + 4, ox = (M - q.larghezza) / 2, oy = (M - q.profondita) / 2 - 1
  const col = (id: string) => q.pavimenti.find((p) => p.id === id)?.colore ?? '#efe3cc' // scena
  const st = scelta === null ? null : q.stanze[scelta]
  const stanza = async (d: Record<string, unknown>) => {
    try { aggiorna(await azione<PiantaBM>('mappe.stanza.modifica', { id: edificio, livello: q.livello, stanza: scelta, ...d }, { attesa: 'pianta' })); void fai('mappe.progetto.leggi') } catch (x) { avvisa((x as Error).message) }
  }
  const rifai = async () => {
    try { aggiorna(await azione<PiantaBM>('mappe.pianta.rifai', { id: edificio, livello: q.livello }, { attesa: 'pianta' })); setScelta(null); void fai('mappe.progetto.leggi') } catch (x) { avvisa((x as Error).message) }
  }
  const colApertura = { porta: '#8a5a2e', finestra: '#7fb0d0', varco: 'none', ingresso: '#c8371e' } // scena
  return <div className="zb-pianta">
    <h4>Piantina <small>dall'alto in basso · clic su una stanza per cambiarla</small></h4>
    <div className="zb-livelli">{q.livelli.map((l) => <button key={l} type="button" aria-pressed={l === q.livello} className={/Cantina|Sotterraneo/.test(l) ? 'sotto' : ''} onClick={() => scegli(l)}>{l}</button>)}</div>
    <svg viewBox={`${-ox} ${-oy} ${M} ${M}`} role="img" aria-label={q.riassunto}>
      {q.stanze.map((s) => s.celle.length ? s.celle.map(([x, y], i) => <rect key={`${s.indice}-${i}`} x={x} y={y} width={1} height={1} fill={col(s.pavimento)} onClick={() => setScelta(s.indice)} />)
        : <rect key={s.indice} className="zb-stanza" x={s.x} y={s.y} width={s.w} height={s.h} fill={col(s.pavimento)} stroke={scelta === s.indice ? '#e08a2c' : 'none'} strokeWidth={.25} onClick={() => setScelta(s.indice)} />)}{/* scena */}
      {q.buchi.map(([x, y], i) => <rect key={'b' + i} x={x + .1} y={y + .1} width={.8} height={.8} fill="#3a3128" opacity={.75} />)}{/* scena */}
      {q.impronta && <rect x={q.impronta.x} y={q.impronta.y} width={q.impronta.w} height={q.impronta.h} fill="none" stroke="#5b4a8a" strokeWidth={.12} strokeDasharray=".5 .3" pointerEvents="none" />}{/* scena */}
      {q.muri.map((m, i) => <polyline key={'m' + i} points={m.map((p) => p.join(',')).join(' ')} fill="none" stroke="#2c2620" strokeWidth={q.sotto ? .3 : .22} strokeLinecap="square" pointerEvents="none" />)}{/* scena */}
      {q.aperture.filter((a) => a.tipo !== 'varco').map((a, i) => <line key={'a' + i} x1={a.da[0]} y1={a.da[1]} x2={a.a[0]} y2={a.a[1]} stroke={colApertura[a.tipo]} strokeWidth={a.tipo === 'finestra' ? .18 : .3} pointerEvents="none" />)}
      {q.scala && <g pointerEvents="none"><rect x={q.scala.x} y={q.scala.y} width={q.scala.w} height={q.scala.h} fill="#fff" stroke="#2c2620" strokeWidth={.1} />{[.5, 1, 1.5, 2, 2.5].map((t) => <line key={t} x1={q.scala!.x} x2={q.scala!.x + q.scala!.w} y1={q.scala!.y + t} y2={q.scala!.y + t} stroke="#2c2620" strokeWidth={.06} />)}</g>}{/* scena */}
      {q.stanze.filter((s) => !s.celle.length).map((s) => <text key={'t' + s.indice} x={s.x + s.w / 2} y={s.y + s.h / 2} fontSize={Math.max(.4, Math.min(.85, s.w / (s.nome.length * .6), s.h / 2.5))} textAnchor="middle" dominantBaseline="middle" fill={s.tua ? '#8a4a10' : '#2c2620'} pointerEvents="none">{s.nome}</text>)}{/* scena */}
      {q.aperture.some((a) => a.tipo === 'ingresso') && <text x={q.larghezza / 2} y={q.profondita + 1.2} fontSize={.7} textAnchor="middle" fill="#c8371e">ingresso · strada ↓</text>}{/* scena */}
    </svg>
    <p className="ng-tenue">{q.riassunto}</p>
    {!bloccata && <div className="zb-riga"><button type="button" onClick={() => void rifai()} title="Stanze, porte e finestre nuove per questo livello">🎲 Rifai la pianta</button></div>}
    {st && !bloccata && <section className="zb-zona" aria-label="Stanza scelta">
      <h4>{st.nome} {st.tua ? <span className="zb-chip tuo">✋ tua</span> : <span className="zb-chip auto">🎲 proposta</span>}</h4>
      <label>Tipo<select value={st.tipo} onChange={(x) => void stanza({ tipo: x.target.value })}>{[...new Set([st.tipo, ...q.tipiStanza])].map((t) => <option key={t}>{t}</option>)}</select></label>
      <label>Nome<input defaultValue={st.nome} key={st.indice + st.nome} onBlur={(x) => x.target.value.trim() && x.target.value !== st.nome && void stanza({ nome: x.target.value })} /></label>
      <label>Pavimento<select value={st.pavimento} onChange={(x) => void stanza({ pavimento: x.target.value })}>{q.pavimenti.map((p) => <option key={p.id} value={p.id}>{p.nome}</option>)}</select></label>
      {!q.sotto && <label className="zb-spunta"><input type="checkbox" checked={st.finestre} onChange={(x) => void stanza({ finestre: x.target.checked })} /> Finestre sui muri esterni</label>}
      {st.tua && <button type="button" onClick={() => void stanza({ torna: true })}>↺ Torna alla proposta</button>}
    </section>}
  </div>
}

function Acque({ p, sel, scegli, fai }: Props) {
  const a = sel?.t === 'acqua' ? p.acque.find((q) => q.id === sel.id) : null
  const [larg, setLarg] = useState<number | null>(null)
  useEffect(() => setLarg(null), [a?.id, a?.larghezza])
  return <section>
    <h4>Acque <small>si dipingono con l'attrezzo «Acqua»</small></h4>
    <p className="ng-tenue">Fiumi, ruscelli e canali sono linee con una larghezza; laghi e stagni sono aree. Le strade che le attraversano fanno da sole un ponte; case e alberi stanno a riva.</p>
    <ul className="zb-albero">{p.acque.map((q) => <li key={q.id}><button type="button" className={`zb-voce ${sel?.id === q.id ? 'scelta' : ''}`} onClick={() => scegli({ t: 'acqua', id: q.id })}><i className="zb-campione" style={{ background: '#6f9fbf' }} />{q.nome}<small>{q.tipo}{q.origine === 'atlante' ? " · dall'Atlante" : ''}</small></button></li>)}</ul>{/* scena */}
    {a && <div className="zb-zona">
      <div className="zb-riga"><Origine o={a.origine} /></div>
      <p className="ng-tenue">Trascina i pallini per ridisegnarla{a.origine === 'atlante' ? ": diventa tua (l'Atlante resta com'è)" : ''}.</p>
      <label>Nome<input defaultValue={a.nome} key={a.id + a.nome} onBlur={(e) => e.target.value.trim() && e.target.value !== a.nome && void fai('mappe.acqua.modifica', { id: a.id, nome: e.target.value })} /></label>
      <label>Tipo<select value={a.tipo} onChange={(e) => void fai('mappe.acqua.modifica', { id: a.id, tipo: e.target.value })}>{(a.area ? ['lago', 'stagno'] : ['fiume', 'ruscello', 'canale']).map((t) => <option key={t}>{t}</option>)}</select></label>
      {!a.area && <label className="zb-cursore">Larghezza: <b>{larg ?? a.larghezza} m</b><input type="range" min={1} max={40} step={1} value={larg ?? a.larghezza} onChange={(e) => setLarg(Number(e.target.value))} onPointerUp={(e) => void fai('mappe.acqua.modifica', { id: a.id, larghezza: Number((e.target as HTMLInputElement).value) })} /></label>}
      <button type="button" className="ng-togli" onClick={() => { scegli(null); void fai('mappe.acqua.togli', { id: a.id }) }}>Togli l'acqua</button>
    </div>}
  </section>
}

function Mura({ p, sel, scegli, fai }: Props) {
  const m = sel?.t === 'muro' ? p.muri.find((q) => q.id === sel.id) : null
  return <section>
    <h4>Mura e difese</h4>
    <p className="ng-tenue">Disegna un muro con l'attrezzo «Mura» o cingi una zona dalla linguetta Zone. Le porte si aprono da sole dove passano le strade che escono; con «Porta» ne apri altre.</p>
    <ul className="zb-albero">{p.muri.map((q) => <li key={q.id}><button type="button" className={`zb-voce ${sel?.id === q.id ? 'scelta' : ''}`} onClick={() => scegli({ t: 'muro', id: q.id })}><i className="zb-campione" style={{ background: p.materiali.find((x) => x.id === q.materiale)?.colore }} />{q.nome}<small>{q.torri.length} torri · {q.porte.length} porte</small></button></li>)}</ul>
    {m && <div className="zb-zona">
      <div className="zb-riga"><Origine o={m.origine} />{m.zona && m.origine === 'auto' && <small className="ng-tenue">segue il contorno della zona</small>}</div>
      <label>Nome<input defaultValue={m.nome} key={m.id + m.nome} onBlur={(e) => e.target.value.trim() && e.target.value !== m.nome && void fai('mappe.muro.modifica', { id: m.id, nome: e.target.value })} /></label>
      <label>Materiale<select value={m.materiale} onChange={(e) => void fai('mappe.muro.modifica', { id: m.id, materiale: e.target.value })}>{p.materiali.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}</select></label>
      <p className="ng-tenue">Spessore {m.spessore} m · altezza {m.altezza} m</p>
      <div className="zb-due">
        <label>Torri<select value={m.tipoTorri} onChange={(e) => void fai('mappe.muro.modifica', { id: m.id, torri: e.target.value })}>{p.torri.map((t) => <option key={t}>{t}</option>)}</select></label>
        <label>Una ogni (m)<input type="number" min={12} max={120} step={4} defaultValue={m.passoTorri} key={m.id + m.passoTorri} onBlur={(e) => Number(e.target.value) !== m.passoTorri && void fai('mappe.muro.modifica', { id: m.id, passo: Number(e.target.value) })} /></label>
      </div>
      <label className="zb-spunta"><input type="checkbox" checked={!!m.fossato} disabled={!m.chiuso} onChange={(e) => void fai('mappe.muro.modifica', { id: m.id, fossato: e.target.checked })} /> Fossato attorno{m.chiuso ? '' : ' (solo per mura chiuse)'}</label>
      <label className="zb-spunta"><input type="checkbox" checked={m.chiuso} disabled={!!m.zona && m.origine === 'auto'} onChange={(e) => void fai('mappe.muro.modifica', { id: m.id, chiuso: e.target.checked })} /> Cinta chiusa</label>
      <h4>Porte</h4>
      {m.porte.length ? <ul className="zb-porte">{m.porte.map((q, i) => <li key={i}><select aria-label="Tipo di porta" value={q.tipo} onChange={(e) => void fai('mappe.muro.modifica', { id: m.id, porta: q.strada ? { strada: q.strada, tipo: e.target.value } : { indice: m.porte.filter((x) => !x.strada).indexOf(q), tipo: e.target.value } })}>{p.porte.map((t) => <option key={t}>{t}</option>)}</select>
        <small>{q.strada ? `sulla ${p.strade.find((s) => s.id === q.strada)?.nome ?? 'strada'}` : 'tua'}</small>
        {!q.strada && <button type="button" className="mini ng-togli" onClick={() => void fai('mappe.muro.porta', { muro: m.id, punto: [q.x, q.y], togli: true })} aria-label="Togli la porta">×</button>}</li>)}</ul> : <p className="ng-tenue">Nessuna porta: nessuna strada esce di qui.</p>}
      <button type="button" className="ng-togli" onClick={() => { scegli(null); void fai('mappe.muro.togli', { id: m.id }) }}>Togli il muro</button>
    </div>}
  </section>
}

function Quest({ p, sel, scegli, fai, posa, inquadra }: Props) {
  return <section>
    <h4>Isole delle quest <small>preset di BM</small></h4>
    <p className="ng-tenue">I luoghi che le quest chiedono, con pianta fissa e innesti stradali (i pallini blu). Posali: il generatore li raccorda e rifà il quartiere attorno.</p>
    {p.isole.map((i) => <div key={i.id} className={`zb-isola ${sel?.id === i.id ? 'scelta' : ''}`}>
      <b>{i.nome}</b><small>quest «{i.quest}» · {i.larghezza} × {i.profondita} m · {i.innesti.length} innesti</small><small>{i.nota}</small>
      <div className="zb-riga">{i.posata ? <>
        <button type="button" onClick={() => { scegli({ t: 'isola', id: i.id }); inquadra([[i.x - 40, i.y - 40], [i.x + 40, i.y + 40]]) }}>Mostra</button>
        <button type="button" onClick={() => void fai('mappe.isola.sposta', { id: i.id, angolo: i.angolo + Math.PI / 2 })}>⟳ Ruota</button>
        <button type="button" className="ng-togli" onClick={() => void fai('mappe.isola.togli', { id: i.id })}>Togli</button></>
        : <button type="button" onClick={() => posa(i.preset)}>Posa sulla mappa</button>}</div>
    </div>)}
  </section>
}

function Preset({ p, sel, fai }: Props) {
  const z = sel?.t === 'zona' ? p.zone.find((q) => q.id === sel.id) : null, e = sel?.t === 'ed' ? p.edifici.find((q) => q.id === sel.id && !q.isola) : null
  return <section>
    <h4>Libreria dei preset <small>prima versione</small></h4>
    <p className="ng-tenue">Salvi una zona o un edificio come preset e lo riapplichi altrove. Le BM delle quest stanno nella linguetta Quest.</p>
    {(['zona', 'edificio'] as const).map((t) => <div key={t}><h4>{t === 'zona' ? 'Zone' : 'Edifici'}</h4>
      {p.preset.filter((q) => q.tipo === t).map((q) => <div key={q.id} className="zb-preset"><span>{q.nome}<small>{q.riassunto}</small></span>
        <button type="button" disabled={t === 'zona' ? !z : !e} onClick={() => void fai('mappe.preset.applica', t === 'zona' ? { preset: q.id, zona: z!.id } : { preset: q.id, edificio: e!.id })}>Applica</button></div>)}</div>)}
    <p className="ng-tenue">{z ? `Zona scelta: ${z.nome}` : e ? `Edificio scelto: ${p.funzioni.find((f) => f.id === e.funzione)?.nome}` : 'Scegli una zona o un edificio per applicare un preset.'}</p>
  </section>
}
