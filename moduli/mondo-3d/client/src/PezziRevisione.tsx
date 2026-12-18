// LIBRERIA E REVISIONE DEI PEZZI 3D: A navigatore a matrioska, B tavolo delle varianti (mazzi, griglia per assi,
// striscia), C scheda col voto da 1 a 10 e le note, D esiti (da rifare, da togliere, gusti). Solo interfaccia.
import { useCallback, useEffect, useState } from 'react'
import { DisegnoPezzo } from './DisegnoPezzo.tsx'
import type { Avviso, Chiedi } from './Pezzi.tsx'
import type { Asse, ElencoPezzi, Esiti, Fascia, GrigliaPezzo, Punto, Ramo, Segno, Variante } from '../../forme/pezzi.ts'

type Vista = 'mazzi' | 'griglia' | 'striscia'
type FiltroFascia = Fascia | 'tutti' | 'ok-esempio'
const FASCE: { id: FiltroFascia; nome: string }[] = [
  { id: 'tutti', nome: 'Tutte' }, { id: 'davotare', nome: 'Da votare' }, { id: 'ok-esempio', nome: 'Vanno bene' },
  { id: 'rifare', nome: 'Da rifare' }, { id: 'togli', nome: 'Da togliere' },
]
const NOME_FASCIA: Record<Fascia, string> = { davotare: 'da votare', togli: 'si toglie', rifare: 'da rifare', ok: 'va bene', esempio: 'esempio del gusto' }
const ASSI: { id: Asse; nome: string }[] = [{ id: 'materiale', nome: 'Materiale' }, { id: 'forma', nome: 'Forma' }, { id: 'condizione', nome: 'Condizione' }, { id: 'ceto', nome: 'Ceto' }]
/** la barra del voto: le tre fasce decise da Nico (1-3, 4-6, 7-9) più il 10 */
const VOTI = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => ({ n, c: n <= 3 ? 'togli' : n <= 6 ? 'rifare' : n <= 9 ? 'ok' : 'esempio' }))

interface Props { chiedi: Chiedi; avvisa: (a: Avviso) => void; scelta: string | null; scegli: (c: string) => void; modifica: (c: string) => void }

