// LA LIBRERIA DEI MATERIALI (filiera nuova, Nico 15/12/2026): la scheda di un materiale con, per ogni valore, cosa
// cambia, dove si usa, il suo campione cotto e la revisione; poi la prova della libreria, le esclusioni e la copertura
// per uso. Tutto quello che si vede lo calcola il back: la pagina mostra e manda azioni.
import { useCallback, useEffect, useState } from 'react'
import { fileCampione } from './server.ts'
import type { CampoDove, Copertura, Dove, EsitoRevisione, Libreria as Lib } from '../../condiviso.ts'

type Chiedi = <T>(nome: string, dati?: unknown) => Promise<T | null>
const CAMPI: CampoDove[] = ['tipo', 'materiale', 'tinta', 'ordine', 'condizione', 'ceto', 'ambiente']
const ESITI: { e: EsitoRevisione; nome: string; spiega: string }[] = [
  { e: 'approvato', nome: 'Va bene', spiega: 'Il valore è giusto così' },
  { e: 'rilievo suo', nome: 'Rilievo suo', spiega: 'Questo valore vuole un rilievo suo: la regola cambia per sempre e, se la ricetta non lo sa fare, va nel Da fare' },
  { e: 'fuori', nome: 'Fuori', spiega: 'Il valore esce dalla libreria: nessuna combinazione lo usa più' },
  { e: 'da rivedere', nome: 'Da rivedere', spiega: 'Toglie la decisione' },
]
const testoDove = (d: Dove) => CAMPI.filter((k) => d[k]).map((k) => `${k}: ${d[k]!.join(', ')}`).join(' · ') || 'ovunque'

