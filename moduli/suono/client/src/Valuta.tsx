// LE SEZIONI DA VOTARE (Nico 17/12/2026): Inizia apre una sezione dalla battuta che si sente, Stop la chiude, poi voto
// 1-10 e nota del perché. La musica intanto continua: si può cambiare mood, tensione o pagina. Il back salva la sezione
// intera per il gusto del compositore; qui si mostra e si mandano azioni.
import { useEffect, useState } from 'react'
import { azione } from './server.ts'
import { Sezione } from './Sezione.tsx'
import type { Orchestra } from '../../cantieri/direttore/esecutore/web.ts'

interface Stato { aperta: { inizio: string; da: number } | null; chiusa: { inizio: string; fine: string; da: number; a: number; battute: number } | null }
interface Voce { id: string; inizio: string; secondi: number; voto: number; nota: string; richieste: number; riassunto: { battute: number; mood: string[]; brani: string[]; tensione: { min: number; media: number; max: number } } }

const durata = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`
const orario = (iso: string) => new Date(iso).toLocaleString('it-IT', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })

export function Valuta({ battuta, orchestra, libreria, fermaDalVivo }: { battuta: () => number | null; orchestra: () => Orchestra; libreria: string; fermaDalVivo: () => void }) {
  const [stato, setStato] = useState<Stato>({ aperta: null, chiusa: null })
  const [voti, setVoti] = useState<Voce[]>([])
  const [voto, setVoto] = useState<number | null>(null)
  const [nota, setNota] = useState('')
  const [errore, setErrore] = useState('')
  const [adesso, setAdesso] = useState(Date.now())
  const prova = async (f: () => Promise<void>) => { setErrore(''); try { await f() } catch (e) { setErrore((e as Error).message) } }
  const ricarica = () => prova(async () => setVoti(await azione<Voce[]>('suono.gusto.valutazioni', { quante: 20 })))
  useEffect(() => {
    void prova(async () => setStato(await azione<Stato>('suono.gusto.stato')))
    void ricarica()
    const t = setInterval(() => setAdesso(Date.now()), 1000)
    return () => clearInterval(t)
  }, [])
  const inizia = () => prova(async () => { setStato(await azione<Stato>('suono.gusto.inizia', { battuta: battuta() })); setVoto(null); setNota('') })
  const ferma = () => prova(async () => setStato(await azione<Stato>('suono.gusto.ferma', { battuta: battuta() })))
  const scarta = () => prova(async () => setStato(await azione<Stato>('suono.gusto.scarta')))
  const salva = () => prova(async () => {
    await azione('suono.gusto.vota', { voto, nota })
    setStato({ aperta: null, chiusa: null }); setVoto(null); setNota(''); await ricarica()
  })
  const { aperta, chiusa } = stato
  return <section className="vv-valuta" aria-label="Valutazione">
    <h2>Valuta una sezione</h2>
    {!aperta && !chiusa && <p><button onClick={() => void inizia()}>● Inizia sezione</button> <span className="vv-quieto">parte dalla battuta che senti adesso; poi puoi cambiare mood o fare altro</span></p>}
    {aperta && <p className="vv-in-corso"><button onClick={() => void ferma()}>■ Stop sezione</button> <span>In valutazione da {durata((adesso - Date.parse(aperta.inizio)) / 1000)}</span> <button className="vv-leggero" onClick={() => void scarta()}>Scarta</button></p>}
    {chiusa && <div className="vv-voto">
      <p>Sezione di {durata((Date.parse(chiusa.fine) - Date.parse(chiusa.inizio)) / 1000)} · {chiusa.battute} battute. Voto a tutta la sezione:</p>
      <div className="vv-dieci" role="group" aria-label="Voto">
        {Array.from({ length: 10 }, (_, i) => i + 1).map((v) => <button key={v} aria-pressed={voto === v} onClick={() => setVoto(v)}>{v}</button>)}
      </div>
      <textarea rows={2} placeholder="Perché, in generale: cosa ti è piaciuto, cosa no, cosa cambieresti" value={nota} onChange={(e) => setNota(e.target.value)} />
      <p><button disabled={voto === null} onClick={() => void salva()}>Salva la valutazione</button> <button className="vv-leggero" onClick={() => void scarta()}>Scarta la sezione</button>
        <span className="vv-quieto">sotto: riascolto, partitura e note su battute, strumenti e singole note</span></p>
      <Sezione orchestra={orchestra} libreria={libreria} fermaDalVivo={fermaDalVivo} />
    </div>}
    {errore && <p className="vv-pericolo">{errore}</p>}
    {voti.length > 0 && <>
      <h3>Ultime sezioni votate</h3>
      <ul className="vv-voti">{voti.map((v) => <li key={v.id}>
        <b>{v.voto}</b> <span className="vv-quieto">{orario(v.inizio)} · {durata(v.secondi)} · {v.riassunto.mood.join(' → ')} · tensione {v.riassunto.tensione.min}-{v.riassunto.tensione.max}</span>
        {v.nota && <div>{v.nota}</div>}
      </li>)}</ul>
    </>}
  </section>
}
