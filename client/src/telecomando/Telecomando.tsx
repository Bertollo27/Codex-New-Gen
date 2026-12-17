// Il TELECOMANDO: la navigazione di NG fra le pagine (Nico 15-16/12/2026, specs/012-telecomando), al posto del sigillo.
// Una colonna a sinistra che non si chiude mai del tutto.
// - RIDOTTO: in cima il ⚙ delle impostazioni, l'orologio digitale, la barra di stato, poi il percorso acceso su almeno
//   3 CILINDRI (ambiente, pagina, sotto-pagina): al centro il corrente per esteso, ai lati le pagine vicine. La rotella
//   gira il cilindro (il centro tratteggiato aspetta); la pagina cambia solo col clic sul centro; un clic su un lato
//   porta quella pagina al centro; uscendo senza confermare torna il percorso acceso. Sotto, al Tavolo, i giocatori.
// - APERTO (clic sulla colonna; si riduce col clic fuori o «◂ Riduci»): orologio analogico, barra di stato, le FASCE
//   (1 ambienti, 2 pagine, 3 sotto-pagine…): clic = sceglie la casella e mostra le sue voci nella fascia sotto, doppio
//   clic = apre la schermata. Il percorso acceso resta evidenziato; il clic su un passaggio acceso torna alla sua
//   fascia. Le fasce in più si stringono, l'orologio non si sposta. Poi la pulsantiera e i giocatori.
// - PULSANTIERA: la schermata scelta dalla barra di stato. Musica è fatta (specs/013-suono-telecomando, Musica.tsx);
//   al Tavolo variazioni sul programma, in Officina tool rapidi (Rapidi.tsx). Meteo e Calendario da progettare. L'icona Musica della barra pulsa col momento pronto e si fa rossa col silenzio.
// - Tab = la schermata gemella (Mappa → Glifo → Bacheca); Maiusc+Tab = la stessa pagina fra Officina e Tavolo.

import { useEffect, useRef, useState } from 'react'
import { icona } from '../icone.ts'
import { Icona } from '../Icona.tsx'
import { Orologio } from './Orologio.tsx'
import { Giocatori } from './Giocatori.tsx'
import { Musica } from './Musica.tsx'
import { Rapidi } from './Rapidi.tsx'
import { azione } from '../server.ts'
import type { SuonoAdesso } from '../../../moduli/suono/forme/adesso.ts'
import { Pannello } from '../kit/Pannello.tsx'
import type { DataGioco, Pagina, Schermata, VoceNavigazione } from '../../../condiviso/tipi.ts'

const CILINDRI = 3 // almeno ambiente, pagina, sotto-pagina
const LATI = 2 // pagine vicine per lato
const DOPPIO = 400 // ms del doppio clic
const PULSANTIERA = [['meteo', 'Meteo', 'gi-3552'], ['musica', 'Musica', 'gi-2474'], ['calendario', 'Calendario', '']] as const
type Linguetta = typeof PULSANTIERA[number][0]

/** La strada fino alla schermata, dal primo giro. */
const strada = (albero: VoceNavigazione[], id: Schermata): VoceNavigazione[] => {
  for (const v of albero) {
    if (v.id === id) return [v]
    const s = strada(v.figli, id)
    if (s.length) return [v, ...s]
  }
  return []
}
const sigla = (n: string) => n.split(/\s+/).map((p) => p[0]).join('').slice(0, 2)

