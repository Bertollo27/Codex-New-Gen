// MUSICA DAL VIVO (Nico 17/12/2026: «suonare la libreria improvvisando dal vivo secondo il mood che seleziono»).
// La pagina mostra e manda azioni: il mood e la tensione vanno al back, che improvvisa le battute; l'esecutore le
// suona con gli strumenti della libreria. A destra il perché di ogni scelta, come lo racconta l'improvvisatore.
import { useEffect, useRef, useState } from 'react'
import { azione, LIBRERIA } from './server.ts'
import { Concerto, Orchestra, type BattutaDaSuonare } from '../../cantieri/direttore/esecutore/web.ts'
import { Valuta } from './Valuta.tsx'

interface Mood { codice: string; nome: string; tensione: number }
interface Strumento { nome: string; titolo: string; tipo: string; usabile: boolean }
interface Stato { mood: string; brano: string; sezione: string; battuta: number; tensione: number; fase: string; chiesto: string | null }
const FASE: Record<string, string> = { suona: '', avvicina: 'la regia si avvicina a', ponte: 'ponte verso', assesta: 'si assesta su' }
interface Risposta { battute: (BattutaDaSuonare & { perche: string[]; brano: string; sezione: string })[]; strumenti: string[]; daCaricare: string[]; stato: Stato }

export function DalVivo() {
  const [moods, setMoods] = useState<Mood[]>([])
  const [mancano, setMancano] = useState<string[]>([])
  const [scelto, setScelto] = useState('sereno')
  const [tensione, setTensione] = useState(30)
  const [netto, setNetto] = useState(false)
  const [suona, setSuona] = useState(false)
  const [stato, setStato] = useState<Stato | null>(null)
  const [registro, setRegistro] = useState<string[]>([])
  const [errore, setErrore] = useState('')
  const [strumenti, setStrumenti] = useState<Strumento[]>([])
  const [inUso, setInUso] = useState<string[]>([])
  const [buchi, setBuchi] = useState({ saltate: 0, ritardi: 0 })
  const concerto = useRef<Concerto | null>(null)
  const orchestra = useRef<Orchestra | null>(null)
  const prendiOrchestra = () => (orchestra.current ??= new Orchestra())
  useEffect(() => {
    azione<{ mood: Mood[]; mancano: string[] }>('suono.vivo.mood').then((x) => { setMoods(x.mood); setMancano(x.mancano) }).catch((e) => setErrore((e as Error).message))
    azione<Strumento[]>('suono.vivo.strumenti').then(setStrumenti).catch((e) => setErrore((e as Error).message))
    // gli strumenti che si sentono adesso, per accenderli nell'elenco
    const t = setInterval(() => {
      setInUso(concerto.current?.suona ? concerto.current.inUso() : [])
      const d = concerto.current?.diagnosi; if (d) setBuchi((b) => (b.saltate === d.saltate && b.ritardi === d.ritardi ? b : { saltate: d.saltate, ritardi: d.ritardi }))
    }, 400)
    return () => { clearInterval(t); concerto.current?.ferma() }
  }, [])
  const cambiaUsabile = (nome: string, usabile: boolean) => { azione<Strumento[]>('suono.vivo.usabile', { strumento: nome, usabile }).then(setStrumenti).catch((e) => setErrore((e as Error).message)) }
  const scegli = async (codice: string, t?: number, modo: 'graduale' | 'netto' = netto ? 'netto' : 'graduale') => {
    setScelto(codice)
    const m = moods.find((x) => x.codice === codice), tt = t ?? m?.tensione ?? 30
    setTensione(tt)
    try { const st = await azione<Stato & { daCaricare: string[] }>('suono.vivo.imposta', { mood: codice, tensione: tt, modo }); setStato(st); concerto.current?.precarica(st.daCaricare) } catch (e) { setErrore((e as Error).message) }
  }
  const avvia = async () => {
    setErrore('')
    if (!concerto.current) {
      const prossime = async (quante: number) => {
        const r = await azione<Risposta>('suono.vivo.battute', { quante })
        setStato(r.stato)
        const nuove = r.battute.flatMap((b) => b.perche)
        if (nuove.length) setRegistro((x) => [...nuove.reverse(), ...x].slice(0, 60))
        return r
      }
      concerto.current = new Concerto(prendiOrchestra(), LIBRERIA, prossime)
      await scegli(scelto, tensione, 'netto')
    }
    orchestra.current?.isola([], [])
    await concerto.current.avvia(); setSuona(true)
  }
  const ferma = () => { concerto.current?.ferma(); setSuona(false) }
  return <main className="vv">
    <header className="vv-testa">
      <h1>Musica dal vivo</h1>
      <button onClick={() => (suona ? ferma() : void avvia())} aria-pressed={suona}>{suona ? '■ Ferma' : '▶ Suona'}</button>
      {stato && <span className="vv-quieto">«{stato.brano}» · sezione {stato.sezione} · tensione {Math.round(stato.tensione)}{stato.chiesto && FASE[stato.fase] ? ` · ${FASE[stato.fase]} ${stato.chiesto.toLowerCase()}` : ''}</span>}
      {errore && <span className="vv-pericolo">{errore}</span>}
    </header>
    <section className="vv-mood" aria-label="Mood">
      {moods.map((m) => <button key={m.codice} aria-pressed={m.codice === scelto} onClick={() => void scegli(m.codice)}>{m.nome}</button>)}
    </section>
    <label className="vv-netto"><input type="checkbox" checked={netto} onChange={(e) => setNetto(e.target.checked)} /> Cambio netto (sigla fissa e brano nuovo subito); spento = la regia lo porta dentro piano piano</label>
    <label className="vv-tensione">Tensione <input type="range" min={0} max={100} value={tensione}
      onChange={(e) => setTensione(Number(e.target.value))} onPointerUp={() => void scegli(scelto, tensione, 'graduale')} onKeyUp={() => void scegli(scelto, tensione, 'graduale')} /> {tensione}</label>
    <Valuta battuta={() => concerto.current?.inAscolto() ?? null} orchestra={prendiOrchestra} libreria={LIBRERIA}
      fermaDalVivo={() => { if (concerto.current?.suona) ferma() }} />
    <section className="vv-strumenti" aria-label="Strumenti">
      <h2>Strumenti <span className="vv-quieto">clic per accendere o spegnere; in evidenza quelli che suonano adesso</span></h2>
      <div>{strumenti.map((s) => <button key={s.nome} className={inUso.includes(s.nome) ? 'vv-suona' : ''} aria-pressed={s.usabile}
        title={s.usabile ? 'Usabile: clic per spegnerlo' : 'Spento: clic per renderlo usabile'} onClick={() => cambiaUsabile(s.nome, !s.usabile)}>
        {inUso.includes(s.nome) ? '♪ ' : ''}{s.titolo}</button>)}</div>
    </section>
    <section className="vv-registro" aria-label="Perché">
      <h2>Cosa fa l'orchestra e perché</h2>
      <ol>{registro.map((r, i) => <li key={i}>{r}</li>)}</ol>
    </section>
    {(buchi.saltate > 0 || buchi.ritardi > 0) && <p className="vv-quieto">Buchi nell'esecuzione: {buchi.saltate} note perse mentre uno strumento si caricava, {buchi.ritardi} volte la coda è rimasta indietro (PC troppo carico).</p>}
    {mancano.length > 0 && <p className="vv-quieto">Ancora assenti dalla libreria (suonati da strumenti vicini): {mancano.join(', ')}.</p>}
  </main>
}
