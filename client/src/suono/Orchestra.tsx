// MUSICA DAL VIVO: gli STRUMENTI campionati (una nota alla volta, cercati fuori e messi in revisione, con la tastiera
// che mostra cosa è coperto), gli SPARTITI (zona di clima, sezioni, ruoli con gli strumenti ammessi) e il DIRETTORE
// (carattere a 4 manopole coi profili, prova con i tag di scena, registro col perché).

import { Fragment, useEffect, useState } from 'react'
import { Icona } from '../Icona.tsx'
import { Cerca } from './Cerca.tsx'
import { ArchivioSpartiti } from './ArchivioSpartiti.tsx'
import { Filiera } from './Filiera.tsx'
import { Nota, Freccia } from '../Guida.tsx'
import { suona, suonaProva, fermaProva, TagRevisione, type Ponte } from './EditorSuono.tsx'
import { azione } from '../server.ts'
import type { ColoreMusica, FamigliaStrumento, NotaProva, ProvaStrumento, Manopola, ProfiloDirettore, RuoloSpartito, Spartito, Strumento } from '../../../condiviso/tipi.ts'

const FAMIGLIE: [FamigliaStrumento, string][] = [['archi', 'Archi'], ['legni', 'Legni'], ['ottoni', 'Ottoni'], ['percussioni', 'Percussioni'], ['pizzico', 'A pizzico'], ['tastiere', 'Tastiere'], ['voci', 'Voci']]
const STATO_NOTA = { vero: 'campione vero', trasp: 'trasportato', buco: 'buco' }