export function Libreria({ chiedi, chiudi }: { chiedi: Chiedi; chiudi: () => void }) {
  const [elenco, setElenco] = useState<{ codice: string; nome: string }[]>([])
  const [ms, setMs] = useState('')
  const [lib, setLib] = useState<Lib | null>(null)
  const [cop, setCop] = useState<Copertura | null>(null)
  const [assi, setAssi] = useState<[CampoDove, CampoDove]>(['ceto', 'condizione'])

  useEffect(() => { chiedi<{ codice: string; nome: string }[]>('mondo3d.materiali.elenco').then((l) => { if (l?.length) { setElenco(l); setMs(l[0].codice) } }) }, [chiedi])
  const leggi = useCallback(() => { if (ms) chiedi<Lib>('mondo3d.materiale.leggi', { materiale: ms }).then((l) => l && setLib(l)) }, [ms, chiedi])
  useEffect(leggi, [leggi])
  useEffect(() => { if (ms) chiedi<Copertura>('mondo3d.materiale.copertura', { materiale: ms, righe: assi[0], colonne: assi[1] }).then((c) => c && setCop(c)) }, [ms, assi, chiedi, lib])
  // mentre i campioni cuociono si rilegge la scheda ogni due secondi
  useEffect(() => {
    if (lib?.campioni.stato !== 'in corso') return
    const t = setTimeout(leggi, 2000)
    return () => clearTimeout(t)
  }, [lib, leggi])

  const decidi = async (valore: string, esito: EsitoRevisione) => { const l = await chiedi<Lib>('mondo3d.materiale.decidi', { materiale: ms, valore, esito }); if (l) setLib(l) }
  const cuoci = async () => { const l = await chiedi<Lib>('mondo3d.materiale.campioni', { materiale: ms }); if (l) setLib(l) }

  const s = lib?.scheda
  const campione = (asse: string, valore: string) => lib?.campioni.elenco.find((c) => c.asse === asse && c.valore === valore)
  const base = lib?.campioni.elenco.find((c) => !c.asse)
  return <div className="m3-libreria">
    <header className="m3-testa">
      <strong>Libreria dei materiali</strong>
      <select value={ms} onChange={(e) => setMs(e.target.value)} aria-label="Materiale">{elenco.map((m) => <option key={m.codice} value={m.codice}>{m.nome} · {m.codice}</option>)}</select>
      <span className="m3-spazio" />
      <button type="button" onClick={cuoci} disabled={!lib || lib.campioni.stato === 'in corso'} title="Blender cuoce un campione per ogni valore e lo confronta con la base">
        {lib?.campioni.stato === 'in corso' ? 'Campioni in cottura…' : 'Cuoci i campioni'}</button>
      <button type="button" onClick={chiudi}>Torna al progetto</button>
    </header>
    {s && lib && <main className="m3-lib-corpo">
      <p className="m3-quieto">{s.origine} · stile {s.stile.mondo.join(', ')}, resa {s.stile.resa.join(', ')} · verso {s.misura.verso}, venatura {s.misura.venatura}{s.misura.ripetibile ? ', ripetibile' : ''} · si usa dove {testoDove(s.dove)}</p>
      {lib.campioni.stato === 'errore' && <p className="m3-pericolo">Campioni: {lib.campioni.errore}</p>}

      <section className="m3-prova">
        <h3>Prova della libreria</h3>
        <p>{lib.combinazioni.tutte} combinazioni: <b>{lib.combinazioni.valide} valide</b>, {lib.combinazioni.escluse.length} escluse dalle regole, {lib.combinazioni.senza_uso} senza nessun uso.</p>
        {!lib.prova.errori.length && !lib.prova.dafare.length && !lib.prova.avvisi.length && <p className="m3-ok">Tutto in regola: ogni valore ha almeno una combinazione valida e ogni combinazione trova il suo uso.</p>}
        {lib.prova.errori.map((x) => <p key={x} className="m3-pericolo">Errore · {x}</p>)}
        {lib.prova.dafare.map((x) => <p key={x} className="m3-fissata">Da fare · {x}</p>)}
        {lib.prova.avvisi.map((x) => <p key={x} className="m3-avviso-riga">Da rivedere · {x}</p>)}
      </section>

      {s.assi.map((a) => <section key={a.nome}>
        <h3>{a.nome[0].toUpperCase() + a.nome.slice(1)}</h3>
        <div className="m3-valori">{a.valori.map((v) => {
          const c = v.base ? base : campione(a.nome, v.nome)
          const dec = lib.decisioni[v.codice]
          return <article key={v.codice} className="m3-valore">
            {c ? <img src={fileCampione(ms, c.file, lib.campioni.fine)} alt={`Campione ${v.nome}`} /> : <div className="m3-senza">nessun campione</div>}
            <b>{v.nome}{v.base && <span className="m3-quieto"> · base</span>}</b>
            <span className="m3-quieto">{v.codice}</span>
            <span>cambia: {v.cambia.join(', ') || '—'}</span>
            <span className="m3-quieto">dove: {testoDove(v.dove)}</span>
            {c?.rilievo !== undefined && <span className="m3-quieto">misurato: rilievo {c.rilievo.toFixed(2)} · colore {c.colore!.toFixed(2)}</span>}
            <div className="m3-esiti">{ESITI.map((x) => <button key={x.e} type="button" aria-pressed={dec?.esito === x.e} title={x.spiega} onClick={() => decidi(v.codice, x.e)}>{x.nome}</button>)}</div>
          </article>
        })}</div>
      </section>)}

      <section>
        <h3>Esclusioni</h3>
        <ul>{s.esclusioni.map((e) => <li key={e.perche}>{Object.entries(e.se).map(([k, l]) => `${k} ${l.join('/')}`).join(', ')} con {Object.entries(e.con).map(([k, l]) => `${k} ${l.join('/')}`).join(', ')}: <i>{e.perche}</i></li>)}</ul>
      </section>

      {cop && <section>
        <h3>Copertura per uso</h3>
        <p className="m3-quieto">Quante combinazioni valide servono ogni incrocio. Gli zeri sono i buchi da riempire (o luoghi dove le assi non vanno).</p>
        <div className="m3-riga">
          <select value={assi[0]} onChange={(e) => setAssi([e.target.value as CampoDove, assi[1]])} aria-label="Righe">{CAMPI.filter((k) => k !== assi[1]).map((k) => <option key={k}>{k}</option>)}</select>
          <span>×</span>
          <select value={assi[1]} onChange={(e) => setAssi([assi[0], e.target.value as CampoDove])} aria-label="Colonne">{CAMPI.filter((k) => k !== assi[0]).map((k) => <option key={k}>{k}</option>)}</select>
          <span className="m3-quieto">{cop.buchi} buchi su {cop.celle}</span>
        </div>
        <table className="m3-copertura"><thead><tr><th />{cop.valori_colonne.map((c) => <th key={c}>{c}</th>)}</tr></thead>
          <tbody>{cop.valori_righe.map((r, i) => <tr key={r}><th>{r}</th>{cop.conta[i].map((n, j) => <td key={j} className={n ? '' : 'm3-buco'}>{n}</td>)}</tr>)}</tbody></table>
      </section>}
    </main>}
  </div>
}
