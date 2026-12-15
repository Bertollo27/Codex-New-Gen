// Le CONNESSIONI di una spina del centralino (A34): quali servizi si possono chiamare, accenderli e spegnerli,
// provarli, e collegarne uno nuovo. La chiave si scrive in un campo protetto e va dritta in cassaforte:
// il server non la rimanda mai indietro.

import { useCallback, useEffect, useState } from 'react'
import { azione } from './server.ts'
import type { Connessione, Servizio, Spina } from '../../condiviso/tipi.ts'

// dove si chiede la chiave personale di un servizio (pagina del servizio, si apre nel browser)
const DOVE_CHIAVE: Record<string, { url: string; passi: string }> = {
  freesound: { url: 'https://freesound.org/apiv2/apply/', passi: 'Entra con il tuo account Freesound (gratuito), compila il modulo con un nome qualsiasi (es. «Codex NG») e copia la «Client secret/Api key».' },
}

export function Connessioni({ spina, avvisa, cambiate }: { spina: Spina; avvisa: (t: string) => void; cambiate?: () => void }) {
  const [servizi, setServizi] = useState<Servizio[]>([])
  const [conn, setConn] = useState<Connessione[]>([])
  const [chiavi, setChiavi] = useState<Record<string, string>>({})
  const [cartelle, setCartelle] = useState<Record<string, string>>({})
  const [lavoro, setLavoro] = useState<string | null>(null)
  const errore = useCallback((e: Error) => avvisa(e.message), [avvisa])
  const leggi = useCallback(() => Promise.all([azione<Servizio[]>('centralino.servizi'), azione<Connessione[]>('centralino.connessioni')])
    .then(([s, c]) => { setServizi(s.filter((x) => x.spine.includes(spina) && x.cerca)); setConn(c.filter((x) => x.spine.includes(spina))) }, errore), [spina, errore])
  useEffect(() => { leggi() }, [leggi])
  const fai = async (chi: string, nome: string, dati: unknown) => {
    setLavoro(chi)
    try { await azione(nome, dati); await leggi(); cambiate?.() } catch (e) { errore(e as Error) }
    setLavoro(null)
  }
  return <div className="ng-connessioni">
    {servizi.map((s) => {
      const c = conn.find((x) => x.servizio === s.id), dove = DOVE_CHIAVE[s.id]
      return <div key={s.id} className={`ng-conn${c?.accesa ? ' accesa' : ''}`}>
        <b>{s.nome}</b> <small className="ng-tenue">{s.chiedeChiave ? 'chiede una chiave personale gratuita' : s.tipo === 'locale' ? 'sul tuo PC' : 'senza chiave'}</small>
        {c ? <span className="ng-riga">
          <button type="button" aria-pressed={c.accesa} disabled={lavoro === s.id} onClick={() => fai(s.id, 'centralino.cambia', { codice: c.codice, accesa: !c.accesa })}>{c.accesa ? 'Accesa' : 'Spenta'}</button>
          <button type="button" disabled={lavoro === s.id} onClick={() => fai(s.id, 'centralino.prova', { codice: c.codice })}>Prova</button>
          {c.ultimoEsito && <small className="ng-tenue">{c.ultimoEsito}</small>}
        </span> : <form className="ng-riga" onSubmit={(e) => { e.preventDefault(); fai(s.id, 'centralino.collega', { servizio: s.id, spine: [spina], ...(s.chiedeChiave ? { chiave: chiavi[s.id] ?? '' } : {}), ...(s.tipo === 'locale' && !s.indirizzo ? { indirizzo: cartelle[s.id] ?? '' } : {}) }) }}>
          {s.chiedeChiave && <input type="password" autoComplete="off" spellCheck={false} placeholder="Incolla qui la chiave" value={chiavi[s.id] ?? ''} onChange={(e) => setChiavi({ ...chiavi, [s.id]: e.target.value })} />}
          {s.tipo === 'locale' && !s.indirizzo && <input placeholder="Cartella sul PC, es. D:\\DOUNGEON MASTER\\Librerie\\suoni" value={cartelle[s.id] ?? ''} onChange={(e) => setCartelle({ ...cartelle, [s.id]: e.target.value })} />}
          <button type="submit" disabled={lavoro === s.id || (s.chiedeChiave && !chiavi[s.id]?.trim()) || (s.tipo === 'locale' && !s.indirizzo && !cartelle[s.id]?.trim())}>Collega e accendi</button>
        </form>}
        {!c && dove && <small className="ng-tenue">Per la chiave: <a href={dove.url} target="_blank" rel="noopener">{dove.url}</a>. {dove.passi} La chiave va nella cassaforte del programma e non si vede più.</small>}
      </div>
    })}
    {!servizi.length && <p className="ng-tenue">Nessun servizio sa cercare su questa spina.</p>}
  </div>
}
