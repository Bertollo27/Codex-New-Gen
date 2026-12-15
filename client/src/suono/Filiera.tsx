// I PASSI DELLA FILIERA con cui un asset è entrato (RV8), letti dal back: comune a effetti, campioni e spartiti.

import { useEffect, useState } from 'react'
import { azione } from '../server.ts'
import type { RigaPasso } from '../../../condiviso/tipi.ts'

const NOMI_PASSI: Record<string, string> = { fonte: '1 Fonte', analisi: '2 Analisi tecnica', tag: '3 Tag', nome: '4 Nome e codice', revisione: '5 Revisione' }
const SEGNO: Record<string, string> = { ok: '✓', dubbio: '?', no: '✗' }

/** I passi della filiera con cui un effetto è entrato (letti dal back, scritti al suo ingresso). */
export function Filiera({ codice }: { codice: string }) {
  const [p, setP] = useState<RigaPasso[] | null>(null)
  useEffect(() => { azione<RigaPasso[]>('asset.filiera', { codice }).then(setP, () => setP([])) }, [codice])
  if (!p) return <p className="ng-tenue">…</p>
  if (!p.length) return <p className="ng-tenue">Entrato senza filiera.</p>
  return <ol className="su-filiera">{p.map((x) => <li key={x.passo} className={`esito-${x.esito}`}><b>{SEGNO[x.esito]} {NOMI_PASSI[x.passo] ?? x.passo}</b>{x.righe.map((r, i) => <small key={i}>{r}</small>)}</li>)}</ol>
}