export function Telecomando({ albero, schermata, pagina, campagna, scegli, mostra, impostazioni, apriImpostazioni, avvisa }: {
  albero: VoceNavigazione[]; schermata: Schermata; pagina: Pagina | null; campagna: string
  scegli: (s: Schermata) => void; mostra: (entita: string) => void
  impostazioni: boolean; apriImpostazioni: () => void; avvisa: (t: string) => void
}) {
  const [largo, setLargo] = useState(false)
  const [fuoco, setFuoco] = useState<Record<number, number>>({}) // cilindro → voce in attesa
  const [scatto, setScatto] = useState<{ k: number; verso: number; n: number } | null>(null) // l'ultimo scatto, per l'animazione
  const [scelte, setScelte] = useState<Schermata[]>([]) // la casella scelta in ogni fascia
  const [linguetta, setLinguetta] = useState<Linguetta | null>(null)
  const [tv, setTv] = useState(false)
  const [data, setData] = useState<DataGioco | null>(null)
  const [adesso, setAdesso] = useState<SuonoAdesso | null>(null) // il suono adesso: per la schermata Musica e l'icona della barra
  const el = useRef<HTMLElement>(null), ultimo = useRef<{ id: string; t: number } | null>(null)
  const percorso = strada(albero, schermata)
  const acceso = (id: string) => percorso.some((v) => v.id === id)

  // il suono adesso, una volta all'apertura (poi lo aggiornano le azioni della schermata Musica)
  useEffect(() => { azione<SuonoAdesso>('suono.adesso.leggi').then(setAdesso, (e: Error) => console.warn('Suono adesso non letto:', e)) }, [])

  // le fasce e i cilindri seguono la schermata aperta
  const chiave = percorso.map((v) => v.id).join('/')
  useEffect(() => { setScelte(chiave ? chiave.split('/') : []); setFuoco({}) }, [chiave])

  // si riduce col clic fuori (non dai pannelli liberi)
  useEffect(() => {
    if (!largo) return
    const fuori = (e: PointerEvent) => { const t = e.target as HTMLElement; if (!el.current?.contains(t) && !t.closest('.ng-pannello')) setLargo(false) }
    addEventListener('pointerdown', fuori)
    return () => removeEventListener('pointerdown', fuori)
  }, [largo])

  // Tab e Maiusc+Tab, solo quando non si sta scrivendo altrove
  useEffect(() => {
    const tasto = (e: KeyboardEvent) => {
      if (e.key !== 'Tab' || (document.activeElement !== document.body && !el.current?.contains(document.activeElement))) return
      const gemella = schermata.startsWith('officina') ? schermata.replace(/^officina/, 'tavolo') : schermata.replace(/^tavolo/, 'officina')
      const meta = e.shiftKey ? gemella : pagina?.tab
      if (!meta || !strada(albero, meta).length || meta === schermata) return
      e.preventDefault(); scegli(meta)
    }
    addEventListener('keydown', tasto)
    return () => removeEventListener('keydown', tasto)
  }, [albero, schermata, pagina, scegli])

  // ---------- cilindri ----------
  const righe: { lista: VoceNavigazione[]; sel: number }[] = [{ lista: albero, sel: albero.findIndex((v) => v.id === percorso[0]?.id) }]
  const quante = Math.max(CILINDRI, percorso.length + (percorso.at(-1)?.figli.length ? 1 : 0))
  for (let k = 1; k < quante; k++) { const lista = percorso[k - 1]?.figli ?? []; righe.push({ lista, sel: lista.findIndex((v) => v.id === percorso[k]?.id) }) }
  const centro = (k: number) => { const { lista, sel } = righe[k], n = lista.length; return n ? (((fuoco[k] ?? Math.max(0, sel)) % n) + n) % n : -1 }
  const ruota = (k: number, verso: number) => {
    const n = righe[k].lista.length
    if (!n) return
    const f = centro(k) + verso
    setFuoco({ ...fuoco, [k]: n > 2 * LATI + 1 ? ((f % n) + n) % n : Math.max(0, Math.min(n - 1, f)) })
    setScatto({ k, verso, n: (scatto?.n ?? 0) + 1 })
  }
  const rotella = useRef(ruota); rotella.current = ruota
  const cilindri = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const c = cilindri.current
    if (!c) return
    const gira = (e: WheelEvent) => { const k = (e.target as HTMLElement).closest<HTMLElement>('[data-cil]')?.dataset.cil; if (k === undefined) return; e.preventDefault(); rotella.current(Number(k), e.deltaY > 0 ? 1 : -1) }
    c.addEventListener('wheel', gira, { passive: false })
    return () => c.removeEventListener('wheel', gira)
  }, [largo])
  const cilindro = (k: number) => {
    const { lista, sel } = righe[k], n = lista.length, f = centro(k), giro = n > 2 * LATI + 1
    const lato = (verso: number) => Array.from({ length: LATI }, (_, i) => {
      let j = f + verso * (i + 1)
      if (giro) j = ((j % n) + n) % n
      else if (j < 0 || j >= n) return <span key={i} className={`ng-ci vuota l${i + 1}`} />
      return <button key={i} type="button" className={`ng-ci l${i + 1}${j === sel ? ' acceso' : ''}`} title={lista[j].nome}
        onClick={(e) => { e.stopPropagation(); setFuoco({ ...fuoco, [k]: j }); setScatto({ k, verso: j > f ? 1 : -1, n: (scatto?.n ?? 0) + 1 }) }}>{sigla(lista[j].nome)}</button>
    })
    const gira = scatto?.k === k ? (scatto.verso > 0 ? ' giraS' : ' giraD') : ''
    return <div key={scatto?.k === k ? `${k}-${scatto.n}` : k} className={`ng-cilindro${gira}`} data-cil={k} data-amb={percorso[0]?.id}>
      <span className="ng-lato">{n ? lato(-1).reverse() : null}</span>
      {n ? <button type="button" className={`ng-cc${f === sel ? ' acceso' : ' attesa'}${lista[f].figli.length ? ' ha' : ''}`} data-amb={k === 0 ? lista[f].id : undefined} title={f === sel ? lista[f].nome : `Vai a ${lista[f].nome}`}
        onClick={(e) => { e.stopPropagation(); if (f !== sel) scegli(lista[f].id) }}>{lista[f].nome}</button> : <span className="ng-cc vuoto">—</span>}
      <span className="ng-lato">{n ? lato(1) : null}</span>
    </div>
  }

  // ---------- fasce ----------
  const fasce: VoceNavigazione[][] = [albero]
  for (const id of scelte) { const v = fasce.at(-1)!.find((x) => x.id === id); if (!v?.figli.length) break; fasce.push(v.figli) }
  const casella = (b: number, v: VoceNavigazione) => {
    const ora = Date.now(), doppio = ultimo.current?.id === v.id && ora - ultimo.current.t < DOPPIO
    ultimo.current = doppio ? null : { id: v.id, t: ora }
    if (doppio) return scegli(v.id)
    // un passaggio acceso riporta alla sua fascia (le fasce sotto si chiudono); un'altra casella si sceglie
    setScelte(acceso(v.id) ? percorso.slice(0, b + 1).map((x) => x.id) : [...scelte.slice(0, b), v.id])
  }

  const linguettaScelta = (l: Linguetta) => { setLinguetta(l); setLargo(true) }

  return (
    <nav ref={el} className={`ng-tc${largo ? ' largo' : ''}`} aria-label="Telecomando: navigazione fra le pagine"
      onClick={(e) => { if (!largo && !(e.target as HTMLElement).closest('button, [data-ruota], .ng-pannello, .ng-richiesta, .ng-conferma-tempo')) setLargo(true) }}>
      <div className="ng-tc-testa">
        <button type="button" className="ng-tc-impostazioni" aria-pressed={impostazioni} title="Impostazioni" aria-label="Impostazioni" onClick={apriImpostazioni}>
          <svg viewBox="0 0 512 512" fill="currentColor" aria-hidden="true" dangerouslySetInnerHTML={{ __html: icona('gi-0929')?.svg ?? '' }} />
        </button>
        <span className="ng-spazio" />
        <button type="button" className="ng-tc-maniglia" onClick={() => setLargo(!largo)}>{largo ? '◂ Riduci' : '▸ Apri tutto'}</button>
      </div>
      <Orologio campagna={campagna} largo={largo} avvisa={avvisa} alData={setData} />
      <div className="ng-barra-stato" role="toolbar" aria-label="Barra di stato">
        {PULSANTIERA.map(([id, nome, ico]) => <button key={id} type="button" aria-pressed={largo && linguetta === id} onClick={() => linguettaScelta(id)}
          className={id === 'musica' && adesso ? `${adesso.silenzio ? 'zitto' : ''}${adesso.momento?.stato === 'pronto' ? ' pulsa' : ''}` : undefined}
          title={id === 'calendario' && data ? `${data.giorno} ${data.nomeMese} · ${data.stagione}` : id === 'musica' && adesso ? `Musica: ${adesso.suona.nome}${adesso.momento?.stato === 'pronto' ? ' · momento pronto' : ''}` : `${nome}: la sua schermata nella pulsantiera`}>{id === 'calendario' ? (data ? `Giorno ${data.giorno}` : nome) : <Icona codice={ico} titolo={nome} />}</button>)}
        <button type="button" aria-pressed={tv} onClick={() => setTv(!tv)} title="Cosa mostra la TV: pannello libero"><Icona codice="gi-3885" titolo="TV" /></button>
      </div>
      {largo
        ? <div className={`ng-fasce n${fasce.length}`} data-amb={scelte[0]}>
            <div className="ng-lcd" title="Il percorso acceso">{percorso.map((v) => v.nome).join(' › ') || '—'}</div>
            {fasce.map((voci, b) => <div key={b ? scelte[b - 1] : 'ambienti'} className="ng-fascia" role="group" aria-label={`Fascia ${b + 1}`}>
              {voci.map((v) => <button key={v.id} type="button" className={`${acceso(v.id) ? 'acceso' : ''}${scelte[b] === v.id ? ' scelta' : ''}`} data-amb={b === 0 ? v.id : undefined}
                aria-current={v.id === schermata ? 'page' : undefined} title={`${v.nome} · clic: le sue voci · doppio clic: apri`}
                onClick={() => casella(b, v)}>{v.nome}</button>)}
            </div>)}
          </div>
        : <div className="ng-cilindri" ref={cilindri} onPointerLeave={() => { setFuoco({}); setScatto(null) }}>{righe.map((_, k) => cilindro(k))}</div>}
      {largo && <section className="ng-pulsantiera" aria-label="Pulsantiera">
        <b>{linguetta === 'musica' && pagina?.ambiente === 'officina' ? 'Suono · tool rapidi' : PULSANTIERA.find(([id]) => id === linguetta)?.[1] ?? 'Pulsantiera'}</b>
        {linguetta === 'musica' && pagina?.ambiente === 'officina'
          ? <Rapidi apriSuono={() => scegli('officina-suono')} avvisa={avvisa} />
          : linguetta === 'musica'
          ? <Musica adesso={adesso} cambia={setAdesso} ambiente={pagina?.ambiente} avvisa={avvisa} apriSuono={() => scegli('officina-suono')} />
          : <p className="ng-tenue">Da progettare: si costruisce piano piano, per ambiente e momento.</p>}
      </section>}
      {pagina?.ambiente === 'tavolo' && <Giocatori largo={largo} mostra={mostra} avvisa={avvisa} />}
      {tv && <Pannello id="tv" titolo="TV" chiudi={() => setTv(false)}>
        <p className="ng-tenue">Cosa mostra la TV ai giocatori: da collegare.</p>
      </Pannello>}
    </nav>
  )
}