export function PezziRevisione({ chiedi, avvisa, scelta, scegli, modifica }: Props) {
  const [albero, setAlbero] = useState<Ramo[]>([])
  const [ramo, setRamo] = useState(0)
  const [fascia, setFascia] = useState<FiltroFascia>('tutti')
  const [tag, setTag] = useState<string[]>([])
  const [cerca, setCerca] = useState('')
  const [vista, setVista] = useState<Vista>('mazzi')
  const [elenco, setElenco] = useState<ElencoPezzi | null>(null)
  const [esiti, setEsiti] = useState<Esiti | null>(null)
  const [giro, setGiro] = useState(0) // cresce a ogni cambio: rilegge elenco, albero ed esiti

  const filtro = { ramo: albero[ramo]?.pezzi ?? null, fascia, tag, cerca }
  useEffect(() => { chiedi<Ramo[]>('mondo3d.pezzi.albero').then((a) => a && setAlbero(a)) }, [chiedi, giro])
  useEffect(() => { chiedi<Esiti>('mondo3d.pezzi.esiti').then((e) => e && setEsiti(e)) }, [chiedi, giro])
  useEffect(() => {
    chiedi<ElencoPezzi>('mondo3d.pezzi.elenco', filtro).then((l) => l && setElenco(l))
  }, [chiedi, giro, ramo, fascia, tag.join('|'), cerca, albero.length]) // eslint-disable-line react-hooks/exhaustive-deps

  const varianti = elenco?.gruppi.flatMap((g) => g.varianti) ?? []
  const corrente = varianti.find((v) => v.codice === scelta) ?? null
  const gruppo = elenco?.gruppi.find((g) => g.pezzo === (corrente?.pezzo ?? elenco.gruppi[0]?.pezzo)) ?? null
  useEffect(() => { if (!corrente && varianti[0]) scegli(varianti[0].codice) }, [elenco]) // eslint-disable-line react-hooks/exhaustive-deps

  const cambiato = useCallback(() => setGiro((g) => g + 1), [])
  const vota = async (v: Variante, voto: number | null) => {
    const prima = v.voto
    if (await chiedi('mondo3d.variante.vota', { variante: v.codice, voto })) {
      cambiato()
      avvisa({ testo: voto == null ? `${v.nome}: di nuovo da votare` : `${v.nome}: ${voto}`, annulla: () => chiedi('mondo3d.variante.vota', { variante: v.codice, voto: prima }).then(cambiato) })
    }
  }

  // la strada fino al ramo scelto: ogni tappa è il ramo più vicino sopra con livello più basso
  const strada: number[] = []
  for (let i = ramo, l = albero[ramo]?.livello ?? 0; i >= 0; i--) if (albero[i] && (i === ramo || albero[i].livello < l)) { strada.unshift(i); l = albero[i].livello }

  return (
    <main className="pz-rev">
      {/* A · navigatore */}
      <aside className="pz-riq pz-nav" aria-label="Navigatore della libreria">
        <h2><span className="pz-lettera">A</span> Libreria 3D</h2>
        <ul>
          {albero.map((r, i) => (
            <li key={`${r.nome}-${i}`} style={{ paddingLeft: r.livello * 14 }}>
              <button type="button" aria-current={i === ramo} onClick={() => setRamo(i)}>
                <span>{r.nome}</span>
                <span className="pz-quieto">{r.totale}</span>
                {r.davotare > 0 && <span className="pz-numero-rev" title="varianti da votare">{r.davotare}</span>}
              </button>
            </li>
          ))}
        </ul>
      </aside>

      {/* B · tavolo delle varianti */}
      <section className="pz-riq pz-tavolo" aria-label="Tavolo delle varianti">
        <div className="pz-seiqui">
          <b>Sei qui:</b>
          {strada.map((i, k) => <span key={i}>{k > 0 && ' › '}<button type="button" className="pz-link" onClick={() => setRamo(i)}>{albero[i].nome}</button></span>)}
          {corrente && <span> › <b>{corrente.nome}</b> <code>{corrente.codice}</code></span>}
        </div>
        <div className="pz-filtri">
          <input type="search" placeholder="Cerca un pezzo o una variante" value={cerca} onChange={(e) => setCerca(e.target.value)} aria-label="Cerca" />
          <div className="pz-gruppo-pulsanti" role="group" aria-label="Esito del voto">
            {FASCE.map((f) => <button key={f.id} type="button" aria-pressed={fascia === f.id} onClick={() => setFascia(f.id)}>{f.nome}</button>)}
          </div>
          <div className="pz-gruppo-pulsanti" role="group" aria-label="Presentazione">
            {(['mazzi', 'griglia', 'striscia'] as Vista[]).map((v) => <button key={v} type="button" aria-pressed={vista === v} onClick={() => setVista(v)}>{v === 'mazzi' ? 'Mazzi' : v === 'griglia' ? 'Griglia per assi' : 'Striscia'}</button>)}
          </div>
        </div>
        <div className="pz-tag-filtro" aria-label="Filtra per tag (si sommano)">
          {elenco?.tag.map((t) => (
            <button key={t.tag} type="button" className="pz-tag" aria-pressed={tag.includes(t.tag)}
              onClick={() => setTag((l) => l.includes(t.tag) ? l.filter((x) => x !== t.tag) : [...l, t.tag])}>{t.tag} <span className="pz-quieto">{t.quante}</span></button>
          ))}
          {tag.length > 0 && <button type="button" className="pz-link" onClick={() => setTag([])}>togli i filtri</button>}
        </div>
        <p className="pz-quieto">{elenco ? `${elenco.totale} varianti` : 'Carico…'}</p>
        {elenco && !elenco.totale && <p className="pz-vuoto">Nessuna variante con questi filtri.</p>}
        {vista === 'mazzi' && <Mazzi elenco={elenco} scelta={scelta} scegli={scegli} />}
        {vista === 'griglia' && gruppo && <Griglia chiedi={chiedi} avvisa={avvisa} pezzo={gruppo.pezzo} nome={gruppo.nome} filtro={filtro} giro={giro} scelta={scelta} scegli={scegli} />}
        {vista === 'striscia' && <Striscia varianti={varianti} corrente={corrente} scegli={scegli} vota={vota} tipo={gruppo?.pezzo ?? ''} tipi={elenco} />}
      </section>

      {/* C · scheda e voto */}
      <section className="pz-riq pz-scheda" aria-label="Scheda e voto">
        <h2><span className="pz-lettera">C</span> Scheda e voto</h2>
        {corrente ? <Scheda key={corrente.codice} v={corrente} tipo={tipoDi(elenco, corrente)} chiedi={chiedi} avvisa={avvisa} vota={vota} cambiato={cambiato} modifica={modifica} />
          : <p className="pz-vuoto">Scegli una variante sul tavolo.</p>}
      </section>

      {/* D · esiti */}
      <section className="pz-riq pz-esiti" aria-label="Esiti del voto">
        <h2><span className="pz-lettera">D</span> Esiti</h2>
        {esiti && <EsitiVista esiti={esiti} chiedi={chiedi} avvisa={avvisa} cambiato={cambiato} scegli={scegli} />}
      </section>
    </main>
  )
}