export function Strumenti({ s, fai, avvisa }: Ponte) {
  const [scelto, setScelto] = useState(s.strumenti[0]?.codice ?? '')
  const [cerca, setCerca] = useState(false)
  const [inProva, setInProva] = useState<NotaProva | null>(null)
  const [buchi, setBuchi] = useState<number | null>(null)
  const [passi, setPassi] = useState<string | null>(null)
  const [soloDubbi, setSoloDubbi] = useState(false)
  useEffect(() => () => fermaProva(), [])
  useEffect(() => { fermaProva(); setInProva(null); setBuchi(null) }, [scelto])
  const provaLo = async (codice: string) => {
    try {
      const p = await azione<ProvaStrumento>('suono.strumento.prova', { strumento: codice })
      setBuchi(p.buchi); suonaProva(p.note, setInProva)
    } catch (e) { avvisa((e as Error).message) }
  }
  const [nuovo, setNuovo] = useState<{ nome: string; famiglia: FamigliaStrumento; parole: string } | null>(null)
  const st = s.strumenti.find((x) => x.codice === scelto)
  const conta = (x: Strumento) => x.copertura.filter((n) => n.stato !== 'buco').length
  return <section className="su-vista su-due">
    <aside className="su-elenco" aria-label="Strumenti per famiglia">
      <Nota n={2} titolo="La libreria degli strumenti">Gli strumenti per famiglia; il numero dice quante note sono già suonabili sul totale. «＋ Strumento» ne aggiunge uno nuovo, con le parole (in inglese) per cercarlo.</Nota>
      {FAMIGLIE.map(([f, nome]) => {
        const qui = s.strumenti.filter((x) => x.famiglia === f)
        return qui.length ? <div key={f}><h4>{nome}</h4>{qui.map((x) => <button key={x.codice} type="button" aria-pressed={x.codice === scelto} onClick={() => setScelto(x.codice)}
          className={x.pezzi.some((p) => p.revisione.stato === 'pareggio') ? 'pulsa' : ''}>{x.nome} <small>{conta(x)}/{x.copertura.length}</small></button>)}</div> : null
      })}
      {nuovo ? <form className="su-nuovo" onSubmit={async (e) => { e.preventDefault(); if (await fai('suono.strumento.crea', nuovo)) setNuovo(null) }}>
        <input value={nuovo.nome} onChange={(e) => setNuovo({ ...nuovo, nome: e.target.value })} placeholder="Nome" autoFocus />
        <select value={nuovo.famiglia} onChange={(e) => setNuovo({ ...nuovo, famiglia: e.target.value as FamigliaStrumento })}>{FAMIGLIE.map(([f, n]) => <option key={f} value={f}>{n}</option>)}</select>
        <input value={nuovo.parole} onChange={(e) => setNuovo({ ...nuovo, parole: e.target.value })} placeholder="Come cercarlo (in inglese)" />
        <div className="ng-riga"><button type="submit">Crea</button><button type="button" onClick={() => setNuovo(null)}>Lascia</button></div>
      </form> : <button type="button" onClick={() => setNuovo({ nome: '', famiglia: 'archi', parole: '' })}>＋ Strumento</button>}
    </aside>
    {st && <div className="su-dettaglio">
      <h2>{st.nome} <small className="ng-tenue">{st.codice} · {st.copertura[0]?.nome}–{st.copertura.at(-1)?.nome}</small></h2>
      <p className="ng-tenue">Ogni nota viene da un campione: verde = campione vero, giallo = trasportato da un vicino (fino a 3 semitoni), rosso = buco. Tocca un tasto per sentirlo.</p>
      <Nota n={3} titolo="La tastiera della copertura">Ogni tasto è una nota dell'estensione. Verde: c'è il campione di quella nota. Giallo: si usa il campione vicino, spostato fino a 3 semitoni. Rosso: buco, serve un campione. Tocca un tasto per sentirlo.</Nota>
      <div className="ng-riga su-prova">
        {inProva ? <button type="button" aria-pressed="true" onClick={() => { fermaProva(); setInProva(null) }}>■ Ferma la prova</button>
          : <button type="button" onClick={() => provaLo(st.codice)}><Icona codice="gi-2766" /> Prova lo strumento</button>}
        <span className="ng-tenue" aria-live="polite">{inProva ? `${inProva.parte} · ${inProva.nome}${inProva.anteprima ? '' : ' (buco: non suona)'}` : buchi ? `L'ultima prova ha trovato ${buchi} note senza campione.` : 'Lo stesso brano per ogni strumento: scala, note lunghe piano e forte, staccato, frase cantabile, estremi.'}</span>
        <Nota n={4} titolo="Il test dello strumento">«Prova lo strumento» gli fa suonare un brano universale, sempre uguale, spostato nella sua estensione: scala lenta, note lunghe piano e forte, staccato, una frase cantabile e le note estreme (le percussioni fanno una serie di colpi). Il tasto che suona si accende: così si sente subito un campione stonato, spostato troppo o con un volume diverso dagli altri.</Nota>
      </div>
      <div className="su-tastiera" role="group" aria-label={`Tastiera di ${st.nome}`}>
        {st.copertura.map((n) => {
          const p = st.pezzi.find((x) => x.codice === n.pezzo)
          return <button key={n.nota} type="button" className={`${n.stato}${n.nome.includes('#') ? ' nero' : ''}${inProva?.nota === n.nota ? ' in-prova' : ''}${p?.filiera && p.filiera !== 'ok' && n.semitoni === 0 ? ` fil-${p.filiera}` : ''}`} title={`${n.nome}: ${STATO_NOTA[n.stato]}`} disabled={!p}
            onClick={() => p && suona(p.anteprima, n.semitoni)}><span>{n.nome.startsWith('Do') && !n.nome.includes('#') ? n.nome : ''}</span></button>
        })}
      </div>
      <div className="ng-riga"><button type="button" onClick={() => setCerca(true)}><Icona codice="gi-2289" /> Cerca campioni di {st.nome.toLowerCase()}</button>
        <Nota n={5} titolo="Cercare e aggiungere campioni">La ricerca chiede alle connessioni accese (Freesound, Openverse) solo suoni con licenze ammesse. Prima ascolti, poi «Aggiungi»: il campione va su questo strumento, sulla nota letta dal titolo o su quella che scegli. Se nessuna connessione è accesa, si apre il riquadro Connessioni.</Nota>
        <Freccia testo="cerca" /><Freccia testo="ascolta" /><Freccia testo="aggiungi" /><Freccia testo="in revisione" /></div>
      <Nota n={6} titolo="Revisione dei campioni">Ogni campione nuovo entra «in revisione» e si usa subito. Pollice su o giù (il giù chiede perché): al decimo voto decide la maggioranza; 5 a 5 è pareggio e la strada pulsa finché non decidi tu. «Approva» e «Boccia» decidono subito.</Nota>
      <Nota n={7} titolo="La filiera dei campioni">Ogni nota passa dai 5 passi di ogni asset: fonte (pacchetto e licenza), analisi (silenzi, distorsione, intonazione rispetto alla nota, volume rispetto alle altre note dello strumento), tag, nome NG e codice ca-, revisione. Un tasto col puntino giallo ha un dubbio, rosso è da scartare. «Passi» mostra il perché.</Nota>
      <label className="ng-riga"><input type="checkbox" checked={soloDubbi} onChange={(e) => setSoloDubbi(e.target.checked)} /> solo le note da guardare ({st.pezzi.filter((p) => p.filiera && p.filiera !== 'ok' && p.revisione.stato !== 'bocciato').length})</label>
      <table className="su-tabella"><thead><tr><th>Nota</th><th>Campione</th><th>Licenza</th><th></th><th>Filiera</th><th>Revisione</th></tr></thead><tbody>
        {st.pezzi.filter((p) => !soloDubbi || (p.filiera && p.filiera !== 'ok' && p.revisione.stato !== 'bocciato')).map((p) => <Fragment key={p.codice}><tr><td>{p.nome}</td><td>{p.credito.titolo}<br /><small className="ng-tenue">{p.credito.autore} · {p.codice}</small></td><td>{p.credito.licenza}</td>
          <td><button type="button" className="mini" onClick={() => suona(p.anteprima)} title="Ascolta"><Icona codice="gi-2766" /></button></td>
          <td>{p.asset ? <button type="button" className={`mini fil-${p.filiera}`} aria-expanded={passi === p.codice} onClick={() => setPassi(passi === p.codice ? null : p.codice)}>{p.filiera === 'ok' ? '✓' : p.filiera === 'no' ? '✗' : '?'} Passi</button> : <small className="ng-tenue">da passare</small>}</td>
          <td><TagRevisione codice={p.codice} r={p.revisione} fai={fai} /></td></tr>
          {passi === p.codice && p.asset && <tr><td colSpan={6}><Filiera codice={p.asset} /></td></tr>}</Fragment>)}
        {!st.pezzi.length && <tr><td colSpan={6} className="ng-tenue">Ancora nessun campione: cercali e aggiungili uno alla volta.</td></tr>}
      </tbody></table>
      {cerca && <Cerca titolo={`Campioni per ${st.nome}`} parole={st.parole} avvisa={avvisa} chiudi={() => setCerca(false)} etichetta={`Aggiungi a ${st.nome}`}
        campo={{ etichetta: 'Nota', vuoto: 'dal titolo', opzioni: st.copertura.map((n) => ({ valore: String(n.nota), nome: `${n.nome}${n.stato === 'buco' ? ' (buco)' : ''}` })) }}
        aggiungi={(r, v) => fai('suono.strumento.aggiungi', { strumento: st.codice, risultato: r, ...(v ? { nota: Number(v) } : {}) })} />}
    </div>}
  </section>
}

