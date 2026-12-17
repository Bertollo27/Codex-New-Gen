// Il pannello dell'editor del Luogo: le linguette dei quattro blocchi (Pianta, Arredo, Resa, Aggancio) con lo stato
// sotto il nome, il 🎲 in testa a ogni blocco, gli attrezzi, i profili a matrioska e i dettagli di quello che è scelto.
// I blocchi sono un ordine consigliato: un obbligato che manca si segnala, mai bloccante. Mostra e manda azioni.

import { useState } from 'react'
import { Nota } from '../Guida.tsx'
import { Icona } from '../Icona.tsx'
import type { LivelloMatrioska } from '../../../condiviso/tipi.ts'
import type { ElementoLuogo, LuogoBM } from '../../../moduli/mappe/forme/luogo.ts'
import type { Attrezzo, Opzioni, Scelta, Vista } from './EditorLuogo.tsx'

export type Blocco = 'pianta' | 'arredo' | 'resa' | 'aggancio'
const ATTREZZI: Record<Attrezzo, [string, string | null, string]> = {
  scegli: ['Scegli e sposta', 'gi-0254', 'Clic sceglie (Maiusc aggiunge o trascina un riquadro), trascina sposta, doppio clic entra in un gruppo'],
  stanza: ['Stanza', 'gi-2751', 'Trascina un rettangolo'], stanzaMano: ['Stanza a punti', null, 'Tocca i punti; ritocca l\'ultimo, doppio clic o Invio per finire'],
  muro: ['Muro a snodi', 'gi-2667', 'Tocca i punti; ritocca l\'ultimo, doppio clic o Invio per finire'], porta: ['Porta', null, 'Clic vicino a un muro: si aggancia da sola'],
  finestra: ['Finestra', null, 'Clic vicino a un muro: si aggancia da sola'], scala: ['Scala', null, 'Crea anche il suo arrivo sul piano sopra'],
  botola: ['Botola', null, 'Crea anche il suo arrivo sul piano sotto'], terreno: ['Terreno o acqua', null, 'Trascina un rettangolo'],
  oggetto: ['Oggetto', 'gi-3453', 'Clic dove metterlo'], luce: ['Luce', 'gi-0678', 'Clic dove metterla'], nota: ['Nota del master', 'gi-3096', 'Clic dove metterla'],
}
const DEL_BLOCCO: Record<Blocco, Attrezzo[]> = { pianta: ['scegli', 'stanza', 'stanzaMano', 'muro', 'porta', 'finestra', 'scala', 'botola', 'terreno'], arredo: ['scegli', 'oggetto', 'luce', 'nota'], resa: ['scegli'], aggancio: [] }
const NOMI_LIVELLO: Record<LivelloMatrioska, string> = { gioco: 'ereditato dal gioco', campagna: 'scelto per la campagna', scheda: 'solo questa scheda', permanente: 'ritocco permanente', veloce: 'ritocco veloce' }
const Livello = ({ l }: { l: LivelloMatrioska }) => <small className={`lg-livello ${l}`}>{NOMI_LIVELLO[l]}</small>
const NOMI: Record<string, string> = { stanza: 'Stanza', porta: 'Porta', oggetto: 'Oggetto', luce: 'Luce', passaggio: 'Passaggio', nota: 'Nota del master', terreno: 'Terreno', muro: 'Muro' }

interface Props {
  L: LuogoBM; blocco: Blocco; setBlocco: (b: Blocco) => void; chiuso: boolean
  attrezzo: Attrezzo; usa: (a: Attrezzo) => void; opz: Opzioni; setOpz: (o: Opzioni) => void; vista: Vista; setVista: (v: Vista) => void
  sel: string[]; comando: (c: 'ruota' | 'specchia' | 'duplica' | 'raggruppa' | 'separa' | 'togli') => void
  fai: (nome: string, dati?: unknown) => Promise<LuogoBM | null>; avvisa: (t: string) => void; mostra: (id: string) => void; scegli: Scelta; pianoNuovo: (id: string) => void
}

