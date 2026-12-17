// L'EDITOR DEL SUONO (specs/008-editor-suono): tre zone, come i tre strati del suono. MUSICA DAL VIVO (Strumenti ·
// Spartiti · Direttore), EFFETTI (carte sonore sulle entità), MOMENTI CLOU (brani e passaggio), più i CREDITI.
// La pagina disegna e manda azioni; l'unica cosa che fa da sé è suonare le anteprime (presentazione).
// Il mixer dei tre strati sta sempre in fondo.

import { useCallback, useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { Icona } from '../Icona.tsx'
import { Guida, Nota } from '../Guida.tsx'
import { Strumenti, Spartiti, Direttore } from './Orchestra.tsx'
import { Effetti, Momenti } from './Strati.tsx'
import type { NotaProva, Revisione, StratoSuono, Suono } from '../../../condiviso/tipi.ts'

type Linguetta = 'strumenti' | 'spartiti' | 'direttore' | 'effetti' | 'momenti' | 'crediti'
const ZONE: { nome: string; linguette: [Linguetta, string][] }[] = [
  { nome: 'Musica dal vivo', linguette: [['strumenti', 'Strumenti'], ['spartiti', 'Spartiti'], ['direttore', 'Direttore']] },
  { nome: 'Effetti', linguette: [['effetti', 'Effetti sonori']] },
  { nome: 'Momenti clou', linguette: [['momenti', 'Momenti clou']] },
]
const STRATI: [StratoSuono, string][] = [['orchestra', 'Orchestra'], ['effetti', 'Effetti'], ['momenti', 'Momenti']]

/** Quello che ogni vista riceve: i dati e il modo di mandare un'azione che risponde con il suono intero. */
export interface Ponte { s: Suono; fai: (nome: string, dati?: unknown) => Promise<boolean>; avvisa: (t: string) => void }

// suonare un'anteprima: un solo suono alla volta; «semitoni» trasporta (cambia la velocità, come un campionatore)
let inCorso: HTMLAudioElement | null = null
export function suona(url: string | null, semitoni = 0, fine?: () => void) {
  inCorso?.pause()
  if (!url) return
  const a = new Audio(url)
  a.preservesPitch = false
  a.playbackRate = 2 ** (semitoni / 12)
  if (fine) a.addEventListener('ended', fine)
  a.play().catch(() => {})
  inCorso = a
}
export const ferma = () => inCorso?.pause()

// il test dello strumento: suona le note del brano di prova all'ora giusta, ognuna col suo volume e il suo
// spostamento, e la chiude con una sfumatura breve (niente schiocchi). «ogni» dice quale nota sta suonando.
let prova: { timer: ReturnType<typeof setTimeout>[]; audio: HTMLAudioElement[] } | null = null
export function fermaProva() { prova?.timer.forEach(clearTimeout); prova?.audio.forEach((a) => a.pause()); prova = null }
export function suonaProva(note: NotaProva[], ogni: (n: NotaProva | null) => void) {
  fermaProva()
  const p: NonNullable<typeof prova> = { timer: [], audio: [] }
  prova = p
  for (const n of note) p.timer.push(setTimeout(() => {
    ogni(n)
    if (!n.anteprima) return
    const a = new Audio(n.anteprima)
    a.preservesPitch = false; a.playbackRate = 2 ** (n.semitoni / 12); a.volume = n.forza
    a.play().catch(() => {})
    p.audio.push(a)
    for (let i = 1; i <= 4; i++) p.timer.push(setTimeout(() => { a.volume = n.forza * (1 - i / 4); if (i === 4) a.pause() }, n.durata * 1000 + i * 30))
  }, n.inizio * 1000))
  const ultima = note.at(-1)
  p.timer.push(setTimeout(() => { ogni(null); if (prova === p) prova = null }, ((ultima?.inizio ?? 0) + (ultima?.durata ?? 0)) * 1000 + 300))
}

export function EditorSuono({ avvisa, vai }: { avvisa: (t: string) => void; vai: (s: string) => void }) {
  const [s, setS] = useState<Suono | null>(null)
  // l'Ingresso audio è passato nella pagina «Brani ed effetti» (17/12): chi l'aveva aperto per ultimo riparte dagli strumenti
  const [vista, setVista] = useState<Linguetta>(() => { const x = localStorage.getItem('ng.suono.vista'); return x && x !== 'ingresso' ? x as Linguetta : 'strumenti' })
  const errore = useCallback((e: Error) => avvisa(e.message), [avvisa])
  useEffect(() => { azione<Suono>('suono.leggi').then(setS, errore) }, [errore])
  useEffect(() => { localStorage.setItem('ng.suono.vista', vista) }, [vista])
  const fai = useCallback((nome: string, dati?: unknown) => azione<Suono>(nome, dati).then((x) => { setS(x); return true }, (e) => { errore(e); return false }), [errore])
  if (!s) return <div className="ng-suono" />
  const p: Ponte = { s, fai, avvisa }
  // il percorso che porta a un asset in pareggio pulsa (RV: «si illumina la strada»)
  const pari = (r: Revisione) => r.stato === 'pareggio'
  const pulsa: Partial<Record<Linguetta, boolean>> = {
    strumenti: s.strumenti.some((x) => x.pezzi.some((y) => pari(y.revisione))), effetti: false, momenti: s.brani.some((x) => pari(x.revisione)),
  }
  return (
    <div className="ng-suono">
      <div className="su-scorre"><div className="su-foglio"><Guida chiave="suono">
        <nav className="su-zone" aria-label="Zone dell'editor del suono">
          <Nota n={1} titolo="Tre zone, tre strati del suono">Musica dal vivo è l'orchestra col direttore (strumenti, spartiti, carattere). Effetti sono i suoni legati alle entità. Momenti clou sono i brani per i momenti chiave. Crediti si scrive da solo. Una linguetta che pulsa porta a un asset in pareggio che aspetta la tua decisione.</Nota>
          {ZONE.map((z) => <div key={z.nome} className="su-zona"><small>{z.nome}</small><div>
            {z.linguette.map(([id, nome]) => <button key={id} type="button" aria-pressed={vista === id} className={pulsa[id] ? 'pulsa' : ''} onClick={() => setVista(id)}>{nome}</button>)}
          </div></div>)}
          <div className="su-zona"><small>&nbsp;</small><div><button type="button" onClick={() => vai('officina-suono-brani')} title="La pagina per far entrare brani ed effetti">Brani ed effetti ›</button><button type="button" aria-pressed={vista === 'crediti'} onClick={() => setVista('crediti')}>Crediti</button></div></div>
        </nav>
        {vista === 'strumenti' && <Strumenti {...p} />}
        {vista === 'spartiti' && <Spartiti {...p} />}
        {vista === 'direttore' && <Direttore {...p} />}
        {vista === 'effetti' && <Effetti {...p} />}
        {vista === 'momenti' && <Momenti {...p} />}
        {vista === 'crediti' && <Crediti s={s} />}
      </Guida></div></div>
      <footer className="su-mixer" aria-label="Mixer dei tre strati">
        {STRATI.map(([id, nome]) => <label key={id}>{nome}
          <input type="range" min={0} max={100} value={s.mixer[id]} onChange={(e) => setS({ ...s, mixer: { ...s.mixer, [id]: Number(e.target.value) } })}
            onPointerUp={(e) => fai('suono.mixer.imposta', { strato: id, livello: Number((e.target as HTMLInputElement).value) })}
            onKeyUp={(e) => fai('suono.mixer.imposta', { strato: id, livello: Number((e.target as HTMLInputElement).value) })} />
          <output>{s.mixer[id]}</output></label>)}
      </footer>
    </div>
  )
}

const MOTIVI = ['troppo forte', 'troppo piano', 'timbro sbagliato', 'stonato', 'rumore o click', 'fuori stile']
/** Il piccolo segno «in revisione» che un asset nuovo porta dove è usato: pollici, conto dei voti, decisione del master. */
export function TagRevisione({ codice, r, fai }: { codice: string; r: Revisione; fai: Ponte['fai'] }) {
  const [perche, setPerche] = useState(false)
  if (r.stato === 'approvato') return null
  if (r.stato === 'bocciato') return <span className="su-rev bocciato">bocciato <button type="button" className="mini" onClick={() => fai('revisione.decidi', { codice, esito: 'in revisione' })}>rimetti in revisione</button></span>
  return <span className={`su-rev${r.stato === 'pareggio' ? ' pulsa' : ''}`}>
    <span>{r.stato === 'pareggio' ? 'pareggio: decidi tu' : `in revisione ${r.si + r.no}/10`}</span>
    {r.stato === 'in revisione' && <>
      <button type="button" className="mini" title="Mi piace" onClick={() => fai('revisione.vota', { codice, voto: 'si' })}><Icona codice="gi-3737" /> {r.si}</button>
      <button type="button" className="mini" title="Non mi piace" aria-expanded={perche} onClick={() => setPerche(!perche)}><Icona codice="gi-3736" /> {r.no}</button>
    </>}
    <button type="button" className="mini" onClick={() => fai('revisione.decidi', { codice, esito: 'approvato' })}>Approva</button>
    <button type="button" className="mini" onClick={() => fai('revisione.decidi', { codice, esito: 'bocciato' })}>Boccia</button>
    {perche && <span className="su-perche">Perché no? {MOTIVI.map((m) => <button key={m} type="button" className="mini" onClick={() => { setPerche(false); fai('revisione.vota', { codice, voto: 'no', motivo: m }) }}>{m}</button>)}</span>}
  </span>
}

function Crediti({ s }: { s: Suono }) {
  // ai crediti degli strumenti e dei brani si aggiungono quelli della libreria vera degli effetti sonori
  const [effetti, setEffetti] = useState<Suono['crediti']>([])
  useEffect(() => { azione<Suono['crediti']>('asset.crediti', { libreria: 'effetti-sonori' }).then(setEffetti, () => setEffetti([])) }, [])
  const tutti = [...s.crediti, ...effetti]
  return <section className="su-vista">
    <h2>Crediti</h2>
    <p className="ng-tenue">Si scrivono da soli dalle schede degli asset presi fuori (CC0, pubblico dominio, CC BY 2.5, 3.0 e 4.0). Un asset bocciato esce da qui.</p>
    {tutti.length ? <table className="su-tabella"><thead><tr><th>Asset</th><th>Titolo</th><th>Autore</th><th>Licenza</th><th>Fonte</th></tr></thead><tbody>
      {tutti.map((c) => <tr key={c.codice}><td>{c.nome} <small className="ng-tenue">{c.codice}</small></td><td>{c.titolo}{c.modificato ? ' (modificato)' : ''}</td><td>{c.autore}</td>
        <td>{c.urlLicenza ? <a href={c.urlLicenza} target="_blank" rel="noopener">{c.licenza}</a> : c.licenza}</td><td>{c.fonte ? <a href={c.fonte} target="_blank" rel="noopener">{c.servizio}</a> : c.servizio}</td></tr>)}
    </tbody></table> : <p className="n">Ancora nessun asset preso fuori.</p>}
  </section>
}
