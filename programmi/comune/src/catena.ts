// LA CATENA A CANCELLI: lo stato di ogni voce si RICAVA dal fascicolo, con una funzione pura. Niente stato a parte da
// tenere allineato: un ritocco a monte cambia una firma e tutto ciò che sta a valle diventa «da rifare». La catena
// (voci, dipendenze, cancelli, versioni dei calcoli) la dà ogni programma col suo catena.json.
import type { Fascicolo, StatoCatena, StatoVoce, Voce } from './forme.ts'
import { firmaVoce } from './firme.ts'

export interface DefVoce { nome: string; dopo: Voce[]; cancello?: string; versione?: string }
export interface DefCatena {
  approvazioni: Record<string, { nome: string; approva: Voce }>; voci: Record<Voce, DefVoce>
  /** versioni dei dati portati da fuori (es. «cantiere») che valgono come fatte finché non arriva il calcolo vero */
  ponte?: string[]
}

/** Le voci in un ordine in cui ognuna viene dopo quelle da cui dipende. */
export function ordine (c: DefCatena): Voce[] {
  const fuori: Voce[] = []; const visti = new Set<Voce>()
  const visita = (v: Voce, giro: Set<Voce>) => {
    if (visti.has(v)) return
    if (giro.has(v)) throw new Error(`catena.json: giro chiuso su ${v}`)
    const d = c.voci[v]; if (!d) throw new Error(`catena.json: voce sconosciuta ${v}`)
    giro.add(v); for (const p of d.dopo) visita(p, giro); giro.delete(v)
    visti.add(v); fuori.push(v)
  }
  for (const v of Object.keys(c.voci)) visita(v, new Set())
  return fuori
}

/** Un'approvazione vale se la voce che approva è fatta e ha ancora la firma approvata. */
export function approvata (f: Fascicolo, c: DefCatena, nome: string, stati: Map<Voce, StatoVoce>): boolean {
  const a = f.approvazioni[nome], def = c.approvazioni[nome]
  if (!a || !def) return false
  return stati.get(def.approva) === 'fatto' && f.voci[def.approva]?.firma === a.firma
}

export function statoCatena (f: Fascicolo, c: DefCatena): StatoCatena[] {
  const stati = new Map<Voce, StatoVoce>(); const fuori: StatoCatena[] = []
  for (const v of ordine(c)) {
    const d = c.voci[v], s = f.voci[v]
    let stato: StatoVoce = 'fatto', nota = ''
    if (d.cancello && !approvata(f, c, d.cancello, stati)) { stato = 'cancello'; nota = 'serve: ' + c.approvazioni[d.cancello].nome }
    else if (!s) { stato = 'manca' }
    else if (firmaVoce({ voce: v, versione: s.versione, parametri: s.parametri, ingressi: s.ingressi, contenuto: s.contenuto }) !== s.firma) { stato = 'da rifare'; nota = 'firma che non torna' }
    else if (d.versione && s.versione !== d.versione && !c.ponte?.includes(s.versione)) { stato = 'da rifare'; nota = `calcolo aggiornato (${s.versione} → ${d.versione})` }
    else {
      const cambiato = d.dopo.find((p) => stati.get(p) !== 'fatto' || f.voci[p]?.firma !== s.ingressi[p])
      if (cambiato) { stato = 'da rifare'; nota = `è cambiato: ${c.voci[cambiato].nome}` }
    }
    stati.set(v, stato); fuori.push({ voce: v, nome: d.nome, stato, nota })
  }
  return fuori
}
