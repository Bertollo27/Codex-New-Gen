// Gli altri due strati: gli EFFETTI SONORI (libreria + carte QUANDO · COSA · DOVE · COME legate alle entità, vince la più
// precisa) e i MOMENTI CLOU (brani registrati con attacco e coda, assegnati con più o meno precisione, e il passaggio
// graduale orchestra → brano → orchestra disegnato fase per fase).

import { useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { Icona } from '../Icona.tsx'
import { Cerca } from './Cerca.tsx'
import { Nota } from '../Guida.tsx'
import { suona, TagRevisione, type Ponte } from './EditorSuono.tsx'
import type { Asset, CartaSonora, FasePassaggio, RigaPasso, MomentoClou, RisultatoRicerca, Specificita } from '../../../condiviso/tipi.ts'

const SPECIFICITA: [Specificita, string][] = [['gioco', 'Gioco'], ['campagna', 'Campagna'], ['tipo', 'Tipo'], ['area', 'Area'], ['scheda', 'Scheda'], ['nodo', 'Nodo di quest'], ['mano', 'Mano del master']]
const nomeSpec = (x: Specificita) => SPECIFICITA.find(([k]) => k === x)?.[1] ?? x
const CATEGORIE = ['porte', 'passi', 'fuoco', 'pioggia', 'vento', 'folla', 'taverna', 'spade', 'magia', 'animali', 'acqua', 'campane']
const NOMI_PASSI: Record<string, string> = { fonte: '1 Fonte', analisi: '2 Analisi tecnica', tag: '3 Tag', nome: '4 Nome e codice', revisione: '5 Revisione' }
const SEGNO: Record<string, string> = { ok: '✓', dubbio: '?', no: '✗' }

/** I passi della filiera con cui un effetto è entrato (letti dal back, scritti al suo ingresso). */
function Filiera({ codice }: { codice: string }) {
  const [p, setP] = useState<RigaPasso[] | null>(null)
  useEffect(() => { azione<RigaPasso[]>('asset.filiera', { codice }).then(setP, () => setP([])) }, [codice])
  if (!p) return <p className="ng-tenue">…</p>
  if (!p.length) return <p className="ng-tenue">Entrato senza filiera.</p>
  return <ol className="su-filiera">{p.map((x) => <li key={x.passo} className={`esito-${x.esito}`}><b>{SEGNO[x.esito]} {NOMI_PASSI[x.passo] ?? x.passo}</b>{x.righe.map((r, i) => <small key={i}>{r}</small>)}</li>)}</ol>
}
const QUANDO = ['sempre', 'entra', 'esce', 'passo', 'colpo', 'apre', 'chiude', 'beve', 'versa', 'caduta', 'lancio']

export function Effetti({ s, fai, avvisa }: Ponte) {
  const [cerca, setCerca] = useState<{ carta?: string } | null>(null)
  const [c, setC] = useState<CartaSonora | null>(null)
  // la libreria vera degli effetti sonori (anagrafe comune): ogni suono è entrato dalla filiera dei 5 passi
  const [effetti, setEffetti] = useState<Asset[]>([])
  const [aperto, setAperto] = useState<string | null>(null)
  const carica = () => Promise.all([azione<Asset[]>('asset.elenco', { libreria: 'effetti-sonori' }), azione<Asset[]>('asset.elenco', { libreria: 'effetti-sonori', stato: 'bocciato' })])
    .then(([v, b]) => setEffetti([...v, ...b]), (e: Error) => avvisa(e.message))
  useEffect(() => { carica() }, [])
  const voto: Ponte['fai'] = (nome, dati) => azione(nome.replace('revisione.', 'asset.'), dati).then(() => { carica(); return true }, (e: Error) => { avvisa(e.message); return false })
  const vivi = effetti.filter((e) => e.revisione.stato !== 'bocciato')
  const nomeEf = (k: string) => effetti.find((e) => e.codice === k)?.nome ?? 'nessun suono'
  const categoria = (e: Asset) => e.cartella.split('/')[1] ?? 'varie'
  const salva = async (x: CartaSonora) => { if (await fai('suono.carta.salva', { carta: x })) setC(null) }
  return <section className="su-vista">
    <h2>Effetti sonori</h2>
    <p className="ng-tenue">Le carte legano un suono a un'entità: QUANDO succede, COSA suona, DOVE (quanto è precisa: vince la più precisa), COME (volume, ciclo, distanza in metri).</p>
    <h3>Carte sonore <Nota n={2} titolo="Le carte sonore">QUANDO succede (sempre, entra, passo, apre…), COSA suona, DOVE (quanto è precisa: vince la più precisa, dal gioco intero fino alla Mano del master), COME (volume, ciclo, fin dove si sente in metri). Su una carta salvata, «Cerca un suono per questa carta» aggiunge l'effetto e glielo assegna.</Nota></h3>
    <div className="su-carte">{s.carte.map((k) => <button key={k.codice} type="button" className={`su-carta spec-${k.specificita}`} onClick={() => setC({ ...k })}>
      <small><Icona codice="gi-1935" /> {k.quando}</small><b>{nomeEf(k.effetto)}</b>
      <small><Icona codice="gi-2751" /> {nomeSpec(k.specificita)} › {k.a}</small><small>volume {k.volume} · {k.ciclo ? 'in ciclo' : 'una volta'} · {k.distanza} m</small>
    </button>)}</div>
    <button type="button" onClick={() => setC({ codice: '', quando: 'sempre', effetto: vivi[0]?.codice ?? '', specificita: 'scheda', a: '', volume: 70, ciclo: false, distanza: 6 })}>＋ Carta</button>
    {c && <div className="su-modulo carta">
      <label>Quando <input list="su-quando" value={c.quando} onChange={(e) => setC({ ...c, quando: e.target.value })} /></label>
      <datalist id="su-quando">{QUANDO.map((q) => <option key={q} value={q} />)}</datalist>
      <label>Cosa <select value={c.effetto} onChange={(e) => setC({ ...c, effetto: e.target.value })}><option value="">— nessun suono —</option>
        {vivi.map((e) => <option key={e.codice} value={e.codice}>{e.nome}</option>)}</select></label>
      <label>Dove <select value={c.specificita} onChange={(e) => setC({ ...c, specificita: e.target.value as Specificita })}>{SPECIFICITA.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
      {c.specificita !== 'gioco' && <label>a <input value={c.a} onChange={(e) => setC({ ...c, a: e.target.value })} placeholder="es. Taverna dei Lupi di Mare" /></label>}
      <label>Volume <input type="range" min={0} max={100} value={c.volume} onChange={(e) => setC({ ...c, volume: Number(e.target.value) })} /></label>
      <label><input type="checkbox" checked={c.ciclo} onChange={(e) => setC({ ...c, ciclo: e.target.checked })} /> in ciclo</label>
      <label>Si sente fino a (m) <input type="number" min={1} max={200} value={c.distanza} onChange={(e) => setC({ ...c, distanza: Number(e.target.value) })} /></label>
      <div className="ng-riga su-azioni">
        <button type="button" onClick={() => salva(c)}>Salva</button>
        {c.codice && <button type="button" onClick={() => setCerca({ carta: c.codice })}><Icona codice="gi-2289" /> Cerca un suono per questa carta</button>}
        {c.codice && <button type="button" onClick={async () => { if (await fai('suono.carta.togli', { codice: c.codice })) setC(null) }}><Icona codice="gi-3807" /> Togli</button>}
        <button type="button" onClick={() => setC(null)}>Lascia</button>
      </div>
    </div>}
    <h3>Libreria degli effetti <Nota n={3} titolo="La libreria degli effetti">Ogni suono preso fuori entra dalla filiera comune degli asset: 1 fonte (licenza ricontrollata, parole tradotte col dizionario), 2 analisi tecnica (i dati che la fonte ha misurato; il resto è scritto «non misurato» finché non c'è l'analizzatore), 3 tag dalla lista chiusa con la sicurezza, 4 nome NG e codice fisso, 5 revisione. «Passi» mostra com'è andato ogni passo.</Nota></h3>
    <ul className="su-lista">{effetti.map((e) => <li key={e.codice} className={e.revisione.stato === 'pareggio' ? 'pulsa' : ''}>
      <button type="button" className="mini" onClick={() => suona(`/api/asset?c=${e.codice}`)} title="Ascolta"><Icona codice="gi-2766" /></button>
      <span><b>{e.nome}</b> <small className="ng-tenue">{categoria(e)} · {e.tag.join(', ')} · {e.credito?.autore} · {e.credito?.licenza} · {e.codice}</small></span>
      <button type="button" className="mini" aria-expanded={aperto === e.codice} onClick={() => setAperto(aperto === e.codice ? null : e.codice)}>Passi</button>
      <TagRevisione codice={e.codice} r={e.revisione} fai={voto} />
      {aperto === e.codice && <Filiera codice={e.codice} />}
    </li>)}{!effetti.length && <li className="ng-tenue">Ancora nessun effetto: cercali e aggiungili.</li>}</ul>
    <button type="button" onClick={() => setCerca({})}><Icona codice="gi-2289" /> Cerca effetti</button>
    {cerca && <Cerca titolo={cerca.carta ? 'Un suono per la carta' : 'Cerca effetti sonori'} parole="" categorie={CATEGORIE} avvisa={avvisa} chiudi={() => setCerca(null)}
      campo={{ etichetta: 'Categoria', vuoto: 'varie', opzioni: CATEGORIE.map((k) => ({ valore: k, nome: k })) }}
      aggiungi={async (r, cat) => {
        try {
          const x = await azione<{ asset: Asset; passi: RigaPasso[] }>('effetto.archivia', { id: r.id, connessione: r.connessione, categoria: cat })
          await carica(); setAperto(x.asset.codice)
          if (cerca.carta) { const k = s.carte.find((y) => y.codice === cerca.carta); if (k) await fai('suono.carta.salva', { carta: { ...k, effetto: x.asset.codice } }); setCerca(null); setC(null) }
          return true
        } catch (e) { avvisa((e as Error).message); return false }
      }} />}
  </section>
}

type Completa = { r: RisultatoRicerca; tonalita: string; tempo: number; battute: number; attacco: { intensita: number; battute: number }; coda: { intensita: number; battute: number } }
const FASI: Record<FasePassaggio['fase'], string> = { avvicinamento: 'Avvicinamento', attacco: 'Attacco', brano: 'Brano', rientro: 'Rientro' }

export function Momenti({ s, fai, avvisa }: Ponte) {
  const [cerca, setCerca] = useState(false)
  const [nuovo, setNuovo] = useState<Completa | null>(null)
  const [m, setM] = useState<MomentoClou | null>(null)
  const [fasi, setFasi] = useState<{ momento: string; fasi: FasePassaggio[] } | null>(null)
  const nomeBr = (k: string) => s.brani.find((b) => b.codice === k)?.nome ?? k
  const passaggio = (codice: string) => azione<FasePassaggio[]>('suono.momento.passaggio', { codice }).then((f) => setFasi({ momento: codice, fasi: f }), (e) => avvisa(e.message))
  const n = (v: string) => Number(v)
  return <section className="su-vista">
    <h2>Momenti clou</h2>
    <p className="ng-tenue">Un brano scelto per un momento chiave, legato a un luogo, un oggetto, un'entità o un nodo di quest. Il direttore ci entra piano rispettando il climax e ne esce allo stesso modo.</p>
    <h3>Momenti <Nota n={2} titolo="I momenti clou">Un momento lega un brano a qualcosa (con la sua precisione) e a un «quando». «Subito» salta l'avvicinamento. «Passaggio» mostra come il direttore entra nel brano e ne esce: avvicinamento, attacco, brano, rientro.</Nota></h3>
    <ul className="su-lista">{s.momenti.map((k) => <li key={k.codice}>
      <span><b>{k.nome}</b> <small className="ng-tenue"><Icona codice="gi-1935" /> {k.quando}{k.subito ? ' · subito' : ''} · {nomeSpec(k.specificita)} › {k.a} · {nomeBr(k.brano)}</small></span>
      <button type="button" className="mini" onClick={() => passaggio(k.codice)}>Passaggio</button>
      <button type="button" className="mini" onClick={() => setM({ ...k })}>Cambia</button>
    </li>)}{!s.momenti.length && <li className="ng-tenue">Ancora nessun momento.</li>}</ul>
    <button type="button" disabled={!s.brani.length} title={s.brani.length ? undefined : 'Prima aggiungi un brano'}
      onClick={() => setM({ codice: '', nome: '', brano: s.brani[0]?.codice ?? '', specificita: 'nodo', a: '', quando: 'il nodo scatta', subito: false })}>＋ Momento</button>
    {m && <div className="su-modulo carta">
      <label>Nome <input value={m.nome} onChange={(e) => setM({ ...m, nome: e.target.value })} /></label>
      <label>Brano <select value={m.brano} onChange={(e) => setM({ ...m, brano: e.target.value })}>{s.brani.filter((b) => b.revisione.stato !== 'bocciato').map((b) => <option key={b.codice} value={b.codice}>{b.nome}</option>)}</select></label>
      <label>Legato a <select value={m.specificita} onChange={(e) => setM({ ...m, specificita: e.target.value as Specificita })}>{SPECIFICITA.map(([k, nn]) => <option key={k} value={k}>{nn}</option>)}</select></label>
      {m.specificita !== 'gioco' && <label>Chi o cosa <input value={m.a} onChange={(e) => setM({ ...m, a: e.target.value })} /></label>}
      <label>Quando <input value={m.quando} onChange={(e) => setM({ ...m, quando: e.target.value })} /></label>
      <label><input type="checkbox" checked={m.subito} onChange={(e) => setM({ ...m, subito: e.target.checked })} /> subito (strappo, senza avvicinamento)</label>
      <div className="ng-riga su-azioni">
        <button type="button" onClick={async () => { if (await fai('suono.momento.salva', { momento: m })) setM(null) }}>Salva</button>
        {m.codice && <button type="button" onClick={async () => { if (await fai('suono.momento.togli', { codice: m.codice })) setM(null) }}><Icona codice="gi-3807" /> Togli</button>}
        <button type="button" onClick={() => setM(null)}>Lascia</button>
      </div>
    </div>}
    {fasi && <Passaggio nome={s.momenti.find((k) => k.codice === fasi.momento)?.nome ?? ''} fasi={fasi.fasi} chiudi={() => setFasi(null)} />}
    <h3>Brani <Nota n={3} titolo="I brani">Si cercano fuori e si completano con tonalità, tempo, durata, attacco e coda: servono al direttore per il ponte senza strappi.</Nota></h3>
    <ul className="su-lista">{s.brani.map((b) => <li key={b.codice} className={b.revisione.stato === 'pareggio' ? 'pulsa' : ''}>
      <button type="button" className="mini" onClick={() => suona(b.anteprima)} title="Ascolta"><Icona codice="gi-2766" /></button>
      <span><b>{b.nome}</b> <small className="ng-tenue">{b.tonalita} · {b.tempo} bpm · {b.battute} battute · attacco {b.attacco.intensita} · coda {b.coda.intensita} · {b.credito.licenza} · {b.codice}</small></span>
      <TagRevisione codice={b.codice} r={b.revisione} fai={fai} />
    </li>)}{!s.brani.length && <li className="ng-tenue">Ancora nessun brano.</li>}</ul>
    <button type="button" onClick={() => setCerca(true)}><Icona codice="gi-2289" /> Cerca un brano</button>
    {cerca && <Cerca titolo="Cerca un brano" parole="medieval music" categorie={['medieval', 'baroque', 'march', 'lament', 'dance', 'choral']} avvisa={avvisa} chiudi={() => setCerca(false)} etichetta="Scegli"
      aggiungi={async (r) => { setNuovo({ r, tonalita: '', tempo: 90, battute: 32, attacco: { intensita: 60, battute: 2 }, coda: { intensita: 40, battute: 2 } }); setCerca(false); return true }} />}
    {nuovo && <div className="ng-velo"><aside className="su-cerca" role="dialog" aria-modal="true" aria-label="Completa il brano">
      <header><b>{nuovo.r.titolo}</b><button type="button" onClick={() => setNuovo(null)} aria-label="Chiudi">×</button></header>
      <p className="ng-tenue">Tonalità e tempo servono al direttore per il ponte; attacco e coda per entrare e uscire senza strappi.</p>
      <div className="su-modulo">
        <label>Tonalità <input value={nuovo.tonalita} onChange={(e) => setNuovo({ ...nuovo, tonalita: e.target.value })} placeholder="es. Re minore" autoFocus /></label>
        <label>Tempo (bpm) <input type="number" min={40} max={200} value={nuovo.tempo} onChange={(e) => setNuovo({ ...nuovo, tempo: n(e.target.value) })} /></label>
        <label>Battute <input type="number" min={4} max={400} value={nuovo.battute} onChange={(e) => setNuovo({ ...nuovo, battute: n(e.target.value) })} /></label>
        <label>Attacco: intensità <input type="range" min={0} max={100} value={nuovo.attacco.intensita} onChange={(e) => setNuovo({ ...nuovo, attacco: { ...nuovo.attacco, intensita: n(e.target.value) } })} /></label>
        <label>battute <input type="number" min={1} max={16} value={nuovo.attacco.battute} onChange={(e) => setNuovo({ ...nuovo, attacco: { ...nuovo.attacco, battute: n(e.target.value) } })} /></label>
        <label>Coda: intensità <input type="range" min={0} max={100} value={nuovo.coda.intensita} onChange={(e) => setNuovo({ ...nuovo, coda: { ...nuovo.coda, intensita: n(e.target.value) } })} /></label>
        <label>battute <input type="number" min={1} max={16} value={nuovo.coda.battute} onChange={(e) => setNuovo({ ...nuovo, coda: { ...nuovo.coda, battute: n(e.target.value) } })} /></label>
      </div>
      <div className="ng-riga su-azioni"><button type="button" onClick={async () => { const { r, ...resto } = nuovo; if (await fai('suono.brano.aggiungi', { risultato: r, ...resto })) setNuovo(null) }}>Aggiungi in revisione</button></div>
    </aside></div>}
  </section>
}

// il grafico del passaggio: in orizzontale le battute, in verticale l'intensità
function Passaggio({ nome, fasi, chiudi }: { nome: string; fasi: FasePassaggio[]; chiudi: () => void }) {
  const tot = fasi.reduce((a, f) => a + f.battute, 0) || 1
  const W = 600, H = 140, x = (b: number) => b / tot * W, y = (v: number) => H - v / 100 * (H - 20) - 10
  let da = 0
  const pezzi = fasi.map((f) => { const p = { f, x0: x(da), x1: x(da + f.battute) }; da += f.battute; return p })
  return <div className="su-passaggio">
    <header><b>Passaggio di «{nome}»</b><button type="button" className="mini" onClick={chiudi} aria-label="Chiudi">×</button></header>
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Intensità lungo il passaggio">
      {pezzi.map(({ f, x0, x1 }) => <g key={f.fase} className={`fase ${f.fase}`}>
        <rect x={x0} y={0} width={x1 - x0} height={H} />
        <line x1={x0} y1={y(f.da)} x2={x1} y2={y(f.a)} />
        {x1 - x0 > 60 && <text x={x0 + 4} y={14}>{FASI[f.fase]}</text>}
      </g>)}
    </svg>
    <ol>{fasi.map((f) => <li key={f.fase}><b>{FASI[f.fase]}</b> · {f.battute} battute · intensità {f.da} → {f.a}<br /><small className="ng-tenue">{f.spiega}</small></li>)}</ol>
  </div>
}