const tipoDi = (e: ElencoPezzi | null, v: Variante) => e?.gruppi.find((g) => g.pezzo === v.pezzo)?.pezzo ?? v.pezzo

function Carta({ v, tipo, scelta, scegli }: { v: Variante; tipo: string; scelta: boolean; scegli: (c: string) => void }) {
  return (
    <button type="button" className={`pz-carta pz-f-${v.fascia}`} aria-pressed={scelta} onClick={() => scegli(v.codice)} title={`${v.nome} · ${NOME_FASCIA[v.fascia]}`}>
      <DisegnoPezzo v={v} tipo={tipo} />
      <span className="pz-carta-nome">{v.nome}</span>
      <span className="pz-voto-tondo">{v.voto ?? '–'}</span>
    </button>
  )
}

function Mazzi({ elenco, scelta, scegli }: { elenco: ElencoPezzi | null; scelta: string | null; scegli: (c: string) => void }) {
  return (
    <div className="pz-mazzi">
      {elenco?.gruppi.map((g) => (
        <div key={g.pezzo} className="pz-mazzo">
          <div className="pz-mazzo-testa"><b>{g.nome}</b> <code>{g.sg}</code>
            <span className="pz-quieto"> · media {g.media ?? '–'} · {g.totale} varianti</span>
            {g.davotare > 0 && <span className="pz-numero-rev">{g.davotare}</span>}</div>
          <div className="pz-ventaglio">{g.varianti.map((v) => <Carta key={v.codice} v={v} tipo={g.pezzo} scelta={v.codice === scelta} scegli={scegli} />)}</div>
        </div>
      ))}
    </div>
  )
}

function Griglia({ chiedi, avvisa, pezzo, nome, filtro, giro, scelta, scegli }: { chiedi: Chiedi; avvisa: (a: Avviso) => void; pezzo: string; nome: string
  filtro: object; giro: number; scelta: string | null; scegli: (c: string) => void }) {
  const [righe, setRighe] = useState<Asse>('materiale')
  const [colonne, setColonne] = useState<Asse>('forma')
  const [g, setG] = useState<GrigliaPezzo | null>(null)
  useEffect(() => { chiedi<GrigliaPezzo>('mondo3d.pezzo.griglia', { ...filtro, pezzo, righe, colonne }).then((x) => x && setG(x)) }, [chiedi, pezzo, righe, colonne, giro]) // eslint-disable-line react-hooks/exhaustive-deps
  const chiediCombinazione = async (riga: string, colonna: string) => {
    const r = await chiedi<{ richiesta: string }>('mondo3d.pezzo.combinazione', { pezzo, riga, colonna })
    if (r) avvisa({ testo: `Chiesta all'IA: ${nome}, ${r.richiesta}` })
  }
  return (
    <div className="pz-griglia-box">
      <div className="pz-filtri">
        <b>{nome}</b>
        <label>Righe <select value={righe} onChange={(e) => setRighe(e.target.value as Asse)}>{ASSI.map((a) => <option key={a.id} value={a.id}>{a.nome}</option>)}</select></label>
        <label>Colonne <select value={colonne} onChange={(e) => setColonne(e.target.value as Asse)}>{ASSI.map((a) => <option key={a.id} value={a.id}>{a.nome}</option>)}</select></label>
      </div>
      {g && (
        <table className="pz-griglia">
          <thead><tr><th />{g.colonne.map((c) => <th key={c}>{c}</th>)}</tr></thead>
          <tbody>{g.righe.map((r) => (
            <tr key={r}><th>{r}</th>{g.colonne.map((c) => {
              const cella = g.celle.find((x) => x.riga === r && x.colonna === c)!
              return <td key={c}>{cella.varianti.length ? cella.varianti.map((v) => <Carta key={v.codice} v={v} tipo={pezzo} scelta={v.codice === scelta} scegli={scegli} />)
                : cella.esclusa ? <span className="pz-esclusa" title="Esclusa dalle regole del pezzo">✕ {cella.esclusa}</span>
                  : <button type="button" className="pz-manca" onClick={() => chiediCombinazione(r, c)} title="Chiedi all'IA questa combinazione">＋ manca</button>}</td>
            })}</tr>
          ))}</tbody>
        </table>
      )}
    </div>
  )
}