export function PannelloLuogo(x: Props) {
  const { L, blocco } = x
  return <aside className={`lg-pannello ${x.chiuso ? 'chiuso' : ''}`} aria-label="Blocchi del luogo">
    <Nota n={2} titolo="I quattro blocchi">Un ordine consigliato: si entra e si esce quando si vuole. Sotto il nome c'è lo stato; un obbligato che manca si segnala ma non blocca mai. Riclic sulla linguetta chiude il pannello.</Nota>
    <header className="lg-blocchi" role="tablist">{L.blocchi.map((b) => <button key={b.id} type="button" role="tab" aria-selected={blocco === b.id} aria-pressed={blocco === b.id} onClick={() => x.setBlocco(b.id)}>
      <b>{b.nome}</b><small className={`lg-stato ${b.stato}`}>{b.stato === 'manca' && <Icona codice="gi-1817" titolo="Obbligato che manca" />} {b.testo}</small></button>)}</header>
    {!x.chiuso && <div className="lg-corpo">
      {blocco === 'pianta' && <Pianta {...x} />}
      {blocco === 'arredo' && <Arredo {...x} />}
      {blocco === 'resa' && <Resa {...x} />}
      {blocco === 'aggancio' && <Aggancio {...x} />}
      <Dettagli {...x} />
    </div>}
  </aside>
}

const Dado = ({ children, onClick }: { children: React.ReactNode; onClick: () => void }) => <button type="button" className="lg-dado" onClick={onClick}><Icona codice="gi-2989" titolo="Genera di nuovo" /> {children}</button>
function Attrezzi({ blocco, attrezzo, usa }: Props) {
  return <div className="lg-attrezzi">{DEL_BLOCCO[blocco].map((a) => <button key={a} type="button" aria-pressed={attrezzo === a} title={ATTREZZI[a][2]} onClick={() => usa(a)}>
    {ATTREZZI[a][1] && <Icona codice={ATTREZZI[a][1]!} />} {ATTREZZI[a][0]}</button>)}</div>
}

function Pianta(x: Props) {
  const { L, fai, avvisa, opz, setOpz, attrezzo } = x, [modelli, setModelli] = useState(false)
  const err = L.controlli.filter((c) => !c.arredo)
  return <>
    <Dado onClick={() => setModelli(!modelli)}>Proponi da un modello…</Dado>
    {modelli && <div className="lg-riga">{L.vocabolario.modelli.map((m) => <button key={m} type="button" className="mini" onClick={async () => { if (await fai('mappe.luogo.modello', { modello: m })) { setModelli(false); avvisa(`Modello «${m}»: tutto proposto, ritocca quello che vuoi`) } }}>{m}</button>)}</div>}
    <h3>Attrezzi <span className="lg-obbligato">obbligato</span></h3>
    <Attrezzi {...x} />
    <div className="lg-riga">
      <label>Nuove stanze <select value={opz.tipoNuovo} onChange={(e) => setOpz({ ...opz, tipoNuovo: e.target.value })}>{L.vocabolario.tipiStanza.map((t) => <option key={t}>{t}</option>)}</select></label>
      {attrezzo === 'terreno' && <label>Terreno <select value={opz.materiale} onChange={(e) => setOpz({ ...opz, materiale: e.target.value })}>{L.vocabolario.materiali.map((t) => <option key={t}>{t}</option>)}</select></label>}
    </div>
    <p className="lg-aiuto">Stanza: trascina un rettangolo. A punti e Muro: tocca i punti, ritocca l'ultimo (o Invio) per finire. Porte e finestre si agganciano al muro più vicino; una scala o una botola crea il suo arrivo.</p>
    <h3>Piani <small>{L.piani.length}</small></h3>
    <div className="lg-riga"><button type="button" className="mini" onClick={async () => { const n = await fai('mappe.luogo.piano', { dove: 'su' }); if (n?.nuovi) { x.pianoNuovo(n.nuovi[0]); avvisa('Piano aggiunto in cima') } }}>＋ piano sopra</button>
      <button type="button" className="mini" onClick={async () => { const n = await fai('mappe.luogo.piano', { dove: 'giu' }); if (n?.nuovi) { x.pianoNuovo(n.nuovi[0]); avvisa('Sotterraneo aggiunto in fondo') } }}>＋ sotterraneo</button></div>
    <h3>Controllo della pianta <small>{err.length || 'tutto a posto'}</small></h3>
    <ul className="lg-lista">{err.length ? err.map((c, i) => <li key={i} className={c.grado}><span>{c.testo}</span>{c.id && <button type="button" className="mini" onClick={() => x.mostra(c.id!)}>Mostra</button>}</li>)
      : <li><span>Muri chiusi, porte sui muri, scale collegate.</span></li>}</ul>
    <div className="lg-profilo"><h3><span>Profilo dei controlli</span><Livello l={L.impostazioni.livelli.controlli} /></h3>
      <select value={L.impostazioni.controlli} onChange={(e) => void fai('mappe.luogo.imposta', { controlli: e.target.value })}>
        <option value="leggero">Leggero (solo errori che rompono il gioco)</option><option value="severo">Severo (anche misure scomode)</option></select></div>
  </>
}

