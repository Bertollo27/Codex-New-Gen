// 🔍 SCANSIONE A PEZZI nella pagina (Nico 21/12 06:45: «automatizzerei… i pezzi ancora da classificare, poi io passo
// in una schermata di review con un pennello»). All'apertura di un modello senza la voce «pezzi_proposta» il programma
// chiede il lavoro al riconoscitore residente; la pagina ripassa ogni 10 s (al massimo 30 minuti) e, quando la voce
// c'è, la passa al Colore (suFatta) che ne fa i pezzi da rivedere zona per zona. Il master intanto lavora: non aspetta.
import type { StatoCatena } from '../forme/fascicolo.ts'
import type { Risposta } from '../forme/pagina.ts'

type Chiama = <T>(f: () => Promise<Risposta<T>>, attesa?: string) => Promise<T | null>
const OGNI = 10_000, GIRI = 180

export class PannelloScansione {
  suFatta: (c: StatoCatena[]) => void = () => {}
  private codice: string | null = null
  private nfacce = 0
  private giro = 0
  private chiama: Chiama; private $: (id: string) => HTMLElement

  constructor (chiama: Chiama, $: (id: string) => HTMLElement) {
    this.chiama = chiama; this.$ = $
    $('bScansiona').addEventListener('click', () => { if (this.codice) void this.giri(this.codice, true) })
  }

  private stato (testo: string, bottone: string | null) {
    this.$('statoScansione').textContent = testo
    const b = this.$('bScansiona') as HTMLButtonElement
    b.hidden = bottone == null; if (bottone) b.textContent = bottone
  }

  /** Il modello aperto: se la scansione c'è già, niente; se no si chiede (o si guarda quella in corso). */
  apri (codice: string, c: StatoCatena[], nfacce: number) {
    this.codice = codice; this.nfacce = nfacce; this.giro++
    if (c.find((x) => x.voce === 'pezzi_proposta')?.stato !== 'manca') { this.stato('', '↻ Rifai la scansione'); return }
    void this.giri(codice, true)
  }

  private async giri (codice: string, avvia: boolean) {
    const g = ++this.giro
    this.stato('🔍 Scansione a pezzi: la chiedo al riconoscitore…', null)
    for (let i = 0; i <= GIRI; i++) {
      if (i) await new Promise((ok) => setTimeout(ok, OGNI))
      if (g !== this.giro || codice !== this.codice) return
      const r = await this.chiama(() => window.banco.scansione(codice, this.nfacce, avvia && i === 0))
      if (g !== this.giro || codice !== this.codice) return
      if (!r) { this.stato('🔍 Scansione a pezzi: ferma.', '↻ Riprova la scansione'); return }
      if (r.stato === 'fatto') { this.stato('', '↻ Rifai la scansione'); this.suFatta(r.catena); return }
      if (r.stato === 'ferma') { this.stato(`🔍 Scansione a pezzi ferma: ${r.nota ?? ''}`, '↻ Riprova la scansione'); return }
      this.stato(`🔍 Scansione a pezzi: ${r.nota ?? 'il riconoscitore lavora'}… (${Math.round(i * OGNI / 60000)} min). Intanto puoi lavorare.`, null)
    }
    this.stato('🔍 Scansione a pezzi: nessuna risposta in 30 minuti. Il riconoscitore è acceso?', '↻ Riprova la scansione')
  }
}
