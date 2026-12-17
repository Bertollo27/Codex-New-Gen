// Il pannello «Richieste delle quest», sempre di lato nell'editor del Luogo (formato comune PC-QUE4): quello che i passi
// delle quest chiedono a questo luogo, diviso in Da posare, Incongrue, Dubbi e Posate. Mostra e manda azioni.

import { Nota } from '../Guida.tsx'
import type { LuogoBM, RichiestaLuogo } from '../../../moduli/mappe/forme/luogo.ts'
import type { Scelta } from './EditorLuogo.tsx'

const GRUPPI: [RichiestaLuogo['stato'], string, string][] = [['posare', 'Da posare', 'Da posare'], ['incongrua', 'Incongrue', 'Incongrua'], ['dubbio', 'Dubbi', 'Dubbio'], ['posata', 'Posate', 'Posata']]
interface Props {
  L: LuogoBM; fai: (nome: string, dati?: unknown) => Promise<LuogoBM | null>; mostra: (id: string) => void; avvisa: (t: string) => void
  scegli: Scelta; posa: (richiesta: string) => void
}

export function RichiesteQuest({ L, fai, mostra, avvisa, scegli, posa }: Props) {
  const posate = L.richieste.filter((r) => r.stato === 'posata').length
  return <details className="lg-richieste" open>
    <summary>📍 Richieste delle quest <small>{posate}/{L.richieste.length} posate</small></summary>
    <Nota n={5} titolo="Richieste delle quest">Le scrive l'editor delle Quest dal passo: cosa serve, dove, con quali proprietà. Il programma controlla da solo se la mappa le rispetta; «Correggi come chiede» sistema l'elemento in un colpo.</Nota>
    {GRUPPI.map(([st, titolo, una]) => {
      const qui = L.richieste.filter((r) => r.stato === st)
      return qui.length > 0 && <section key={st}><h4>{titolo}</h4>{qui.map((r) => <div key={r.id} className="lg-richiesta">
        <b><span className={`lg-stato-req ${st}`}>{una}</span> {r.cosa}</b>
        <small>{r.dove || 'dove: ?'} · {r.proprieta}</small>
        {r.perche && <small>→ {r.perche}</small>}
        <div className="lg-riga">
          {st === 'posare' && r.posabile && <button type="button" className="mini" onClick={() => { posa(r.id); avvisa(`Tocca dove mettere: ${r.cosa} (${r.dove})`) }}>📍 Posa</button>}
          {st === 'dubbio' && <button type="button" className="mini" onClick={async () => { const s = await scegli('stanza'); if (s?.stanza && await fai('mappe.luogo.richiesta.dove', { id: r.id, stanza: s.stanza })) avvisa(`«${r.cosa}» va in «${s.nome}»: ora è da posare`) }}>Scegli la stanza</button>}
          {r.elemento && <button type="button" className="mini" onClick={() => mostra(r.elemento!)}>Mostra</button>}
          {r.correggibile && <button type="button" className="mini" onClick={async () => { if (await fai('mappe.luogo.richiesta.correggi', { id: r.id })) { mostra(r.elemento!); avvisa('Corretto come chiede la quest') } }}>Correggi come chiede</button>}
          <button type="button" className="mini" title="Apre il passo nell'editor delle quest (da collegare)" onClick={() => avvisa(`«${r.passo}»: l'editor delle quest è da collegare`)}>↗ {r.passo.split(' · ')[0]}</button>
        </div>
      </div>)}</section>
    })}
  </details>
}
