// LAVORO NON SALVATO (Nico 22/12): la pagina dice al programma che cosa non è ancora sul disco, così prima di chiudere
// (una scheda o tutta la finestra) compare il conto degli elementi non salvati con «Salva tutti», «Continua senza
// salvare» e «Annulla». Il programma la interroga con executeJavaScript (schede.ts, chiusura.ts).

export interface LavoroNonSalvato {
  /** gli elementi non ancora sul disco, in parole («punti dello scheletro», «zone e pezzi»); [] = tutto salvato */
  conto (): string[]
  /** salva subito tutto quello che si può */
  salvaTutto (): Promise<void>
}

/** Nome con cui il programma trova il lavoro non salvato nella pagina. */
export const NOME_LAVORO = 'lavoroNonSalvato'

export function registraLavoroNonSalvato (l: LavoroNonSalvato) {
  const g = globalThis as unknown as Record<string, unknown>
  g[NOME_LAVORO] = {
    conto: () => l.conto(),
    salvaTutto: async () => { await l.salvaTutto(); return l.conto() },
  }
  // riserva: se il programma non chiede (pagina aperta in altro modo), resta la domanda del browser
  globalThis.addEventListener?.('beforeunload', (e: Event) => { if (l.conto().length) e.preventDefault() })
}
