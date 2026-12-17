// LA CARD DELLA SEZIONE IN ANALISI (Nico 17/12/2026): il pezzo appena sentito in formato editor, con gli strumenti
// isolabili (muto e solo) e riascoltabile a piacere, da una battuta, a ciclo. Le note e i voti si mettono a ogni
// livello: tutta la sezione, alcune battute, uno strumento, una nota sola; una nota si può anche correggere (altezza o
// toglierla). Due viste: il rullo (esatto, cliccabile) e la partitura (MusicXML scritto dal back).
import { useEffect, useRef, useState } from 'react'
import { OpenSheetMusicDisplay } from 'opensheetmusicdisplay'
import { azione } from './server.ts'
import { Riascolto, type Orchestra, type BattutaDaSuonare } from '../../cantieri/direttore/esecutore/web.ts'

type Nota = BattutaDaSuonare['note'][number] & { i: number; originale: number; corretta: boolean; tolta: boolean; strato: string }
type Battuta = { n: number; durata: number; brano: string; sezione: string; mood: string; tensione: number; perche: string[]; note: Nota[] }
interface Commento { id: number; da: number | null; a: number | null; strumento: string | null; nota: number | null; voto: number | null; testo: string }
interface Vista { battute: Battuta[]; commenti: Commento[]; strumenti: string[]; partitura: string; correzioni: number }
interface Scelta { da: number | null; a: number | null; strumento: string | null; nota: number | null }

const NOMI = ['do', 'do♯', 're', 're♯', 'mi', 'fa', 'fa♯', 'sol', 'sol♯', 'la', 'la♯', 'si']
const altezza = (m: number) => `${NOMI[m % 12]}${Math.floor(m / 12) - 1}`
const titolo = (s: string) => s.replace(/-/g, ' ')
const PX = 70, RIGA = 46

