// I GIOCATORI nel telecomando (Nico 15/12/2026): solo al Tavolo e solo con giocatori connessi. Da ridotto una riga per
// giocatore: token (porta al PG sulla mappa), barra dei PF, scheda, inventario, cosa vede sul suo dispositivo, stato
// della connessione. Da aperto restano token, PF e stato. Il token BRILLA: rosso = bloccato, aspetta il master (clic =
// la sua richiesta e il fuoco sull'entità); giallo = mano alzata. Il rosso vince sempre.

import { useEffect, useState } from 'react'
import { azione } from '../server.ts'
import { Icona } from '../Icona.tsx'

// copia della forma di «tavolo.giocatori» finché l'azione è simulata (poi viene da condiviso/tipi.ts)
interface Richiesta { tipo: 'blocco' | 'mano'; testo: string; entita?: string }
interface Giocatore {
  profilo: string; nome: string; pg: string | null; nomePg: string | null; pf: { ora: number; max: number } | null
  connessione: 'collegato' | 'distratto' | 'assente'; dispositivo: string; richieste: Richiesta[]
}
const STATO = { collegato: 'Collegato', distratto: 'Distratto (app in secondo piano)', assente: 'Non collegato' }
const sigla = (n: string) => n.split(/\s+/).map((p) => p[0]).join('').slice(0, 2).toUpperCase()
// la richiesta che conta: il blocco vince sempre sulla mano
const urgente = (g: Giocatore) => g.richieste.find((r) => r.tipo === 'blocco') ?? g.richieste.find((r) => r.tipo === 'mano')

export function Giocatori({ largo, mostra, avvisa }: { largo: boolean; mostra: (entita: string) => void; avvisa: (t: string) => void }) {
  const [giocatori, setGiocatori] = useState<Giocatore[]>([])
  const [aperta, setAperta] = useState<{ g: Giocatore; r: Richiesta } | null>(null)
  useEffect(() => { azione<Giocatore[]>('tavolo.giocatori').then(setGiocatori, (e) => avvisa(e.message)) }, [avvisa])
  if (!giocatori.some((g) => g.connessione === 'collegato')) return null

  const tocca = (g: Giocatore) => {
    const r = urgente(g)
    if (r?.tipo === 'blocco') { setAperta({ g, r }); if (r.entita) mostra(r.entita) }
    else if (g.pg) mostra(g.pg)
    else avvisa(`${g.nome} non ha ancora un PG`)
  }
  const da = (cosa: string) => () => avvisa(`${cosa}: da collegare`)

  return (
    <section className={`ng-giocatori${largo ? ' largo' : ''}`} aria-label="Giocatori al tavolo">
      {giocatori.map((g) => {
        const r = urgente(g)
        return <div key={g.profilo} className="ng-giocatore">
          <button type="button" className={`ng-token${r ? ' ' + r.tipo : ''}`} onClick={() => tocca(g)}
            title={`${g.nomePg ?? g.nome}${r ? ' · ' + r.testo : ''}`}>{sigla(g.nomePg ?? g.nome)}</button>
          <span className="ng-gioc-mezzo">
            {!largo && <span className="ng-gioc-nome">{g.nomePg ?? g.nome}</span>}
            {g.pf && (largo ? <small>{g.pf.ora}/{g.pf.max}</small>
              : <span className="ng-pf" title={`PF ${g.pf.ora} su ${g.pf.max}`}><i style={{ width: `${100 * g.pf.ora / g.pf.max}%` }} /></span>)}
          </span>
          <i className={`ng-conn ${g.connessione}`} title={`${STATO[g.connessione]} · ${g.dispositivo}`} />
          {!largo && <>
            <button type="button" disabled={!g.pg} onClick={() => g.pg && mostra(g.pg)} title="Scheda: pronta in Bacheca e aperta come bolla sulla mappa">Scheda</button>
            <button type="button" disabled={!g.pg} onClick={() => g.pg && mostra(g.pg)} title="Inventario: la bolla del PG sulla mappa" aria-label="Inventario"><Icona codice="gi-2095" titolo="Inventario" /></button>
            <button type="button" onClick={da('Cosa vede sul suo dispositivo')} title="Cosa vede sul suo dispositivo (da collegare)" aria-label="Cosa vede"><Icona codice="gi-0435" titolo="Cosa vede sul suo dispositivo" /></button>
          </>}
        </div>
      })}
      {aperta && <div className="ng-richiesta" role="dialog" aria-label={`Richiesta di ${aperta.g.nome}`}>
        <b>{aperta.g.nomePg ?? aperta.g.nome} aspetta te</b>
        <p>{aperta.r.testo}</p>
        <button type="button" onClick={() => setAperta(null)}>Chiudi</button>
      </div>}
    </section>
  )
}