function Striscia({ varianti, corrente, scegli, vota, tipi }: { varianti: Variante[]; corrente: Variante | null; scegli: (c: string) => void
  vota: (v: Variante, n: number | null) => void; tipo: string; tipi: ElencoPezzi | null }) {
  useEffect(() => {
    const tasto = (e: KeyboardEvent) => {
      if (!corrente || (e.target as HTMLElement).closest('input, textarea, select')) return
      const i = varianti.indexOf(corrente)
      if (/^[0-9]$/.test(e.key)) { vota(corrente, e.key === '0' ? 10 : Number(e.key)); if (varianti[i + 1]) scegli(varianti[i + 1].codice) }
      else if (e.key === 'ArrowRight' && varianti[i + 1]) scegli(varianti[i + 1].codice)
      else if (e.key === 'ArrowLeft' && varianti[i - 1]) scegli(varianti[i - 1].codice)
    }
    addEventListener('keydown', tasto); return () => removeEventListener('keydown', tasto)
  }, [corrente, varianti, scegli, vota])
  return (
    <div className="pz-striscia">
      {corrente && <div className="pz-striscia-grande"><DisegnoPezzo v={corrente} tipo={tipoDi(tipi, corrente)} /></div>}
      <p className="pz-quieto">Tasti da 1 a 9 per il voto, 0 per il 10; poi passa alla variante dopo. Frecce ← → per scorrere.</p>
      <div className="pz-striscia-fila">{varianti.map((v) => <Carta key={v.codice} v={v} tipo={tipoDi(tipi, v)} scelta={v === corrente} scegli={scegli} />)}</div>
    </div>
  )
}