function Arredo(x: Props) {
  const { L, fai, avvisa, opz, setOpz, attrezzo, vista } = x
  const stanze = L.elementi.filter((e) => e.cosa === 'stanza' && e.piano === vista.piano), storia = L.controlli.filter((c) => c.arredo)
  const conArredo = (e: ElementoLuogo) => L.vocabolario.conArredo.includes(e.tipo ?? '')
  return <>
    <Dado onClick={async () => { if (await fai('mappe.luogo.arreda')) avvisa('Riarredate le stanze non fissate: quello che hai toccato resta') }}>Riarreda le stanze automatiche</Dado>
    <h3>Attrezzi <span className="lg-libero">libero</span></h3>
    <Attrezzi {...x} />
    <div className="lg-riga">
      {attrezzo === 'oggetto' && !opz.richiesta && <label>Pezzo <select value={opz.tipoOggetto} onChange={(e) => setOpz({ ...opz, tipoOggetto: e.target.value })}>{L.vocabolario.pezzi.map((t) => <option key={t}>{t}</option>)}</select></label>}
      {attrezzo === 'luce' && <label>Luce <select value={opz.tipoLuce} onChange={(e) => setOpz({ ...opz, tipoLuce: e.target.value })}>{L.vocabolario.luci.map((t) => <option key={t}>{t}</option>)}</select></label>}
    </div>
    {opz.richiesta && <p className="lg-aiuto"><b>Posa:</b> {L.richieste.find((r) => r.id === opz.richiesta)?.cosa} → tocca la mappa.</p>}
    <p className="lg-aiuto">Ogni stanza si arreda da sola secondo il tipo. I pezzi proposti hanno il bordo tratteggiato: spostali e diventano tuoi. I disegni vengono dalla libreria di base in bianco e nero; dove un pezzo manca resta una forma neutra.</p>
    <h3>Stanze</h3>
    <ul className="lg-lista">{stanze.map((s) => <li key={s.id}><span>{s.nome || s.tipo} <small>{s.tipo}</small></span>
      {!conArredo(s) ? <small>senza arredo</small> : s.fissa
        ? <span><small className="lg-livello scheda" title="Arredo fissato: vale solo per questa stanza">■ fissato</small> <button type="button" className="mini" onClick={async () => { if (await fai('mappe.luogo.fissa', { stanza: s.id, fissa: false })) avvisa('Arredo sciolto: torna automatico') }}>sciogli</button></span>
        : <button type="button" className="mini" onClick={async () => { if (await fai('mappe.luogo.fissa', { stanza: s.id, fissa: true })) avvisa('Arredo fissato: ora è tuo, non cambia più') }}>Fissa l'arredo</button>}</li>)}</ul>
    {storia.length > 0 && <><h3>Oggetti della storia <span className="lg-obbligato">obbligato</span></h3>
      <ul className="lg-lista">{storia.map((c, i) => <li key={i} className="errore"><span>{c.testo}</span>{c.id && <button type="button" className="mini" onClick={() => x.mostra(c.id!)}>Mostra</button>}</li>)}</ul></>}
    <div className="lg-profilo"><h3><span>Profilo dell'arredo</span><Livello l={L.impostazioni.livelli.arredo} /></h3>
      <div className="lg-riga"><select value={L.impostazioni.arredo} onChange={(e) => void fai('mappe.luogo.imposta', { arredo: Number(e.target.value) })}>
        <option value={0}>Spoglio</option><option value={1}>Comune</option><option value={2}>Ricco</option></select>
        <button type="button" className="mini" onClick={() => avvisa('Salva con nome: i profili personali sono da collegare al nucleo')}>Salva con nome…</button></div>
      <p className="lg-aiuto">Cambia quanti pezzi mette ogni ricetta.</p></div>
  </>
}

function Resa(x: Props) {
  const { L, fai, avvisa, vista, setVista } = x
  return <>
    <Dado onClick={async () => { if (await fai('mappe.luogo.componi')) { setVista({ ...vista, modo: 'resa' }); avvisa('Composta. Nel programma vero la fa il compositore sul server, una volta sola') } }}>Componi la resa</Dado>
    <h3>Come si vede <span className="lg-libero">libero</span></h3>
    <div className="lg-riga">
      <span className="lg-gruppo">{(['schizzo', 'resa'] as const).map((m) => <button key={m} type="button" aria-pressed={vista.modo === m} onClick={() => setVista({ ...vista, modo: m })}>{m === 'schizzo' ? 'Schizzo' : 'Dipinta'}</button>)}</span>
      <span className="lg-gruppo">{[false, true].map((n) => <button key={String(n)} type="button" aria-pressed={vista.notte === n} onClick={() => setVista({ ...vista, notte: n })}>{n ? 'Notte' : 'Giorno'}</button>)}</span>
    </div>
    <h3><span>Stile del luogo</span><Livello l={L.impostazioni.livelli.stile} /></h3>
    <select value={L.impostazioni.stile} onChange={(e) => void fai('mappe.luogo.imposta', { stile: e.target.value })}>{L.vocabolario.stili.map((s) => <option key={s}>{s}</option>)}</select>
    <p className="lg-aiuto">Lo stile sceglie i pavimenti di partenza; ogni stanza si può cambiare a mano.</p>
    <h3>Suono</h3><p className="lg-aiuto lg-da-collegare">Strato comune dell'editor del Suono: da collegare.</p>
    <h3><span><Icona codice="gi-0678" /> Luce</span></h3><p className="lg-aiuto">Le luci della pianta: di notte resta buio fuori dal loro raggio.</p>
  </>
}

function Aggancio(x: Props) {
  const { L, fai, avvisa, scegli } = x, a = L.aggancio
  return <>
    <Dado onClick={async () => { if (await fai('mappe.luogo.aggancio.proponi')) avvisa("Proposto un lotto della misura giusta, con la strada davanti all'ingresso") }}>Proponi un lotto nella Zona</Dado>
    <h3>Dove sta <span className="lg-libero">libero</span></h3>
    <p className="lg-aiuto">{a.lotto ? <>Agganciato al lotto <b>{a.lotto}</b> della Zona «{a.zona}», girato di {a.rot}°. La Zona non lo rigenera e ci porta le strade.</> : <>Staccato: resta sul tavolo di lavoro accanto alla Zona. Sull'Atlante è il <b>●</b> della sua scheda.</>}</p>
    <svg className="lg-zona" viewBox="0 0 200 110" role="img" aria-label="Zona d'esempio con i lotti">
      <path d="M0 60H200M110 0V110" stroke="#c9b892" strokeWidth={10} /><path d="M0 60H200M110 0V110" stroke="#e2d6bb" strokeWidth={7} />
      {a.lotti.map((l) => { const mio = a.lotto === l.id; return <g key={l.id} className="lg-lotto" transform={`translate(${l.x + l.w / 2} ${l.y + l.h / 2}) rotate(${mio ? a.rot : 0})`} onClick={async () => { if (await fai('mappe.luogo.aggancio', { lotto: l.id })) avvisa(`Agganciato al lotto ${l.id}: la Zona porta le strade agli ingressi`) }}>
        <rect x={-l.w / 2} y={-l.h / 2} width={l.w} height={l.h} fill={mio ? '#c8371e33' : l.inProgetto ? '#ffffff88' : '#d8cfbd'} stroke={mio ? '#c8371e' : '#7a6f5c'} strokeWidth={1.2} strokeDasharray={l.inProgetto || mio ? '3 2' : undefined} />
        <text y={3} fontSize={8} textAnchor="middle" fill="#3a342c">{mio ? '🔗 ' : ''}{l.id}</text></g> })}
    </svg>
    <div className="lg-riga">{a.lotto ? <><span>Gira</span><span className="lg-gruppo">{[0, 90, 180, 270].map((r) => <button key={r} type="button" aria-pressed={a.rot === r} onClick={() => void fai('mappe.luogo.aggancio', { rot: r })}>{r}°</button>)}</span>
      <button type="button" className="mini" onClick={async () => { if (await fai('mappe.luogo.aggancio', { lotto: null })) avvisa("Staccato: è sul tavolo di lavoro, sull'Atlante resta il ● della scheda") }}>Stacca</button></>
      : <span className="lg-aiuto">Tocca un lotto per agganciare il Luogo (quello tratteggiato è «in progetto»).</span>}</div>
    <h3>Ingressi verso la strada</h3>
    <ul className="lg-lista">{a.ingressi.map((i) => <li key={i.id}><span>{i.nome}</span><label><input type="checkbox" checked={i.innesto} onChange={(e) => void fai('mappe.luogo.ingresso', { id: i.id, innesto: e.target.checked })} /> innesto</label>
      <button type="button" className="mini" onClick={() => x.mostra(i.id)}>Mostra</button></li>)}</ul>
    <h3>Chi usa questo luogo</h3>
    <ul className="lg-lista">{a.usi.map((u, i) => <li key={i}><span>{u.tipo === 'scontro' && <Icona codice="gi-1040" />} {u.testo}</span></li>)}</ul>
    <div className="lg-riga">
      <button type="button" className="mini" onClick={async () => { const p = await scegli('punto'); if (p) avvisa(`Punto di comparsa: ${(p.x * L.metriCasella).toLocaleString('it')} m, ${(p.y * L.metriCasella).toLocaleString('it')} m · ${L.piani.find((q) => q.id === p.piano)?.nome}`) }}>Prova: scegli un punto come lo Scontro</button>
      <button type="button" className="mini" onClick={async () => { const s = await scegli('stanza'); if (s) avvisa(`La scena avviene in «${s.nome}»`) }}>come la Scena: scegli una stanza</button>
    </div>
    <button type="button" className="mini" onClick={() => avvisa('La scheda del luogo nella Bacheca: da collegare')}>Apri la scheda del luogo</button>
  </>
}

/** I dettagli di quello che è scelto, uguali in ogni blocco. */
function Dettagli({ L, sel, fai, comando, avvisa }: Props) {
  if (!sel.length) return null
  const comandi = <div className="lg-riga lg-comandi">
    <button type="button" className="mini" title="Ruota (R)" onClick={() => comando('ruota')}><Icona codice="gi-0899" /></button>
    <button type="button" className="mini" title="Specchia (M)" onClick={() => comando('specchia')}><Icona codice="gi-2407" /></button>
    <button type="button" className="mini" title="Duplica (Ctrl+D)" onClick={() => comando('duplica')}>Duplica</button>
    {sel.length > 1 && <button type="button" className="mini" title="Raggruppa (Ctrl+G)" onClick={() => comando('raggruppa')}><Icona codice="gi-2105" /> Raggruppa</button>}
    {L.elementi.some((e) => sel.includes(e.id) && e.gruppo) && <button type="button" className="mini" title="Separa (Maiusc+Ctrl+G)" onClick={() => comando('separa')}>Separa</button>}
    <button type="button" className="mini" title="Elimina (Canc)" onClick={() => comando('togli')}><Icona codice="gi-3807" /> Elimina</button>
  </div>
  if (sel.length > 1) return <div className="lg-scelta"><h4>{sel.length} elementi scelti</h4>{comandi}</div>
  const e = L.elementi.find((q) => q.id === sel[0]); if (!e) return null
  const cambia = (campi: Record<string, unknown>) => void fai('mappe.luogo.modifica', { id: e.id, campi })
  const scelta = (campo: string, valore: string | undefined, voci: [string, string][]) => <select value={valore ?? ''} onChange={(ev) => cambia({ [campo]: ev.target.value })}>{voci.map(([v, n]) => <option key={v} value={v}>{n}</option>)}</select>
  const io = (v: string[]) => v.map((t): [string, string] => [t, t])
  const testo = (campo: string, valore: string | undefined, segnaposto = '') => <input type="text" key={e.id + campo} defaultValue={valore ?? ''} placeholder={segnaposto} onBlur={(ev) => { if (ev.target.value !== (valore ?? '')) cambia({ [campo]: ev.target.value }) }} onKeyDown={(ev) => { if (ev.key === 'Enter') (ev.target as HTMLInputElement).blur() }} />
  const numero = (campo: string, valore: number | undefined, passo = 1) => <input type="number" key={e.id + campo + valore} step={passo} defaultValue={valore ?? ''} onBlur={(ev) => { const n = Number(ev.target.value); if (ev.target.value !== '' && n !== valore) cambia({ [campo]: n }) }} />
  const spunta = (campo: string, valore: boolean | undefined, nome: string) => <label><input type="checkbox" checked={!!valore} onChange={(ev) => cambia({ [campo]: ev.target.checked })} /> {nome}</label>
  const legame = e.legame ? L.richieste.find((r) => r.id === e.legame) : undefined
  return <div className="lg-scelta">
    <h4>{NOMI[e.cosa]} {e.auto ? <span className="lg-etic auto"><Icona codice="gi-2989" titolo="Proposto dal programma" /> proposto</span> : e.mano ? <span className="lg-etic tuo" title="Ritocco permanente: resta finché non premi ↺">tuo</span> : null}
      {e.mano && (e.origine === 'arredo' || e.cosa === 'oggetto') && <button type="button" className="mini" title="Torna alla proposta del programma" onClick={async () => { if (await fai('mappe.luogo.torna', { id: e.id })) avvisa('Torna al programma: il prossimo 🎲 lo può rifare') }}><Icona codice="gi-2925" livello="permanente" titolo="Torna all'automatico" /></button>}</h4>
    {e.cosa === 'stanza' && <><div className="lg-riga"><label>Nome {testo('nome', e.nome)}</label></div>
      <div className="lg-riga"><label>Tipo {scelta('tipo', e.tipo, io(L.vocabolario.tipiStanza))}</label><label>Pavimento {scelta('pavimento', e.pavimento, io(L.vocabolario.pavimenti))}</label></div>
      <p className="lg-aiuto">Con un nome diventa un sotto-luogo con la sua scheda, dentro questo luogo.</p></>}
    {e.cosa === 'porta' && <div className="lg-riga"><label>Tipo {scelta('tipo', e.tipo, L.vocabolario.porte.map((p) => [p.id, p.nome]))}</label>{(e.tipo === 'chiave' || e.tipo === 'segreta') && <label>CD {numero('cd', e.cd ?? 12)}</label>}</div>}
    {e.cosa === 'oggetto' && <><div className="lg-riga"><label>Pezzo {scelta('tipo', e.tipo, io(L.vocabolario.pezzi))}</label><label>Taglia {scelta('taglia', e.taglia ?? 'media', io(['piccola', 'media', 'grande']))}</label></div>
      <div className="lg-riga"><label>Grado {scelta('grado', e.grado, [['fuso', 'Fuso (dipinto nel fondo)'], ['stati', 'Stati (fermo, cambia o si scopre)'], ['libero', 'Libero (si sposta, ha scheda)']])}</label></div>
      {e.grado !== 'fuso' && <div className="lg-riga"><label>Stati {testo('stati', e.stati, 'chiusa, aperta')}</label>{spunta('nascosto', e.nascosto, 'nascosto')}</div>}
      {legame && <p className="lg-aiuto">↗ Legato a «{legame.cosa}» (quest).</p>}</>}
    {e.cosa === 'luce' && <div className="lg-riga"><label>Tipo {scelta('tipo', e.tipo, io(L.vocabolario.luci))}</label><label>Raggio {numero('raggio', e.raggio, .5)} caselle</label></div>}
    {e.cosa === 'passaggio' && <div className="lg-riga"><span>{e.tipo === 'botola' ? 'Botola' : 'Scala'} {e.verso === 'su' ? "verso l'alto ▲" : 'verso il basso ▼'}</span>{spunta('nascosto', e.nascosto, 'nascosta')}{e.nascosto && <label>CD {numero('cd', e.cd ?? 12)}</label>}</div>}
    {e.cosa === 'nota' && <><textarea key={e.id} defaultValue={e.testo} placeholder="Cosa si nota, prova, esito…" onBlur={(ev) => { if (ev.target.value !== e.testo) cambia({ testo: ev.target.value }) }} />
      <p className="lg-aiuto">La nota vive nella Scena e qui ha il suo «dove». I giocatori non la vedono.</p></>}
    {e.cosa === 'terreno' && <><div className="lg-riga"><label>Materiale {scelta('materiale', e.materiale, io(L.vocabolario.materiali))}</label></div>{e.materiale === 'acqua' && <p className="lg-aiuto">Acqua = velo semitrasparente sopra il fondo, mai dipinta piena.</p>}</>}
    {e.cosa === 'muro' && <div className="lg-riga"><label>Spessore {numero('spessore', e.spessore, .1)} caselle</label></div>}
    {comandi}
  </div>
}