const COLORI: ColoreMusica[] = ['rustico', 'naturale', 'sacro', 'arcano', 'marziale', 'nobile', 'cupo']
const RUOLI: RuoloSpartito[] = ['melodia', 'accordi', 'basso', 'percussioni', 'tappeto', 'contrappunto']
const CADENZE = ['perfetta', 'plagale', 'sospesa', 'd\'inganno']
const vuoto = (): Spartito => ({ codice: '', nome: '', tonalita: 'Do maggiore', tempo: 90, metro: '4/4', clima: { umore: [-20, 40], tensione: [10, 50], colori: [] }, sezioni: [{ nome: 'A', battute: 8, cadenza: 'perfetta', energia: 50 }], ruoli: [] })

export function Spartiti({ s, fai, avvisa }: Ponte) {
  const [b, setB] = useState<Spartito | null>(null)
  const nomeSt = (c: string) => s.strumenti.find((x) => x.codice === c)?.nome ?? c
  const num = (v: string) => Number(v)
  if (!b) return <section className="su-vista">
    <h2>Spartiti</h2>
    <Nota n={2} titolo="Gli spartiti">Il direttore sceglie fra questi. Ogni spartito ha una zona di clima (umore, tensione, colori), sezioni con cadenza ed energia, e per ogni ruolo gli strumenti che possono suonarlo e da che tensione entrano. Tocca una carta per cambiarla.</Nota>
    <p className="ng-tenue">Ogni spartito dice in che clima sta bene, come è fatto (sezioni con cadenza ed energia) e quali strumenti possono suonare ogni ruolo. Il direttore sceglie fra questi.</p>
    <div className="su-carte">{s.spartiti.map((x) => <button key={x.codice} type="button" className="su-carta" onClick={() => setB(structuredClone(x))}>
      <b>{x.nome}</b><small>{x.tonalita} · {x.tempo} bpm · {x.metro}</small>
      <small>umore {x.clima.umore.join('…')} · tensione {x.clima.tensione.join('…')}{x.clima.colori.length ? ` · ${x.clima.colori.join(', ')}` : ''}</small>
      <small>{x.ruoli.map((r) => r.ruolo).join(' · ')}</small>
    </button>)}</div>
    <button type="button" onClick={() => setB(vuoto())}>＋ Spartito</button>
    <ArchivioSpartiti avvisa={avvisa} />
  </section>
  const metti = (x: Partial<Spartito>) => setB({ ...b, ...x })
  const clima = (x: Partial<Spartito['clima']>) => metti({ clima: { ...b.clima, ...x } })
  return <section className="su-vista">
    <h2>{b.codice ? b.nome : 'Spartito nuovo'} <small className="ng-tenue">{b.codice}</small></h2>
    <div className="su-modulo">
      <label>Nome <input value={b.nome} onChange={(e) => metti({ nome: e.target.value })} /></label>
      <label>Tonalità <input value={b.tonalita} onChange={(e) => metti({ tonalita: e.target.value })} /></label>
      <label>Tempo (bpm) <input type="number" min={40} max={200} value={b.tempo} onChange={(e) => metti({ tempo: num(e.target.value) })} /></label>
      <label>Metro <input value={b.metro} onChange={(e) => metti({ metro: e.target.value })} /></label>
    </div>
    <h3>Zona di clima</h3>
    <div className="su-modulo">
      <label>Umore da <input type="number" min={-100} max={100} value={b.clima.umore[0]} onChange={(e) => clima({ umore: [num(e.target.value), b.clima.umore[1]] })} /></label>
      <label>a <input type="number" min={-100} max={100} value={b.clima.umore[1]} onChange={(e) => clima({ umore: [b.clima.umore[0], num(e.target.value)] })} /></label>
      <label>Tensione da <input type="number" min={0} max={100} value={b.clima.tensione[0]} onChange={(e) => clima({ tensione: [num(e.target.value), b.clima.tensione[1]] })} /></label>
      <label>a <input type="number" min={0} max={100} value={b.clima.tensione[1]} onChange={(e) => clima({ tensione: [b.clima.tensione[0], num(e.target.value)] })} /></label>
    </div>
    <div className="su-chip">Colori: {COLORI.map((c) => <button key={c} type="button" className="mini" aria-pressed={b.clima.colori.includes(c)}
      onClick={() => clima({ colori: b.clima.colori.includes(c) ? b.clima.colori.filter((x) => x !== c) : [...b.clima.colori, c] })}>{c}</button>)}</div>
    <h3>Sezioni</h3>
    {b.sezioni.map((z, i) => <div key={i} className="su-modulo riga">
      <input aria-label="Nome della sezione" value={z.nome} onChange={(e) => metti({ sezioni: b.sezioni.map((y, j) => j === i ? { ...y, nome: e.target.value } : y) })} />
      <label>battute <input type="number" min={2} max={32} value={z.battute} onChange={(e) => metti({ sezioni: b.sezioni.map((y, j) => j === i ? { ...y, battute: num(e.target.value) } : y) })} /></label>
      <label>cadenza <select value={z.cadenza} onChange={(e) => metti({ sezioni: b.sezioni.map((y, j) => j === i ? { ...y, cadenza: e.target.value } : y) })}>{CADENZE.map((c) => <option key={c}>{c}</option>)}</select></label>
      <label>energia <input type="range" min={0} max={100} value={z.energia} onChange={(e) => metti({ sezioni: b.sezioni.map((y, j) => j === i ? { ...y, energia: num(e.target.value) } : y) })} /></label>
      <button type="button" className="mini" onClick={() => metti({ sezioni: b.sezioni.filter((_, j) => j !== i) })} aria-label="Togli la sezione"><Icona codice="gi-3807" /></button>
    </div>)}
    <button type="button" className="mini" onClick={() => metti({ sezioni: [...b.sezioni, { nome: String.fromCharCode(65 + b.sezioni.length), battute: 8, cadenza: 'perfetta', energia: 50 }] })}>＋ Sezione</button>
    <h3>Ruoli e strumenti ammessi</h3>
    {b.ruoli.map((r, i) => <div key={i} className="su-ruolo">
      <select value={r.ruolo} onChange={(e) => metti({ ruoli: b.ruoli.map((y, j) => j === i ? { ...y, ruolo: e.target.value as RuoloSpartito } : y) })}>{RUOLI.map((x) => <option key={x}>{x}</option>)}</select>
      <label>entra da tensione <input type="number" min={0} max={100} value={r.soglia} onChange={(e) => metti({ ruoli: b.ruoli.map((y, j) => j === i ? { ...y, soglia: num(e.target.value) } : y) })} /></label>
      <button type="button" className="mini" onClick={() => metti({ ruoli: b.ruoli.filter((_, j) => j !== i) })} aria-label="Togli il ruolo"><Icona codice="gi-3807" /></button>
      <div className="su-chip">{s.strumenti.map((x) => <button key={x.codice} type="button" className="mini" aria-pressed={r.strumenti.includes(x.codice)}
        onClick={() => metti({ ruoli: b.ruoli.map((y, j) => j === i ? { ...y, strumenti: y.strumenti.includes(x.codice) ? y.strumenti.filter((c) => c !== x.codice) : [...y.strumenti, x.codice] } : y) })}>{nomeSt(x.codice)}</button>)}</div>
    </div>)}
    <button type="button" className="mini" onClick={() => metti({ ruoli: [...b.ruoli, { ruolo: 'melodia', strumenti: [], soglia: 0 }] })}>＋ Ruolo</button>
    <div className="ng-riga su-azioni"><button type="button" onClick={async () => { if (await fai('suono.spartito.salva', { spartito: b })) setB(null) }}>Salva</button><button type="button" onClick={() => setB(null)}>Lascia</button></div>
  </section>
}

