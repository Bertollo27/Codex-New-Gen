// LO STATO DELLE NOTE nella pagina di un banco (avvisi.ts nel processo principale le spedisce): accanto alla chat o
// alla nota, un segno per nota (⏳ in attesa, ✉ inviata, 👁 letta, 💬 risposta). Qui niente Node: la pagina riceve
// l'elenco dal suo ponte e lo disegna con mostraAvvisi.

export type StatoAvviso = 'in_attesa' | 'inviata' | 'letta' | 'risposta'
export interface AvvisoVisto { id: string; testo: string; stato: StatoAvviso; tentativi: number; errore?: string; fotoTolta?: boolean; risposta?: { testo: string } }

/** Come si mostra uno stato: simbolo e parola. */
export function statoLeggibile (a: Pick<AvvisoVisto, 'stato' | 'tentativi'>): { simbolo: string; testo: string } {
  switch (a.stato) {
    case 'in_attesa': return { simbolo: '⏳', testo: a.tentativi ? `in attesa di rete (${a.tentativi} tentativi)` : 'in attesa di invio' }
    case 'inviata': return { simbolo: '✉', testo: 'inviata a Claude' }
    case 'letta': return { simbolo: '👁', testo: 'letta' }
    case 'risposta': return { simbolo: '💬', testo: 'c\'è una risposta' }
  }
}

/** Disegna l'elenco nell'elemento dato (dalla più nuova); ad avvisi spenti lo dice. Solo testo, niente HTML dalle note. */
export function mostraAvvisi (el: HTMLElement, note: AvvisoVisto[], acceso: boolean): void {
  el.replaceChildren()
  const riga = (t: string, titolo?: string) => { const d = document.createElement('div'); d.textContent = t; if (titolo) d.title = titolo; el.append(d); return d }
  if (!acceso) riga('Avvisi a Claude spenti: le note restano qui e partono quando li accendi.')
  for (const a of [...note].reverse()) {
    const s = statoLeggibile(a)
    riga(`${s.simbolo} ${a.testo.length > 60 ? a.testo.slice(0, 59) + '…' : a.testo}`, s.testo + (a.errore ? ` · ${a.errore}` : '') + (a.fotoTolta ? ' · foto troppo grande, partita senza' : ''))
    if (a.risposta) riga(`   ↳ ${a.risposta.testo}`)
  }
}