function Scheda({ v, tipo, chiedi, avvisa, vota, cambiato, modifica }: { v: Variante; tipo: string; chiedi: Chiedi; avvisa: (a: Avviso) => void
  vota: (v: Variante, n: number | null) => void; cambiato: () => void; modifica: (c: string) => void }) {
  const [segno, setSegno] = useState<Segno>('-')
  const [testo, setTesto] = useState('')
  const [puntina, setPuntina] = useState(false)
  const [punto, setPunto] = useState<{ punto: Punto; parte: string | null } | null>(null)
  const [lista, setLista] = useState<string[]>([])
  useEffect(() => { chiedi<string[]>('mondo3d.pezzi.tag').then((l) => l && setLista(l)) }, [chiedi])

  const salvaNota = async () => {
    if (await chiedi('mondo3d.variante.nota', { variante: v.codice, segno, testo, punto: punto?.punto ?? null, parte: punto?.parte ?? null })) {
      setTesto(''); setPunto(null); setPuntina(false); cambiato()
    }
  }
  const cambiaTag = async (dati: { aggiungi?: string; togli?: string }) => { if (await chiedi('mondo3d.variante.tag', { variante: v.codice, ...dati })) cambiato() }
  const togli = async () => {
    if (await chiedi('mondo3d.variante.togli', { variante: v.codice })) {
      cambiato(); avvisa({ testo: `${v.nome} tolta: l'IA non la riproporrà`, annulla: () => chiedi('mondo3d.variante.rimetti', { variante: v.codice }).then(cambiato) })
    }
  }
  const rifai = async () => { if (await chiedi('mondo3d.variante.rifai', { variante: v.codice })) avvisa({ testo: `${v.nome}: in coda all'IA, la rifà dalle note` }) }

  return (
    <div className="pz-scheda-corpo">
      <div className={`pz-foto-grande${puntina ? ' pz-mira' : ''}`}>
        <DisegnoPezzo v={v} tipo={tipo} tocca={puntina ? (parte, p) => setPunto({ punto: p, parte }) : undefined} />
        {v.note.filter((n) => n.punto).map((n) => (
          <span key={n.numero} className={`pz-puntina pz-segno-${n.segno === '+' ? 'piu' : 'meno'}`} style={{ left: `${n.punto!.x}%`, top: `${n.punto!.y}%` }} title={n.testo}>{n.numero}</span>
        ))}
        {punto && <span className="pz-puntina pz-nuova" style={{ left: `${punto.punto.x}%`, top: `${punto.punto.y}%` }}>＋</span>}
      </div>
      <div className="pz-titolo-scheda"><b>{v.nome}</b> <code>{v.codice}</code> <span className={`pz-fascia pz-f-${v.fascia}`}>{NOME_FASCIA[v.fascia]}</span></div>
      <p className="pz-quieto">{v.famiglia} {v.finitura} · {v.forma} · {v.condizione} · ceto {v.ceto} · usata in {v.usi}</p>

      <div className="pz-voto" role="group" aria-label="Voto da 1 a 10">
        {VOTI.map(({ n, c }) => <button key={n} type="button" className={`pz-v-${c}`} aria-pressed={v.voto === n} onClick={() => vota(v, n)}>{n}</button>)}
      </div>
      <div className="pz-voto-legenda"><span>1-3 si toglie</span><span>4-6 da rifare</span><span>7-9 va bene</span><span>10 esempio</span></div>
      {v.voto != null && <button type="button" className="pz-link" onClick={() => vota(v, null)}>togli il voto</button>}

      <h3>Nota (facoltativa)</h3>
      <div className="pz-gruppo-pulsanti">
        <button type="button" aria-pressed={segno === '+'} onClick={() => setSegno('+')}>＋ mi piace</button>
        <button type="button" aria-pressed={segno === '-'} onClick={() => setSegno('-')}>－ non mi piace</button>
        <button type="button" aria-pressed={puntina} onClick={() => setPuntina((x) => !x)} title="Poi clicca sulla foto nel punto a cui si riferisce la nota">📍 Ancora a un punto</button>
      </div>
      {puntina && <p className="pz-quieto">{punto ? `Puntina su ${punto.parte ?? 'il pezzo'}` : 'Clicca sulla foto nel punto giusto.'}</p>}
      <textarea rows={2} value={testo} onChange={(e) => setTesto(e.target.value)} placeholder="Cosa va bene o cosa non va, e dove" aria-label="Testo della nota" />
      <button type="button" onClick={salvaNota} disabled={!testo.trim()}>Salva la nota</button>
      {v.note.length > 0 && <ol className="pz-note">{v.note.map((n) => <li key={n.numero} className={`pz-segno-${n.segno === '+' ? 'piu' : 'meno'}`}>{n.segno === '+' ? '＋' : '－'} {n.testo}{n.punto && ' 📍'}</li>)}</ol>}

      <h3>Tag</h3>
      <div className="pz-tag-lista">
        {v.tag.map((t) => (
          <span key={t.tag} className={`pz-tag${t.da === 'IA' ? ' pz-tag-ia' : ''}`} title={t.da === 'IA' ? `Messo dall'IA, sicura al ${t.sicurezza}%: cliccalo per confermarlo` : 'Messo a mano'}>
            <button type="button" className="pz-link" onClick={() => t.da === 'IA' && cambiaTag({ aggiungi: t.tag })}>{t.tag}{t.da === 'IA' && <small> {t.sicurezza}%</small>}</button>
            <button type="button" className="pz-x" onClick={() => cambiaTag({ togli: t.tag })} aria-label={`Togli ${t.tag}`}>×</button>
          </span>
        ))}
        <select value="" onChange={(e) => e.target.value && cambiaTag({ aggiungi: e.target.value })} aria-label="Aggiungi un tag">
          <option value="">＋ tag</option>
          {lista.filter((t) => !v.tag.some((x) => x.tag === t)).map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      <div className="pz-azioni">
        <button type="button" className="pz-primario" onClick={() => modifica(v.codice)}>✎ Modifica il modello</button>
        <button type="button" onClick={rifai} title="L'IA la rifà leggendo le note">↻ Rifai con l'IA</button>
        <button type="button" className="pz-pericolo" onClick={togli}>Togli</button>
      </div>
    </div>
  )
}

function EsitiVista({ esiti, chiedi, avvisa, cambiato, scegli }: { esiti: Esiti; chiedi: Chiedi; avvisa: (a: Avviso) => void; cambiato: () => void; scegli: (c: string) => void }) {
  const [quale, setQuale] = useState<'rifare' | 'togliere' | 'gusti'>('rifare')
  const togliTutte = async () => {
    const tolte: string[] = []
    for (const r of esiti.togliere) if (await chiedi('mondo3d.variante.togli', { variante: r.variante.codice })) tolte.push(r.variante.codice)
    cambiato()
    avvisa({ testo: `Tolte ${tolte.length} varianti`, annulla: async () => { for (const c of tolte) await chiedi('mondo3d.variante.rimetti', { variante: c }); cambiato() } })
  }
  return (
    <>
      <nav className="pz-linguette pz-piccole" role="tablist">
        <button type="button" role="tab" aria-selected={quale === 'rifare'} onClick={() => setQuale('rifare')}>Da rifare <span className="pz-quieto">{esiti.rifare.length}</span></button>
        <button type="button" role="tab" aria-selected={quale === 'togliere'} onClick={() => setQuale('togliere')}>Da togliere <span className="pz-quieto">{esiti.togliere.length}</span></button>
        <button type="button" role="tab" aria-selected={quale === 'gusti'} onClick={() => setQuale('gusti')}>Gusti imparati</button>
      </nav>
      {quale === 'rifare' && (esiti.rifare.length ? <ol className="pz-coda">{esiti.rifare.map((r) => (
        <li key={r.variante.codice}>
          <span className={`pz-priorita pz-p-${r.priorita}`}>{r.priorita}</span>
          <button type="button" className="pz-link" onClick={() => scegli(r.variante.codice)}><b>{r.nomePezzo} · {r.variante.nome}</b></button> <span className="pz-voto-tondo">{r.variante.voto}</span>
          <div className="pz-quieto">{r.perche}</div>
        </li>
      ))}</ol> : <p className="pz-vuoto">Niente da rifare.</p>)}
      {quale === 'togliere' && (esiti.togliere.length ? <>
        <ul className="pz-coda">{esiti.togliere.map((r) => <li key={r.variante.codice}><button type="button" className="pz-link" onClick={() => scegli(r.variante.codice)}>{r.nomePezzo} · {r.variante.nome}</button> <span className="pz-voto-tondo">{r.variante.voto}</span></li>)}</ul>
        <p className="pz-quieto">Tolte vanno negli scarti permanenti: l'IA non le ripropone.</p>
        <button type="button" className="pz-pericolo" onClick={togliTutte}>Togli tutte ({esiti.togliere.length})</button>
      </> : <p className="pz-vuoto">Niente da togliere.</p>)}
      {quale === 'gusti' && <>
        <table className="pz-gusti"><tbody>{esiti.gusti.map((g) => (
          <tr key={`${g.asse}-${g.valore}`}><td className="pz-quieto">{g.asse}</td><td>{g.valore}</td>
            <td><span className={`pz-barretta pz-f-${g.fascia}`} style={{ width: `${g.media * 10}%` }} /></td><td>{g.media}</td><td className="pz-quieto">{g.voti} voti</td></tr>
        ))}</tbody></table>
        {esiti.piace.length > 0 && <><h3>Ti piace</h3><ul className="pz-note">{esiti.piace.map((t, i) => <li key={i} className="pz-segno-piu">＋ {t}</li>)}</ul></>}
        {esiti.nonPiace.length > 0 && <><h3>Non ti piace</h3><ul className="pz-note">{esiti.nonPiace.map((t, i) => <li key={i} className="pz-segno-meno">－ {t}</li>)}</ul></>}
      </>}
    </>
  )
}