const PROFILI: [ProfiloDirettore, string, string][] = [['discreto', 'Discreto', 'cambia poco e con calma'], ['cinematografico', 'Cinematografico', 'segue la scena'], ['teatrale', 'Teatrale', 'sottolinea tutto']]
const MANOPOLE: [Manopola, string, string][] = [['pazienza', 'Pazienza', 'quanto aspetta prima di cambiare'], ['sensibilita', 'Sensibilità', 'quanto ascolta i tag'], ['fantasia', 'Fantasia', 'quanto varia per non annoiare'], ['rispetto', 'Rispetto dei momenti', 'quanto prepara e chiude i brani']]

export function Direttore({ s, fai }: Ponte) {
  const d = s.direttore
  const [man, setMan] = useState(d.manopole)
  useEffect(() => setMan(d.manopole), [d.manopole]) // i cursori seguono quello che dice il server
  const [tag, setTag] = useState<string[]>(d.tag)
  const [battute, setBattute] = useState(8)
  const [voci, setVoci] = useState(false)
  const sp = s.spartiti.find((x) => x.codice === d.spartito)
  const imposta = (dati: unknown) => fai('suono.direttore.imposta', dati).then(() => {})
  return <section className="su-vista">
    <h2>Direttore d'orchestra</h2>
    <p className="ng-tenue">Ascolta i tag della scena, li traduce in un clima e decide con gusto: pochi cambi, al momento giusto, e scrive sempre il perché.</p>
    <h3>Carattere <Nota n={2} titolo="Il carattere del direttore">Tre profili pronti e quattro manopole. Pazienza: quanto aspetta prima di cambiare. Sensibilità: quanti tag ascolta e quanto basta per cambiare. Fantasia: quanto varia per non annoiare. Rispetto dei momenti: quanto prepara e chiude i brani. Toccare una manopola fa un profilo personale; «Apri le voci» mostra le soglie che ne vengono.</Nota></h3>
    <div className="su-chip">{PROFILI.map(([id, nome, cosa]) => <button key={id} type="button" aria-pressed={d.profilo === id} title={cosa}
      onClick={() => imposta({ profilo: id })}>{nome}</button>)}
      {d.profilo === 'mio' && <span className="su-mio">profilo personale</span>}</div>
    <div className="su-manopole">{MANOPOLE.map(([k, nome, cosa]) => <label key={k} title={cosa}>{nome}
      <input type="range" min={0} max={100} value={man[k]} onChange={(e) => setMan({ ...man, [k]: Number(e.target.value) })}
        onPointerUp={() => imposta({ manopole: { [k]: man[k] } })} onKeyUp={() => imposta({ manopole: { [k]: man[k] } })} /><output>{man[k]}</output></label>)}</div>
    <button type="button" className="mini" aria-expanded={voci} onClick={() => setVoci(!voci)}><Icona codice="gi-0929" /> {voci ? 'Chiudi le voci' : 'Apri le voci'}</button>
    {voci && <ul className="su-voci">{d.dettagli.map((v) => <li key={v.nome}>{v.nome}<b>{v.valore}</b></li>)}</ul>}
    <h3>Prova con una scena <Nota n={3} titolo="Provarlo con una scena">Scegli i tag della scena e quante battute passano, poi «Fai ascoltare». Il direttore ricava il clima e decide; nel registro c'è il perché di ogni scelta, anche dei cambi lasciati cadere. I tag tratteggiati sono strappi: cambiano subito.</Nota></h3>
    <div className="su-chip"><Freccia testo="tag di scena" /><Freccia testo="clima" /><Freccia testo="scelta con gusto" /><Freccia testo="registro" /></div>
    <div className="su-chip">{s.tagScena.map((t) => <button key={t.nome} type="button" className={`mini${t.strappo ? ' strappo' : ''}`} aria-pressed={tag.includes(t.nome)}
      title={t.strappo ? 'strappo: cambia subito' : undefined} onClick={() => setTag(tag.includes(t.nome) ? tag.filter((x) => x !== t.nome) : [...tag, t.nome])}>{t.nome}</button>)}</div>
    <div className="ng-riga">
      <label>passano <select value={battute} onChange={(e) => setBattute(Number(e.target.value))}>{[1, 4, 8, 16, 32].map((n) => <option key={n} value={n}>{n} battute</option>)}</select></label>
      <button type="button" onClick={() => fai('suono.direttore.ascolta', { tag, battute })}><Icona codice="gi-2766" /> Fai ascoltare</button>
      <button type="button" onClick={async () => { await fai('suono.direttore.ricomincia'); setTag([]) }}><Icona codice="gi-2941" /> Ricomincia</button>
    </div>
    <div className="su-clima">
      <span>Umore <b>{d.clima.umore}</b></span><span>Tensione <b>{d.clima.tensione}</b></span><span>Colore <b>{d.clima.colore ?? '—'}</b></span>
      <span>Suona <b>{sp ? `${sp.nome}, sezione ${sp.sezioni[d.sezione]?.nome ?? ''}` : 'niente'}</b></span><span>Battuta <b>{d.battuta}</b></span>
    </div>
    <ol className="su-registro" reversed>{[...d.registro].reverse().map((r, i) => <li key={i} className={r.fatto ? '' : 'caduto'}>
      <small>battuta {r.battuta}</small> <b>{r.cosa}</b> <span>{r.perche}</span>{!r.fatto && <em> lasciato cadere</em>}</li>)}</ol>
  </section>
}
