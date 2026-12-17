// Il controllo della pianta e le richieste delle quest (Storia ↔ mappa). Un obbligato che manca si segnala, mai
// bloccante. Profilo dei controlli a matrioska: «leggero» = solo quello che rompe il gioco; «severo» anche le misure.
import type { ElementoLuogo, LuogoBM, RichiestaLuogo } from '../../../../condiviso/luogo.ts'

type ControlloLuogo = LuogoBM['controlli'][number]
type BloccoLuogo = LuogoBM['blocchi'][number]
import { PORTE, box, dentro, lati, vicinoSegmento, type Richiesta, type Stato } from './pianta.ts'

const nome = (s: ElementoLuogo) => s.nome || s.tipo || 'stanza'
const suLato = (e: ElementoLuogo, s: ElementoLuogo) => lati(s.punti!).some(([a, b]) => vicinoSegmento([e.x!, e.y!], a, b).d < .08)
export const stanzaDi = (S: Stato, e: ElementoLuogo) => S.elementi.find((s) => s.cosa === 'stanza' && s.piano === e.piano && dentro([e.x!, e.y!], s.punti!))

export function controlli(S: Stato): ControlloLuogo[] {
  const out: ControlloLuogo[] = [], pianoN = (id: string) => S.piani.find((p) => p.id === id)?.nome ?? id
  const stanze = S.elementi.filter((e) => e.cosa === 'stanza'), porte = S.elementi.filter((e) => e.cosa === 'porta'), pass = S.elementi.filter((e) => e.cosa === 'passaggio')
  if (!stanze.length) out.push({ grado: 'errore', testo: 'Nessuna stanza: disegna almeno una stanza' })
  for (const s of stanze) {
    const ha = porte.some((p) => p.piano === s.piano && p.tipo !== 'finestra' && suLato(p, s)) || pass.some((p) => p.piano === s.piano && dentro([p.x!, p.y!], s.punti!))
    if (!ha) out.push({ grado: 'errore', testo: `«${nome(s)}» (${pianoN(s.piano)}) non ha un ingresso`, id: s.id })
  }
  for (const p of porte) if (!stanze.some((s) => s.piano === p.piano && suLato(p, s)) && !S.elementi.some((m) => m.cosa === 'muro' && m.piano === p.piano))
    out.push({ grado: 'errore', testo: `${PORTE[p.tipo ?? 'chiusa']} non è su un muro`, id: p.id })
  const ordine = S.piani.map((p) => p.id)
  for (const p of pass) {
    const dest = ordine[ordine.indexOf(p.piano) + (p.verso === 'su' ? -1 : 1)]
    if (!dest || !pass.some((q) => q.piano === dest && Math.abs(q.x! - p.x!) < .6 && Math.abs(q.y! - p.y!) < .6))
      out.push({ grado: 'errore', testo: `${p.tipo === 'botola' ? 'Botola' : 'Scala'} senza arrivo (${pianoN(p.piano)})`, id: p.id })
  }
  for (const o of S.elementi.filter((e) => e.cosa === 'oggetto')) {
    if (!stanzaDi(S, o)) out.push({ grado: 'avviso', testo: `${o.tipo} fuori dalle stanze`, id: o.id })
    else if (!o.auto && porte.some((p) => p.piano === o.piano && p.tipo !== 'finestra' && Math.hypot(p.x! - o.x!, p.y! - o.y!) < .9)) out.push({ grado: 'avviso', testo: `${o.tipo} davanti a una porta`, id: o.id })
    if (o.legame && o.grado === 'fuso') out.push({ grado: 'errore', testo: `${o.tipo} è della storia: non può essere «fuso»`, id: o.id, arredo: true })
  }
  if (S.controlli === 'severo') for (const s of stanze) {
    const b = box(s)
    if (b[2] - b[0] < 2 || b[3] - b[1] < 2) out.push({ grado: 'avviso', testo: `«${nome(s)}» è più stretta di 2 caselle (3 m)`, id: s.id })
  }
  return out
}

export function statoRichiesta(S: Stato, r: Richiesta): Omit<RichiestaLuogo, 'id' | 'cosa' | 'dove' | 'proprieta' | 'passo' | 'correggibile' | 'posabile'> & { e?: ElementoLuogo } {
  const e = S.elementi.find((x) => x.legame === r.id)
  if (!r.dove) return { stato: 'dubbio', perche: 'dove vago: scegli una stanza' }
  if (!e) return { stato: 'posare', perche: 'non è sulla mappa' }
  if (r.chiede) for (const [k, v] of Object.entries(r.chiede)) if (e[k as keyof ElementoLuogo] !== v)
    return { stato: 'incongrua', perche: k === 'tipo' ? 'la porta non è chiusa a chiave' : 'non è nascosta', elemento: e.id, e }
  const s = stanzaDi(S, e)
  if (s && e.cosa !== 'porta' && s.nome !== r.dove && s.tipo !== r.dove) return { stato: 'incongrua', perche: `è in «${nome(s)}», la quest dice «${r.dove}»`, elemento: e.id, e }
  if (e.cosa === 'oggetto' && e.grado === 'fuso') return { stato: 'incongrua', perche: 'è «fuso»: al Tavolo non si tocca', elemento: e.id, e }
  return { stato: 'posata', elemento: e.id, e }
}

export const richieste = (S: Stato): RichiestaLuogo[] => S.richieste.map((r) => {
  const { e: _e, ...st } = statoRichiesta(S, r)
  return { id: r.id, cosa: r.cosa, dove: r.dove, proprieta: r.proprieta, passo: r.passo, ...st, correggibile: st.stato === 'incongrua' && !!r.chiede, posabile: !!r.posa }
})

export function blocchi(S: Stato, c: ControlloLuogo[]): BloccoLuogo[] {
  const errPianta = c.filter((x) => x.grado === 'errore' && !x.arredo).length, errArredo = c.filter((x) => x.arredo).length
  const auto = S.elementi.filter((e) => e.origine === 'arredo').length
  return [
    { id: 'pianta', nome: 'Pianta', ...(errPianta ? { stato: 'manca', testo: `obbligato · ${errPianta} da sistemare` } : { stato: 'ok', testo: '✓ pronta' }) },
    { id: 'arredo', nome: 'Arredo', ...(errArredo ? { stato: 'manca', testo: 'oggetti della storia' } : { stato: '', testo: `libero · ${auto} auto` }) },
    { id: 'resa', nome: 'Resa', ...(S.composta ? { stato: 'ok', testo: '✓ composta' } : { stato: '', testo: 'libero' }) },
    { id: 'aggancio', nome: 'Aggancio', ...(S.aggancio.lotto ? { stato: 'ok', testo: '✓ lotto ' + S.aggancio.lotto } : { stato: '', testo: 'libero · staccato' }) },
  ]
}
