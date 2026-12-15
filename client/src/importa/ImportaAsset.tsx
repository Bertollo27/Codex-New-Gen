// IMPORTA ASSET (specs/009-importa-asset): il mattone comune che ogni editor di asset apre al suo interno.
// In alto la filiera, un bottone per passo; a sinistra le schede di variante da fare e la scheda aperta (assi e
// copertura); al centro gli asset, ognuno con la prova ripetuta, gli esiti dei passi, le correzioni e la decisione;
// in fondo il censimento di ciò che resta fuori. La pagina disegna e manda azioni; la prova ripetuta e la correzione
// a colpo d'occhio sono solo presentazione (sfondo ripetuto e filtro).

import { Fragment, useCallback, useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { Guida, Nota, Freccia } from '../Guida.tsx'
import type { Candidato, Importo, LibreriaImporto, SchedaVariante } from '../../../condiviso/tipi.ts'

type Fai = (nome: string, dati?: Record<string, unknown>) => Promise<void>

export function ImportaAsset({ libreria, avvisa }: { libreria: LibreriaImporto; avvisa: (t: string) => void }) {
  const [im, setIm] = useState<Importo | null>(null)
  const errore = useCallback((e: Error) => avvisa(e.message), [avvisa])
  useEffect(() => { azione<Importo>('importa.leggi', { libreria }).then(setIm, errore) }, [libreria, errore])
  const fai: Fai = useCallback((nome, dati) => azione<Importo>(nome, { libreria, ...dati }).then(setIm, errore), [libreria, errore])
  if (!im) return <div className="ng-importa" />
  const sc = im.scheda, aperta = sc && !sc.chiusa
  return (
    <div className="ng-importa"><div className="ia-foglio"><Guida chiave="importa">
      <p className="ia-intro"><Nota n={0} titolo="A cosa serve questa pagina">Qui gli asset del Codex di prima entrano nella libreria nuova, già nel formato di NG.
        Si lavora una scheda di variante alla volta, per esempio «Assi di legno». Ogni asset passa dalla filiera: i passi 1-4 li fa il programma quando premi il bottone, il 5 lo fai tu.
        Quello che resta fuori va nel censimento, che ci servirà per il pacchetto base. Segui i numeri in ordine e le frecce.</Nota></p>
      <header className="ia-filiera" aria-label="La filiera">
        <Nota n={1} titolo="La filiera">Sono i 5 passi che ogni asset attraversa. Premi i bottoni da 1 a 4 in ordine: il programma traduce i dati vecchi negli assi (1),
          controlla misura, buchi, scala, luce e doppioni (2), propone i tag dalla lista chiusa con la sicurezza (3), compone nome NG e codice fisso (4).
          Un passo fatto diventa verde. Se rifai un passo, quelli dopo vanno rifatti. Il 5, la revisione, lo fai tu sulle carte.</Nota>
        {im.passi.map((p, i) => {
          const fatto = !!sc?.passiFatti.includes(p.passo)
          return <Fragment key={p.passo}>{i > 0 && <Freccia />}<button type="button" className={fatto ? 'fatto' : ''} title={p.cosa} disabled={!aperta || !p.automatico}
            onClick={() => fai('importa.passo', { passo: p.passo })}>
            <b>{i + 1}</b> {p.nome}<small>{fatto ? 'fatto' : p.automatico ? 'fai il passo' : 'tocca a te'}</small>
          </button></Fragment>
        })}
      </header>
      <div className="ia-flusso"><Freccia verso="giu" testo="poi guarda le carte una per una e decidi" /></div>
      <div className="ia-due">
        <aside className="ia-lato">
          <h4>Schede di variante <Nota n={2} titolo="Schede di variante">Ogni riga è una cosa della libreria (assi di legno, pietra, erba…) con quanti asset vecchi ha.
            Si apre una scheda alla volta: finché è aperta, le altre restano ferme. Per ora nella prova c'è solo «Assi di legno».</Nota></h4>
          <div className="ia-schede">{im.schede.map((x) => <button key={x.nome} type="button" className={x.stato.replace(' ', '-')} disabled={x.stato !== 'da fare' || !!aperta}
            onClick={() => fai('importa.apri', { nome: x.nome })} title={x.stato === 'da fare' ? 'Apri questa scheda' : x.stato}>
            {x.nome}<small>{x.candidati} · {x.stato}</small></button>)}</div>
          {sc && <Scheda sc={sc} fai={fai} />}
        </aside>
        <main>
          {!sc && <p className="ng-tenue">Apri una scheda dall'elenco: si costruisce la libreria una scheda di variante alla volta.</p>}
          {sc && <>
            <h2>{sc.nome} <small className="ng-tenue">{sc.codice} · {sc.cartella}/{sc.chiusa ? ' · chiusa' : ''}</small></h2>
            <Riepilogo sc={sc} />
            <Nota n={5} titolo="Le carte degli asset">Ogni carta è un asset vecchio. Il bordo dice com'è andata la filiera: verde tutto ok, giallo c'è un dubbio da guardare, rosso c'è un problema.
              Le carte sono raggruppate per nome vecchio: le A, B, C dello stesso gruppo sono alternative della stessa variante, per non ripetere la tessera.</Nota>
            {gruppi(sc.candidati).map(([g, cs]) => <section key={g} className="ia-gruppo"><h3>{g} <small className="ng-tenue">nome vecchio</small></h3>
              <div className="ia-carte">{cs.map((c) => <Carta key={c.id} c={c} sc={sc} im={im} fai={fai} prima={c.id === sc.candidati[0].id} />)}</div></section>)}
            {aperta && <><Freccia verso="giu" testo="quando hai deciso tutte le carte" />
              <p><button type="button" className="ia-chiudi" disabled={!sc.passiFatti.includes('revisione')} onClick={() => fai('importa.chiudi')}>Chiudi la scheda</button>
              <Nota n={8} titolo="Chiudi la scheda">Si accende quando ogni carta ha la sua decisione. Chi entra resta nella scheda col suo codice; chi è fuori va nel censimento qui sotto, col motivo.</Nota></p></>}
          </>}
          <h3>Censimento di ciò che resta fuori <Nota n={9} titolo="Censimento">Qui finisce tutto quello che hai lasciato fuori, con il motivo. Da questo elenco capiremo come impostare il pacchetto base.</Nota></h3>
          {im.censimento.length ? <table className="su-tabella"><thead><tr><th>Asset vecchio</th><th>Scheda</th><th>Motivo</th></tr></thead><tbody>
            {im.censimento.map((v) => <tr key={v.id}><td>{v.nome}</td><td>{v.scheda}</td><td>{v.motivo}</td></tr>)}
          </tbody></table> : <p className="ng-tenue">Ancora vuoto: si riempie quando chiudi una scheda.</p>}
        </main>
      </div>
    </Guida></div></div>
  )
}

const gruppi = (cs: Candidato[]) => [...cs.reduce((m, c) => m.set(c.gruppo, [...(m.get(c.gruppo) ?? []), c]), new Map<string, Candidato[]>())]

function Riepilogo({ sc }: { sc: SchedaVariante }) {
  const n = (f: (c: Candidato) => boolean) => sc.candidati.filter(f).length
  const dubbi = n((c) => c.passi.some((p) => p.esito !== 'ok') && !c.decisione)
  return <p className="ia-riepilogo">{sc.candidati.length} asset · <b className="ok">{n((c) => c.decisione === 'entra')} entrano</b> · <b className="no">{n((c) => c.decisione === 'fuori')} fuori</b> · {n((c) => !c.decisione)} da decidere{dubbi ? <> · <b className="dubbio">{dubbi} con dubbi</b></> : null}</p>
}

/** La scheda di variante: gli assi coi valori (si cambiano) e la copertura su due assi. */
function Scheda({ sc, fai }: { sc: SchedaVariante; fai: Fai }) {
  const [x, setX] = useState('tinta'), [y, setY] = useState('stato'), [nuovo, setNuovo] = useState('')
  const ax = sc.assi.find((a) => a.nome === x) ?? sc.assi[0], ay = sc.assi.find((a) => a.nome === y) ?? sc.assi[1] ?? sc.assi[0]
  const dentro = sc.candidati.filter((c) => c.decisione !== 'fuori')
  return <>
    <h4>Assi della scheda <Nota n={3} titolo="Assi della scheda">Sono le domande che distinguono le varianti: tinta, stato, lusso, taglio, situazione. Ogni asse ha i suoi valori.
      Togli un valore con ×, aggiungine uno scrivendo e premendo Invio, o crea un asse nuovo in fondo. Il nome NG di ogni asset si compone da questi valori.</Nota></h4>
    {sc.assi.map((a) => <div key={a.nome} className="ia-asse"><b>{a.nome}</b>
      {a.valori.map((v) => <span key={v} className="ia-valore">{v}{!sc.chiusa && <button type="button" className="mini" aria-label={`Togli ${v}`} onClick={() => fai('importa.asse', { nome: a.nome, valori: a.valori.filter((z) => z !== v) })}>×</button>}</span>)}
      {!sc.chiusa && <input aria-label={`Nuovo valore di ${a.nome}`} placeholder="+ valore" onKeyDown={(e) => {
        const t = e.currentTarget
        if (e.key === 'Enter' && t.value.trim()) { fai('importa.asse', { nome: a.nome, valori: [...a.valori, t.value] }); t.value = '' }
      }} />}
    </div>)}
    {!sc.chiusa && <div className="ia-asse"><input value={nuovo} placeholder="+ asse nuovo (es. cultura)" onChange={(e) => setNuovo(e.target.value)}
      onKeyDown={(e) => { if (e.key === 'Enter' && nuovo.trim()) { fai('importa.asse', { nome: nuovo, valori: ['da definire'] }); setNuovo('') } }} /></div>}
    {ax && ay && <>
      <h4>Copertura <Nota n={4} titolo="Copertura">Incrocia due assi a scelta e conta quanti asset ci sono in ogni casella. Le caselle rigate sono i buchi:
        varianti che mancano, da disegnare o da prendere fuori.</Nota></h4>
      <div className="ia-scelta"><select value={ax.nome} onChange={(e) => setX(e.target.value)}>{sc.assi.map((a) => <option key={a.nome}>{a.nome}</option>)}</select> ×
        <select value={ay.nome} onChange={(e) => setY(e.target.value)}>{sc.assi.map((a) => <option key={a.nome}>{a.nome}</option>)}</select></div>
      <table className="ia-copertura"><thead><tr><th />{ay.valori.map((v) => <th key={v}>{v}</th>)}</tr></thead><tbody>
        {ax.valori.map((vx) => <tr key={vx}><th>{vx}</th>{ay.valori.map((vy) => {
          const k = dentro.filter((c) => c.valori[ax.nome] === vx && c.valori[ay.nome] === vy).length
          return <td key={vy} className={k ? 'pieno' : 'buco'} title={k ? `${k} asset` : 'buco: manca'}>{k || ''}</td>
        })}</tr>)}
      </tbody></table>
      <p className="ng-tenue">Le caselle vuote sono i buchi della scheda: da disegnare o da prendere fuori.</p>
    </>}
  </>
}

/** Un asset nella filiera: prova ripetuta, esiti dei passi, valori, tag, correzione, decisione. */
function Carta({ c, sc, im, fai, prima }: { c: Candidato; sc: SchedaVariante; im: Importo; fai: Fai; prima: boolean }) {
  const [ripetuta, setRipetuta] = useState(false), [correggi, setCorreggi] = useState(false), [fuori, setFuori] = useState(false)
  const k = c.correzione, filtro = `brightness(${k.luce}%) contrast(${k.contrasto}%) saturate(${k.saturazione}%)`
  const esito = c.passi.some((p) => p.esito === 'no') ? 'no' : c.passi.some((p) => p.esito === 'dubbio') ? 'dubbio' : c.passi.length ? 'ok' : ''
  const chiusa = sc.chiusa, rivedibile = !chiusa && sc.passiFatti.includes('nome')
  return <article className={`ia-carta ${esito} ${c.decisione ?? ''}`}>
    <button type="button" className={`ia-prova${ripetuta ? ' ripetuta' : ''}`} title={ripetuta ? 'Torna alla tessera singola' : 'Prova ripetuta 3×3: guarda le giunture'}
      style={{ backgroundImage: `url(${c.anteprima})`, filter: filtro }} onClick={() => setRipetuta(!ripetuta)} />
    <div className="ia-testo">
      <b>{c.nome || c.nomeVecchio}{prima && <Nota n={6} titolo="Dentro la carta">Tocca l'immagine per la prova ripetuta 3×3: così vedi se le giunture si notano. Sotto ci sono gli esiti dei passi:
        aprili per leggere cosa ha trovato il programma. Poi controlla i valori degli assi e i tag: un tag col bordo tratteggiato è poco sicuro, toccalo per toglierlo o aggiungerlo.</Nota>}</b>
      <small className="ng-tenue">{c.codice ? `${c.codice} · era «${c.nomeVecchio}»` : Object.entries(c.dati).filter(([n]) => n !== 'impronta').map(([n, v]) => `${n}: ${v}`).join(' · ')}</small>
      {c.passi.map((p) => <details key={p.passo} className={`ia-esito ${p.esito}`}><summary>{im.passi.find((x) => x.passo === p.passo)?.nome}: {p.esito === 'ok' ? 'ok' : p.esito === 'dubbio' ? 'dubbio' : 'no'}</summary>
        <ul>{p.righe.map((r, i) => <li key={i}>{r}</li>)}</ul></details>)}
      {Object.keys(c.valori).length > 0 && <div className="ia-valori">{sc.assi.map((a) => <label key={a.nome}>{a.nome}
        <select value={c.valori[a.nome] ?? ''} disabled={chiusa} onChange={(e) => fai('importa.modifica', { id: c.id, valori: { [a.nome]: e.target.value } })}>
          {!c.valori[a.nome] && <option value="">?</option>}{a.valori.map((v) => <option key={v}>{v}</option>)}</select></label>)}</div>}
      {c.passi.some((p) => p.passo === 'tag') && <div className="ia-tag">{im.listaTag.map((t) => {
        const p = c.tag.find((x) => x.tag === t)
        if (!p && chiusa) return null
        return <button key={t} type="button" className={`mini${p ? ' su' : ''}${p && p.sicurezza < 70 ? ' incerto' : ''}`} disabled={chiusa} title={p ? `sicurezza ${p.sicurezza}%: tocca per toglierlo` : 'aggiungi'}
          onClick={() => fai('importa.modifica', { id: c.id, tag: p ? c.tag.filter((x) => x.tag !== t).map((x) => x.tag) : [...c.tag.map((x) => x.tag), t] })}>{t}{p && p.sicurezza < 100 ? ` ${p.sicurezza}%` : ''}</button>
      })}</div>}
      {rivedibile && <div className="ia-decidi">
        {prima && <Nota n={7} titolo="La tua decisione">Correggi apre luce, contrasto e saturazione (l'originale resta, «Com'era» torna indietro).
          Entra fa entrare l'asset nella scheda; Fuori chiede il motivo. Puoi cambiare idea finché la scheda è aperta.</Nota>}
        <button type="button" className="mini" aria-pressed={correggi} onClick={() => setCorreggi(!correggi)}>Correggi</button>
        <button type="button" className="mini" aria-pressed={c.decisione === 'entra'} onClick={() => fai('importa.decidi', { id: c.id, decisione: c.decisione === 'entra' ? null : 'entra' })}>Entra</button>
        <button type="button" className="mini" aria-pressed={c.decisione === 'fuori' || fuori} onClick={() => c.decisione === 'fuori' ? fai('importa.decidi', { id: c.id, decisione: null }) : setFuori(!fuori)}>{c.decisione === 'fuori' ? `Fuori: ${c.motivo}` : 'Fuori'}</button>
        {fuori && c.decisione !== 'fuori' && <span className="ia-motivi">{im.motiviFuori.map((m) => <button key={m} type="button" className="mini" onClick={() => { setFuori(false); fai('importa.decidi', { id: c.id, decisione: 'fuori', motivo: m }) }}>{m}</button>)}</span>}
      </div>}
      {chiusa && c.decisione && <small className={`ia-fine ${c.decisione}`}>{c.decisione === 'entra' ? 'entrata nella scheda' : `fuori: ${c.motivo}`}</small>}
      {correggi && rivedibile && <div className="ia-correggi">
        {(['luce', 'contrasto', 'saturazione'] as const).map((n) => <label key={n}>{n}
          <input key={k[n]} type="range" min={40} max={160} defaultValue={k[n]} onPointerUp={(e) => fai('importa.modifica', { id: c.id, correzione: { [n]: Number(e.currentTarget.value) } })}
            onKeyUp={(e) => fai('importa.modifica', { id: c.id, correzione: { [n]: Number(e.currentTarget.value) } })} /><output>{k[n]}%</output></label>)}
        <button type="button" className="mini" onClick={() => fai('importa.modifica', { id: c.id, correzione: { luce: 100, contrasto: 100, saturazione: 100 } })}>Com'era</button>
      </div>}
    </div>
  </article>
}