export function Sezione({ orchestra, libreria, fermaDalVivo }: { orchestra: () => Orchestra; libreria: string; fermaDalVivo: () => void }) {
  const [vista, setVista] = useState<Vista | null>(null)
  const [scelta, setScelta] = useState<Scelta>({ da: null, a: null, strumento: null, nota: null })
  const [muti, setMuti] = useState<string[]>([])
  const [soli, setSoli] = useState<string[]>([])
  const [ciclo, setCiclo] = useState(false)
  const [modo, setModo] = useState<'rullo' | 'partitura'>('rullo')
  const [testo, setTesto] = useState('')
  const [voto, setVoto] = useState<number | null>(null)
  const [errore, setErrore] = useState('')
  const [pos, setPos] = useState<{ battuta: number; frazione: number } | null>(null)
  const riascolto = useRef<Riascolto | null>(null)
  const prova = async (f: () => Promise<void>) => { setErrore(''); try { await f() } catch (e) { setErrore((e as Error).message) } }
  const usa = (v: Vista) => { setVista(v); riascolto.current?.aggiorna(v.battute) }

  useEffect(() => {
    void prova(async () => usa(await azione<Vista>('suono.gusto.sezione')))
    const t = setInterval(() => setPos(riascolto.current?.posizione() ?? null), 100)
    return () => { clearInterval(t); riascolto.current?.ferma(); orchestra().isola([], []) }
  }, [])
  useEffect(() => { orchestra().isola(muti, soli) }, [muti, soli])

  if (!vista) return <p className="vv-quieto">{errore || 'Preparo la sezione…'}</p>
  const B = vista.battute, idx = new Map(B.map((b, i) => [b.n, i]))
  const num = (n: number | null) => (n === null ? '' : String((idx.get(n) ?? 0) + 1))

  const suona = () => prova(async () => {
    fermaDalVivo()
    riascolto.current ??= new Riascolto(orchestra(), libreria, B)
    riascolto.current.aggiorna(B)
    // una battuta sola = da lì alla fine; più battute = solo quelle
    const da = scelta.da === null ? 0 : idx.get(scelta.da) ?? 0, a = scelta.a === null || scelta.a === scelta.da ? B.length - 1 : idx.get(scelta.a) ?? B.length - 1
    await riascolto.current.suona(da, a, ciclo)
    orchestra().isola(muti, soli)
  })
  const fermaR = () => { riascolto.current?.ferma(); setPos(null) }
  const alterna = (l: string[], set: (x: string[]) => void, s: string) => set(l.includes(s) ? l.filter((x) => x !== s) : [...l, s])

  const sceltaBattuta = (n: number, estendi: boolean) => setScelta((c) => estendi && c.da !== null ? { ...c, a: n, nota: null } : { da: n, a: n, strumento: c.strumento, nota: null })
  const notaScelta = scelta.nota !== null && scelta.da !== null ? B[idx.get(scelta.da) ?? -1]?.note[scelta.nota] : undefined
  const correggi = (dati: Record<string, unknown>) => prova(async () => { if (scelta.da !== null && scelta.nota !== null) usa(await azione<Vista>('suono.gusto.correggi', { battuta: scelta.da, nota: scelta.nota, ...dati })) })
  const commenta = () => prova(async () => {
    usa(await azione<Vista>('suono.gusto.commenta', { ...scelta, voto, testo })); setTesto(''); setVoto(null)
  })
  const togli = (id: number) => prova(async () => usa(await azione<Vista>('suono.gusto.togli', { id })))
  const su = (c: { da: number | null; a: number | null; strumento: string | null; nota: number | null }, n?: Nota) => {
    const p: string[] = []
    if (c.da === null) p.push('tutta la sezione')
    else p.push(c.da === c.a ? `battuta ${num(c.da)}` : `battute ${num(c.da)}-${num(c.a)}`)
    if (c.strumento) p.push(titolo(c.strumento))
    if (c.nota !== null) { const x = n ?? B[idx.get(c.da ?? -1) ?? -1]?.note[c.nota]; p.push(x ? `nota ${altezza(x.midi)}` : `nota ${c.nota + 1}`) }
    return p.join(' · ')
  }

  // il rullo: x = tempo (secondi), una riga per strumento, altezza dentro la riga
  const inizi: number[] = []; let tot = 0
  for (const b of B) { inizi.push(tot); tot += b.durata }
  const campo = Object.fromEntries(vista.strumenti.map((s) => {
    const m = B.flatMap((b) => b.note.filter((n) => n.strumento === s).map((n) => n.midi)); return [s, [Math.min(...m), Math.max(...m)]]
  })) as Record<string, [number, number]>
  const larg = Math.ceil(tot * PX) + 10
  const testa = pos ? (inizi[pos.battuta] + pos.frazione * B[pos.battuta].durata) * PX : null
  const tasti = (e: React.KeyboardEvent) => {
    if (!notaScelta) return
    if (e.key === 'ArrowUp' || e.key === 'ArrowDown') { e.preventDefault(); void correggi({ midi: notaScelta.midi + (e.key === 'ArrowUp' ? 1 : -1) }) }
    if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); void correggi({ midi: null }) }
  }

  return <div className="vv-sezione">
    <div className="vv-lettore">
      {riascolto.current?.attivo ? <button onClick={fermaR}>■ Ferma</button> : <button onClick={() => void suona()}>▶ Riascolta {scelta.da !== null ? (scelta.da === scelta.a ? `dalla battuta ${num(scelta.da)}` : `battute ${num(scelta.da)}-${num(scelta.a)}`) : 'tutto'}</button>}
      <label><input type="checkbox" checked={ciclo} onChange={(e) => setCiclo(e.target.checked)} /> a ciclo</label>
      <button className="vv-leggero" onClick={() => setScelta({ da: null, a: null, strumento: null, nota: null })}>Togli la selezione</button>
      <span className="vv-schede">
        <button aria-pressed={modo === 'rullo'} onClick={() => setModo('rullo')}>Rullo</button>
        <button aria-pressed={modo === 'partitura'} onClick={() => setModo('partitura')}>Partitura</button>
      </span>
      {vista.correzioni > 0 && <span className="vv-quieto">{vista.correzioni} note corrette</span>}
    </div>

    {modo === 'rullo' && <div className="vv-rullo" tabIndex={0} onKeyDown={tasti}>
      <div className="vv-nomi">
        <div className="vv-righello-vuoto" />
        {vista.strumenti.map((s) => <div key={s} className={`vv-nome${scelta.strumento === s ? ' scelto' : ''}`} style={{ height: RIGA }}>
          <button className="vv-nome-testo" onClick={() => setScelta((c) => ({ ...c, strumento: c.strumento === s ? null : s, nota: null }))}>{titolo(s)}</button>
          <button className="vv-ms" aria-pressed={muti.includes(s)} title="Muto" onClick={() => alterna(muti, setMuti, s)}>M</button>
          <button className="vv-ms" aria-pressed={soli.includes(s)} title="Solo" onClick={() => alterna(soli, setSoli, s)}>S</button>
        </div>)}
      </div>
      <div className="vv-tela">
        <div style={{ position: 'relative', width: larg, height: 22 + RIGA * vista.strumenti.length }}>
          {B.map((b, i) => {
            const dentro = scelta.da !== null && scelta.a !== null && b.n >= scelta.da && b.n <= scelta.a
            const cambio = i === 0 || B[i - 1].mood !== b.mood
            return <div key={b.n}>
              <button className={`vv-battuta${dentro ? ' scelta' : ''}`} style={{ left: inizi[i] * PX, width: b.durata * PX }}
                title={`${b.mood} · tensione ${b.tensione} · ${b.brano} ${b.sezione}\n${b.perche.join('\n')}\n(Maiuscolo + clic per allargare la selezione)`}
                onClick={(e) => sceltaBattuta(b.n, e.shiftKey)}>{i + 1}{cambio ? ` · ${b.mood}` : ''}</button>
              <div className={`vv-sbarra${dentro ? ' scelta' : ''}`} style={{ left: inizi[i] * PX, width: b.durata * PX, height: RIGA * vista.strumenti.length }} />
            </div>
          })}
          {vista.strumenti.map((s, r) => {
            const [lo, hi] = campo[s], h = (m: number) => 22 + r * RIGA + 4 + (RIGA - 12) * (hi === lo ? 0.5 : 1 - (m - lo) / (hi - lo))
            return B.flatMap((b, i) => b.note.map((n) => n.strumento !== s ? null : <button key={`${b.n}-${n.i}`}
              className={`vv-nota${n.tolta ? ' tolta' : ''}${n.corretta ? ' corretta' : ''}${scelta.nota === n.i && scelta.da === b.n ? ' scelta' : ''}${muti.includes(s) || (soli.length && !soli.includes(s)) ? ' muta' : ''}`}
              style={{ left: (inizi[i] + n.t) * PX, top: h(n.midi), width: Math.max(3, n.d * PX) }}
              title={`${titolo(s)} ${altezza(n.midi)}${n.corretta ? ` (era ${altezza(n.originale)})` : ''} · forza ${n.vel} · strato ${n.strato}`}
              onClick={() => setScelta({ da: b.n, a: b.n, strumento: s, nota: n.i })} />))
          })}
          {testa !== null && <div className="vv-testa-lettura" style={{ left: testa, height: 22 + RIGA * vista.strumenti.length }} />}
        </div>
      </div>
    </div>}
    {modo === 'partitura' && <Spartito xml={vista.partitura} />}

    <div className="vv-commento">
      <p><b>Nota su: {su(scelta, notaScelta)}</b>
        {notaScelta && <span className="vv-correggi">
          <button onClick={() => void correggi({ midi: notaScelta.midi + 1 })} title="Un semitono su (freccia su)">▲</button>
          <button onClick={() => void correggi({ midi: notaScelta.midi - 1 })} title="Un semitono giù (freccia giù)">▼</button>
          <button onClick={() => void correggi({ midi: null })} title="Toglila (Canc)">Togli</button>
          {notaScelta.corretta && <button onClick={() => void correggi({ ripristina: true })}>Rimetti com'era ({altezza(notaScelta.originale)})</button>}
        </span>}
      </p>
      <div className="vv-dieci piccolo" role="group" aria-label="Voto della nota">
        {Array.from({ length: 10 }, (_, i) => i + 1).map((v) => <button key={v} aria-pressed={voto === v} onClick={() => setVoto(voto === v ? null : v)}>{v}</button>)}
      </div>
      <textarea rows={2} placeholder="Scegli battute (clic sul numero, Maiuscolo + clic per allargare), uno strumento (clic sul nome) o una nota, poi scrivi. Senza scelta vale per tutta la sezione." value={testo} onChange={(e) => setTesto(e.target.value)} />
      <p><button disabled={!testo.trim() && voto === null} onClick={() => void commenta()}>Aggiungi la nota</button> {errore && <span className="vv-pericolo">{errore}</span>}</p>
      {vista.commenti.length > 0 && <ul className="vv-voti">{vista.commenti.map((c) => <li key={c.id}>
        {c.voto !== null && <b>{c.voto}</b>} <button className="vv-leggero" onClick={() => setScelta({ da: c.da, a: c.a, strumento: c.strumento, nota: c.nota })}>{su(c)}</button> {c.testo}
        <button className="vv-leggero" title="Togli" onClick={() => void togli(c.id)}>✕</button>
      </li>)}</ul>}
    </div>
  </div>
}

/** La partitura disegnata da opensheetmusicdisplay, dal MusicXML che scrive il back. */
function Spartito({ xml }: { xml: string }) {
  const box = useRef<HTMLDivElement>(null)
  const [stato, setStato] = useState<'carico' | 'pronta' | 'errore'>('carico')
  useEffect(() => {
    if (!box.current) return
    box.current.innerHTML = ''; setStato('carico')
    const osmd = new OpenSheetMusicDisplay(box.current, { autoResize: true, backend: 'svg', drawTitle: false, drawPartNames: true, drawingParameters: 'compacttight' })
    let vivo = true
    osmd.load(xml).then(() => { if (vivo) { osmd.zoom = 0.6; osmd.render(); setStato('pronta') } }, () => { if (vivo) setStato('errore') })
    return () => { vivo = false; osmd.clear() }
  }, [xml])
  return <div className="vv-spartito">
    {stato === 'carico' && <p className="vv-quieto">Preparo la partitura…</p>}
    {stato === 'errore' && <p className="vv-pericolo">Questa partitura non si legge.</p>}
    <div ref={box} />
  </div>
}
